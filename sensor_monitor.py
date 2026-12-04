"""
Sensor-Assisted Plant Disease Risk Monitor backend & adapter for AgroScan AI.

Design rules:
- Connects to real hardware ONLY when its model, data format, and live adapter feed exist.
- Never fabricates or simulates sensor readings when hardware is disconnected.
- Clearly marks every measurement as:
  1. live         -> received from a connected sensor via backend adapter
  2. manual       -> entered manually by the farmer
  3. unavailable  -> neither live hardware nor manual entry supplied
- Marks hardware integration honestly as "not hardware-verified" when no physical
  sensor hardware has been verified in testing.
- Generates cautious, crop-specific field inspection reminders strictly grounded in
  verified local reference data (Global Crop Disease Risk Library / Kaggle CSVs),
  without outputting unvalidated disease probabilities or treatment prescriptions.
"""

from __future__ import annotations

import json
import logging
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from agroguide import format_crop_kn, load_env_values, load_kaggle_disease_records

ROOT_DIR = Path(__file__).resolve().parent
DB_PATH = ROOT_DIR / "data" / "agrosignal_history.db"
ADAPTER_SPOOL_PATH = ROOT_DIR / "data" / "sensor_adapter_latest.json"

logger = logging.getLogger("agroscan.sensor")
if not logger.handlers:
    logging.basicConfig(level=logging.INFO)

DEFAULT_LIVE_TTL_SECONDS = 1800

METRIC_SPECS: tuple[dict[str, Any], ...] = (
    {
        "key": "air_temp_c",
        "label_en": "Air Temperature",
        "label_kn": "ಗಾಳಿಯ ಉಷ್ಣಾಂಶ",
        "unit": "°C",
        "icon": "🌡️",
        "min": -20.0,
        "max": 65.0,
    },
    {
        "key": "relative_humidity_pct",
        "label_en": "Relative Humidity",
        "label_kn": "ಸಾಪೇಕ್ಷ ಆರ್ದ್ರತೆ",
        "unit": "%",
        "icon": "💧",
        "min": 0.0,
        "max": 100.0,
    },
    {
        "key": "leaf_wetness_pct",
        "label_en": "Leaf Wetness",
        "label_kn": "ಎಲೆ ತೇವಾಂಶ",
        "unit": "%",
        "icon": "🍃",
        "min": 0.0,
        "max": 100.0,
    },
    {
        "key": "soil_moisture_pct",
        "label_en": "Soil Moisture",
        "label_kn": "ಮಣ್ಣಿನ ತೇವಾಂಶ",
        "unit": "%",
        "icon": "🌱",
        "min": 0.0,
        "max": 100.0,
    },
)

_CROP_ALIAS_MAP = {
    "pepper bell": "chili",
    "bell pepper": "chili",
    "pepper": "chili",
    "chilli": "chili",
    "corn": "maize",
    "grapes": "grapes",
    "grape": "grapes",
}

_MONITOR_CROPS = [
    "Tomato",
    "Potato",
    "Rice",
    "Wheat",
    "Maize",
    "Chili",
    "Cotton",
    "Groundnut",
    "Apple",
    "Grapes",
    "Banana",
    "Mango",
    "Onion",
    "Okra",
    "Cabbage",
    "Cucumber",
]


def list_supported_monitor_crops() -> list[str]:
    """Return crops supported by the verified Kaggle reference dataset (sorted cleanly)."""
    records = load_kaggle_disease_records()
    found = {str(r.get("crop_type", "")).strip() for r in records if r.get("crop_type")}
    ordered = [c for c in _MONITOR_CROPS if c in found]
    for extra in sorted(found):
        if extra not in ordered:
            ordered.append(extra)
    return ordered or list(_MONITOR_CROPS)


