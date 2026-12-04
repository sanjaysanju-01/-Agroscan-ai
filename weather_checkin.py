"""
AgroScan AI - Weather & Field Check-In Module (Open-Meteo Edition).

Uses Open-Meteo's free, keyless Geocoding and Forecast REST APIs strictly from
the Python server/backend with timeouts, TTL caching, and separate error states:
- Geocoding: https://geocoding-api.open-meteo.com/v1/search
- Forecast : https://api.open-meteo.com/v1/forecast

Never fabricates or substitutes sample weather when live weather fails.
Provides cautious scouting reminders (never claiming weather confirms disease or
prescribing treatments) and persistent SQLite field check-in logs.
"""

from __future__ import annotations

import html
import io
import json
import logging
import re
import sqlite3
import time
import uuid
from concurrent.futures import ThreadPoolExecutor, as_completed
from contextlib import closing
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

import requests
from PIL import Image, ImageOps

logger = logging.getLogger("agroscan.weather")
if not logger.handlers:
    logging.basicConfig(level=logging.INFO)

ROOT_DIR = Path(__file__).resolve().parent
DEFAULT_DB_PATH = ROOT_DIR / "data" / "agrosignal_history.db"
CHECKIN_PHOTO_DIR = ROOT_DIR / "data" / "checkin_photos"

OPEN_METEO_GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
OPEN_METEO_FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
REQUEST_TIMEOUT_SECONDS = 8
CACHE_TTL_SECONDS = 600  # 10 minutes server-side TTL cache for live weather
HQ_GEO_CACHE_TTL_SECONDS = 86400  # 24 hours for verified static HQ coordinates

_GEO_CACHE: dict[str, tuple[float, list[dict[str, Any]]]] = {}
_WEATHER_CACHE: dict[tuple[float, float, str], tuple[float, dict[str, Any]]] = {}
_DISTRICT_GEO_CACHE: dict[str, tuple[float, dict[str, Any]]] = {}
_ALL_DISTRICTS_CACHE: dict[str, tuple[float, dict[str, Any]]] = {}

KARNATAKA_DISTRICTS_PORTAL_URL = "https://karnataka.gov.in"
OPEN_METEO_ATTRIBUTION = "Weather data by Open-Meteo (open-meteo.com)"
OPEN_METEO_LICENSE_NOTE_EN = (
    "Non-commercial prototype using Open-Meteo's free API. "
    "Any commercial deployment must follow Open-Meteo's current API licensing terms."
)
OPEN_METEO_LICENSE_NOTE_KN = (
    "ಇದು Open-Meteo ಉಚಿತ API ಬಳಸುವ ವಾಣಿಜ್ಯೇತರ ಪ್ರಾಯೋಗಿಕ ಆವೃತ್ತಿಯಾಗಿದೆ. "
    "ವಾಣಿಜ್ಯ ಬಳಕೆಗೆ Open-Meteo ಪ್ರಸ್ತುತ ಪರವಾನಗಿ ನಿಯಮಗಳನ್ನು ಪಾಲಿಸಬೇಕು."
)
DISTRICT_VARIATION_NOTE_EN = (
    "Headquarters town weather shown here — rain, wind, and temperature can vary across taluks and villages within the district."
)
DISTRICT_VARIATION_NOTE_KN = (
    "ಇಲ್ಲಿ ಜಿಲ್ಲಾ ಕೇಂದ್ರ ಪಟ್ಟಣದ ಹವಾಮಾನ ತೋರಿಸಲಾಗಿದೆ — ಜಿಲ್ಲೆಯ ಬೇರೆ ಬೇರೆ ತಾಲೂಕು ಮತ್ತು ಗ್ರಾಮಗಳಲ್ಲಿ ಮಳೆ ಹಾಗೂ ತಾಪಮಾನ ವ್ಯತ್ಯಾಸವಾಗಬಹುದು."
)

# Official 31 Karnataka Districts (source: Government of Karnataka official district portal, karnataka.gov.in)
# Each entry maps the official district name to its administrative headquarters town and
# verified Open-Meteo Geocoding query aliases (never guessed coordinates or centroids).
KARNATAKA_DISTRICTS: tuple[dict[str, Any], ...] = (
    {"district_en": "Bagalkote", "district_kn": "ಬಾಗಲಕೋಟೆ", "hq_town_en": "Bagalkote", "hq_town_kn": "ಬಾಗಲಕೋಟೆ", "geocode_queries": ("Bagalkot", "Bagalkote")},
    {"district_en": "Ballari", "district_kn": "ಬಳ್ಳಾರಿ", "hq_town_en": "Ballari", "hq_town_kn": "ಬಳ್ಳಾರಿ", "geocode_queries": ("Ballari", "Bellary")},
    {"district_en": "Belagavi", "district_kn": "ಬೆಳಗಾವಿ", "hq_town_en": "Belagavi", "hq_town_kn": "ಬೆಳಗಾವಿ", "geocode_queries": ("Belagavi", "Belgaum")},
    {"district_en": "Bengaluru Rural", "district_kn": "ಬೆಂಗಳೂರು ಗ್ರಾಮಾಂತರ", "hq_town_en": "Devanahalli", "hq_town_kn": "ದೇವನಹಳ್ಳಿ", "geocode_queries": ("Devanahalli",)},
    {"district_en": "Bengaluru South", "district_kn": "ಬೆಂಗಳೂರು ದಕ್ಷಿಣ", "hq_town_en": "Ramanagara", "hq_town_kn": "ರಾಮನಗರ", "geocode_queries": ("Ramanagara", "Closepet")},
    {"district_en": "Bengaluru Urban", "district_kn": "ಬೆಂಗಳೂರು ನಗರ", "hq_town_en": "Bengaluru", "hq_town_kn": "ಬೆಂಗಳೂರು", "geocode_queries": ("Bengaluru", "Bangalore")},
    {"district_en": "Bidar", "district_kn": "ಬೀದರ್", "hq_town_en": "Bidar", "hq_town_kn": "ಬೀದರ್", "geocode_queries": ("Bidar",)},
    {"district_en": "Chamarajanagar", "district_kn": "ಚಾಮರಾಜನಗರ", "hq_town_en": "Chamarajanagar", "hq_town_kn": "ಚಾಮರಾಜನಗರ", "geocode_queries": ("Chamarajanagar",)},
    {"district_en": "Chikkaballapur", "district_kn": "ಚಿಕ್ಕಬಳ್ಳಾಪುರ", "hq_town_en": "Chikkaballapur", "hq_town_kn": "ಚಿಕ್ಕಬಳ್ಳಾಪುರ", "geocode_queries": ("Chik Ballapur", "Chikkaballapur")},
    {"district_en": "Chikkamagaluru", "district_kn": "ಚಿಕ್ಕಮಗಳೂರು", "hq_town_en": "Chikkamagaluru", "hq_town_kn": "ಚಿಕ್ಕಮಗಳೂರು", "geocode_queries": ("Chikkamagaluru", "Chikmagalur")},
    {"district_en": "Chitradurga", "district_kn": "ಚಿತ್ರದುರ್ಗ", "hq_town_en": "Chitradurga", "hq_town_kn": "ಚಿತ್ರದುರ್ಗ", "geocode_queries": ("Chitradurga",)},
    {"district_en": "Dakshina Kannada", "district_kn": "ದಕ್ಷಿಣ ಕನ್ನಡ", "hq_town_en": "Mangaluru", "hq_town_kn": "ಮಂಗಳೂರು", "geocode_queries": ("Mangaluru", "Mangalore")},
    {"district_en": "Davanagere", "district_kn": "ದಾವಣಗೆರೆ", "hq_town_en": "Davanagere", "hq_town_kn": "ದಾವಣಗೆರೆ", "geocode_queries": ("Davangere",)},
    {"district_en": "Dharwad", "district_kn": "ಧಾರವಾಡ", "hq_town_en": "Dharwad", "hq_town_kn": "ಧಾರವಾಡ", "geocode_queries": ("Dharwad",)},
    {"district_en": "Gadag", "district_kn": "ಗದಗ", "hq_town_en": "Gadag", "hq_town_kn": "ಗದಗ", "geocode_queries": ("Gadag",)},
    {"district_en": "Hassan", "district_kn": "ಹಾಸನ", "hq_town_en": "Hassan", "hq_town_kn": "ಹಾಸನ", "geocode_queries": ("Hassan",)},
    {"district_en": "Haveri", "district_kn": "ಹಾವೇರಿ", "hq_town_en": "Haveri", "hq_town_kn": "ಹಾವೇರಿ", "geocode_queries": ("Haveri",)},
    {"district_en": "Kalaburagi", "district_kn": "ಕಲಬುರಗಿ", "hq_town_en": "Kalaburagi", "hq_town_kn": "ಕಲಬುರಗಿ", "geocode_queries": ("Kalaburagi", "Gulbarga")},
    {"district_en": "Kodagu", "district_kn": "ಕೊಡಗು", "hq_town_en": "Madikeri", "hq_town_kn": "ಮಡಿಕೇರಿ", "geocode_queries": ("Madikeri",)},
    {"district_en": "Kolar", "district_kn": "ಕೋಲಾರ", "hq_town_en": "Kolar", "hq_town_kn": "ಕೋಲಾರ", "geocode_queries": ("Kolar",)},
    {"district_en": "Koppal", "district_kn": "ಕೊಪ್ಪಳ", "hq_town_en": "Koppal", "hq_town_kn": "ಕೊಪ್ಪಳ", "geocode_queries": ("Koppal",)},
    {"district_en": "Mandya", "district_kn": "ಮಂಡ್ಯ", "hq_town_en": "Mandya", "hq_town_kn": "ಮಂಡ್ಯ", "geocode_queries": ("Mandya",)},
    {"district_en": "Mysuru", "district_kn": "ಮೈಸೂರು", "hq_town_en": "Mysuru", "hq_town_kn": "ಮೈಸೂರು", "geocode_queries": ("Mysuru", "Mysore")},
    {"district_en": "Raichur", "district_kn": "ರಾಯಚೂರು", "hq_town_en": "Raichur", "hq_town_kn": "ರಾಯಚೂರು", "geocode_queries": ("Raichur",)},
    {"district_en": "Shivamogga", "district_kn": "ಶಿವಮೊಗ್ಗ", "hq_town_en": "Shivamogga", "hq_town_kn": "ಶಿವಮೊಗ್ಗ", "geocode_queries": ("Shivamogga", "Shimoga")},
    {"district_en": "Tumakuru", "district_kn": "ತುಮಕೂರು", "hq_town_en": "Tumakuru", "hq_town_kn": "ತುಮಕೂರು", "geocode_queries": ("Tumakuru", "Tumkur")},
    {"district_en": "Udupi", "district_kn": "ಉಡುಪಿ", "hq_town_en": "Udupi", "hq_town_kn": "ಉಡುಪಿ", "geocode_queries": ("Udupi",)},
    {"district_en": "Uttara Kannada", "district_kn": "ಉತ್ತರ ಕನ್ನಡ", "hq_town_en": "Karwar", "hq_town_kn": "ಕಾರವಾರ", "geocode_queries": ("Karwar",)},
    {"district_en": "Vijayanagara", "district_kn": "ವಿಜಯನಗರ", "hq_town_en": "Hosapete", "hq_town_kn": "ಹೊಸಪೇಟೆ", "geocode_queries": ("Hosapete", "Hospet")},
    {"district_en": "Vijayapura", "district_kn": "ವಿಜಯಪುರ", "hq_town_en": "Vijayapura", "hq_town_kn": "ವಿಜಯಪುರ", "geocode_queries": ("Vijayapura", "Bijapur")},
    {"district_en": "Yadgiri", "district_kn": "ಯಾದಗಿರಿ", "hq_town_en": "Yadgiri", "hq_town_kn": "ಯಾದಗಿರಿ", "geocode_queries": ("Yadgir", "Yadgiri")},
)

_DISTRICT_BY_KEY: dict[str, dict[str, Any]] = {
    d["district_en"].lower(): d for d in KARNATAKA_DISTRICTS
}

REMINDER_FREQUENCIES = ["Daily", "Every 2 days", "Weekly"]

CROP_STAGES = [
    "Seedling / Young plant",
    "Vegetative growth",
    "Flowering",
    "Fruiting / Pod fill",
    "Near harvest",
]

CROP_STAGE_KN = {
    "Seedling / Young plant": "ಸಸಿ ಹಂತ (Seedling)",
    "Vegetative growth": "ಬೆಳವಣಿಗೆ ಹಂತ (Vegetative)",
    "Flowering": "ಹೂವು ಬಿಡುವ ಹಂತ (Flowering)",
    "Fruiting / Pod fill": "ಕಾಯಿ ಕಟ್ಟುವ ಹಂತ (Fruiting)",
    "Near harvest": "ಕೊಯ್ಲಿಗೆ ಹತ್ತಿರ (Near harvest)",
}

# Plain-language WMO weather interpretation codes in English & Kannada
_WMO_WEATHER_MAP: dict[int, dict[str, str]] = {
    0: {"icon": "☀️", "en": "Clear sky", "kn": "ಶುಭ್ರ ಆಕಾಶ", "kind": "clear"},
    1: {"icon": "🌤️", "en": "Mostly clear", "kn": "ಬಹುತೇಕ ಶುಭ್ರ", "kind": "clear"},
    2: {"icon": "⛅", "en": "Partly cloudy", "kn": "ಸ್ವಲ್ಪ ಮೋಡ ಕವಿದಿದೆ", "kind": "cloudy"},
    3: {"icon": "☁️", "en": "Cloudy sky", "kn": "ಮೋಡ ಕವಿದ ಆಕಾಶ", "kind": "cloudy"},
    45: {"icon": "🌫️", "en": "Foggy", "kn": "ಮಂಜು ಕವಿದಿದೆ", "kind": "cloudy"},
    48: {"icon": "🌫️", "en": "Heavy fog", "kn": "ದಟ್ಟ ಮಂಜು", "kind": "cloudy"},
    51: {"icon": "🌦️", "en": "Light drizzle", "kn": "ಸಣ್ಣ ತುಂತುರು ಮಳೆ", "kind": "rain"},
    53: {"icon": "🌦️", "en": "Drizzle", "kn": "ತುಂತುರು ಮಳೆ", "kind": "rain"},
    55: {"icon": "🌧️", "en": "Steady drizzle", "kn": "ನಿರಂತರ ತುಂತುರು ಮಳೆ", "kind": "rain"},
    61: {"icon": "🌦️", "en": "Light rain", "kn": "ಸಣ್ಣ ಮಳೆ", "kind": "rain"},
    63: {"icon": "🌧️", "en": "Rain", "kn": "ಮಳೆ ಬರುತ್ತಿದೆ", "kind": "rain"},
    65: {"icon": "🌧️", "en": "Heavy rain", "kn": "ಭಾರಿ ಮಳೆ", "kind": "rain"},
    66: {"icon": "🌧️", "en": "Cold rain", "kn": "ತಂಪಾದ ಮಳೆ", "kind": "rain"},
    67: {"icon": "🌧️", "en": "Heavy cold rain", "kn": "ಭಾರಿ ತಂಪು ಮಳೆ", "kind": "rain"},
    71: {"icon": "🌨️", "en": "Light snow", "kn": "ಸಣ್ಣ ಹಿಮಪಾತ", "kind": "cloudy"},
    73: {"icon": "🌨️", "en": "Snow", "kn": "ಹಿಮಪಾತ", "kind": "cloudy"},
    75: {"icon": "🌨️", "en": "Heavy snow", "kn": "ಭಾರಿ ಹಿಮಪಾತ", "kind": "cloudy"},
    80: {"icon": "🌦️", "en": "Light rain showers", "kn": "ತುಂತುರು ಮಳೆ ಹನಿಗಳು", "kind": "rain"},
    81: {"icon": "🌧️", "en": "Rain showers", "kn": "ಮಳೆ ಹನಿಗಳು", "kind": "rain"},
    82: {"icon": "⛈️", "en": "Heavy showers", "kn": "ಜೋರು ಮಳೆ", "kind": "rain"},
    95: {"icon": "⛈️", "en": "Thunderstorm", "kn": "ಗುಡುಗು ಸಹಿತ ಮಳೆ", "kind": "rain"},
    96: {"icon": "⛈️", "en": "Storm with hail", "kn": "ಆಲಿಕಲ್ಲು ಮಳೆ", "kind": "rain"},
    99: {"icon": "⛈️", "en": "Strong thunderstorm", "kn": "ಭಾರಿ ಗುಡುಗು ಮಳೆ", "kind": "rain"},
}


def describe_wmo_code(code: Any) -> dict[str, str]:
    try:
        c_int = int(code)
    except (TypeError, ValueError):
        c_int = -1
    return _WMO_WEATHER_MAP.get(
        c_int,
        {"icon": "⛅", "en": "Changing weather", "kn": "ಬದಲಾಗುವ ಹವಾಮಾನ", "kind": "cloudy"},
    )


def clear_weather_cache() -> None:
    _GEO_CACHE.clear()
    _WEATHER_CACHE.clear()
    _DISTRICT_GEO_CACHE.clear()
    _ALL_DISTRICTS_CACHE.clear()


def get_weather_api_config(env_path: Path | None = None) -> dict[str, Any]:
    """Open-Meteo requires no API key; always active on server side."""
    return {
        "configured": True,
        "provider": "Open-Meteo",
        "requires_key": False,
        "attribution": "Weather data by Open-Meteo (open-meteo.com)",
    }


def _parse_lat_lon(location: str) -> tuple[float, float] | None:
    """Detect decimal 'lat,lon' pairs from device GPS coordinates cleanly."""
    match = re.fullmatch(r"\s*(-?\d+(?:\.\d+)?)\s*,\s*(-?\d+(?:\.\d+)?)\s*", str(location or ""))
    if not match:
        return None
    lat = float(match.group(1))
    lon = float(match.group(2))
    if -90.0 <= lat <= 90.0 and -180.0 <= lon <= 180.0:
        return lat, lon
    return None


def _format_place_label(item: dict[str, Any]) -> str:
    parts = [item.get("name"), item.get("admin1"), item.get("country")]
    seen: list[str] = []
    for p in parts:
        clean = str(p or "").strip()
        if clean and clean not in seen:
            seen.append(clean)
    return ", ".join(seen) or "Selected place"