def _get_conn(db_path: Path | None = None) -> sqlite3.Connection:
    target = db_path or DB_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(target), timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS sensor_readings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source_type TEXT NOT NULL,
            sensor_source TEXT NOT NULL,
            hardware_model TEXT DEFAULT '',
            connection_type TEXT DEFAULT '',
            device_id TEXT DEFAULT '',
            crop_name TEXT DEFAULT '',
            air_temp_c REAL,
            relative_humidity_pct REAL,
            leaf_wetness_pct REAL,
            soil_moisture_pct REAL,
            sensor_timestamp TEXT NOT NULL,
            received_at TEXT NOT NULL,
            hardware_verified INTEGER NOT NULL DEFAULT 0,
            raw_payload_json TEXT DEFAULT ''
        )
        """
    )
    conn.commit()
    return conn


def _parse_iso_dt(raw: str | None) -> datetime | None:
    if not raw:
        return None
    s = str(raw).strip()
    if not s:
        return None
    try:
        if s.endswith("Z"):
            s = s[:-1] + "+00:00"
        dt = datetime.fromisoformat(s)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except Exception:
        return None


def _format_display_ts(raw: str | None) -> str:
    dt = _parse_iso_dt(raw)
    if dt is not None:
        return dt.astimezone().strftime("%d %b %Y, %I:%M %p")
    return str(raw or "").strip()


def _coerce_metric_value(raw_val: Any, min_v: float, max_v: float, allow_bool: bool = False) -> float | None:
    if raw_val is None or raw_val == "":
        return None
    if allow_bool and isinstance(raw_val, bool):
        return 100.0 if raw_val else 0.0
    if allow_bool and isinstance(raw_val, str):
        low = raw_val.strip().lower()
        if low in {"wet", "true", "yes", "1"}:
            return 100.0
        if low in {"dry", "false", "no", "0"}:
            return 0.0
    try:
        num = float(raw_val)
    except (TypeError, ValueError):
        return None
    if num < min_v or num > max_v:
        return None
    return round(num, 1)


def _extract_metrics_from_payload(payload: dict[str, Any]) -> dict[str, float | None]:
    nested = payload.get("readings") if isinstance(payload.get("readings"), dict) else {}
    merged = {**nested, **payload}

    def _pick(*keys: str) -> Any:
        for k in keys:
            if k in merged and merged[k] is not None and merged[k] != "":
                return merged[k]
        return None

    return {
        "air_temp_c": _coerce_metric_value(
            _pick("air_temp_c", "air_temperature_c", "air_temperature", "temperature_c", "temperature", "temp_c", "temp"),
            -20.0,
            65.0,
        ),
        "relative_humidity_pct": _coerce_metric_value(
            _pick("relative_humidity_pct", "relative_humidity", "humidity_pct", "humidity", "rh"),
            0.0,
            100.0,
        ),
        "leaf_wetness_pct": _coerce_metric_value(
            _pick("leaf_wetness_pct", "leaf_wetness", "wetness_pct", "wetness"),
            0.0,
            100.0,
            allow_bool=True,
        ),
        "soil_moisture_pct": _coerce_metric_value(
            _pick("soil_moisture_pct", "soil_moisture", "moisture_pct", "moisture"),
            0.0,
            100.0,
        ),
    }


def get_sensor_adapter_status(
    env_path: Path | None = None,
    db_path: Path | None = None,
    spool_path: Path | None = None,
) -> dict[str, Any]:
    """
    Inspect configured sensor hardware & recent backend telemetry.
    Never invents or marks unverified hardware as verified.
    """
    sync_adapter_spool_to_db(db_path=db_path, spool_path=spool_path, env_path=env_path)

    env_map = load_env_values(env_path)
    hw_model = (os.environ.get("SENSOR_HARDWARE_MODEL") or env_map.get("SENSOR_HARDWARE_MODEL") or "").strip()
    conn_type = (os.environ.get("SENSOR_CONNECTION_TYPE") or env_map.get("SENSOR_CONNECTION_TYPE") or "").strip()
    token_configured = bool((os.environ.get("SENSOR_INGEST_TOKEN") or env_map.get("SENSOR_INGEST_TOKEN") or "").strip())

    try:
        ttl_s = int(os.environ.get("SENSOR_LIVE_TTL_SECONDS") or env_map.get("SENSOR_LIVE_TTL_SECONDS") or DEFAULT_LIVE_TTL_SECONDS)
    except ValueError:
        ttl_s = DEFAULT_LIVE_TTL_SECONDS

    latest_live: dict[str, Any] | None = None
    try:
        with _get_conn(db_path) as conn:
            row = conn.execute(
                "SELECT * FROM sensor_readings WHERE source_type = 'live_sensor' ORDER BY id DESC LIMIT 1"
            ).fetchone()
            if row is not None:
                latest_live = dict(row)
    except Exception as exc:
        logger.exception("Failed reading sensor adapter DB status: %s", exc)

    connected = False
    stale = False
    if latest_live is not None:
        dt = _parse_iso_dt(latest_live.get("received_at") or latest_live.get("sensor_timestamp"))
        if dt is not None:
            age_s = (datetime.now(timezone.utc) - dt).total_seconds()
            if age_s <= max(60, ttl_s):
                connected = True
            else:
                stale = True

    return {
        "connected": connected,
        "stale": stale,
        "hardware_verified": False,
        "hardware_model": hw_model or "Unknown (not configured)",
        "hardware_model_known": bool(hw_model),
        "connection_type": conn_type or "Unknown (not configured)",
        "connection_type_known": bool(conn_type),
        "token_configured": token_configured,
        "ingest_endpoint": "/api/sensor/readings",
        "latest_live": latest_live,
    }


def ingest_sensor_payload(
    payload: dict[str, Any],
    provided_token: str | None = None,
    db_path: Path | None = None,
    env_path: Path | None = None,
) -> dict[str, Any]:
    """
    Validate and store an incoming reading from a supported sensor adapter.
    Strictly rejects malformed/empty payloads without inventing missing fields.
    """
    if not isinstance(payload, dict):
        logger.warning("Sensor adapter received non-dict payload: %r", type(payload).__name__)
        return {
            "ok": False,
            "error_type": "invalid_payload",
            "error_en": "Sensor reading could not be saved. Please check the device connection and try again.",
            "error_kn": "ಸಂವೇದಕ ಮಾಪನವನ್ನು ಉಳಿಸಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ. ಸಾಧನದ ಸಂಪರ್ಕವನ್ನು ಪರಿಶೀಲಿಸಿ ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ.",
            "technical_detail": "Payload must be a JSON object.",
        }

    env_map = load_env_values(env_path)
    expected_token = (os.environ.get("SENSOR_INGEST_TOKEN") or env_map.get("SENSOR_INGEST_TOKEN") or "").strip()
    if expected_token and (provided_token or payload.get("token") or "") != expected_token:
        logger.warning("Rejected sensor payload due to invalid ingest token.")
        return {
            "ok": False,
            "error_type": "unauthorized",
            "error_en": "Sensor device is not authorized to send readings yet.",
            "error_kn": "ಈ ಸಂವೇದಕ ಸಾಧನಕ್ಕೆ ಡೇಟಾ ಕಳುಹಿಸಲು ಅನುಮತಿ ಇಲ್ಲ.",
            "technical_detail": "SENSOR_INGEST_TOKEN mismatch.",
        }

    metrics = _extract_metrics_from_payload(payload)
    if all(v is None for v in metrics.values()):
        logger.warning("Rejected sensor payload with no valid supported environmental fields: %r", list(payload.keys()))
        return {
            "ok": False,
            "error_type": "no_valid_readings",
            "error_en": "No valid environmental readings were received from the sensor.",
            "error_kn": "ಸಂವೇದಕದಿಂದ ಯಾವುದೇ ಮಾನ್ಯ ಪರಿಸರ ಮಾಪನಗಳು ಬಂದಿಲ್ಲ.",
            "technical_detail": "Expected at least one valid field among air_temp_c, relative_humidity_pct, leaf_wetness_pct, soil_moisture_pct.",
        }

    now_iso = datetime.now(timezone.utc).isoformat()
    raw_ts = str(payload.get("timestamp") or payload.get("recorded_at") or "").strip()
    sensor_ts = raw_ts if _parse_iso_dt(raw_ts) is not None else now_iso

    hw_model = str(payload.get("hardware_model") or env_map.get("SENSOR_HARDWARE_MODEL") or "").strip()
    conn_type = str(payload.get("connection_type") or env_map.get("SENSOR_CONNECTION_TYPE") or "").strip()
    device_id = str(payload.get("device_id") or payload.get("sensor_id") or "").strip()
    crop_name = str(payload.get("crop_name") or "").strip()

    src_parts = [p for p in [hw_model or device_id or "Sensor Adapter", conn_type] if p]
    sensor_source = str(payload.get("sensor_source") or " · ".join(src_parts)).strip()

    try:
        with _get_conn(db_path) as conn:
            cur = conn.execute(
                """
                INSERT INTO sensor_readings (
                    source_type, sensor_source, hardware_model, connection_type,
                    device_id, crop_name, air_temp_c, relative_humidity_pct,
                    leaf_wetness_pct, soil_moisture_pct, sensor_timestamp,
                    received_at, hardware_verified, raw_payload_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?)
                """,
                (
                    "live_sensor",
                    sensor_source,
                    hw_model,
                    conn_type,
                    device_id,
                    crop_name,
                    metrics["air_temp_c"],
                    metrics["relative_humidity_pct"],
                    metrics["leaf_wetness_pct"],
                    metrics["soil_moisture_pct"],
                    sensor_ts,
                    now_iso,
                    json.dumps(payload, ensure_ascii=False)[:4000],
                ),
            )
            row_id = int(cur.lastrowid)
            conn.commit()
    except Exception as exc:
        logger.exception("Failed saving sensor payload to SQLite: %s", exc)
        return {
            "ok": False,
            "error_type": "storage_error",
            "error_en": "Could not save the sensor reading right now. Please try again.",
            "error_kn": "ಸಂವೇದಕ ಮಾಪನವನ್ನು ಈಗ ಉಳಿಸಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ. ದಯವಿಟ್ಟು ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ.",
            "technical_detail": str(exc),
        }

    return {
        "ok": True,
        "id": row_id,
        "source_type": "live_sensor",
        "sensor_source": sensor_source,
        "hardware_verified": False,
        "metrics": metrics,
        "timestamp": _format_display_ts(sensor_ts),
    }


def save_manual_sensor_reading(
    air_temp_c: float | None = None,
    relative_humidity_pct: float | None = None,
    leaf_wetness_pct: float | None = None,
    soil_moisture_pct: float | None = None,
    crop_name: str = "",
    db_path: Path | None = None,
) -> dict[str, Any]:
    """
    Save manually observed field measurements (tagged strictly as manual_entry,
    never disguised as live hardware telemetry).
    """
    metrics = {
        "air_temp_c": _coerce_metric_value(air_temp_c, -20.0, 65.0),
        "relative_humidity_pct": _coerce_metric_value(relative_humidity_pct, 0.0, 100.0),
        "leaf_wetness_pct": _coerce_metric_value(leaf_wetness_pct, 0.0, 100.0, allow_bool=True),
        "soil_moisture_pct": _coerce_metric_value(soil_moisture_pct, 0.0, 100.0),
    }
    if all(v is None for v in metrics.values()):
        return {
            "ok": False,
            "error_type": "empty_manual_entry",
            "error_en": "Enter at least one measurement (or connect a sensor) before saving.",
            "error_kn": "ಉಳಿಸುವ ಮೊದಲು ಕನಿಷ್ಠ ಒಂದು ಮಾಪನವನ್ನು ನಮೂದಿಸಿ ಅಥವಾ ಸಂವೇದಕವನ್ನು ಸಂಪರ್ಕಿಸಿ.",
        }

    now_iso = datetime.now(timezone.utc).isoformat()
    try:
        with _get_conn(db_path) as conn:
            cur = conn.execute(
                """
                INSERT INTO sensor_readings (
                    source_type, sensor_source, hardware_model, connection_type,
                    device_id, crop_name, air_temp_c, relative_humidity_pct,
                    leaf_wetness_pct, soil_moisture_pct, sensor_timestamp,
                    received_at, hardware_verified, raw_payload_json
                ) VALUES (?, ?, '', 'manual', '', ?, ?, ?, ?, ?, ?, ?, 0, '')
                """,
                (
                    "manual_entry",
                    "Manual farmer entry",
                    str(crop_name or "").strip(),
                    metrics["air_temp_c"],
                    metrics["relative_humidity_pct"],
                    metrics["leaf_wetness_pct"],
                    metrics["soil_moisture_pct"],
                    now_iso,
                    now_iso,
                ),
            )
            row_id = int(cur.lastrowid)
            conn.commit()
    except Exception as exc:
        logger.exception("Failed saving manual sensor reading: %s", exc)
        return {
            "ok": False,
            "error_type": "storage_error",
            "error_en": "Could not save your entry right now. Please try again.",
            "error_kn": "ನಿಮ್ಮ ಮಾಹಿತಿಯನ್ನು ಈಗ ಉಳಿಸಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ.",
            "technical_detail": str(exc),
        }

    return {"ok": True, "id": row_id, "source_type": "manual_entry", "metrics": metrics}


def sync_adapter_spool_to_db(
    db_path: Path | None = None,
    spool_path: Path | None = None,
    env_path: Path | None = None,
) -> dict[str, Any]:
    """
    If an HTTP backend route (e.g. Node POST /api/sensor/readings) spooled an
    incoming hardware packet to JSON, ingest it once into SQLite cleanly.
    """
    target_spool = spool_path or ADAPTER_SPOOL_PATH
    if not target_spool.is_file():
        return {"ok": True, "synced": False}

    try:
        raw = json.loads(target_spool.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            return {"ok": False, "synced": False, "technical_detail": "Spool JSON was not an object."}
        if raw.get("_ingested"):
            return {"ok": True, "synced": False}
        res = ingest_sensor_payload(
            raw,
            provided_token=str(raw.get("token") or ""),
            db_path=db_path,
            env_path=env_path,
        )
        raw["_ingested"] = True
        raw["_ingest_ok"] = bool(res.get("ok"))
        target_spool.write_text(json.dumps(raw, ensure_ascii=False, indent=2), encoding="utf-8")
        return {"ok": True, "synced": bool(res.get("ok")), "result": res}
    except Exception as exc:
        logger.warning("Failed syncing sensor adapter spool file: %s", exc)
        return {"ok": False, "synced": False, "technical_detail": str(exc)}


def clear_sensor_readings(
    source_type: str | None = None,
    db_path: Path | None = None,
    spool_path: Path | None = None,
) -> dict[str, Any]:
    """Clear stored live and/or manual sensor readings."""
    try:
        with _get_conn(db_path) as conn:
            if source_type in {"live_sensor", "manual_entry"}:
                conn.execute("DELETE FROM sensor_readings WHERE source_type = ?", (source_type,))
            else:
                conn.execute("DELETE FROM sensor_readings")
            conn.commit()
        target_spool = spool_path or ADAPTER_SPOOL_PATH
        if (source_type is None or source_type == "live_sensor") and target_spool.is_file():
            target_spool.unlink(missing_ok=True)
        return {"ok": True}
    except Exception as exc:
        logger.exception("Failed clearing sensor readings: %s", exc)
        return {"ok": False, "technical_detail": str(exc)}


def get_sensor_monitor_snapshot(
    env_path: Path | None = None,
    db_path: Path | None = None,
    spool_path: Path | None = None,
) -> dict[str, Any]:
    """
    Build the complete display snapshot for the Sensor-Assisted Plant Disease Risk Monitor:
    - Honest connection state ("Sensor not connected." when no active live device)
    - Explicit provenance per metric: 'live' | 'manual' | 'unavailable'
    - Never returns fake or simulated values.
    """
    adapter_status = get_sensor_adapter_status(env_path=env_path, db_path=db_path, spool_path=spool_path)
    live_row = adapter_status["latest_live"] if adapter_status["connected"] else None

    manual_row: dict[str, Any] | None = None
    try:
        with _get_conn(db_path) as conn:
            row = conn.execute(
                "SELECT * FROM sensor_readings WHERE source_type = 'manual_entry' ORDER BY id DESC LIMIT 1"
            ).fetchone()
            if row is not None:
                manual_row = dict(row)
    except Exception as exc:
        logger.exception("Failed loading manual sensor reading: %s", exc)

    metrics_list: list[dict[str, Any]] = []
    counts = {"live": 0, "manual": 0, "unavailable": 0}
    for spec in METRIC_SPECS:
        k = spec["key"]
        live_val = live_row.get(k) if live_row is not None else None
        manual_val = manual_row.get(k) if manual_row is not None else None

        if live_val is not None:
            status = "live"
            val = float(live_val)
            ts = _format_display_ts(live_row.get("sensor_timestamp") or live_row.get("received_at"))
            source_label = str(live_row.get("sensor_source") or "Connected sensor")
        elif manual_val is not None:
            status = "manual"
            val = float(manual_val)
            ts = _format_display_ts(manual_row.get("sensor_timestamp") or manual_row.get("received_at"))
            source_label = "Manual farmer entry"
        else:
            status = "unavailable"
            val = None
            ts = ""
            source_label = "Not connected"

        counts[status] += 1
        metrics_list.append(
            {
                **spec,
                "status": status,
                "value": val,
                "display_value": f"{val:.1f} {spec['unit']}" if val is not None else "Unavailable",
                "display_value_kn": f"{val:.1f} {spec['unit']}" if val is not None else "ಲಭ್ಯವಿಲ್ಲ",
                "timestamp": ts,
                "sensor_source": source_label,
            }
        )

    return {
        "adapter": adapter_status,
        "connected": adapter_status["connected"],
        "hardware_verified": False,
        "status_headline_en": "Sensor connected (adapter active)" if adapter_status["connected"] else "Sensor not connected.",
        "status_headline_kn": "ಸಂವೇದಕ ಸಂಪರ್ಕಗೊಂಡಿದೆ" if adapter_status["connected"] else "ಸಂವೇದಕ ಸಂಪರ್ಕಗೊಂಡಿಲ್ಲ (Sensor not connected).",
        "metrics": metrics_list,
        "counts": counts,
        "has_any_reading": (counts["live"] + counts["manual"]) > 0,
    }


def _find_verified_crop_records(crop_name: str) -> list[dict[str, str]]:
    """Lookup verified Kaggle records for the given crop name (exact/alias match)."""
    raw = str(crop_name or "").strip().lower()
    if not raw:
        return []
    target = _CROP_ALIAS_MAP.get(raw, raw)
    records = load_kaggle_disease_records()
    matched = [r for r in records if str(r.get("crop_type", "")).strip().lower() == target]
    if not matched:
        matched = [r for r in records if target in str(r.get("crop_type", "")).strip().lower()]
    return matched


def build_cautious_sensor_inspection_reminders(
    snapshot: dict[str, Any],
    crop_name: str = "Tomato",
    language: str = "en",
) -> dict[str, Any]:
    """
    Build cautious crop-specific field inspection reminders strictly grounded in
    verified Kaggle reference data + available sensor/manual measurements.
    Never predicts unvalidated disease probabilities or prescribes chemical treatment.
    """
    is_kn = language == "kn"
    crop_disp = format_crop_kn(crop_name) if is_kn else (crop_name or "Crop")
    records = _find_verified_crop_records(crop_name)

    metric_by_key = {m["key"]: m for m in (snapshot.get("metrics") or [])}
    temp = metric_by_key.get("air_temp_c", {})
    hum = metric_by_key.get("relative_humidity_pct", {})
    wet = metric_by_key.get("leaf_wetness_pct", {})
    soil = metric_by_key.get("soil_moisture_pct", {})

    reminders: list[dict[str, str]] = []

    def _source_tag(m: dict[str, Any]) -> str:
        if m.get("status") == "live":
            return "ಲೈವ್ ಸಂವೇದಕ" if is_kn else "live sensor"
        if m.get("status") == "manual":
            return "ಕೈಯಾರೆ ದಾಖಲೆ" if is_kn else "manual entry"
        return ""

    # 1. Environmental inspection-timing cues ONLY when actual readings exist
    hum_val = hum.get("value")
    wet_val = wet.get("value")
    soil_val = soil.get("value")
    temp_val = temp.get("value")

    if (hum_val is not None and hum_val >= 80.0) or (wet_val is not None and wet_val >= 60.0):
        cues = []
        if hum_val is not None and hum_val >= 80.0:
            cues.append(f"{hum_val:.0f}% {'ಆರ್ದ್ರತೆ' if is_kn else 'RH'} ({_source_tag(hum)})")
        if wet_val is not None and wet_val >= 60.0:
            cues.append(f"{wet_val:.0f}% {'ಎಲೆ ತೇವಾಂಶ' if is_kn else 'leaf wetness'} ({_source_tag(wet)})")
        cue_txt = ", ".join(cues)
        reminders.append(
            {
                "level": "watch",
                "source": "Sensor timing cue + verified reference crop guidance",
                "title": (
                    f"{crop_disp}: ತೇವಾಂಶ ಹೆಚ್ಚಿದೆ — ಎಲೆಗಳನ್ನು ಪರಿಶೀಲಿಸಿ"
                    if is_kn
                    else f"{crop_disp}: High moisture detected — good time to inspect leaves"
                ),
                "body": (
                    f"ಅಳತೆ ({cue_txt}) ತೇವಾಂಶ ಹೆಚ್ಚಿರುವುದನ್ನು ತೋರಿಸುತ್ತದೆ. ಎಲೆಗಳು ಒಣಗಿದ ಮೇಲೆ ಕೆಳಗಿನ ಎಲೆಗಳು ಮತ್ತು ದಟ್ಟವಾದ ಭಾಗಗಳನ್ನು ಪರಿಶೀಲಿಸಿ. ಇದು ರೋಗವನ್ನು ಖಚಿತಪಡಿಸುವುದಿಲ್ಲ."
                    if is_kn
                    else f"Recorded conditions ({cue_txt}) show prolonged dampness. Walk the plot once foliage dries to inspect lower leaves and dense canopy. Readings never confirm a disease."
                ),
            }
        )

    if soil_val is not None and soil_val >= 80.0:
        reminders.append(
            {
                "level": "watch",
                "source": f"{_source_tag(soil)}",
                "title": (
                    f"{crop_disp}: ಮಣ್ಣಿನ ತೇವಾಂಶ ಹೆಚ್ಚು ({soil_val:.0f}%)"
                    if is_kn
                    else f"{crop_disp}: Very wet soil ({soil_val:.0f}%) — check bed drainage"
                ),
                "body": (
                    "ಬುಡದಲ್ಲಿ ನೀರು ನಿಲ್ಲದಂತೆ ಬಸಿಗಾಲುವೆ ನೋಡಿರಿ ಮತ್ತು ಬೆಳಿಗ್ಗೆ ಮಾತ್ರ ಬುಡಕ್ಕೆ ನೀರು ಕೊಡಿ."
                    if is_kn
                    else "Check root-zone drainage for standing water and pause overhead watering."
                ),
            }
        )
    elif (soil_val is not None and soil_val <= 25.0) or (temp_val is not None and temp_val >= 34.0):
        reminders.append(
            {
                "level": "info",
                "source": "Measured field condition",
                "title": (
                    f"{crop_disp}: ಬಿಸಿಲು / ಒಣ ಹವೆ — ಬೆಳಿಗ್ಗೆ ಬುಡದ ತೇವಾಂಶ ನೋಡಿ"
                    if is_kn
                    else f"{crop_disp}: Warm or dry reading — inspect early morning"
                ),
                "body": (
                    "ಬೆಳಿಗ್ಗೆ ಎಲೆಗಳು ಬಾಡಿವೆಯೇ ಎಂದು ನೋಡಿ ಮತ್ತು ಬೇರಿನ ಸುತ್ತಲಿನ ಮಣ್ಣಿನ ತೇವಾಂಶ ಪರಿಶೀಲಿಸಿ."
                    if is_kn
                    else "Inspect plants in the cool morning for wilting or leaf-underside stress before midday heat."
                ),
            }
        )

    # 2. Grounded crop-specific scouting habits from verified Kaggle records (NEVER chemical treatment!)
    if records:
        parts = sorted({r["affected_plant_part"] for r in records if r.get("affected_plant_part")})
        preventions = []
        for r in records:
            p = r.get("prevention_method", "").strip()
            if p and p not in preventions:
                preventions.append(p)
        parts_txt = ", ".join(parts[:3]) if parts else ("Leaves / Stem" if not is_kn else "ಎಲೆಗಳು / ಕಾಂಡ")
        prev_txt = "; ".join(preventions[:2])
        reminders.append(
            {
                "level": "verified",
                "source": "Global Crop Disease Risk Library (Kaggle · verified local CSV)",
                "title": (
                    f"{crop_disp} ತಪಾಸಣೆ ಮಾರ್ಗದರ್ಶಿ (ದೃಢೀಕೃತ ಉಲ್ಲೇಖ ಡೇಟಾ)"
                    if is_kn
                    else f"{crop_disp} scouting checklist (verified reference data)"
                ),
                "body": (
                    f"ಗಮನಿಸಬೇಕಾದ ಭಾಗಗಳು: {parts_txt}. ದೃಢೀಕೃತ ಮುನ್ನೆಚ್ಚರಿಕೆಗಳು: {prev_txt}."
                    if is_kn
                    else f"Focus inspection on: {parts_txt}. Verified preventive care practices: {prev_txt}."
                ),
            }
        )
    else:
        reminders.append(
            {
                "level": "info",
                "source": "Reference coverage note",
                "title": (
                    f"{crop_disp}: ಬೆಳೆ-ನಿರ್ದಿಷ್ಟ ಸಂವೇದಕ ಮಿತಿಗಳು ಲಭ್ಯವಿಲ್ಲ"
                    if is_kn
                    else f"{crop_disp}: No verified crop-specific sensor threshold record available"
                ),
                "body": (
                    "ಈ ಬೆಳೆಗೆ ದೃಢೀಕೃತ ಸಂವೇದಕ ಮಾರ್ಗಸೂಚಿ ಇಲ್ಲದ ಕಾರಣ ಅಂದಾಜು ಅಪಾಯ ಶೇಕಡಾ ತೋರಿಸಲಾಗುತ್ತಿಲ್ಲ. ಎಲೆಯ ಚಿತ್ರ ಸ್ಕ್ಯಾನ್ ಬಳಸಿ."
                    if is_kn
                    else "Because this crop has no verified reference threshold record in the local library, no sensor risk score is shown. Use the leaf camera scan above."
                ),
            }
        )

    disclaimer = (
        "ಗಮನಿಸಿ: ಸಂವೇದಕ ಮಾಪನಗಳು ಜಮೀನು ಯಾವಾಗ ಪರಿಶೀಲಿಸಬೇಕು ಎಂದು ತಿಳಿಯಲು ಮಾತ್ರ. ಇವು ರೋಗವನ್ನು ದೃಢಪಡಿಸುವುದಿಲ್ಲ, ರೋಗದ ಶೇಕಡಾವಾರು ನೀಡುವುದಿಲ್ಲ ಮತ್ತು ಯಾವುದೇ ಔಷಧಿಯನ್ನು ಸೂಚಿಸುವುದಿಲ್ಲ."
        if is_kn
        else "Important: Environmental sensors help decide when to inspect your field—they do not confirm a plant disease, calculate an unvalidated disease probability, or prescribe any treatment. Use the camera scan above for visible leaf symptoms."
    )

    return {
        "has_verified_reference": bool(records),
        "reference_source": "Global Crop Disease Risk Library (Kaggle)",
        "crop_name": crop_name,
        "reminders": reminders,
        "disclaimer": disclaimer,
    }