def geocode_location(
    query: str,
    count: int = 6,
    use_cache: bool = True,
) -> dict[str, Any]:
    """
    Search Open-Meteo Geocoding API for matching towns/villages.
    Supports multi-token input like 'Mandya, IN' or 'Mandya, Karnataka' gracefully.
    """
    clean_q = re.sub(r"\s+", " ", str(query or "")).strip()
    if not clean_q:
        return {
            "ok": False,
            "error_type": "empty_location",
            "error_en": "Please enter a village, town, or use your phone location.",
            "error_kn": "ದಯವಿಟ್ಟು ಊರಿನ ಹೆಸರು ಬರೆಯಿರಿ ಅಥವಾ ಫೋನ್ ಸ್ಥಳ ಬಳಸಿ.",
            "candidates": [],
        }

    cache_key = clean_q.lower()
    now = time.monotonic()
    if use_cache and cache_key in _GEO_CACHE:
        ts, cached_cands = _GEO_CACHE[cache_key]
        if (now - ts) < CACHE_TTL_SECONDS:
            return {"ok": True, "candidates": cached_cands, "cached": True}

    parts = [p.strip() for p in clean_q.split(",") if p.strip()]
    search_name = parts[0] if parts else clean_q
    filter_tokens = [p.lower() for p in parts[1:]]

    try:
        resp = requests.get(
            OPEN_METEO_GEOCODING_URL,
            params={"name": search_name, "count": int(count), "language": "en", "format": "json"},
            timeout=REQUEST_TIMEOUT_SECONDS,
        )
        resp.raise_for_status()
        payload = resp.json()
    except requests.Timeout as exc:
        logger.warning("Open-Meteo geocoding timeout for %r: %s", clean_q, exc)
        return {
            "ok": False,
            "error_type": "timeout",
            "error_en": "Weather place lookup took too long. Please try again.",
            "error_kn": "ಸ್ಥಳ ಹುಡುಕಾಟ ತಡವಾಗುತ್ತಿದೆ. ದಯವಿಟ್ಟು ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ.",
            "technical_detail": str(exc),
            "candidates": [],
        }
    except requests.RequestException as exc:
        logger.warning("Open-Meteo geocoding request error for %r: %s", clean_q, exc)
        return {
            "ok": False,
            "error_type": "api_network_error",
            "error_en": "Could not connect to the weather service right now. Check internet and try again.",
            "error_kn": "ಹವಾಮಾನ ಸೇವೆಗೆ ಸಂಪರ್ಕಿಸಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ. ಇಂಟರ್ನೆಟ್ ಪರಿಶೀಲಿಸಿ ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ.",
            "technical_detail": str(exc),
            "candidates": [],
        }
    except Exception as exc:
        logger.exception("Unexpected Open-Meteo geocoding parse failure for %r", clean_q)
        return {
            "ok": False,
            "error_type": "unexpected_error",
            "error_en": "Weather is not available right now.",
            "error_kn": "ಈಗ ಹವಾಮಾನ ಮಾಹಿತಿ ಲಭ್ಯವಿಲ್ಲ.",
            "technical_detail": str(exc),
            "candidates": [],
        }

    raw_results = payload.get("results") or []
    candidates: list[dict[str, Any]] = []
    for item in raw_results:
        lat = item.get("latitude")
        lon = item.get("longitude")
        if lat is None or lon is None:
            continue
        label = _format_place_label(item)
        candidates.append(
            {
                "name": str(item.get("name") or search_name),
                "admin1": str(item.get("admin1") or ""),
                "country": str(item.get("country") or ""),
                "country_code": str(item.get("country_code") or ""),
                "label": label,
                "latitude": round(float(lat), 5),
                "longitude": round(float(lon), 5),
            }
        )

    if filter_tokens and candidates:
        narrowed = []
        for c in candidates:
            hay = f"{c['label']} {c['country_code']}".lower()
            if all((tok == "in" and ("india" in hay or c["country_code"].lower() == "in")) or (tok in hay) for tok in filter_tokens):
                narrowed.append(c)
        if narrowed:
            candidates = narrowed

    if not candidates:
        return {
            "ok": False,
            "error_type": "no_matching_place",
            "error_en": f"No matching village or town found for '{clean_q}'. Try another nearby town name.",
            "error_kn": f"'{clean_q}' ಹೆಸರಿನ ಸ್ಥಳ ಸಿಗಲಿಲ್ಲ. ಹತ್ತಿರದ ದೊಡ್ಡ ಊರಿನ ಹೆಸರು ಬರೆಯಿರಿ.",
            "candidates": [],
        }

    # Deduplicate identical labels cleanly
    deduped: list[dict[str, Any]] = []
    seen_labels: set[str] = set()
    for c in candidates:
        key_l = c["label"].lower()
        if key_l not in seen_labels:
            seen_labels.add(key_l)
            deduped.append(c)

    _GEO_CACHE[cache_key] = (now, deduped)
    return {"ok": True, "candidates": deduped, "cached": False}


def fetch_weather_for_coordinates(
    latitude: float,
    longitude: float,
    location_label: str = "",
    language: str = "en",
    use_cache: bool = True,
) -> dict[str, Any]:
    """
    Fetch real current conditions and a 4-day forecast from Open-Meteo for exact coordinates.
    Caches results by rounded coordinates & language for CACHE_TTL_SECONDS.
    """
    is_kn = language == "kn"
    lat_r = round(float(latitude), 4)
    lon_r = round(float(longitude), 4)
    cache_key = (lat_r, lon_r, "kn" if is_kn else "en")
    now = time.monotonic()

    if use_cache and cache_key in _WEATHER_CACHE:
        ts, cached_res = _WEATHER_CACHE[cache_key]
        if (now - ts) < CACHE_TTL_SECONDS:
            return {**cached_res, "cached": True}

    try:
        resp = requests.get(
            OPEN_METEO_FORECAST_URL,
            params={
                "latitude": lat_r,
                "longitude": lon_r,
                "current": "temperature_2m,apparent_temperature,relative_humidity_2m,precipitation,weather_code,wind_speed_10m",
                "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_sum,precipitation_probability_max",
                "timezone": "auto",
                "forecast_days": 4,
            },
            timeout=REQUEST_TIMEOUT_SECONDS,
        )
        resp.raise_for_status()
        payload = resp.json()
    except requests.Timeout as exc:
        logger.warning("Open-Meteo forecast timeout for (%s, %s): %s", lat_r, lon_r, exc)
        return {
            "ok": False,
            "configured": True,
            "error_type": "timeout",
            "error": (
                "ಹವಾಮಾನ ಮಾಹಿತಿ ಪಡೆಯಲು ತುಂಬಾ ಸಮಯ ಹಿಡಿಯಿತು. ದಯವಿಟ್ಟು ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ."
                if is_kn
                else "Weather service timed out. Please tap Try again."
            ),
            "technical_detail": str(exc),
        }
    except requests.RequestException as exc:
        logger.warning("Open-Meteo forecast request failed for (%s, %s): %s", lat_r, lon_r, exc)
        return {
            "ok": False,
            "configured": True,
            "error_type": "api_network_error",
            "error": (
                "ಹವಾಮಾನ ಸೇವೆಯನ್ನು ತಲುಪಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ. ಇಂಟರ್ನೆಟ್ ಪರಿಶೀಲಿಸಿ ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ."
                if is_kn
                else "Could not connect to the weather service. Please check your internet and try again."
            ),
            "technical_detail": str(exc),
        }
    except Exception as exc:
        logger.exception("Unexpected Open-Meteo response error for (%s, %s)", lat_r, lon_r)
        return {
            "ok": False,
            "configured": True,
            "error_type": "unexpected_error",
            "error": (
                "ಈಗ ಹವಾಮಾನ ಮಾಹಿತಿ ಲಭ್ಯವಿಲ್ಲ."
                if is_kn
                else "Weather is not available right now."
            ),
            "technical_detail": str(exc),
        }

    cur_raw = payload.get("current") or {}
    daily_raw = payload.get("daily") or {}
    wmo_cur = describe_wmo_code(cur_raw.get("weather_code"))

    current = {
        "temp_c": round(float(cur_raw.get("temperature_2m", 0.0)), 1),
        "feels_like_c": round(float(cur_raw.get("apparent_temperature", cur_raw.get("temperature_2m", 0.0))), 1),
        "humidity_pct": int(round(float(cur_raw.get("relative_humidity_2m", 0)))),
        "wind_kph": round(float(cur_raw.get("wind_speed_10m", 0.0)), 1),
        "precip_mm": round(float(cur_raw.get("precipitation", 0.0)), 1),
        "weather_code": cur_raw.get("weather_code"),
        "condition": wmo_cur["kn"] if is_kn else wmo_cur["en"],
        "condition_en": wmo_cur["en"],
        "condition_kn": wmo_cur["kn"],
        "condition_icon": wmo_cur["icon"],
        "condition_kind": wmo_cur["kind"],
    }

    times = daily_raw.get("time") or []
    codes = daily_raw.get("weather_code") or []
    tmaxs = daily_raw.get("temperature_2m_max") or []
    tmins = daily_raw.get("temperature_2m_min") or []
    psums = daily_raw.get("precipitation_sum") or []
    pprobs = daily_raw.get("precipitation_probability_max") or []

    forecast: list[dict[str, Any]] = []
    for idx, d_str in enumerate(times[:4]):
        d_wmo = describe_wmo_code(codes[idx] if idx < len(codes) else -1)
        t_min = round(float(tmins[idx]), 1) if idx < len(tmins) and tmins[idx] is not None else current["temp_c"]
        t_max = round(float(tmaxs[idx]), 1) if idx < len(tmaxs) and tmaxs[idx] is not None else current["temp_c"]
        r_mm = round(float(psums[idx]), 1) if idx < len(psums) and psums[idx] is not None else 0.0
        r_pct = int(round(float(pprobs[idx]))) if idx < len(pprobs) and pprobs[idx] is not None else (65 if r_mm >= 1.0 else 0)
        forecast.append(
            {
                "date": str(d_str),
                "temp_min_c": t_min,
                "temp_max_c": t_max,
                "humidity_pct": current["humidity_pct"],
                "rain_chance_pct": r_pct,
                "rain_mm": r_mm,
                "weather_code": codes[idx] if idx < len(codes) else None,
                "condition": d_wmo["kn"] if is_kn else d_wmo["en"],
                "condition_en": d_wmo["en"],
                "condition_kn": d_wmo["kn"],
                "icon": d_wmo["icon"],
            }
        )

    loc_disp = str(location_label or "").strip() or f"{lat_r:.4f}, {lon_r:.4f}"
    updated_local = datetime.now().strftime("%d %b %Y, %I:%M %p")
    updated_utc = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    result: dict[str, Any] = {
        "ok": True,
        "configured": True,
        "provider": "Open-Meteo",
        "attribution": "Weather data by Open-Meteo (open-meteo.com)",
        "location": loc_disp,
        "latitude": lat_r,
        "longitude": lon_r,
        "timezone": str(payload.get("timezone") or ""),
        "current": current,
        "forecast": forecast,
        "last_updated": updated_local,
        "fetched_at": updated_utc,
        "cached": False,
    }
    result["reminders"] = build_cautious_weather_reminders(result, language=language)
    result["farmer_summary"] = build_farmer_weather_summary(result)

    _WEATHER_CACHE[cache_key] = (now, result)
    return result


def fetch_weather_and_forecast(
    location: str,
    language: str = "en",
    env_path: Path | None = None,
    use_cache: bool = True,
) -> dict[str, Any]:
    """
    Resolve either GPS 'lat,lon' coordinates or a typed village/town name using
    Open-Meteo Geocoding + Forecast APIs strictly on the server.
    Returns candidate places cleanly when multiple locations match.
    """
    is_kn = language == "kn"
    clean_loc = str(location or "").strip()
    if not clean_loc:
        return {
            "ok": False,
            "configured": True,
            "error_type": "empty_location",
            "error": (
                "ದಯವಿಟ್ಟು ಊರಿನ ಹೆಸರು ಬರೆಯಿರಿ, ಉಳಿಸಿದ ಜಮೀನು ಆರಿಸಿ, ಅಥವಾ ಫೋನ್ ಸ್ಥಳ ಬಳಸಿ."
                if is_kn
                else "Please tap a saved field, use your phone location, or enter a village or town."
            ),
        }

    coords = _parse_lat_lon(clean_loc)
    if coords is not None:
        return fetch_weather_for_coordinates(
            coords[0],
            coords[1],
            location_label=f"Phone location ({coords[0]:.2f}, {coords[1]:.2f})",
            language=language,
            use_cache=use_cache,
        )

    geo = geocode_location(clean_loc, count=6, use_cache=use_cache)
    if not geo.get("ok"):
        return {
            "ok": False,
            "configured": True,
            "error_type": geo.get("error_type", "api_network_error"),
            "error": geo["error_kn"] if is_kn else geo["error_en"],
            "technical_detail": geo.get("technical_detail", ""),
        }

    candidates = geo["candidates"]
    top = candidates[0]
    weather = fetch_weather_for_coordinates(
        top["latitude"],
        top["longitude"],
        location_label=top["label"],
        language=language,
        use_cache=use_cache,
    )
    if weather.get("ok"):
        weather["candidates"] = candidates
    return weather


def resolve_district_hq(district_en: str, use_cache: bool = True) -> dict[str, Any]:
    """
    Resolve a Karnataka district's administrative headquarters town coordinates
    strictly via Open-Meteo Geocoding API (filtered to Karnataka, India).
    Never guesses coordinates or uses district centroids.
    """
    entry = _DISTRICT_BY_KEY.get(str(district_en or "").strip().lower())
    if entry is None:
        return {
            "ok": False,
            "error_type": "unknown_district",
            "error_en": f"District '{district_en}' is not in the 31 Karnataka district list.",
            "error_kn": f"'{district_en}' ಕರ್ನಾಟಕದ 31 ಜಿಲ್ಲೆಗಳ ಪಟ್ಟಿಯಲ್ಲಿಲ್ಲ.",
        }

    cache_key = entry["district_en"].lower()
    now = time.monotonic()
    if use_cache and cache_key in _DISTRICT_GEO_CACHE:
        ts, cached_geo = _DISTRICT_GEO_CACHE[cache_key]
        if (now - ts) < HQ_GEO_CACHE_TTL_SECONDS:
            return {**cached_geo, "cached": True}

    last_err: dict[str, Any] | None = None
    for q in entry["geocode_queries"]:
        geo = geocode_location(f"{q}, Karnataka, India", count=10, use_cache=use_cache)
        if not geo.get("ok"):
            last_err = geo
            if geo.get("error_type") in {"timeout", "api_network_error"}:
                return {
                    "ok": False,
                    "district_en": entry["district_en"],
                    "district_kn": entry["district_kn"],
                    "hq_town_en": entry["hq_town_en"],
                    "hq_town_kn": entry["hq_town_kn"],
                    "error_type": geo["error_type"],
                    "error_en": geo["error_en"],
                    "error_kn": geo["error_kn"],
                    "technical_detail": geo.get("technical_detail", ""),
                }
            continue

        for cand in geo.get("candidates") or []:
            if (
                str(cand.get("country_code", "")).upper() == "IN"
                and "karnataka" in str(cand.get("admin1", "")).lower()
            ):
                resolved = {
                    "ok": True,
                    "district_en": entry["district_en"],
                    "district_kn": entry["district_kn"],
                    "hq_town_en": entry["hq_town_en"],
                    "hq_town_kn": entry["hq_town_kn"],
                    "resolved_place": cand["name"],
                    "resolved_label": cand["label"],
                    "geocode_query_used": q,
                    "latitude": float(cand["latitude"]),
                    "longitude": float(cand["longitude"]),
                    "cached": False,
                }
                _DISTRICT_GEO_CACHE[cache_key] = (now, resolved)
                return resolved

    logger.warning(
        "Failed geocoding Karnataka district HQ for %s (queries=%s): %s",
        entry["district_en"],
        entry["geocode_queries"],
        last_err,
    )
    return {
        "ok": False,
        "district_en": entry["district_en"],
        "district_kn": entry["district_kn"],
        "hq_town_en": entry["hq_town_en"],
        "hq_town_kn": entry["hq_town_kn"],
        "error_type": (last_err or {}).get("error_type", "no_matching_place"),
        "error_en": f"Could not verify coordinates for {entry['district_en']} ({entry['hq_town_en']}).",
        "error_kn": f"{entry['district_kn']} ({entry['hq_town_kn']}) ಸ್ಥಳದ ವಿವರ ಸಿಗಲಿಲ್ಲ.",
        "technical_detail": (last_err or {}).get("technical_detail", ""),
    }


def fetch_karnataka_district_weather(
    district_en: str,
    language: str = "en",
    use_cache: bool = True,
) -> dict[str, Any]:
    """
    Fetch live Open-Meteo current conditions & forecast for an official Karnataka
    district headquarters using its Open-Meteo-verified HQ coordinates.
    """
    is_kn = language == "kn"
    hq = resolve_district_hq(district_en, use_cache=use_cache)
    if not hq.get("ok"):
        return {
            "ok": False,
            "configured": True,
            "district_en": hq.get("district_en", district_en),
            "district_kn": hq.get("district_kn", district_en),
            "hq_town_en": hq.get("hq_town_en", ""),
            "hq_town_kn": hq.get("hq_town_kn", ""),
            "error_type": hq.get("error_type", "api_network_error"),
            "error": hq.get("error_kn") if is_kn else hq.get("error_en"),
            "technical_detail": hq.get("technical_detail", ""),
        }

    loc_label = (
        f"{hq['district_kn']} ಜಿಲ್ಲೆ — {hq['hq_town_kn']} (ಜಿಲ್ಲಾ ಕೇಂದ್ರ)"
        if is_kn
        else f"{hq['district_en']} District — {hq['hq_town_en']} HQ"
    )
    wx = fetch_weather_for_coordinates(
        hq["latitude"],
        hq["longitude"],
        location_label=loc_label,
        language=language,
        use_cache=use_cache,
    )
    if wx.get("ok"):
        wx["district_en"] = hq["district_en"]
        wx["district_kn"] = hq["district_kn"]
        wx["hq_town_en"] = hq["hq_town_en"]
        wx["hq_town_kn"] = hq["hq_town_kn"]
        wx["resolved_place"] = hq["resolved_place"]
        wx["portal_url"] = KARNATAKA_DISTRICTS_PORTAL_URL
        wx["variation_notice"] = DISTRICT_VARIATION_NOTE_KN if is_kn else DISTRICT_VARIATION_NOTE_EN
        wx["license_notice"] = OPEN_METEO_LICENSE_NOTE_KN if is_kn else OPEN_METEO_LICENSE_NOTE_EN
        wx["farmer_summary"] = build_farmer_weather_summary(wx)
    return wx


def fetch_all_karnataka_districts_weather(
    language: str = "en",
    use_cache: bool = True,
) -> dict[str, Any]:
    """
    Fetch live weather & today's rain summary for all 31 official Karnataka district
    headquarters in parallel geocoding + 1 batch Open-Meteo Forecast request.
    Never invents or substitutes fake weather if the API or geocoding fails.
    """
    is_kn = language == "kn"
    cache_key = "kn" if is_kn else "en"
    now = time.monotonic()
    if use_cache and cache_key in _ALL_DISTRICTS_CACHE:
        ts, cached_overview = _ALL_DISTRICTS_CACHE[cache_key]
        if (now - ts) < CACHE_TTL_SECONDS:
            return {**cached_overview, "cached": True}

    resolved_list: list[dict[str, Any]] = []
    failed_geos: dict[str, dict[str, Any]] = {}

    with ThreadPoolExecutor(max_workers=8) as pool:
        fut_map = {
            pool.submit(resolve_district_hq, d["district_en"], use_cache): d
            for d in KARNATAKA_DISTRICTS
        }
        for fut in as_completed(fut_map):
            d_meta = fut_map[fut]
            try:
                res = fut.result()
            except Exception as exc:
                res = {
                    "ok": False,
                    "district_en": d_meta["district_en"],
                    "error_type": "unexpected_error",
                    "technical_detail": str(exc),
                }
            if res.get("ok"):
                resolved_list.append(res)
            else:
                failed_geos[d_meta["district_en"]] = res

    by_dist = {r["district_en"]: r for r in resolved_list}
    ordered_ok = [by_dist[d["district_en"]] for d in KARNATAKA_DISTRICTS if d["district_en"] in by_dist]

    if not ordered_ok:
        first_err = next(iter(failed_geos.values()), {})
        err_type = first_err.get("error_type", "api_network_error")
        return {
            "ok": False,
            "error_type": err_type,
            "error": (
                "ಕರ್ನಾಟಕ ಜಿಲ್ಲೆಗಳ ಹವಾಮಾನ ಸೇವೆಗೆ ಸಂಪರ್ಕ ಸಾಧ್ಯವಾಗಲಿಲ್ಲ. ದಯವಿಟ್ಟು ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ."
                if is_kn
                else "Could not load Karnataka districts weather right now. Check internet and tap Try again."
            ),
            "technical_detail": first_err.get("technical_detail", ""),
            "districts": [],
        }

    lats_param = ",".join(f"{r['latitude']:.5f}" for r in ordered_ok)
    lons_param = ",".join(f"{r['longitude']:.5f}" for r in ordered_ok)

    try:
        resp = requests.get(
            OPEN_METEO_FORECAST_URL,
            params={
                "latitude": lats_param,
                "longitude": lons_param,
                "current": "temperature_2m,precipitation,weather_code,wind_speed_10m",
                "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_sum,precipitation_probability_max",
                "timezone": "Asia/Kolkata",
                "forecast_days": 2,
            },
            timeout=12,
        )
        resp.raise_for_status()
        payload = resp.json()
    except requests.Timeout as exc:
        logger.warning("Open-Meteo 31-district batch forecast timeout: %s", exc)
        return {
            "ok": False,
            "error_type": "timeout",
            "error": (
                "ಎಲ್ಲಾ ಜಿಲ್ಲೆಗಳ ಹವಾಮಾನ ಪಡೆಯಲು ತುಂಬಾ ಸಮಯ ಹಿಡಿಯಿತು. ದಯವಿಟ್ಟು ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ."
                if is_kn
                else "All-districts weather check timed out. Please tap Try again."
            ),
            "technical_detail": str(exc),
            "districts": [],
        }
    except requests.RequestException as exc:
        logger.warning("Open-Meteo 31-district batch forecast error: %s", exc)
        return {
            "ok": False,
            "error_type": "api_network_error",
            "error": (
                "ಹವಾಮಾನ ಸೇವೆಯನ್ನು ತಲುಪಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ. ಇಂಟರ್ನೆಟ್ ಪರಿಶೀಲಿಸಿ."
                if is_kn
                else "Could not connect to Open-Meteo for district weather. Please try again."
            ),
            "technical_detail": str(exc),
            "districts": [],
        }
    except Exception as exc:
        logger.exception("Unexpected Open-Meteo 31-district batch response failure")
        return {
            "ok": False,
            "error_type": "unexpected_error",
            "error": "ಈಗ ಹವಾಮಾನ ಮಾಹಿತಿ ಲಭ್ಯವಿಲ್ಲ." if is_kn else "Weather is not available right now.",
            "technical_detail": str(exc),
            "districts": [],
        }

    items_raw = payload if isinstance(payload, list) else ([payload] if isinstance(payload, dict) else [])
    if len(items_raw) != len(ordered_ok):
        logger.warning("Batch forecast count mismatch: expected %d got %d", len(ordered_ok), len(items_raw))

    updated_local = datetime.now().strftime("%d %b %Y, %I:%M %p")
    rows_by_dist: dict[str, dict[str, Any]] = {}
    for hq_item, raw in zip(ordered_ok, items_raw):
        cur = raw.get("current") or {}
        daily = raw.get("daily") or {}
        wmo = describe_wmo_code(cur.get("weather_code"))
        temp_c = round(float(cur.get("temperature_2m", 0.0)), 1)
        precip_now = round(float(cur.get("precipitation", 0.0)), 1)
        probs = daily.get("precipitation_probability_max") or []
        sums = daily.get("precipitation_sum") or []
        tmaxs = daily.get("temperature_2m_max") or []
        tmins = daily.get("temperature_2m_min") or []

        rain_mm = round(float(sums[0]), 1) if sums and sums[0] is not None else precip_now
        rain_pct = int(round(float(probs[0]))) if probs and probs[0] is not None else (65 if rain_mm >= 1.0 else 0)
        tmax = round(float(tmaxs[0]), 1) if tmaxs and tmaxs[0] is not None else temp_c
        tmin = round(float(tmins[0]), 1) if tmins and tmins[0] is not None else temp_c

        rain_likely = rain_pct >= 50 or rain_mm >= 1.0 or wmo["kind"] == "rain"
        if rain_likely:
            short_tip_en = "Rain likely — check leaves after rain"
            short_tip_kn = "ಮಳೆ ಸಾಧ್ಯತೆ — ಮಳೆ ನಿಂತ ಮೇಲೆ ಎಲೆ ನೋಡಿ"
        elif round(temp_c) >= 34:
            short_tip_en = "Very warm — check soil moisture early"
            short_tip_kn = "ಬಿಸಿಲು ಹೆಚ್ಚು — ಬೆಳಿಗ್ಗೆ ತೇವಾಂಶ ನೋಡಿ"
        else:
            short_tip_en = "Good time to check the field"
            short_tip_kn = "ಜಮೀನು ನೋಡಲು ಒಳ್ಳೆಯ ಸಮಯ"

        rows_by_dist[hq_item["district_en"]] = {
            "ok": True,
            "district_en": hq_item["district_en"],
            "district_kn": hq_item["district_kn"],
            "hq_town_en": hq_item["hq_town_en"],
            "hq_town_kn": hq_item["hq_town_kn"],
            "resolved_place": hq_item["resolved_place"],
            "latitude": hq_item["latitude"],
            "longitude": hq_item["longitude"],
            "icon": wmo["icon"],
            "kind": wmo["kind"],
            "condition_en": wmo["en"],
            "condition_kn": wmo["kn"],
            "temp_c": temp_c,
            "temp_min_c": tmin,
            "temp_max_c": tmax,
            "rain_chance_pct": rain_pct,
            "rain_mm": rain_mm,
            "rain_likely": rain_likely,
            "short_tip_en": short_tip_en,
            "short_tip_kn": short_tip_kn,
        }

    ordered_results: list[dict[str, Any]] = []
    for d_meta in KARNATAKA_DISTRICTS:
        d_en = d_meta["district_en"]
        if d_en in rows_by_dist:
            ordered_results.append(rows_by_dist[d_en])
        else:
            fail_info = failed_geos.get(d_en, {})
            ordered_results.append(
                {
                    "ok": False,
                    "district_en": d_en,
                    "district_kn": d_meta["district_kn"],
                    "hq_town_en": d_meta["hq_town_en"],
                    "hq_town_kn": d_meta["hq_town_kn"],
                    "icon": "⛅",
                    "error": fail_info.get("error_kn" if is_kn else "error_en", "Unavailable"),
                }
            )

    overview = {
        "ok": True,
        "provider": "Open-Meteo",
        "attribution": OPEN_METEO_ATTRIBUTION,
        "license_notice": OPEN_METEO_LICENSE_NOTE_KN if is_kn else OPEN_METEO_LICENSE_NOTE_EN,
        "variation_notice": DISTRICT_VARIATION_NOTE_KN if is_kn else DISTRICT_VARIATION_NOTE_EN,
        "portal_url": KARNATAKA_DISTRICTS_PORTAL_URL,
        "total_districts": len(KARNATAKA_DISTRICTS),
        "loaded_count": sum(1 for r in ordered_results if r.get("ok")),
        "last_updated": updated_local,
        "cached": False,
        "districts": ordered_results,
    }
    _ALL_DISTRICTS_CACHE[cache_key] = (now, overview)
    return overview


def build_farmer_weather_summary(weather_data: dict[str, Any]) -> dict[str, str]:
    """
    Create plain-language Today's Weather summaries & spoken EN/KN scripts.
    Includes temperature, rain chance/amount, simple description, and one cautious
    suggestion without confirming disease or recommending medicine.
    """
    cur = weather_data.get("current") or {}
    forecast = weather_data.get("forecast") or []
    loc_name = str(weather_data.get("location") or "your field").split(",")[0].strip()

    temp_int = int(round(float(cur.get("temp_c", 0.0))))
    wind_kph = float(cur.get("wind_kph", 0.0))
    precip_mm = float(cur.get("precip_mm", 0.0))
    cond_kind = str(cur.get("condition_kind") or "")
    cond_en = str(cur.get("condition_en") or cur.get("condition") or "Clear")
    cond_kn = str(cur.get("condition_kn") or cur.get("condition") or "ಶುಭ್ರ")

    today_rain_chance = int(round(float(forecast[0].get("rain_chance_pct", 0)))) if forecast else 0
    today_rain_mm = round(float(forecast[0].get("rain_mm", precip_mm)), 1) if forecast else round(precip_mm, 1)
    tmrw_rain = (
        int(round(float(forecast[1].get("rain_chance_pct", 0)))) >= 50
        or float(forecast[1].get("rain_mm", 0)) >= 1.5
    ) if len(forecast) > 1 else False

    rain_likely = (
        precip_mm >= 0.3
        or today_rain_mm >= 1.0
        or today_rain_chance >= 50
        or cond_kind == "rain"
    )

    if rain_likely:
        icon = cur.get("condition_icon") or "🌧️"
        tone = "rain"
        head_en = "Rain likely today"
        head_kn = "ಇಂದು ಮಳೆ ಬರಬಹುದು"
        sug_en = "Rain is expected. Check the field after the rain."
        sug_kn = "ಮಳೆ ನಿರೀಕ್ಷಿಸಲಾಗಿದೆ. ಮಳೆ ನಿಂತ ಮೇಲೆ ಜಮೀನಿನ ಎಲೆಗಳನ್ನು ನೋಡಿ."
    elif temp_int >= 34:
        icon = "☀️"
        tone = "hot"
        head_en = "Very warm today"
        head_kn = "ಇಂದು ಬಿಸಿಲು ಹೆಚ್ಚಾಗಿದೆ"
        sug_en = "Very warm day ahead. Check soil around roots in the cool morning."
        sug_kn = "ಬಿಸಿಲು ಹೆಚ್ಚಿರುತ್ತದೆ. ಬೆಳಿಗ್ಗೆ ಬೇರಿನ ಸುತ್ತ ಮಣ್ಣು ಒಣಗಿದೆಯೇ ನೋಡಿ."
    elif wind_kph >= 25.0:
        icon = "💨"
        tone = "wind"
        head_en = "Windy today"
        head_kn = "ಇಂದು ಗಾಳಿ ಜೋರಾಗಿದೆ"
        sug_en = "Strong wind today. Check plant sticks and young stems."
        sug_kn = "ಗಾಳಿ ಜೋರಾಗಿದೆ. ಗಿಡಗಳ ಆಧಾರ ಕಡ್ಡಿಗಳನ್ನು ನೋಡಿ."
    elif cond_kind == "cloudy":
        icon = cur.get("condition_icon") or "⛅"
        tone = "good"
        head_en = "Cloudy — good time to check the field"
        head_kn = "ಮೋಡ ಕವಿದಿದೆ — ಜಮೀನು ನೋಡಲು ಒಳ್ಳೆಯ ಸಮಯ"
        sug_en = "Calm, mild weather. Good time to walk the field and inspect leaves."
        sug_kn = "ಹವಾಮಾನ ತಂಪಾಗಿದೆ. ಜಮೀನಿಗೆ ಹೋಗಿ ಎಲೆಗಳನ್ನು ನೋಡಲು ಇದು ಒಳ್ಳೆಯ ಸಮಯ."
    else:
        icon = cur.get("condition_icon") or "☀️"
        tone = "good"
        head_en = "Good time to check the field"
        head_kn = "ಜಮೀನು ನೋಡಲು ಒಳ್ಳೆಯ ಸಮಯ"
        sug_en = "Clear weather today. Walk the field and look closely at a few leaves."
        sug_kn = "ಶುಭ್ರ ಹವಾಮಾನವಿದೆ. ಜಮೀನಿನಲ್ಲಿ ಕೆಲವು ಎಲೆಗಳನ್ನು ಗಮನಿಸಿ ನೋಡಿ."

    rain_line_en = f"Rain chance {today_rain_chance}% ({today_rain_mm} mm)"
    rain_line_kn = f"ಮಳೆ ಸಾಧ್ಯತೆ {today_rain_chance}% ({today_rain_mm} mm)"
    tmrw_en = "Rain expected tomorrow." if tmrw_rain else "Tomorrow looks calm."
    tmrw_kn = "ನಾಳೆಯೂ ಮಳೆ ಬರಬಹುದು." if tmrw_rain else "ನಾಳೆ ಶಾಂತ ಹವಾಮಾನವಿರುತ್ತದೆ."

    spoken_en = (
        f"Today's weather in {loc_name}: {temp_int} degrees, {cond_en}. "
        f"Rain chance {today_rain_chance} percent, {today_rain_mm} millimeters. "
        f"{head_en}. {sug_en}"
    )
    spoken_kn = (
        f"{loc_name} ಇಂದಿನ ಹವಾಮಾನ: {temp_int} ಡಿಗ್ರಿ, {cond_kn}. "
        f"ಮಳೆ ಸಾಧ್ಯತೆ ಶೇಕಡಾ {today_rain_chance}. "
        f"{head_kn}. {sug_kn}"
    )

    return {
        "icon": str(icon),
        "tone": tone,
        "temp_display": f"{temp_int}°C",
        "location_short": loc_name,
        "cond_en": cond_en,
        "cond_kn": cond_kn,
        "rain_line_en": rain_line_en,
        "rain_line_kn": rain_line_kn,
        "rain_chance_pct": str(today_rain_chance),
        "rain_mm": str(today_rain_mm),
        "headline_en": head_en,
        "headline_kn": head_kn,
        "suggestion_en": sug_en,
        "suggestion_kn": sug_kn,
        "tomorrow_short_en": tmrw_en,
        "tomorrow_short_kn": tmrw_kn,
        "spoken_en": spoken_en,
        "spoken_kn": spoken_kn,
    }


def build_cautious_weather_reminders(weather_data: dict[str, Any], language: str = "en") -> list[dict[str, str]]:
    """Convert real weather metrics into cautious observational scouting reminders only."""
    is_kn = language == "kn"
    cur = weather_data.get("current") or {}
    forecast = weather_data.get("forecast") or []

    humidity = float(cur.get("humidity_pct", 0.0))
    temp_c = float(cur.get("temp_c", 0.0))
    wind_kph = float(cur.get("wind_kph", 0.0))
    precip_mm = float(cur.get("precip_mm", 0.0))

    wet_days = sum(
        1
        for d in forecast
        if float(d.get("rain_chance_pct", 0)) >= 50
        or float(d.get("rain_mm", 0)) >= 1.5
    )
    max_temp = max([temp_c] + [float(d.get("temp_max_c", temp_c)) for d in forecast])

    items: list[dict[str, str]] = []
    if wet_days >= 1 or humidity >= 80 or precip_mm >= 0.5:
        items.append(
            {
                "level": "watch",
                "title": "ಮಳೆ ನಿಂತ ಮೇಲೆ ಎಲೆಗಳನ್ನು ನೋಡಿ" if is_kn else "Check leaves after wet weather",
                "body": (
                    "ಮಳೆ ಅಥವಾ ತೇವಾಂಶ ಇರುವುದರಿಂದ, ಎಲೆಗಳು ಒಣಗಿದ ಮೇಲೆ ಕೆಳಗಿನ ಎಲೆಗಳನ್ನು ಪರಿಶೀಲಿಸಿ. ಹವಾಮಾನವು ರೋಗವನ್ನು ದೃಢಪಡಿಸುವುದಿಲ್ಲ ಅಥವಾ ಔಷಧಿ ಸೂಚಿಸುವುದಿಲ್ಲ."
                    if is_kn
                    else "Wet weather or rain is expected—inspect lower leaves gently once foliage dries. Weather cues do not confirm a disease or prescribe any medicine."
                ),
            }
        )
    if max_temp >= 34.0 and wet_days == 0:
        items.append(
            {
                "level": "watch",
                "title": "ಬಿಸಿಲು ಹೆಚ್ಚು — ಬೆಳಿಗ್ಗೆ ನೀರು ನೋಡಿ" if is_kn else "Warm weather — check soil moisture early",
                "body": (
                    "ಹೆಚ್ಚು ಬಿಸಿಲು ಇರುವುದರಿಂದ ಬೆಳಿಗ್ಗೆ ಗಿಡದ ಬುಡದ ತೇವಾಂಶ ಪರೀಕ್ಷಿಸಿ."
                    if is_kn
                    else "Warm afternoons expected—check topsoil around roots in the morning."
                ),
            }
        )
    if wind_kph >= 25.0:
        items.append(
            {
                "level": "info",
                "title": "ಗಾಳಿ ಜೋರಾಗಿದೆ — ಆಧಾರ ಕಡ್ಡಿ ನೋಡಿ" if is_kn else "Windy conditions — check stakes",
                "body": (
                    "ಗಾಳಿ ವೇಗ ಹೆಚ್ಚಿರುವುದರಿಂದ ಎಳೆಯ ಗಿಡಗಳ ಕಡ್ಡಿಗಳನ್ನು ನೋಡಿರಿ."
                    if is_kn
                    else "Check tall crops and stakes after gusty winds."
                ),
            }
        )
    if not items:
        items.append(
            {
                "level": "ok",
                "title": "ಜಮೀನು ನೋಡಲು ಒಳ್ಳೆಯ ಸಮಯ" if is_kn else "Good time to check the field",
                "body": (
                    "ಹವಾಮಾನ ಶಾಂತವಾಗಿದೆ; ನಿಯಮಿತ ಎಲೆ ಪರಿಶೀಲನೆ ಮುಂದುವರಿಸಿ. ಇದು ರೋಗ ನಿರ್ಣಯವಲ್ಲ."
                    if is_kn
                    else "Steady conditions ahead; do a routine walk-through. Weather checks never confirm a disease."
                ),
            }
        )
    return items


def build_weather_speech_widget_html(
    spoken_text: str,
    language: str = "en",
    button_label: str | None = None,
) -> str:
    """High-contrast Web Speech TTS readout button in Kannada or English."""
    is_kn = language == "kn"
    locale = "kn-IN" if is_kn else "en-US"
    btn_hear = button_label or ("🔊 ಇಂದಿನ ಹವಾಮಾನ ಕೇಳಿ" if is_kn else "🔊 Hear today's weather")
    btn_stop = "⏹️ ನಿಲ್ಲಿಸಿ" if is_kn else "⏹️ Stop"
    nosup = (
        "ಈ ಬ್ರೌಸರ್‌ನಲ್ಲಿ ಧ್ವನಿ ಓದುವಿಕೆ ಲಭ್ಯವಿಲ್ಲ — ಮೇಲಿನ ಸರಳ ಪಠ್ಯವನ್ನು ಓದಿ."
        if is_kn
        else "Spoken audio is unavailable in this browser — read the short summary above."
    )
    speaking_msg = "ಓದಲಾಗುತ್ತಿದೆ..." if is_kn else "Speaking aloud..."

    return f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8" />
<style>
  body {{ margin:0; padding:2px 0; font-family: 'Plus Jakarta Sans', 'Noto Sans Kannada', sans-serif; background:transparent; }}
  .tts-bar {{ display:flex; flex-wrap:wrap; align-items:center; gap:10px; }}
  .tts-play {{
    background: linear-gradient(135deg, #2b6e3f, #3b8d55);
    color: #ffffff;
    border: 0;
    border-radius: 999px;
    padding: 13px 22px;
    font-size: 16px;
    font-weight: 800;
    cursor: pointer;
    box-shadow: 0 8px 18px rgba(43, 110, 63, 0.35);
  }}
  .tts-stop {{
    background: #faf8f2;
    color: #182218;
    border: 1.5px solid #d2c8b2;
    border-radius: 999px;
    padding: 11px 16px;
    font-size: 14px;
    font-weight: 700;
    cursor: pointer;
  }}
  .tts-status {{ font-size: 13px; font-weight: 600; color: #2d7a47; }}
</style>
</head>
<body>
  <div class="tts-bar">
    <button id="hearBtn" class="tts-play" type="button">{html.escape(btn_hear)}</button>
    <button id="stopBtn" class="tts-stop" type="button">{html.escape(btn_stop)}</button>
    <span id="ttsStatus" class="tts-status"></span>
  </div>
<script>
  const textToRead = {json.dumps(spoken_text)};
  const locale = {json.dumps(locale)};
  const nosupMsg = {json.dumps(nosup)};
  const speakingMsg = {json.dumps(speaking_msg)};
  const statusEl = document.getElementById('ttsStatus');
  const hearBtn = document.getElementById('hearBtn');
  const stopBtn = document.getElementById('stopBtn');

  if (!('speechSynthesis' in window)) {{
    hearBtn.disabled = true;
    hearBtn.style.opacity = '0.55';
    statusEl.textContent = nosupMsg;
  }}

  hearBtn.addEventListener('click', () => {{
    if (!('speechSynthesis' in window)) return;
    window.speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance(textToRead);
    u.lang = locale;
    u.rate = 0.92;
    statusEl.textContent = speakingMsg;
    u.onend = () => {{ statusEl.textContent = ''; }};
    u.onerror = () => {{ statusEl.textContent = nosupMsg; }};
    window.speechSynthesis.speak(u);
  }});

  stopBtn.addEventListener('click', () => {{
    if ('speechSynthesis' in window) window.speechSynthesis.cancel();
    statusEl.textContent = '';
  }});
</script>
</body>
</html>"""


def build_location_helper_widget_html(language: str = "en", target_page: str = "tracker") -> str:
    """
    Browser GPS & Speech-to-Text town selector. Reports permission denial or
    timeout cleanly via ?page=<target_page>&loc_err=gps_denied|gps_timeout|gps_unavailable.
    """
    is_kn = language == "kn"
    locale = "kn-IN" if is_kn else "en-US"
    gps_label = "📍 ನನ್ನ ಫೋನ್ ಸ್ಥಳ ಬಳಸಿ (GPS)" if is_kn else "📍 Use my phone location"
    mic_label = "🎙️ ಊರಿನ ಹೆಸರು ಹೇಳಿ (Speak town)" if is_kn else "🎙️ Say village or town"
    listening_txt = "ಕೇಳುತ್ತಿದೆ... ಊರಿನ ಹೆಸರು ಹೇಳಿ" if is_kn else "Listening... say your town or village"
    gps_wait = "ಸ್ಥಳ ಪಡೆಯಲಾಗುತ್ತಿದೆ..." if is_kn else "Getting your location..."
    gps_denied = "ಸ್ಥಳ ಅನುಮತಿ ನಿರಾಕರಿಸಲಾಗಿದೆ — ಕೆಳಗೆ ಊರಿನ ಹೆಸರು ಆರಿಸಿ." if is_kn else "Location permission denied — pick a saved field or type your town below."
    mic_nosup = "ಈ ಬ್ರೌಸರ್‌ನಲ್ಲಿ ಮೈಕ್ ಬೆಂಬಲ ಇಲ್ಲ — ಕೆಳಗೆ ಟೈಪ್ ಮಾಡಿ." if is_kn else "Voice input unavailable here — pick a saved field or type below."

    return f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8" />
<style>
  body {{ margin:0; padding:4px 0; font-family: 'Plus Jakarta Sans', 'Noto Sans Kannada', sans-serif; background:transparent; }}
  .loc-row {{ display:flex; flex-wrap:wrap; gap:10px; align-items:center; }}
  .loc-btn {{
    background: #faf8f2;
    color: #182218;
    border: 1.5px solid #2d7a47;
    border-radius: 999px;
    padding: 12px 18px;
    font-size: 15px;
    font-weight: 700;
    cursor: pointer;
    box-shadow: 0 6px 14px rgba(24, 34, 24, 0.08);
  }}
  .loc-btn:hover {{ background: #e5f2e7; }}
  .loc-status {{ font-size: 13px; font-weight: 600; color: #2d7a47; width: 100%; margin-top: 4px; }}
</style>
</head>
<body>
  <div class="loc-row">
    <button id="gpsBtn" class="loc-btn" type="button">{html.escape(gps_label)}</button>
    <button id="voiceLocBtn" class="loc-btn" type="button">{html.escape(mic_label)}</button>
  </div>
  <div id="locStatus" class="loc-status"></div>
<script>
  const locale = {json.dumps(locale)};
  const statusEl = document.getElementById('locStatus');
  const gpsBtn = document.getElementById('gpsBtn');
  const voiceBtn = document.getElementById('voiceLocBtn');

  function navigateWithParams(paramsObj) {{
    try {{
      const u = new URL(window.top.location.href);
      u.searchParams.set('page', {json.dumps(target_page)});
      u.searchParams.delete('gps_lat');
      u.searchParams.delete('gps_lon');
      u.searchParams.delete('spoken_loc');
      u.searchParams.delete('loc_err');
      for (const [k, v] of Object.entries(paramsObj)) u.searchParams.set(k, v);
      window.top.location.href = u.toString();
    }} catch (err) {{
      statusEl.textContent = Object.values(paramsObj).join(', ');
    }}
  }}

  gpsBtn.addEventListener('click', () => {{
    if (!navigator.geolocation) {{
      navigateWithParams({{ loc_err: 'gps_unavailable' }});
      return;
    }}
    statusEl.textContent = {json.dumps(gps_wait)};
    navigator.geolocation.getCurrentPosition(
      (pos) => {{
        const lat = pos.coords.latitude.toFixed(4);
        const lon = pos.coords.longitude.toFixed(4);
        navigateWithParams({{ gps_lat: lat, gps_lon: lon }});
      }},
      (err) => {{
        if (err && err.code === 1) {{
          navigateWithParams({{ loc_err: 'gps_denied' }});
        }} else if (err && err.code === 3) {{
          navigateWithParams({{ loc_err: 'gps_timeout' }});
        }} else {{
          statusEl.textContent = {json.dumps(gps_denied)};
        }}
      }},
      {{ enableHighAccuracy: false, timeout: 9000 }}
    );
  }});

  const Rec = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!Rec) {{
    voiceBtn.title = {json.dumps(mic_nosup)};
  }}
  voiceBtn.addEventListener('click', () => {{
    if (!Rec) {{
      statusEl.textContent = {json.dumps(mic_nosup)};
      return;
    }}
    const r = new Rec();
    r.lang = locale;
    r.interimResults = false;
    statusEl.textContent = {json.dumps(listening_txt)};
    r.onresult = (ev) => {{
      const spoken = (ev.results[0] && ev.results[0][0] && ev.results[0][0].transcript || '').trim();
      if (spoken) navigateWithParams({{ spoken_loc: spoken }});
    }};
    r.onerror = () => {{
      statusEl.textContent = {json.dumps(mic_nosup)};
    }};
    r.start();
  }});
</script>
</body>
</html>"""


def init_weather_checkin_db(db_path: Path | None = None) -> Path:
    target = Path(db_path or DEFAULT_DB_PATH)
    target.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(str(target))) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS monitored_fields (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                field_name TEXT NOT NULL,
                crop_name TEXT NOT NULL,
                location TEXT NOT NULL,
                monitoring_enabled INTEGER NOT NULL DEFAULT 1,
                reminders_enabled INTEGER NOT NULL DEFAULT 1,
                reminder_frequency TEXT NOT NULL DEFAULT 'Every 2 days',
                notes TEXT DEFAULT '',
                last_checkin_at TEXT DEFAULT '',
                created_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS field_checkins (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                field_id INTEGER NOT NULL,
                checkin_date TEXT NOT NULL,
                crop_stage TEXT DEFAULT '',
                leaf_observation TEXT NOT NULL,
                weather_summary TEXT DEFAULT '',
                weather_snapshot_json TEXT DEFAULT '',
                note TEXT DEFAULT '',
                photo_path TEXT DEFAULT '',
                field_name_snapshot TEXT DEFAULT '',
                crop_name_snapshot TEXT DEFAULT '',
                location_snapshot TEXT DEFAULT '',
                created_at TEXT NOT NULL
            )
            """
        )
        existing_cols = {
            row[1]
            for row in conn.execute("PRAGMA table_info(field_checkins)").fetchall()
        }
        migrations = [
            ("crop_stage", "TEXT DEFAULT ''"),
            ("weather_snapshot_json", "TEXT DEFAULT ''"),
            ("photo_path", "TEXT DEFAULT ''"),
            ("field_name_snapshot", "TEXT DEFAULT ''"),
            ("crop_name_snapshot", "TEXT DEFAULT ''"),
            ("location_snapshot", "TEXT DEFAULT ''"),
        ]
        for col_name, col_def in migrations:
            if col_name not in existing_cols:
                conn.execute(f"ALTER TABLE field_checkins ADD COLUMN {col_name} {col_def}")
        conn.commit()
    return target


def save_monitored_field(
    field_name: str,
    crop_name: str,
    location: str,
    monitoring_enabled: bool = True,
    reminders_enabled: bool = True,
    reminder_frequency: str = "Every 2 days",
    notes: str = "",
    db_path: Path | None = None,
) -> dict[str, Any]:
    clean_name = str(field_name or "").strip()
    clean_crop = str(crop_name or "").strip()
    clean_loc = str(location or "").strip()
    if not clean_name or not clean_crop or not clean_loc:
        return {"ok": False, "error": "Field name, crop name, and location are all required."}

    freq = reminder_frequency if reminder_frequency in REMINDER_FREQUENCIES else "Every 2 days"
    target = init_weather_checkin_db(db_path)
    now_iso = datetime.now(timezone.utc).isoformat()
    with closing(sqlite3.connect(str(target))) as conn:
        cur = conn.execute(
            """
            INSERT INTO monitored_fields
            (field_name, crop_name, location, monitoring_enabled, reminders_enabled, reminder_frequency, notes, last_checkin_at, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, '', ?)
            """,
            (clean_name, clean_crop, clean_loc, int(bool(monitoring_enabled)), int(bool(reminders_enabled)), freq, str(notes or "").strip(), now_iso),
        )
        conn.commit()
        row_id = int(cur.lastrowid)
    return {"ok": True, "id": row_id}


def list_monitored_fields(db_path: Path | None = None) -> dict[str, Any]:
    target = init_weather_checkin_db(db_path)
    with closing(sqlite3.connect(str(target))) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute("SELECT * FROM monitored_fields ORDER BY id DESC").fetchall()
    records = []
    for r in rows:
        records.append(
            {
                "id": int(r["id"]),
                "field_name": r["field_name"],
                "crop_name": r["crop_name"],
                "location": r["location"],
                "monitoring_enabled": bool(r["monitoring_enabled"]),
                "reminders_enabled": bool(r["reminders_enabled"]),
                "reminder_frequency": r["reminder_frequency"],
                "notes": r["notes"] or "",
                "last_checkin_at": r["last_checkin_at"] or "",
                "created_at": r["created_at"],
            }
        )
    return {"ok": True, "records": records}


def update_field_monitoring(
    field_id: int,
    monitoring_enabled: bool,
    reminders_enabled: bool,
    reminder_frequency: str | None = None,
    location: str | None = None,
    db_path: Path | None = None,
) -> dict[str, Any]:
    target = init_weather_checkin_db(db_path)
    with closing(sqlite3.connect(str(target))) as conn:
        conn.execute(
            """
            UPDATE monitored_fields
            SET monitoring_enabled = ?,
                reminders_enabled = ?,
                reminder_frequency = COALESCE(?, reminder_frequency),
                location = COALESCE(?, location)
            WHERE id = ?
            """,
            (
                int(bool(monitoring_enabled)),
                int(bool(reminders_enabled)),
                reminder_frequency if reminder_frequency in REMINDER_FREQUENCIES else None,
                location.strip() if location and location.strip() else None,
                int(field_id),
            ),
        )
        conn.commit()
    return {"ok": True}


def delete_monitored_field(field_id: int, db_path: Path | None = None) -> dict[str, Any]:
    target = init_weather_checkin_db(db_path)
    with closing(sqlite3.connect(str(target))) as conn:
        conn.execute("DELETE FROM field_checkins WHERE field_id = ?", (int(field_id),))
        conn.execute("DELETE FROM monitored_fields WHERE id = ?", (int(field_id),))
        conn.commit()
    return {"ok": True}


def save_checkin_photo(
    photo_bytes: bytes,
    file_name: str = "checkin.jpg",
    photo_dir: Path | None = None,
) -> str:
    """Save a compact JPEG thumbnail of an optional check-in photo cleanly on disk."""
    if not photo_bytes:
        return ""
    ext = Path(file_name).suffix.lower()
    if ext not in {".jpg", ".jpeg", ".png", ".webp"}:
        raise ValueError(f"Unsupported check-in photo format '{ext or 'unknown'}'.")

    target_dir = Path(photo_dir or CHECKIN_PHOTO_DIR)
    target_dir.mkdir(parents=True, exist_ok=True)
    out_name = f"checkin_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:8]}.jpg"
    out_path = target_dir / out_name

    with Image.open(io.BytesIO(photo_bytes)) as img:
        rgb = ImageOps.exif_transpose(img).convert("RGB")
        rgb.thumbnail((720, 720))
        rgb.save(out_path, format="JPEG", quality=86)

    try:
        return str(out_path.relative_to(ROOT_DIR))
    except ValueError:
        return str(out_path)


def format_weather_snapshot(weather_data: dict[str, Any] | None) -> tuple[str, str]:
    """Return `(human_summary, json_snapshot)` strictly from real weather data if ok, else empty strings."""
    if not weather_data or not weather_data.get("ok"):
        return "", ""
    cur = weather_data.get("current") or {}
    fs = weather_data.get("farmer_summary") or {}
    loc = weather_data.get("location") or ""
    rain_pct = fs.get("rain_chance_pct", "0")
    rain_mm = fs.get("rain_mm", cur.get("precip_mm", 0))
    summary = (
        f"{loc}: {cur.get('temp_c')}°C, {cur.get('condition', '')}, "
        f"Rain {rain_pct}% ({rain_mm} mm) [Open-Meteo]"
    ).strip()
    snapshot_payload = {
        "provider": "Open-Meteo",
        "location": loc,
        "last_updated": weather_data.get("last_updated", ""),
        "fetched_at": weather_data.get("fetched_at", ""),
        "current": cur,
    }
    return summary, json.dumps(snapshot_payload)


def log_field_checkin(
    field_id: int | None,
    leaf_observation: str,
    crop_stage: str = "",
    note: str = "",
    weather_summary: str = "",
    weather_snapshot_json: str = "",
    checkin_date: str | None = None,
    field_name: str = "",
    crop_name: str = "",
    location: str = "",
    photo_bytes: bytes | None = None,
    photo_name: str = "",
    photo_dir: Path | None = None,
    db_path: Path | None = None,
) -> dict[str, Any]:
    obs = str(leaf_observation or "").strip()
    if not obs:
        return {"ok": False, "error": "Please select or enter at least one visible observation."}

    c_date = str(checkin_date or date.today().isoformat()).strip()
    now_iso = datetime.now(timezone.utc).isoformat()
    target = init_weather_checkin_db(db_path)

    photo_rel = ""
    if photo_bytes:
        try:
            photo_rel = save_checkin_photo(photo_bytes, photo_name or "checkin.jpg", photo_dir=photo_dir)
        except Exception as exc:
            return {"ok": False, "error": f"Could not save optional check-in photo: {exc}"}

    resolved_field_id = field_id
    snap_name = str(field_name or "").strip()
    snap_crop = str(crop_name or "").strip()
    snap_loc = str(location or "").strip()

    with closing(sqlite3.connect(str(target))) as conn:
        conn.row_factory = sqlite3.Row
        if resolved_field_id is not None:
            row = conn.execute(
                "SELECT field_name, crop_name, location FROM monitored_fields WHERE id = ?",
                (int(resolved_field_id),),
            ).fetchone()
            if row:
                snap_name = snap_name or row["field_name"]
                snap_crop = snap_crop or row["crop_name"]
                snap_loc = snap_loc or row["location"]
        else:
            if not snap_name or not snap_loc:
                return {"ok": False, "error": "Please enter both field name and location, or select a saved field."}
            cur_f = conn.execute(
                """
                INSERT INTO monitored_fields
                (field_name, crop_name, location, monitoring_enabled, reminders_enabled, reminder_frequency, notes, last_checkin_at, created_at)
                VALUES (?, ?, ?, 1, 1, 'Every 2 days', '', ?, ?)
                """,
                (snap_name, snap_crop or "Crop", snap_loc, c_date, now_iso),
            )
            resolved_field_id = int(cur_f.lastrowid)

        cur = conn.execute(
            """
            INSERT INTO field_checkins (
                field_id, checkin_date, crop_stage, leaf_observation,
                weather_summary, weather_snapshot_json, note, photo_path,
                field_name_snapshot, crop_name_snapshot, location_snapshot, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                int(resolved_field_id),
                c_date,
                str(crop_stage or "").strip(),
                obs,
                str(weather_summary or "").strip(),
                str(weather_snapshot_json or "").strip(),
                str(note or "").strip(),
                photo_rel,
                snap_name,
                snap_crop,
                snap_loc,
                now_iso,
            ),
        )
        conn.execute(
            "UPDATE monitored_fields SET last_checkin_at = ? WHERE id = ?",
            (c_date, int(resolved_field_id)),
        )
        conn.commit()
        cid = int(cur.lastrowid)
    return {
        "ok": True,
        "id": cid,
        "field_id": int(resolved_field_id),
        "checkin_date": c_date,
        "photo_path": photo_rel,
    }


def list_field_checkins(
    field_id: int | None = None,
    limit: int = 30,
    ascending: bool = False,
    db_path: Path | None = None,
) -> dict[str, Any]:
    target = init_weather_checkin_db(db_path)
    order_dir = "ASC" if ascending else "DESC"
    with closing(sqlite3.connect(str(target))) as conn:
        conn.row_factory = sqlite3.Row
        if field_id is not None:
            rows = conn.execute(
                f"""
                SELECT c.*,
                       COALESCE(NULLIF(c.field_name_snapshot, ''), f.field_name) AS field_name,
                       COALESCE(NULLIF(c.crop_name_snapshot, ''), f.crop_name) AS crop_name,
                       COALESCE(NULLIF(c.location_snapshot, ''), f.location) AS location
                FROM field_checkins c
                LEFT JOIN monitored_fields f ON f.id = c.field_id
                WHERE c.field_id = ?
                ORDER BY c.checkin_date {order_dir}, c.id {order_dir}
                LIMIT ?
                """,
                (int(field_id), int(limit)),
            ).fetchall()
        else:
            rows = conn.execute(
                f"""
                SELECT c.*,
                       COALESCE(NULLIF(c.field_name_snapshot, ''), f.field_name) AS field_name,
                       COALESCE(NULLIF(c.crop_name_snapshot, ''), f.crop_name) AS crop_name,
                       COALESCE(NULLIF(c.location_snapshot, ''), f.location) AS location
                FROM field_checkins c
                LEFT JOIN monitored_fields f ON f.id = c.field_id
                ORDER BY c.checkin_date {order_dir}, c.id {order_dir}
                LIMIT ?
                """,
                (int(limit),),
            ).fetchall()
    return {"ok": True, "records": [dict(r) for r in rows]}


def is_checkin_due(field_record: dict[str, Any], today_val: date | None = None) -> bool:
    """Determine if a monitored field with reminders enabled is due for a gentle check-in today."""
    if not field_record.get("monitoring_enabled") or not field_record.get("reminders_enabled"):
        return False

    last_raw = str(field_record.get("last_checkin_at") or "").strip()
    if not last_raw:
        return True

    try:
        last_date = date.fromisoformat(last_raw[:10])
    except ValueError:
        return True

    today_ref = today_val or date.today()
    days_elapsed = (today_ref - last_date).days
    freq = str(field_record.get("reminder_frequency") or "Every 2 days")
    needed_days = 1 if freq == "Daily" else (7 if freq == "Weekly" else 2)
    return days_elapsed >= needed_days
