"""
Find Farm Supplies Nearby — Backend & Regulatory Verification for AgroScan AI (Karnataka).

Data sources (strictly server-side):
1. Shop Locations:
   - Primary keyless source: OpenStreetMap Nominatim API
     (https://nominatim.openstreetmap.org/search) bounded around verified Karnataka
     district HQ / town / browser GPS coordinates.
   - Optional Google Places Text Search API when `GOOGLE_PLACES_API_KEY` is configured
     on the server (.env), never exposed to the client.
2. Pesticide Registration & Banned/Restricted Status:
   - Official Directorate of Plant Protection, Quarantine & Storage (PPQS) /
     Central Insecticides Board & Registration Committee (CIB&RC), Government of India
     ("List of Pesticides which are Banned, Refused Registration and Restricted in Use"
     updated 31.10.2026, and "Major Uses of Pesticides" at https://ppqs.gov.in/).
3. Shop Inventory:
   - Connected SQLite `shop_inventory` table only (never fabricated). When no real
     connected stock record exists or stock is older than STOCK_STALE_HOURS (48h),
     explicitly instructs the farmer to "Call to confirm".
"""

from __future__ import annotations

import logging
import math
import os
import sqlite3
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import quote_plus

import requests

from agroguide import load_env_values

logger = logging.getLogger("agroscan.supplies")
if not logger.handlers:
    logging.basicConfig(level=logging.INFO)

ROOT_DIR = Path(__file__).resolve().parent
DEFAULT_DB_PATH = ROOT_DIR / "data" / "agrosignal_history.db"

NOMINATIM_SEARCH_URL = "https://nominatim.openstreetmap.org/search"
GOOGLE_PLACES_TEXTSEARCH_URL = "https://maps.googleapis.com/maps/api/place/textsearch/json"
REQUEST_TIMEOUT_SECONDS = 8
SHOP_CACHE_TTL_SECONDS = 600  # 10-minute server cache for public OSM POI lookups
STOCK_STALE_HOURS = 48

_SHOP_CACHE: dict[tuple[float, float, int], tuple[float, dict[str, Any]]] = {}

PPQS_OFFICIAL_PORTAL_URL = "https://ppqs.gov.in/"
PPQS_MAJOR_USES_URL = "https://ppqs.gov.in/divisions/cibrc/major-uses-of-pesticides"
PPQS_LIST_UPDATE_DATE = "31.10.2026"
PPQS_OFFICIAL_SOURCE_LABEL = (
    "Directorate of Plant Protection, Quarantine & Storage (PPQS) / CIB&RC, Govt. of India"
)

# Official PPQS / CIB&RC verified status snapshot (sourced from ppqs.gov.in notifications & lists).
# Never guesses status for unknown entries.
PPQS_CIBRC_CATALOG: tuple[dict[str, Any], ...] = (
    # ---- REGISTERED / PERMITTED (Major Uses of Pesticides, Insecticides Act 1968) ----
    {
        "active_ingredient": "Mancozeb",
        "aliases": ("mancozeb", "dithane", "indofil m-45", "m-45"),
        "status": "registered",
        "category_en": "Fungicide (Registered)",
        "category_kn": "ಶಿಲೀಂಧ್ರನಾಶಕ (ನೋಂದಾಯಿತ)",
        "summary_en": "Listed in PPQS Major Uses of Pesticides for approved crop/disease labels. Always match the crop and waiting period on the label.",
        "summary_kn": "PPQS/CIB&RC ಅಧಿಕೃತ ಪಟ್ಟಿಯಲ್ಲಿ ಅನುಮೋದಿತ ಬೆಳೆಗಳಿಗೆ ನೋಂದಾಯಿತವಾಗಿದೆ. ಪ್ಯಾಕೆಟ್ ಲೇಬಲ್ ಮತ್ತು ಕಾಯುವ ಅವಧಿಯನ್ನು ತಪ್ಪದೇ ಪರಿಶೀಲಿಸಿ.",
        "official_doc": "CIB&RC Major Uses of Pesticides (Fungicides)",
        "updated_date": PPQS_LIST_UPDATE_DATE,
    },
    {
        "active_ingredient": "Azoxystrobin",
        "aliases": ("azoxystrobin", "amistar"),
        "status": "registered",
        "category_en": "Fungicide (Registered)",
        "category_kn": "ಶಿಲೀಂಧ್ರನಾಶಕ (ನೋಂದಾಯಿತ)",
        "summary_en": "Registered under CIB&RC Major Uses of Pesticides (single & combination fungicides). Verify exact target crop and dosage on label.",
        "summary_kn": "CIB&RC ಅಧಿಕೃತ ಶಿಲೀಂಧ್ರನಾಶಕ ಪಟ್ಟಿಯಲ್ಲಿ ನೋಂದಾಯಿತವಾಗಿದೆ. ಬೆಳೆ ಮತ್ತು ಪ್ರಮಾಣವನ್ನು ಲೇಬಲ್‌ನಲ್ಲಿ ನೋಡಿ.",
        "official_doc": "CIB&RC Major Uses of Pesticides (Fungicides)",
        "updated_date": PPQS_LIST_UPDATE_DATE,
    },
    {
        "active_ingredient": "Propiconazole",
        "aliases": ("propiconazole", "tilt"),
        "status": "registered",
        "category_en": "Fungicide (Registered)",
        "category_kn": "ಶಿಲೀಂಧ್ರನಾಶಕ (ನೋಂದಾಯಿತ)",
        "summary_en": "Registered systemic fungicide under PPQS Major Uses of Pesticides for approved crops.",
        "summary_kn": "ಅನುಮೋದಿತ ಬೆಳೆಗಳಿಗೆ PPQS ಪಟ್ಟಿಯಲ್ಲಿ ನೋಂದಾಯಿತ ಶಿಲೀಂಧ್ರನಾಶಕ.",
        "official_doc": "CIB&RC Major Uses of Pesticides (Fungicides)",
        "updated_date": PPQS_LIST_UPDATE_DATE,
    },
    {
        "active_ingredient": "Tebuconazole",
        "aliases": ("tebuconazole", "folicur"),
        "status": "registered",
        "category_en": "Fungicide (Registered)",
        "category_kn": "ಶಿಲೀಂಧ್ರನಾಶಕ (ನೋಂದಾಯಿತ)",
        "summary_en": "Listed in PPQS Major Uses of Pesticides (Fungicides) for specific crop label claims.",
        "summary_kn": "ನಿರ್ದಿಷ್ಟ ಬೆಳೆಗಳಿಗೆ PPQS ಶಿಲೀಂಧ್ರನಾಶಕ ಪಟ್ಟಿಯಲ್ಲಿ ನೋಂದಾಯಿತವಾಗಿದೆ.",
        "official_doc": "CIB&RC Major Uses of Pesticides (Fungicides)",
        "updated_date": PPQS_LIST_UPDATE_DATE,
    },
    {
        "active_ingredient": "Tricyclazole",
        "aliases": ("tricyclazole", "beam", "baan"),
        "status": "registered",
        "category_en": "Fungicide (Registered)",
        "category_kn": "ಶಿಲೀಂಧ್ರನಾಶಕ (ನೋಂದಾಯಿತ)",
        "summary_en": "Registered fungicide under CIB&RC Major Uses of Pesticides (e.g., approved Rice Blast label uses).",
        "summary_kn": "ಭತ್ತದ ಬೆಳೆ ಇತ್ಯಾದಿಗಳಿಗೆ CIB&RC ಪಟ್ಟಿಯಲ್ಲಿ ನೋಂದಾಯಿತ ಶಿಲೀಂಧ್ರನಾಶಕ.",
        "official_doc": "CIB&RC Major Uses of Pesticides (Fungicides)",
        "updated_date": PPQS_LIST_UPDATE_DATE,
    },
    {
        "active_ingredient": "Copper Oxychloride",
        "aliases": ("copper oxychloride", "coc", "blitox", "copper"),
        "status": "registered",
        "category_en": "Fungicide (Registered)",
        "category_kn": "ಶಿಲೀಂಧ್ರನಾಶಕ (ನೋಂದಾಯಿತ)",
        "summary_en": "Registered inorganic fungicide under CIB&RC Major Uses of Pesticides. Follow crop-specific dilution and label safety.",
        "summary_kn": "CIB&RC ಪಟ್ಟಿಯಲ್ಲಿ ಅನುಮೋದಿತ ತಾಮ್ರ ಆಧಾರಿತ ಶಿಲೀಂಧ್ರನಾಶಕ.",
        "official_doc": "CIB&RC Major Uses of Pesticides (Fungicides)",
        "updated_date": PPQS_LIST_UPDATE_DATE,
    },
    {
        "active_ingredient": "Sulphur",
        "aliases": ("sulphur", "sulfur", "wettable sulphur"),
        "status": "registered",
        "category_en": "Fungicide / Miticide (Registered)",
        "category_kn": "ಗಂಧಕ ಶಿಲೀಂಧ್ರನಾಶಕ (ನೋಂದಾಯಿತ)",
        "summary_en": "Registered fungicide/acaricide under PPQS Major Uses of Pesticides. Check temperature warnings on label.",
        "summary_kn": "PPQS ಪಟ್ಟಿಯಲ್ಲಿ ನೋಂದಾಯಿತ ಗಂಧಕ ಆಧಾರಿತ ಉತ್ಪನ್ನ.",
        "official_doc": "CIB&RC Major Uses of Pesticides (Fungicides)",
        "updated_date": PPQS_LIST_UPDATE_DATE,
    },
    {
        "active_ingredient": "Carbendazim",
        "aliases": ("carbendazim", "bavistin"),
        "status": "registered",
        "category_en": "Fungicide (Registered — follow current label restrictions)",
        "category_kn": "ಶಿಲೀಂಧ್ರನಾಶಕ (ನೋಂದಾಯಿತ — ಲೇಬಲ್ ನಿಯಮ ಪಾಲಿಸಿ)",
        "summary_en": "Features in PPQS Major Uses (Fungicides) under regulatory review scopes; verify exact allowed crops and state advisories.",
        "summary_kn": "PPQS ಪಟ್ಟಿಯಲ್ಲಿ ನೋಂದಾಯಿತವಾಗಿದ್ದರೂ ನಿಯಂತ್ರಣ ಪರಿಶೀಲನೆಯಲ್ಲಿದೆ; ಬಳಸುವ ಮೊದಲು ಕೃಷಿ ಅಧಿಕಾರಿಯ ಸಲಹೆ ಪಡೆಯಿರಿ.",
        "official_doc": "CIB&RC Major Uses of Pesticides (Fungicides)",
        "updated_date": PPQS_LIST_UPDATE_DATE,
    },
    {
        "active_ingredient": "Streptomycin Sulphate + Tetracycline Hydrochloride",
        "aliases": ("streptomycin", "streptocycline", "tetracycline"),
        "status": "registered",
        "category_en": "Bactericide / Antibiotic Combination (Registered for approved label uses)",
        "category_kn": "ಬ್ಯಾಕ್ಟೀರಿಯಾ ನಾಶಕ (ನಿರ್ದಿಷ್ಟ ಲೇಬಲ್ ಬಳಕೆಗೆ ನೋಂದಾಯಿತ)",
        "summary_en": "Listed in PPQS Major Uses for specific approved bacterial disease labels only; confirm state/extension guidance before use.",
        "summary_kn": "ನಿರ್ದಿಷ್ಟ ಬ್ಯಾಕ್ಟೀರಿಯಾ ರೋಗಗಳಿಗೆ ಮಾತ್ರ PPQS ಪಟ್ಟಿಯಲ್ಲಿ ನೋಂದಾಯಿತವಾಗಿದೆ; ಕೃಷಿ ತಜ್ಞರ ಸಲಹೆಯ ನಂತರವೇ ಬಳಸಿ.",
        "official_doc": "CIB&RC Major Uses of Pesticides (Fungicides / Bactericides)",
        "updated_date": PPQS_LIST_UPDATE_DATE,
    },
    {
        "active_ingredient": "Azadirachtin (Neem-based Bio-Pesticide)",
        "aliases": ("neem", "azadirachtin", "neem oil", "nim"),
        "status": "registered",
        "category_en": "Bio-Pesticide (Registered)",
        "category_kn": "ಜೈವಿಕ ಕೀಟನಾಶಕ / ಬೇವಿನ ಎಣ್ಣೆ (ನೋಂದಾಯಿತ)",
        "summary_en": "Approved bio-pesticide listed under PPQS Bio-Pesticides for low-risk Integrated Pest Management (IPM).",
        "summary_kn": "ಸಮಗ್ರ ಕೀಟ ನಿರ್ವಹಣೆಗಾಗಿ (IPM) PPQS ಜೈವಿಕ ಪಟ್ಟಿಯಲ್ಲಿ ಅನುಮೋದಿತವಾಗಿದೆ.",
        "official_doc": "CIB&RC Major Uses of Bio-Pesticides",
        "updated_date": PPQS_LIST_UPDATE_DATE,
    },
    {
        "active_ingredient": "Trichoderma",
        "aliases": ("trichoderma", "trichoderma viride", "trichoderma harzianum"),
        "status": "registered",
        "category_en": "Bio-Fungicide (Registered)",
        "category_kn": "ಜೈವಿಕ ಶಿಲೀಂಧ್ರನಾಶಕ (ನೋಂದಾಯಿತ)",
        "summary_en": "Approved microbial bio-pesticide listed under CIB&RC Bio-Pesticides when registered with valid CIR label.",
        "summary_kn": "ಅಧಿಕೃತ CIR ಸಂಖ್ಯೆಯೊಂದಿಗೆ CIB&RC ಜೈವಿಕ ಪಟ್ಟಿಯಲ್ಲಿ ಅನುಮೋದಿತವಾಗಿದೆ.",
        "official_doc": "CIB&RC Major Uses of Bio-Pesticides",
        "updated_date": PPQS_LIST_UPDATE_DATE,
    },
    # ---- RESTRICTED IN USE (PPQS List as on 31.10.2026) ----
    {
        "active_ingredient": "Monocrotophos",
        "aliases": ("monocrotophos", "monocil", "nuvacron"),
        "status": "restricted",
        "category_en": "RESTRICTED IN INDIA (Banned on vegetables)",
        "category_kn": "ನಿರ್ಬಂಧಿತ ಕೀಟನಾಶಕ (ತರಕಾರಿ ಬೆಳೆಗಳಲ್ಲಿ ನಿಷೇಧಿಸಲಾಗಿದೆ)",
        "summary_en": "PPQS/CIB&RC RESTRICTED: Monocrotophos is prohibited on vegetables due to high toxicity. Never use on vegetable crops; verify current Karnataka bans.",
        "summary_kn": "PPQS ನಿರ್ಬಂಧಿತ ಪಟ್ಟಿ: ತರಕಾರಿಗಳ ಮೇಲೆ ಬಳಸುವುದು ಸಂಪೂರ್ಣ ನಿಷೇಧ. ಬಳಸುವ ಮೊದಲು ಕೃಷಿ ಅಧಿಕಾರಿಯನ್ನು ಸಂಪರ್ಕಿಸಿ.",
        "official_doc": "PPQS List of Banned, Refused & Restricted Pesticides",
        "updated_date": PPQS_LIST_UPDATE_DATE,
    },
    {
        "active_ingredient": "Carbofuran",
        "aliases": ("carbofuran", "furadan"),
        "status": "restricted",
        "category_en": "RESTRICTED IN INDIA (Only 3% CG permitted under label rules)",
        "category_kn": "ನಿರ್ಬಂಧಿತ (ಕೇವಲ 3% CG ಮಾತ್ರ ಲೇಬಲ್ ನಿಯಮದಡಿ ಅನುಮತಿ)",
        "summary_en": "PPQS/CIB&RC RESTRICTED: Other Carbofuran formulations (such as 50% SP) are prohibited; only Carbofuran 3% CG is permitted with strict label conditions.",
        "summary_kn": "PPQS ನಿರ್ಬಂಧಿತ ಪಟ್ಟಿ: ಉಳಿದ ರೂಪಗಳು ನಿಷೇಧಿತವಾಗಿದ್ದು ಕೇವಲ Carbofuran 3% CG ಮಾತ್ರ ನಿರ್ದಿಷ್ಟ ನಿಯಮದಡಿ ಅನುಮತಿ.",
        "official_doc": "PPQS List of Banned, Refused & Restricted Pesticides",
        "updated_date": PPQS_LIST_UPDATE_DATE,
    },
    {
        "active_ingredient": "Aluminium Phosphide",
        "aliases": ("aluminium phosphide", "aluminum phosphide", "celphos", "quickphos"),
        "status": "restricted",
        "category_en": "RESTRICTED IN INDIA (Govt/Licensed PCO supervision only)",
        "category_kn": "ನಿರ್ಬಂಧಿತ (ಅಧಿಕೃತ ಪರವಾನಗಿ ತಜ್ಞರ ಮೇಲ್ವಿಚಾರಣೆ ಮಾತ್ರ)",
        "summary_en": "PPQS/CIB&RC RESTRICTED: Allowed only under Govt or licensed Pest Control Operator supervision; 10- and 20-tablet 3g tubes are banned.",
        "summary_kn": "PPQS ನಿರ್ಬಂಧಿತ ಪಟ್ಟಿ: ಸರ್ಕಾರಿ/ಪರವಾನಗಿ ಪಡೆದ ತಜ್ಞರ ಮೇಲ್ವಿಚಾರಣೆಯಲ್ಲಿ ಮಾತ್ರ ಬಳಕೆಗೆ ಅನುಮತಿ.",
        "official_doc": "PPQS List of Banned, Refused & Restricted Pesticides",
        "updated_date": PPQS_LIST_UPDATE_DATE,
    },
    {
        "active_ingredient": "DDT",
        "aliases": ("ddt",),
        "status": "restricted",
        "category_en": "RESTRICTED IN INDIA (Withdrawn from agriculture)",
        "category_kn": "ನಿರ್ಬಂಧಿತ (ಕೃಷಿ ಬಳಕೆಯಿಂದ ಸಂಪೂರ್ಣ ಹಿಂಪಡೆಯಲಾಗಿದೆ)",
        "summary_en": "PPQS/CIB&RC RESTRICTED: DDT is withdrawn from agricultural use and restricted strictly to public health vector programs.",
        "summary_kn": "ಕೃಷಿ ಬಳಕೆಗೆ ನಿಷೇಧಿಸಲಾಗಿದೆ; ಸಾರ್ವಜನಿಕ ಆರೋಗ್ಯ ಕಾರ್ಯಕ್ರಮಗಳಿಗೆ ಮಾತ್ರ ಸೀಮಿತವಾಗಿದೆ.",
        "official_doc": "PPQS List of Banned, Refused & Restricted Pesticides",
        "updated_date": PPQS_LIST_UPDATE_DATE,
    },
    {
        "active_ingredient": "Dazomet",
        "aliases": ("dazomet", "basamid"),
        "status": "restricted",
        "category_en": "RESTRICTED IN INDIA (Not permitted on Tea)",
        "category_kn": "ನಿರ್ಬಂಧಿತ (ಚಹಾ ಬೆಳೆಗೆ ಅನುಮತಿಯಿಲ್ಲ)",
        "summary_en": "PPQS/CIB&RC RESTRICTED: Use of Dazomet is not permitted on Tea crops.",
        "summary_kn": "ಚಹಾ ಬೆಳೆಗಳಲ್ಲಿ Dazomet ಬಳಸಲು ಅನುಮತಿಯಿಲ್ಲ.",
        "official_doc": "PPQS List of Banned, Refused & Restricted Pesticides",
        "updated_date": PPQS_LIST_UPDATE_DATE,
    },
    # ---- BANNED IN INDIA (Manufacture, Import & Use Prohibited) ----
    {
        "active_ingredient": "Paraquat Dichloride / Paraquat Dimethyl Sulphate",
        "aliases": ("paraquat", "paraquat dichloride", "paraquat dimethyl sulphate", "gramoxone"),
        "status": "banned",
        "category_en": "BANNED IN INDIA (Do NOT buy or use)",
        "category_kn": "ಭಾರತದಲ್ಲಿ ನಿಷೇಧಿತ (ಖರೀದಿಸಬೇಡಿ / ಬಳಸಬೇಡಿ)",
        "summary_en": "PPQS/CIB&RC BANNED: Paraquat Dimethyl Sulphate is banned, and Paraquat Dichloride registration certificates were cancelled via Gazette S.O. 5234(E).",
        "summary_kn": "PPQS/CIB&RC ನಿಷೇಧಿತ ಪಟ್ಟಿ: ಪ್ಯಾರಾಕ್ವಾಟ್ ಭಾರತದಲ್ಲಿ ನಿಷೇಧಿತವಾಗಿದೆ. ಇದನ್ನು ಖರೀದಿಸಬೇಡಿ ಅಥವಾ ಬಳಸಬೇಡಿ.",
        "official_doc": "PPQS List of Banned, Refused & Restricted Pesticides (S.O. 5234(E))",
        "updated_date": PPQS_LIST_UPDATE_DATE,
    },
    {
        "active_ingredient": "Endosulfan",
        "aliases": ("endosulfan", "thiodan"),
        "status": "banned",
        "category_en": "BANNED IN INDIA (Do NOT buy or use)",
        "category_kn": "ಭಾರತದಲ್ಲಿ ನಿಷೇಧಿತ (ಖರೀದಿಸಬೇಡಿ / ಬಳಸಬೇಡಿ)",
        "summary_en": "PPQS/CIB&RC BANNED: Manufacture, import, and use banned across India (Supreme Court W.P.(C) 213 of 2011).",
        "summary_kn": "ಭಾರತದಲ್ಲಿ ಎಂಡೋಸಲ್ಫಾನ್ ತಯಾರಿಕೆ, ಆಮದು ಮತ್ತು ಬಳಕೆ ಸಂಪೂರ್ಣ ನಿಷೇಧಿತವಾಗಿದೆ.",
        "official_doc": "PPQS List of Banned, Refused & Restricted Pesticides",
        "updated_date": PPQS_LIST_UPDATE_DATE,
    },
    {
        "active_ingredient": "Phorate",
        "aliases": ("phorate", "thimet"),
        "status": "banned",
        "category_en": "BANNED IN INDIA (Do NOT buy or use)",
        "category_kn": "ಭಾರತದಲ್ಲಿ ನಿಷೇಧಿತ (ಖರೀದಿಸಬೇಡಿ / ಬಳಸಬೇಡಿ)",
        "summary_en": "PPQS/CIB&RC BANNED for manufacture, import, and use (Gazette S.O. 3951(E)).",
        "summary_kn": "ಫೋರೇಟ್ ಭಾರತದಲ್ಲಿ ಸಂಪೂರ್ಣ ನಿಷೇಧಿತವಾಗಿದೆ (S.O. 3951(E)).",
        "official_doc": "PPQS List of Banned, Refused & Restricted Pesticides (S.O. 3951(E))",
        "updated_date": PPQS_LIST_UPDATE_DATE,
    },
    {
        "active_ingredient": "Triazophos",
        "aliases": ("triazophos", "hostathion"),
        "status": "banned",
        "category_en": "BANNED IN INDIA (Do NOT buy or use)",
        "category_kn": "ಭಾರತದಲ್ಲಿ ನಿಷೇಧಿತ (ಖರೀದಿಸಬೇಡಿ / ಬಳಸಬೇಡಿ)",
        "summary_en": "PPQS/CIB&RC BANNED for manufacture, import, and use (Gazette S.O. 3951(E)).",
        "summary_kn": "ಟ್ರೈಅಜೋಫಾಸ್ ಭಾರತದಲ್ಲಿ ಸಂಪೂರ್ಣ ನಿಷೇಧಿತವಾಗಿದೆ (S.O. 3951(E)).",
        "official_doc": "PPQS List of Banned, Refused & Restricted Pesticides (S.O. 3951(E))",
        "updated_date": PPQS_LIST_UPDATE_DATE,
    },
    {
        "active_ingredient": "Carbaryl",
        "aliases": ("carbaryl", "sevin"),
        "status": "banned",
        "category_en": "BANNED IN INDIA (Do NOT buy or use)",
        "category_kn": "ಭಾರತದಲ್ಲಿ ನಿಷೇಧಿತ (ಖರೀದಿಸಬೇಡಿ / ಬಳಸಬೇಡಿ)",
        "summary_en": "PPQS/CIB&RC BANNED for manufacture, import, and use (Gazette S.O. 3951(E)).",
        "summary_kn": "ಕಾರ್ಬರಿಲ್ ಭಾರತದಲ್ಲಿ ಸಂಪೂರ್ಣ ನಿಷೇಧಿತವಾಗಿದೆ (S.O. 3951(E)).",
        "official_doc": "PPQS List of Banned, Refused & Restricted Pesticides (S.O. 3951(E))",
        "updated_date": PPQS_LIST_UPDATE_DATE,
    },
)


def clear_supplies_cache() -> None:
    _SHOP_CACHE.clear()


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance in kilometers between two GPS coordinates."""
    r = 6371.0
    p1 = math.radians(lat1)
    p2 = math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2.0) ** 2 + math.cos(p1) * math.cos(p2) * (math.sin(dl / 2.0) ** 2)
    return round(2.0 * r * math.asin(min(1.0, math.sqrt(a))), 1)


def _get_conn(db_path: Path | None = None) -> sqlite3.Connection:
    target = db_path or DEFAULT_DB_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(target), timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS shop_inventory (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            shop_external_id TEXT NOT NULL,
            shop_name TEXT DEFAULT '',
            product_name TEXT NOT NULL,
            active_ingredient TEXT DEFAULT '',
            stock_status TEXT NOT NULL,
            source_name TEXT NOT NULL,
            last_confirmed_at TEXT NOT NULL
        )
        """
    )
    conn.commit()
    return conn


def check_ppqs_product_status(query: str, language: str = "en") -> dict[str, Any]:
    """
    Verify product or active ingredient status against the PPQS / CIB&RC regulatory table.
    - Returns banned / restricted / registered / unverified cleanly.
    - Never labels restricted, banned, or unknown products as approved.
    """
    is_kn = language == "kn"
    clean_q = str(query or "").strip()
    q_low = clean_q.lower()

    if not q_low:
        return {
            "found": False,
            "status": "none",
            "query": "",
            "source_label": PPQS_OFFICIAL_SOURCE_LABEL,
            "source_url": PPQS_OFFICIAL_PORTAL_URL,
            "updated_date": PPQS_LIST_UPDATE_DATE,
        }

    matches: list[dict[str, Any]] = []
    for rec in PPQS_CIBRC_CATALOG:
        ai_low = rec["active_ingredient"].lower()
        if q_low in ai_low or any(q_low in al or al in q_low for al in rec["aliases"]):
            matches.append(
                {
                    **rec,
                    "category": rec["category_kn"] if is_kn else rec["category_en"],
                    "summary": rec["summary_kn"] if is_kn else rec["summary_en"],
                }
            )

    if not matches:
        return {
            "found": False,
            "status": "unverified",
            "query": clean_q,
            "matches": [],
            "message": (
                f"'{clean_q}' PPQS/CIB&RC ಸ್ಥಳೀಯ ಪರಿಶೀಲನೆ ಪಟ್ಟಿಯಲ್ಲಿ ಕಂಡುಬಂದಿಲ್ಲ — ಖರೀದಿಸುವ ಮೊದಲು ppqs.gov.in ನಲ್ಲಿ CIR ನೋಂದಣಿ ಸಂಖ್ಯೆಯನ್ನು ಮತ್ತು ಕೃಷಿ ಅಧಿಕಾರಿಯನ್ನು ಪರಿಶೀಲಿಸಿ."
                if is_kn
                else f"'{clean_q}' is not verified in the local PPQS/CIB&RC snapshot — do not treat it as approved until you check its official CIR registration on ppqs.gov.in and consult an agricultural officer."
            ),
            "source_label": PPQS_OFFICIAL_SOURCE_LABEL,
            "source_url": PPQS_OFFICIAL_PORTAL_URL,
            "updated_date": PPQS_LIST_UPDATE_DATE,
        }

    # Sort safest visibility order: banned / restricted warnings prominently first
    priority = {"banned": 0, "restricted": 1, "registered": 2}
    matches.sort(key=lambda m: priority.get(m["status"], 9))
    primary_status = matches[0]["status"]

    return {
        "found": True,
        "status": primary_status,
        "query": clean_q,
        "matches": matches,
        "source_label": PPQS_OFFICIAL_SOURCE_LABEL,
        "source_url": PPQS_OFFICIAL_PORTAL_URL,
        "updated_date": PPQS_LIST_UPDATE_DATE,
    }


def _parse_iso(ts: str | None) -> datetime | None:
    if not ts:
        return None
    s = str(ts).strip()
    try:
        if s.endswith("Z"):
            s = s[:-1] + "+00:00"
        dt = datetime.fromisoformat(s)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except Exception:
        return None


def lookup_connected_shop_inventory(
    shop_external_id: str,
    product_query: str = "",
    language: str = "en",
    db_path: Path | None = None,
) -> dict[str, Any]:
    """
    Query real connected shop inventory ONLY from SQLite `shop_inventory`.
    Never fabricates stock or prices. Flags stale stock older than STOCK_STALE_HOURS.
    """
    is_kn = language == "kn"
    q_low = str(product_query or "").strip().lower()
    rows: list[dict[str, Any]] = []
    try:
        with closing(_get_conn(db_path)) as conn:
            if q_low:
                raw_rows = conn.execute(
                    """
                    SELECT * FROM shop_inventory
                    WHERE shop_external_id = ?
                      AND (LOWER(product_name) LIKE ? OR LOWER(active_ingredient) LIKE ?)
                    ORDER BY id DESC
                    """,
                    (shop_external_id, f"%{q_low}%", f"%{q_low}%"),
                ).fetchall()
            else:
                raw_rows = conn.execute(
                    "SELECT * FROM shop_inventory WHERE shop_external_id = ? ORDER BY id DESC",
                    (shop_external_id,),
                ).fetchall()
            rows = [dict(r) for r in raw_rows]
    except Exception as exc:
        logger.warning("Failed reading connected shop inventory for %s: %s", shop_external_id, exc)
        rows = []

    if not rows:
        return {
            "connected": False,
            "stale": False,
            "stock_label": "ದಾಸ್ತಾನು: ಫೋನ್ ಮಾಡಿ ಖಚಿತಪಡಿಸಿ" if is_kn else "Call to confirm",
            "last_confirmed": "",
            "source_name": "",
            "items": [],
        }

    now = datetime.now(timezone.utc)
    enriched: list[dict[str, Any]] = []
    any_fresh = False
    latest_ts_disp = ""
    source_name = str(rows[0].get("source_name") or "Connected Shop Feed")
    for r in rows:
        dt = _parse_iso(r.get("last_confirmed_at"))
        age_h = ((now - dt).total_seconds() / 3600.0) if dt is not None else 9999.0
        is_stale = age_h > STOCK_STALE_HOURS
        if not is_stale:
            any_fresh = True
        ts_disp = dt.astimezone().strftime("%d %b %Y, %I:%M %p") if dt is not None else str(r.get("last_confirmed_at") or "")
        if not latest_ts_disp:
            latest_ts_disp = ts_disp
        enriched.append({**r, "stale": is_stale, "confirmed_display": ts_disp})

    if not any_fresh:
        return {
            "connected": True,
            "stale": True,
            "stock_label": (
                f"ಹಳೆಯ ದಾಸ್ತಾನು ({latest_ts_disp}) — ಫೋನ್ ಮಾಡಿ ಖಚಿತಪಡಿಸಿ"
                if is_kn
                else f"Outdated stock ({latest_ts_disp}) — Call to confirm"
            ),
            "last_confirmed": latest_ts_disp,
            "source_name": source_name,
            "items": enriched,
        }

    return {
        "connected": True,
        "stale": False,
        "stock_label": (
            f"ಸಂಪರ್ಕಿತ ದಾಸ್ತಾನು (ಕೊನೆಯ ದೃಢೀಕರಣ: {latest_ts_disp})"
            if is_kn
            else f"Confirmed stock (last confirmed: {latest_ts_disp})"
        ),
        "last_confirmed": latest_ts_disp,
        "source_name": source_name,
        "items": enriched,
    }


def save_connected_shop_inventory_record(
    shop_external_id: str,
    shop_name: str,
    product_name: str,
    active_ingredient: str,
    stock_status: str,
    source_name: str,
    last_confirmed_at: str | None = None,
    db_path: Path | None = None,
) -> dict[str, Any]:
    """Store a real connected shop inventory record with timestamp (for adapter/testing)."""
    ts = last_confirmed_at or datetime.now(timezone.utc).isoformat(timespec="seconds")
    try:
        with closing(_get_conn(db_path)) as conn:
            cur = conn.execute(
                """
                INSERT INTO shop_inventory
                (shop_external_id, shop_name, product_name, active_ingredient, stock_status, source_name, last_confirmed_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (shop_external_id, shop_name, product_name, active_ingredient, stock_status, source_name, ts),
            )
            conn.commit()
            return {"ok": True, "id": int(cur.lastrowid)}
    except Exception as exc:
        logger.exception("Failed saving connected shop inventory record: %s", exc)
        return {"ok": False, "error": str(exc)}


def _is_valid_agri_poi(item: dict[str, Any]) -> bool:
    """Filter out unrelated OpenStreetMap categories (e.g. preschools matching 'nursery')."""
    cls = str(item.get("class") or "").lower()
    typ = str(item.get("type") or "").lower()
    if typ in {"kindergarten", "school", "college", "university", "hospital", "residential", "administrative"}:
        return False
    if cls == "amenity" and typ in {"school", "kindergarten", "childcare", "college", "restaurant", "cafe"}:
        return False
    return True


def _query_nominatim_agri_shops(
    latitude: float,
    longitude: float,
    radius_km: int,
    location_hint: str = "",
) -> dict[str, Any]:
    """
    Query OpenStreetMap Nominatim strictly on the server for nearby agricultural
    input shops, fertilizer dealers, seed centers, or Raitha Samparka Kendras.
    """
    deg_lat = max(0.12, float(radius_km) / 111.0)
    deg_lon = max(0.12, float(radius_km) / max(40.0, 111.0 * math.cos(math.radians(latitude))))
    viewbox = f"{longitude - deg_lon:.5f},{latitude + deg_lat:.5f},{longitude + deg_lon:.5f},{latitude - deg_lat:.5f}"

    headers = {"User-Agent": "AgroScanAI/1.0 (Karnataka non-commercial agriculture prototype)"}
    search_terms = ["agro", "fertilizer", "seeds", "raitha samparka", "krishi kendra"]
    if location_hint:
        clean_hint = location_hint.split(",")[0].strip()
        if clean_hint:
            search_terms.append(f"agro {clean_hint}")

    raw_items: list[dict[str, Any]] = []
    any_success = False
    last_error_type = ""
    last_detail = ""

    def _run_one(term: str) -> tuple[bool, list[dict[str, Any]], str, str]:
        try:
            resp = requests.get(
                NOMINATIM_SEARCH_URL,
                params={
                    "q": term,
                    "format": "jsonv2",
                    "addressdetails": 1,
                    "extratags": 1,
                    "viewbox": viewbox,
                    "bounded": 1,
                    "countrycodes": "in",
                    "limit": 10,
                },
                headers=headers,
                timeout=REQUEST_TIMEOUT_SECONDS,
            )
            resp.raise_for_status()
            data = resp.json()
            return True, (data if isinstance(data, list) else []), "", ""
        except requests.Timeout as exc:
            return False, [], "timeout", str(exc)
        except requests.RequestException as exc:
            return False, [], "api_network_error", str(exc)
        except Exception as exc:
            return False, [], "unexpected_error", str(exc)

    with ThreadPoolExecutor(max_workers=4) as pool:
        futs = [pool.submit(_run_one, term) for term in search_terms]
        for fut in as_completed(futs):
            ok, data, etype, edetail = fut.result()
            if ok:
                any_success = True
                raw_items.extend(data)
            else:
                last_error_type = etype
                last_detail = edetail

    if not any_success:
        logger.warning("OpenStreetMap Nominatim shop lookup failed (%s): %s", last_error_type, last_detail)
        return {
            "ok": False,
            "error_type": last_error_type or "api_network_error",
            "technical_detail": last_detail,
            "shops": [],
        }

    deduped: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for item in raw_items:
        if not _is_valid_agri_poi(item):
            continue
        try:
            s_lat = float(item["lat"])
            s_lon = float(item["lon"])
        except (KeyError, TypeError, ValueError):
            continue
        dist_km = haversine_km(latitude, longitude, s_lat, s_lon)
        if dist_km > max(5.0, float(radius_km) + 2.0):
            continue

        osm_id = f"osm:{item.get('osm_type', 'node')}:{item.get('osm_id', '')}"
        name = str(item.get("name") or "").strip()
        if not name:
            name = str(item.get("display_name") or "").split(",")[0].strip()
        if not name:
            continue
        dedup_key = f"{name.lower()}::{round(s_lat, 3)}::{round(s_lon, 3)}"
        if dedup_key in seen_ids:
            continue
        seen_ids.add(dedup_key)

        ext = item.get("extratags") or {}
        phone = str(ext.get("phone") or ext.get("contact:phone") or ext.get("contact:mobile") or "").strip()
        addr = str(item.get("display_name") or "").strip()
        directions_url = f"https://www.google.com/maps/dir/?api=1&destination={s_lat},{s_lon}"
        osm_url = f"https://www.openstreetmap.org/{item.get('osm_type', 'node')}/{item.get('osm_id', '')}"

        deduped.append(
            {
                "shop_id": osm_id,
                "name": name,
                "distance_km": dist_km,
                "address": addr,
                "phone": phone,
                "latitude": round(s_lat, 6),
                "longitude": round(s_lon, 6),
                "directions_url": directions_url,
                "osm_url": osm_url,
                "source": "OpenStreetMap (Nominatim)",
            }
        )

    deduped.sort(key=lambda s: s["distance_km"])
    return {
        "ok": True,
        "provider": "OpenStreetMap Nominatim (live keyless POI search)",
        "shops": deduped[:20],
    }


def _query_optional_google_places(
    latitude: float,
    longitude: float,
    radius_km: int,
    api_key: str,
) -> list[dict[str, Any]]:
    """Optional server-side Google Places supplement when GOOGLE_PLACES_API_KEY is configured in .env."""
    if not api_key:
        return []
    try:
        resp = requests.get(
            GOOGLE_PLACES_TEXTSEARCH_URL,
            params={
                "query": "agricultural fertilizer pesticide seeds shop",
                "location": f"{latitude},{longitude}",
                "radius": int(min(50000, max(5000, radius_km * 1000))),
                "key": api_key,
            },
            timeout=REQUEST_TIMEOUT_SECONDS,
        )
        resp.raise_for_status()
        payload = resp.json()
        if payload.get("status") not in {"OK", "ZERO_RESULTS"}:
            logger.warning("Google Places returned status=%s", payload.get("status"))
            return []
        out = []
        for p in (payload.get("results") or [])[:15]:
            loc = (p.get("geometry") or {}).get("location") or {}
            if "lat" not in loc or "lng" not in loc:
                continue
            s_lat, s_lon = float(loc["lat"]), float(loc["lng"])
            out.append(
                {
                    "shop_id": f"gplaces:{p.get('place_id', '')}",
                    "name": str(p.get("name") or "").strip(),
                    "distance_km": haversine_km(latitude, longitude, s_lat, s_lon),
                    "address": str(p.get("formatted_address") or "").strip(),
                    "phone": "",
                    "latitude": round(s_lat, 6),
                    "longitude": round(s_lon, 6),
                    "directions_url": f"https://www.google.com/maps/dir/?api=1&destination={s_lat},{s_lon}",
                    "osm_url": "",
                    "source": "Google Places API (server-side)",
                }
            )
        return out
    except Exception as exc:
        logger.warning("Optional Google Places lookup skipped due to error: %s", exc)
        return []


def find_nearby_farm_shops(
    latitude: float,
    longitude: float,
    location_label: str = "",
    radius_km: int = 30,
    product_query: str = "",
    language: str = "en",
    use_cache: bool = True,
    env_path: Path | None = None,
    db_path: Path | None = None,
) -> dict[str, Any]:
    """
    Find real agricultural input shops near (latitude, longitude), attach connected
    SQLite inventory ONLY when genuinely present (otherwise 'Call to confirm'),
    and pair with official PPQS/CIB&RC regulatory lookup for searched products.
    """
    is_kn = language == "kn"
    lat_r = round(float(latitude), 4)
    lon_r = round(float(longitude), 4)
    cache_key = (lat_r, lon_r, int(radius_km))
    now = time.monotonic()

    base_res: dict[str, Any] | None = None
    if use_cache and cache_key in _SHOP_CACHE:
        ts, cached_val = _SHOP_CACHE[cache_key]
        if (now - ts) < SHOP_CACHE_TTL_SECONDS:
            base_res = {**cached_val, "cached": True}

    if base_res is None:
        env_map = load_env_values(env_path)
        google_key = (os.environ.get("GOOGLE_PLACES_API_KEY") or env_map.get("GOOGLE_PLACES_API_KEY") or "").strip()

        osm_res = _query_nominatim_agri_shops(
            lat_r,
            lon_r,
            radius_km=radius_km,
            location_hint=location_label,
        )
        shops = list(osm_res.get("shops") or [])
        provider_used = osm_res.get("provider", "OpenStreetMap (Nominatim)")

        if google_key:
            g_shops = _query_optional_google_places(lat_r, lon_r, radius_km, google_key)
            if g_shops:
                seen_names = {s["name"].lower() for s in shops}
                for gs in g_shops:
                    if gs["name"].lower() not in seen_names:
                        shops.append(gs)
                        seen_names.add(gs["name"].lower())
                shops.sort(key=lambda s: s["distance_km"])
                provider_used = "Google Places + OpenStreetMap (Nominatim)"

        if not osm_res.get("ok") and not shops:
            err_type = osm_res.get("error_type", "api_network_error")
            place_fallback = location_label or f"{lat_r},{lon_r}"
            return {
                "ok": False,
                "error_type": err_type,
                "error": (
                    "ಹತ್ತಿರದ ಅಂಗಡಿಗಳ ಹುಡುಕಾಟ ತಡವಾಗುತ್ತಿದೆ. ದಯವಿಟ್ಟು ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ."
                    if is_kn and err_type == "timeout"
                    else "ಹತ್ತಿರದ ಅಂಗಡಿಗಳ ಮಾಹಿತಿ ತರಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ. ಇಂಟರ್ನೆಟ್ ಪರಿಶೀಲಿಸಿ ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ."
                    if is_kn
                    else "Shop search timed out. Please tap Try again."
                    if err_type == "timeout"
                    else "Could not connect to the nearby shop map service right now. Please tap Try again."
                ),
                "technical_detail": osm_res.get("technical_detail", ""),
                "shops": [],
                "ppqs": check_ppqs_product_status(product_query, language=language),
                "map_search_url": f"https://www.google.com/maps/search/?api=1&query={quote_plus(f'agricultural fertilizer seed shop near {place_fallback}')}",
            }

        base_res = {
            "ok": True,
            "cached": False,
            "provider": provider_used,
            "location_label": location_label or f"{lat_r:.4f}, {lon_r:.4f}",
            "latitude": lat_r,
            "longitude": lon_r,
            "radius_km": int(radius_km),
            "last_updated": datetime.now().strftime("%d %b %Y, %I:%M %p"),
            "shops": shops,
        }
        _SHOP_CACHE[cache_key] = (now, base_res)

    # Attach real connected SQLite inventory check per shop (strictly never cached globally across updates)
    enriched_shops: list[dict[str, Any]] = []
    any_connected_inventory = False
    for sh in base_res["shops"]:
        inv = lookup_connected_shop_inventory(
            sh["shop_id"],
            product_query=product_query,
            language=language,
            db_path=db_path,
        )
        if inv.get("connected"):
            any_connected_inventory = True
        enriched_shops.append({**sh, "inventory": inv})

    ppqs_res = check_ppqs_product_status(product_query, language=language)
    place_q = location_label.split("—")[0].strip() or f"{lat_r},{lon_r}"
    map_search_url = f"https://www.google.com/maps/search/?api=1&query={quote_plus(f'agricultural fertilizer pesticide seed shop near {place_q} Karnataka')}"

    return {
        **base_res,
        "shops": enriched_shops,
        "any_connected_inventory": any_connected_inventory,
        "ppqs": ppqs_res,
        "map_search_url": map_search_url,
    }


def build_supplies_spoken_summary(
    supplies_res: dict[str, Any],
    language: str = "en",
) -> str:
    """Create a plain-language spoken summary for TTS in Kannada or English."""
    is_kn = language == "kn"
    shops = supplies_res.get("shops") or []
    ppqs = supplies_res.get("ppqs") or {}
    loc = str(supplies_res.get("location_label") or "your area").split("—")[0].strip()

    if not supplies_res.get("ok"):
        return (
            "ಹತ್ತಿರದ ಕೃಷಿ ಅಂಗಡಿಗಳ ಮಾಹಿತಿ ಈಗ ಲಭ್ಯವಿಲ್ಲ. ದಯವಿಟ್ಟು ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ ಅಥವಾ ನಕ್ಷೆಯಲ್ಲಿ ಹುಡುಕಿ."
            if is_kn
            else "Nearby farm shops could not be loaded right now. Please tap Try again or open map search."
        )

    if not shops:
        base_msg = (
            f"{loc} ಹತ್ತಿರ ಯಾವುದೇ ನೋಂದಾಯಿತ ಕೃಷಿ ಅಂಗಡಿ ಕಂಡುಬಂದಿಲ್ಲ. ದಯವಿಟ್ಟು ವಿಸ್ತಾರ ವ್ಯಾಪ್ತಿ ಹೆಚ್ಚಿಸಿ ಅಥವಾ ನಕ್ಷೆಯಲ್ಲಿ ಹುಡುಕಿ."
            if is_kn
            else f"No agricultural shops were found listed near {loc}. Try a wider radius or open map search."
        )
    else:
        first = shops[0]
        base_msg = (
            f"{loc} ಹತ್ತಿರ {len(shops)} ಕೃಷಿ ಅಂಗಡಿಗಳು ಕಂಡುಬಂದಿವೆ. ಅತ್ಯಂತ ಹತ್ತಿರದ ಅಂಗಡಿ {first['name']}, {first['distance_km']} ಕಿಲೋಮೀಟರ್ ದೂರದಲ್ಲಿದೆ. ದಾಸ್ತಾನು ತಿಳಿಯಲು ದಯವಿಟ್ಟು ಫೋನ್ ಮಾಡಿ ಖಚಿತಪಡಿಸಿ."
            if is_kn
            else f"Found {len(shops)} farm supply locations near {loc}. Nearest is {first['name']}, {first['distance_km']} kilometers away. Please call the shop to confirm stock and prices."
        )

    if ppqs.get("found"):
        p_status = ppqs.get("status")
        if p_status == "banned":
            base_msg += (
                " ಎಚ್ಚರಿಕೆ: ನೀವು ಹುಡುಕಿದ ಉತ್ಪನ್ನವು ಭಾರತದಲ್ಲಿ ನಿಷೇಧಿತವಾಗಿದೆ. ಇದನ್ನು ಬಳಸಬೇಡಿ."
                if is_kn
                else " Warning: the searched product is banned in India. Do not buy or use it."
            )
        elif p_status == "restricted":
            base_msg += (
                " ಗಮನಿಸಿ: ಈ ಉತ್ಪನ್ನವು ಭಾರತದಲ್ಲಿ ನಿರ್ಬಂಧಿತವಾಗಿದೆ. ಕೃಷಿ ಅಧಿಕಾರಿಯ ಸಲಹೆ ಪಡೆಯಿರಿ."
                if is_kn
                else " Caution: the searched product is restricted in India. Consult an agricultural officer."
            )

    return base_msg


ICAR_OFFICIAL_PORTAL_URL = "https://icar.org.in/"
ICAR_IIHR_PORTAL_URL = "https://www.iihr.res.in/"

ICAR_PPE_SAFETY_EN = (
    "Wear face mask/respirator, chemical-resistant gloves, protective goggles, long-sleeved overalls, and rubber boots. "
    "Never eat, drink, or smoke while handling agrochemicals. Avoid spraying against wind, bathe and wash gear separately after work, "
    "and follow the printed Pre-Harvest Interval (PHI) and label directions strictly."
)
ICAR_PPE_SAFETY_KN = (
    "ಮುಖವಾಡ/ರೆಸ್ಪಿರೇಟರ್, ರಾಸಾಯನಿಕ ನಿರೋಧಕ ಕೈಗವಸು, ಕನ್ನಡಕ, ಪೂರ್ಣ ತೋಳಿನ ಬಟ್ಟೆ ಮತ್ತು ರಬ್ಬರ್ ಬೂಟ್‌ಗಳನ್ನು ಧರಿಸಿ. "
    "ಸಿಂಪಡಣೆ ವೇಳೆ ಆಹಾರ/ಪಾನೀಯ ಸೇವಿಸಬೇಡಿ; ಗಾಳಿಗೆ ಎದುರಾಗಿ ಸಿಂಪಡಿಸಬೇಡಿ; ಕೆಲಸದ ನಂತರ ಸ್ನಾನ ಮಾಡಿ ಬಟ್ಟೆಯನ್ನು ಪ್ರತ್ಯೇಕವಾಗಿ ತೊಳೆಯಿರಿ. "
    "ಕೊಯ್ಲು ಪೂರ್ವ ಕಾಯುವ ಅವಧಿ (PHI) ಮತ್ತು ಪ್ಯಾಕ್ ಲೇಬಲ್ ನಿಯಮಗಳನ್ನು ತಪ್ಪದೇ ಪಾಲಿಸಿ."
)

# Verified Indian PPQS / CIB&RC ("Major Uses of Pesticides") + ICAR cultural guidance registry.
# Strictly contains ONLY verified active ingredients & official PHI where published; NEVER contains doses, mixing ratios, or schedules.
VERIFIED_PPQS_CROP_LABELS: dict[tuple[str, str], dict[str, Any]] = {
    ("tomato", "early blight"): {
        "crop_label_en": "Tomato",
        "crop_label_kn": "ಟೊಮ್ಯಾಟೊ (Tomato)",
        "disease_label_en": "Early Blight (Alternaria solani)",
        "disease_label_kn": "ಆರಂಭಿಕ ಬ್ಲೈಟ್ (Early Blight)",
        "source_name": "PPQS / CIB&RC Major Uses of Pesticides & ICAR-IIHR IPM",
        "source_url": PPQS_MAJOR_USES_URL,
        "icar_url": ICAR_IIHR_PORTAL_URL,
        "source_updated": PPQS_LIST_UPDATE_DATE,
        "products": [
            {
                "active_ingredient": "Azoxystrobin + Difenoconazole",
                "approved_crop": "Tomato",
                "approved_target": "Early Blight",
                "phi_en": "7 days waiting period before harvest (verify exact formulation label)",
                "phi_kn": "ಕೊಯ್ಲಿಗೆ ಮುನ್ನ 7 ದಿನಗಳ ಕಾಯುವ ಅವಧಿ (PHI) — ಪ್ಯಾಕ್ ಲೇಬಲ್ ದೃಢೀಕರಿಸಿ",
                "ppe_en": ICAR_PPE_SAFETY_EN,
                "ppe_kn": ICAR_PPE_SAFETY_KN,
                "source_url": PPQS_MAJOR_USES_URL,
            },
            {
                "active_ingredient": "Mancozeb + Azoxystrobin",
                "approved_crop": "Tomato",
                "approved_target": "Early Blight",
                "phi_en": "5 days waiting period before harvest (verify exact formulation label)",
                "phi_kn": "ಕೊಯ್ಲಿಗೆ ಮುನ್ನ 5 ದಿನಗಳ ಕಾಯುವ ಅವಧಿ (PHI) — ಪ್ಯಾಕ್ ಲೇಬಲ್ ದೃಢೀಕರಿಸಿ",
                "ppe_en": ICAR_PPE_SAFETY_EN,
                "ppe_kn": ICAR_PPE_SAFETY_KN,
                "source_url": PPQS_MAJOR_USES_URL,
            },
        ],
        "cultural_en": [
            "ICAR-IIHR IPM: Maintain balanced plant nutrition and regular irrigation to reduce crop stress.",
            "Adopt wider spacing and carefully remove aging lower leaves touching wet soil.",
            "Ask your local KVK / Raitha Samparka Kendra about bio-agents (such as Pseudomonas fluorescens) and field sanitation.",
        ],
        "cultural_kn": [
            "ICAR-IIHR ಸಲಹೆ: ಬೆಳೆಗೆ ಸಮತೋಲಿತ ಪೋಷಕಾಂಶ ಮತ್ತು ನಿಯಮಿತ ನೀರಾವರಿ ಒದಗಿಸಿ.",
            "ಗಿಡಗಳ ನಡುವೆ ಸೂಕ್ತ ಅಂತರವಿರಿಸಿ; ಮಣ್ಣಿಗೆ ತಾಗುವ ಹಳೆಯ ಕೆಳಭಾಗದ ಎಲೆಗಳನ್ನು ತೆಗೆದು ನಾಶಪಡಿಸಿ.",
            "ಸೂಡೋಮೊನಾಸ್ ಫ್ಲೋರೆಸೆನ್ಸ್ (Pseudomonas fluorescens) ನಂತಹ ಜೈವಿಕ ನಿಯಂತ್ರಣ ವಿಧಾನಗಳ ಬಗ್ಗೆ ಹತ್ತಿರದ KVK / ರೈತ ಸಂಪರ್ಕ ಕೇಂದ್ರವನ್ನು ಕೇಳಿ.",
        ],
    },
    ("tomato", "late blight"): {
        "crop_label_en": "Tomato",
        "crop_label_kn": "ಟೊಮ್ಯಾಟೊ (Tomato)",
        "disease_label_en": "Late Blight (Phytophthora infestans)",
        "disease_label_kn": "ತಡವಾದ ಬ್ಲೈಟ್ (Late Blight)",
        "source_name": "PPQS / CIB&RC Major Uses of Pesticides & ICAR-IIHR IPM",
        "source_url": PPQS_MAJOR_USES_URL,
        "icar_url": ICAR_IIHR_PORTAL_URL,
        "source_updated": PPQS_LIST_UPDATE_DATE,
        "products": [
            {
                "active_ingredient": "Azoxystrobin + Difenoconazole",
                "approved_crop": "Tomato",
                "approved_target": "Late Blight",
                "phi_en": "7 days waiting period before harvest (verify exact formulation label)",
                "phi_kn": "ಕೊಯ್ಲಿಗೆ ಮುನ್ನ 7 ದಿನಗಳ ಕಾಯುವ ಅವಧಿ (PHI) — ಪ್ಯಾಕ್ ಲೇಬಲ್ ದೃಢೀಕರಿಸಿ",
                "ppe_en": ICAR_PPE_SAFETY_EN,
                "ppe_kn": ICAR_PPE_SAFETY_KN,
                "source_url": PPQS_MAJOR_USES_URL,
            },
            {
                "active_ingredient": "Mancozeb + Azoxystrobin",
                "approved_crop": "Tomato",
                "approved_target": "Late Blight",
                "phi_en": "5 days waiting period before harvest (verify exact formulation label)",
                "phi_kn": "ಕೊಯ್ಲಿಗೆ ಮುನ್ನ 5 ದಿನಗಳ ಕಾಯುವ ಅವಧಿ (PHI) — ಪ್ಯಾಕ್ ಲೇಬಲ್ ದೃಢೀಕರಿಸಿ",
                "ppe_en": ICAR_PPE_SAFETY_EN,
                "ppe_kn": ICAR_PPE_SAFETY_KN,
                "source_url": PPQS_MAJOR_USES_URL,
            },
        ],
        "cultural_en": [
            "ICAR-IIHR guidance: Use certified disease-free seed/seedlings; consider resistant varieties (such as IIHR Arka Abhed F1) in next season.",
            "Avoid waterlogging, apply clean soil mulching, practice crop rotation, and safely remove infected debris away from healthy beds.",
        ],
        "cultural_kn": [
            "ICAR-IIHR ಸಲಹೆ: ಪ್ರಮಾಣೀಕೃತ ರೋಗರಹಿತ ಬೀಜ/ಸಸಿಗಳನ್ನು ಬಳಸಿ; ಮುಂದಿನ ಹಂಗಾಮಿನಲ್ಲಿ Arka Abhed F1 ನಂತಹ ನಿರೋಧಕ ತಳಿಗಳನ್ನು ಪರಿಗಣಿಸಿ.",
            "ನೀರು ನಿಲ್ಲದಂತೆ ಬಸಿಗಾಲುವೆ ಸರಿಪಡಿಸಿ, ಮಲ್ಚಿಂಗ್ ಮಾಡಿ, ಬೆಳೆ ಪರಿವರ್ತನೆ ಪಾಲಿಸಿ ಹಾಗೂ ಸೋಂಕಿತ ತ್ಯಾಜ್ಯವನ್ನು ಬೇರ್ಪಡಿಸಿ.",
        ],
    },
    ("potato", "early blight"): {
        "crop_label_en": "Potato",
        "crop_label_kn": "ಆಲೂಗಡ್ಡೆ (Potato)",
        "disease_label_en": "Early Blight (Alternaria solani)",
        "disease_label_kn": "ಆಲೂಗಡ್ಡೆ ಆರಂಭಿಕ ಬ್ಲೈಟ್ (Early Blight)",
        "source_name": "PPQS / CIB&RC Major Uses of Pesticides & ICAR Guidance",
        "source_url": PPQS_MAJOR_USES_URL,
        "icar_url": ICAR_OFFICIAL_PORTAL_URL,
        "source_updated": PPQS_LIST_UPDATE_DATE,
        "products": [
            {
                "active_ingredient": "Chlorothalonil + Mancozeb (e.g., 12.5% + 62.5% WG)",
                "approved_crop": "Potato",
                "approved_target": "Early Blight",
                "phi_en": "35 days waiting period reported for Chlorothalonil + Mancozeb WG on Potato (always check exact container label)",
                "phi_kn": "ಕ್ಲೋರೋಥಲೋನಿಲ್ + ಮ್ಯಾಂಕೋಜೆಬ್ WG ಗೆ 35 ದಿನಗಳ ಕಾಯುವ ಅವಧಿ (ಪ್ಯಾಕ್ ಲೇಬಲ್ ತಪ್ಪದೇ ಪರಿಶೀಲಿಸಿ)",
                "ppe_en": ICAR_PPE_SAFETY_EN,
                "ppe_kn": ICAR_PPE_SAFETY_KN,
                "source_url": PPQS_MAJOR_USES_URL,
            },
            {
                "active_ingredient": "Azoxystrobin combinations (or Mancozeb protectants registered for Potato)",
                "approved_crop": "Potato",
                "approved_target": "Early Blight",
                "phi_en": "Check exact registered formulation Waiting Period (PHI) printed on the container label",
                "phi_kn": "ನಿರ್ದಿಷ್ಟ ನೋಂದಾಯಿತ ಸೂತ್ರೀಕರಣದ ಕೊಯ್ಲು ಪೂರ್ವ ಕಾಯುವ ಅವಧಿ (PHI) ಅನ್ನು ಪ್ಯಾಕ್ ಲೇಬಲ್‌ನಲ್ಲಿ ಓದಿ",
                "ppe_en": ICAR_PPE_SAFETY_EN,
                "ppe_kn": ICAR_PPE_SAFETY_KN,
                "source_url": PPQS_MAJOR_USES_URL,
            },
        ],
        "cultural_en": [
            "ICAR cultural care: Plant certified healthy seed tubers, maintain balanced nitrogen/potash nutrition, and do proper earthing-up.",
            "Remove heavily affected haulms and follow crop rotation with non-solanaceous crops.",
        ],
        "cultural_kn": [
            "ICAR ಸಲಹೆ: ಪ್ರಮಾಣೀಕೃತ ರೋಗರಹಿತ ಬಿತ್ತನೆ ಗಡ್ಡೆ ಬಳಸಿ, ಸಮತೋಲಿತ ಗೊಬ್ಬರ ನೀಡಿ ಹಾಗೂ ಸರಿಯಾಗಿ ಮಣ್ಣು ಏರಿಸಿ.",
            "ಸೋಂಕಿತ ಗಿಡಗಳ ಭಾಗಗಳನ್ನು ತೆಗೆದುಹಾಕಿ ಮತ್ತು ಟೊಮ್ಯಾಟೊ/ಆಲೂಗಡ್ಡೆಯೇತರ ಬೆಳೆಗಳೊಂದಿಗೆ ಬೆಳೆ ಪರಿವರ್ತನೆ ಮಾಡಿ.",
        ],
    },
    ("potato", "late blight"): {
        "crop_label_en": "Potato",
        "crop_label_kn": "ಆಲೂಗಡ್ಡೆ (Potato)",
        "disease_label_en": "Late Blight (Phytophthora infestans)",
        "disease_label_kn": "ಆಲೂಗಡ್ಡೆ ತಡವಾದ ಬ್ಲೈಟ್ (Late Blight)",
        "source_name": "PPQS / CIB&RC Major Uses of Pesticides & ICAR Guidance",
        "source_url": PPQS_MAJOR_USES_URL,
        "icar_url": ICAR_OFFICIAL_PORTAL_URL,
        "source_updated": PPQS_LIST_UPDATE_DATE,
        "products": [
            {
                "active_ingredient": "Chlorothalonil + Mancozeb (e.g., 12.5% + 62.5% WG)",
                "approved_crop": "Potato",
                "approved_target": "Late Blight",
                "phi_en": "35 days waiting period reported for Chlorothalonil + Mancozeb WG on Potato (always check exact container label)",
                "phi_kn": "ಕ್ಲೋರೋಥಲೋನಿಲ್ + ಮ್ಯಾಂಕೋಜೆಬ್ WG ಗೆ 35 ದಿನಗಳ ಕಾಯುವ ಅವಧಿ (ಪ್ಯಾಕ್ ಲೇಬಲ್ ತಪ್ಪದೇ ಪರಿಶೀಲಿಸಿ)",
                "ppe_en": ICAR_PPE_SAFETY_EN,
                "ppe_kn": ICAR_PPE_SAFETY_KN,
                "source_url": PPQS_MAJOR_USES_URL,
            },
            {
                "active_ingredient": "Azoxystrobin combinations (or Mancozeb protectants registered for Potato)",
                "approved_crop": "Potato",
                "approved_target": "Late Blight",
                "phi_en": "Check exact registered formulation Waiting Period (PHI) printed on the container label",
                "phi_kn": "ನಿರ್ದಿಷ್ಟ ನೋಂದಾಯಿತ ಸೂತ್ರೀಕರಣದ ಕೊಯ್ಲು ಪೂರ್ವ ಕಾಯುವ ಅವಧಿ (PHI) ಅನ್ನು ಪ್ಯಾಕ್ ಲೇಬಲ್‌ನಲ್ಲಿ ಓದಿ",
                "ppe_en": ICAR_PPE_SAFETY_EN,
                "ppe_kn": ICAR_PPE_SAFETY_KN,
                "source_url": PPQS_MAJOR_USES_URL,
            },
        ],
        "cultural_en": [
            "ICAR cultural care: Use disease-free seed tubers, improve field drainage, and avoid late-evening overhead watering.",
            "Destroy cull piles and ask local KVK about dehaulming before harvest if tubers are at risk.",
        ],
        "cultural_kn": [
            "ICAR ಸಲಹೆ: ರೋಗರಹಿತ ಬಿತ್ತನೆ ಗಡ್ಡೆ ಬಳಸಿ, ಬಸಿಗಾಲುವೆ ಸರಿಪಡಿಸಿ ಮತ್ತು ಸಂಜೆ ವೇಳೆ ಮೇಲ್ಭಾಗದ ನೀರಾವರಿ ತಪ್ಪಿಸಿ.",
            "ಕೊಯ್ಲಿನ ಮೊದಲು ಗಿಡದ ಮೇಲ್ಭಾಗ ಕತ್ತರಿಸುವ (dehaulming) ಬಗ್ಗೆ ಸ್ಥಳೀಯ KVK / ಕೃಷಿ ತಜ್ಞರ ಸಲಹೆ ಪಡೆಯಿರಿ.",
        ],
    },
    ("apple", "apple scab"): {
        "crop_label_en": "Apple",
        "crop_label_kn": "ಸೇಬು (Apple)",
        "disease_label_en": "Apple Scab",
        "disease_label_kn": "ಸೇಬು ಸ್ಕ್ಯಾಬ್ (Apple Scab)",
        "source_name": "PPQS / CIB&RC Major Uses of Pesticides & ICAR Guidance",
        "source_url": PPQS_MAJOR_USES_URL,
        "icar_url": ICAR_OFFICIAL_PORTAL_URL,
        "source_updated": PPQS_LIST_UPDATE_DATE,
        "products": [
            {
                "active_ingredient": "Mancozeb protectants / Tebuconazole combinations",
                "approved_crop": "Apple",
                "approved_target": "Apple Scab",
                "phi_en": "Check exact formulation Waiting Period (PHI) on the official CIB&RC container label",
                "phi_kn": "ಪ್ಯಾಕ್ ಮೇಲಿನ ಅಧಿಕೃತ CIB&RC ಕೊಯ್ಲು ಪೂರ್ವ ಕಾಯುವ ಅವಧಿ (PHI) ಅನ್ನು ಪರಿಶೀಲಿಸಿ",
                "ppe_en": ICAR_PPE_SAFETY_EN,
                "ppe_kn": ICAR_PPE_SAFETY_KN,
                "source_url": PPQS_MAJOR_USES_URL,
            },
        ],
        "cultural_en": [
            "ICAR cultural care: Prune orchard canopy for good sunlight/air circulation and destroy fallen scabby leaves.",
        ],
        "cultural_kn": [
            "ICAR ಸಲಹೆ: ಗಾಳಿ-ಬೆಳಕಿಗಾಗಿ ರೆಂಬೆ ಕತ್ತರಿಸಿ (pruning) ಮತ್ತು ಬಿದ್ದ ರೋಗಪೀಡಿತ ಎಲೆಗಳನ್ನು ನಾಶಪಡಿಸಿ.",
        ],
    },
    ("apple", "black rot"): {
        "crop_label_en": "Apple",
        "crop_label_kn": "ಸೇಬು (Apple)",
        "disease_label_en": "Black Rot",
        "disease_label_kn": "ಕಪ್ಪು ಕೊಳೆತ (Black Rot)",
        "source_name": "PPQS / CIB&RC Major Uses of Pesticides & ICAR Guidance",
        "source_url": PPQS_MAJOR_USES_URL,
        "icar_url": ICAR_OFFICIAL_PORTAL_URL,
        "source_updated": PPQS_LIST_UPDATE_DATE,
        "products": [
            {
                "active_ingredient": "Mancozeb protectants",
                "approved_crop": "Apple",
                "approved_target": "Black Rot / Frog-eye Leaf Spot",
                "phi_en": "Check exact formulation Waiting Period (PHI) on the official CIB&RC container label",
                "phi_kn": "ಪ್ಯಾಕ್ ಮೇಲಿನ ಅಧಿಕೃತ CIB&RC ಕೊಯ್ಲು ಪೂರ್ವ ಕಾಯುವ ಅವಧಿ (PHI) ಅನ್ನು ಪರಿಶೀಲಿಸಿ",
                "ppe_en": ICAR_PPE_SAFETY_EN,
                "ppe_kn": ICAR_PPE_SAFETY_KN,
                "source_url": PPQS_MAJOR_USES_URL,
            },
        ],
        "cultural_en": [
            "ICAR cultural care: Prune out dead wood, branch cankers, and mummified fruit; sanitize pruning tools.",
        ],
        "cultural_kn": [
            "ICAR ಸಲಹೆ: ಒಣಗಿದ ರೆಂಬೆಗಳು ಮತ್ತು ಕೊಳೆತ ಹಣ್ಣುಗಳನ್ನು ಕತ್ತರಿಸಿ ತೆಗೆದುಹಾಕಿ; ಕತ್ತರಿಸುವ ಸಾಧನಗಳನ್ನು ಸ್ವಚ್ಛಗೊಳಿಸಿ.",
        ],
    },
    ("apple", "powdery mildew"): {
        "crop_label_en": "Apple",
        "crop_label_kn": "ಸೇಬು (Apple)",
        "disease_label_en": "Powdery Mildew",
        "disease_label_kn": "ಬೂದಿ ರೋಗ (Powdery Mildew)",
        "source_name": "PPQS / CIB&RC Major Uses of Pesticides & ICAR Guidance",
        "source_url": PPQS_MAJOR_USES_URL,
        "icar_url": ICAR_OFFICIAL_PORTAL_URL,
        "source_updated": PPQS_LIST_UPDATE_DATE,
        "products": [
            {
                "active_ingredient": "Sulphur (Wettable Sulphur) / Tebuconazole combinations",
                "approved_crop": "Apple",
                "approved_target": "Powdery Mildew",
                "phi_en": "Check exact formulation Waiting Period (PHI) on the official CIB&RC container label",
                "phi_kn": "ಪ್ಯಾಕ್ ಮೇಲಿನ ಅಧಿಕೃತ CIB&RC ಕೊಯ್ಲು ಪೂರ್ವ ಕಾಯುವ ಅವಧಿ (PHI) ಅನ್ನು ಪರಿಶೀಲಿಸಿ",
                "ppe_en": ICAR_PPE_SAFETY_EN,
                "ppe_kn": ICAR_PPE_SAFETY_KN,
                "source_url": PPQS_MAJOR_USES_URL,
            },
        ],
        "cultural_en": [
            "ICAR cultural care: Prune silvered overwintering shoots and open the canopy for airflow.",
        ],
        "cultural_kn": [
            "ICAR ಸಲಹೆ: ಬೂದಿ ರೋಗ ತಗುಲಿದ ಎಳೆಯ ಚಿಗುರುಗಳನ್ನು ಕತ್ತರಿಸಿ ತೋಟದಲ್ಲಿ ಗಾಳಿಯಾಡುವಂತೆ ನೋಡಿಕೊಳ್ಳಿ.",
        ],
    },
    ("grapes", "powdery mildew"): {
        "crop_label_en": "Grapes",
        "crop_label_kn": "ದ್ರಾಕ್ಷಿ (Grapes)",
        "disease_label_en": "Powdery Mildew",
        "disease_label_kn": "ದ್ರಾಕ್ಷಿ ಬೂದಿ ರೋಗ (Powdery Mildew)",
        "source_name": "PPQS / CIB&RC Major Uses of Pesticides & ICAR-NRCG Guidance",
        "source_url": PPQS_MAJOR_USES_URL,
        "icar_url": ICAR_OFFICIAL_PORTAL_URL,
        "source_updated": PPQS_LIST_UPDATE_DATE,
        "products": [
            {
                "active_ingredient": "Sulphur / Azoxystrobin + Tebuconazole (or Tebuconazole combinations)",
                "approved_crop": "Grapes",
                "approved_target": "Powdery Mildew",
                "phi_en": "Check exact registered formulation Waiting Period (PHI) printed on the CIB&RC container label",
                "phi_kn": "ನಿರ್ದಿಷ್ಟ ನೋಂದಾಯಿತ ಸೂತ್ರೀಕರಣದ ಕೊಯ್ಲು ಪೂರ್ವ ಕಾಯುವ ಅವಧಿ (PHI) ಅನ್ನು ಪ್ಯಾಕ್ ಲೇಬಲ್‌ನಲ್ಲಿ ಓದಿ",
                "ppe_en": ICAR_PPE_SAFETY_EN,
                "ppe_kn": ICAR_PPE_SAFETY_KN,
                "source_url": PPQS_MAJOR_USES_URL,
            },
        ],
        "cultural_en": [
            "ICAR-NRCG cultural care: Prune overcrowded shoots and selectively remove shade leaves around fruit bunches for sunlight and ventilation.",
            "Avoid excessive nitrogen fertilizer that encourages dense, susceptible shoots.",
        ],
        "cultural_kn": [
            "ICAR-NRCG ಸಲಹೆ: ದ್ರಾಕ್ಷಿ ಗೊಂಚಲುಗಳಿಗೆ ಸೂರ್ಯನ ಬೆಳಕು ಮತ್ತು ಗಾಳಿ ಸಿಗುವಂತೆ ಒತ್ತಾದ ಎಲೆ/ರೆಂಬೆಗಳನ್ನು ಸವರಿ.",
            "ಹೆಚ್ಚುವರಿ ಸಾರಜನಕ (Nitrogen) ಗೊಬ್ಬರ ಬಳಕೆಯನ್ನು ಕಡಿಮೆ ಮಾಡಿ.",
        ],
    },
    ("chilli", "powdery mildew"): {
        "crop_label_en": "Chilli",
        "crop_label_kn": "ಮೆಣಸಿನಕಾಯಿ (Chilli)",
        "disease_label_en": "Powdery Mildew",
        "disease_label_kn": "ಮೆಣಸಿನಕಾಯಿ ಬೂದಿ ರೋಗ (Powdery Mildew)",
        "source_name": "PPQS / CIB&RC Major Uses of Pesticides & ICAR Guidance",
        "source_url": PPQS_MAJOR_USES_URL,
        "icar_url": ICAR_OFFICIAL_PORTAL_URL,
        "source_updated": PPQS_LIST_UPDATE_DATE,
        "products": [
            {
                "active_ingredient": "Sulphur (Wettable Sulphur 80% WP) / Tebuconazole combinations",
                "approved_crop": "Chilli",
                "approved_target": "Powdery Mildew",
                "phi_en": "5–7 days waiting period typically for Wettable Sulphur WP (always verify exact container label)",
                "phi_kn": "ಸಲ್ಫರ್ 80% WP ಗೆ ಸಾಮಾನ್ಯವಾಗಿ 5–7 ದಿನಗಳ PHI (ಪ್ಯಾಕ್ ಮೇಲಿನ ಲೇಬಲ್ ತಪ್ಪದೇ ಪರಿಶೀಲಿಸಿ)",
                "ppe_en": ICAR_PPE_SAFETY_EN,
                "ppe_kn": ICAR_PPE_SAFETY_KN,
                "source_url": PPQS_MAJOR_USES_URL,
            },
        ],
        "cultural_en": [
            "ICAR cultural care: Remove severely infected lower leaves carefully and avoid late-evening sprinkler irrigation.",
        ],
        "cultural_kn": [
            "ICAR ಸಲಹೆ: ಹೆಚ್ಚು ರೋಗ ತಗುಲಿದ ಕೆಳಗಿನ ಎಲೆಗಳನ್ನು ತೆಗೆದುಹಾಕಿ ಮತ್ತು ಸಂಜೆ ವೇಳೆ ಸ್ಪ್ರಿಂಕ್ಲರ್ ನೀರಾವರಿ ತಪ್ಪಿಸಿ.",
        ],
    },
}

CONFIRMED_CROP_OPTIONS: list[tuple[str, str]] = [
    ("Tomato", "ಟೊಮ್ಯಾಟೊ (Tomato)"),
    ("Potato", "ಆಲೂಗಡ್ಡೆ (Potato)"),
    ("Chilli", "ಮೆಣಸಿನಕಾಯಿ (Chilli)"),
    ("Pepper Bell", "ದೊಡ್ಡ ಮೆಣಸಿನಕಾಯಿ (Bell Pepper / Capsicum)"),
    ("Grapes", "ದ್ರಾಕ್ಷಿ (Grapes)"),
    ("Apple", "ಸೇಬು (Apple)"),
    ("Rice / Paddy", "ಭತ್ತ (Rice / Paddy)"),
    ("Ragi", "ರಾಗಿ (Ragi / Finger Millet)"),
    ("Maize / Corn", "ಮೆಕ್ಕೆಜೋಳ (Maize / Corn)"),
    ("Squash", "ಕುಂಬಳಕಾಯಿ (Squash)"),
    ("Orange", "ಕಿತ್ತಳೆ (Orange / Citrus)"),
    ("Strawberry", "ಸ್ಟ್ರಾಬೆರಿ (Strawberry)"),
    ("Peach", "ಪೀಚ್ (Peach)"),
    ("Cherry", "ಚೆರಿ (Cherry)"),
    ("Other / Not Listed", "ಇತರ ಬೆಳೆ (Other / Not Listed)"),
]


def normalize_crop_key(crop_name: str) -> str:
    txt = str(crop_name or "").strip().lower()
    if not txt:
        return ""
    if "tomato" in txt or "ಟೊಮ್ಯಾಟೊ" in txt:
        return "tomato"
    if "potato" in txt or "ಆಲೂಗಡ್ಡೆ" in txt:
        return "potato"
    if "bell" in txt or "capsicum" in txt or "ದೊಡ್ಡ ಮೆಣಸಿನಕಾಯಿ" in txt:
        return "pepper_bell"
    if "chilli" in txt or "chili" in txt or "ಮೆಣಸಿನಕಾಯಿ" in txt:
        return "chilli"
    if "grape" in txt or "ದ್ರಾಕ್ಷಿ" in txt:
        return "grapes"
    if "apple" in txt or "ಸೇಬು" in txt:
        return "apple"
    if "squash" in txt or "ಕುಂಬಳ" in txt:
        return "squash"
    if "orange" in txt or "citrus" in txt or "ಕಿತ್ತಳೆ" in txt:
        return "orange"
    if "rice" in txt or "paddy" in txt or "ಭತ್ತ" in txt:
        return "rice"
    if "ragi" in txt or "ರಾಗಿ" in txt:
        return "ragi"
    if "corn" in txt or "maize" in txt or "ಮೆಕ್ಕೆ" in txt:
        return "maize"
    return re.sub(r"[^a-z0-9]+", "_", txt).strip("_")


def normalize_disease_key(disease_name: str) -> str:
    txt = str(disease_name or "").strip().lower()
    if not txt:
        return ""
    if "healthy" in txt or "ಆರೋಗ್ಯ" in txt:
        return "healthy"
    # Viral / bacterial diseases — explicitly never mapped to fungal chemical labels
    if "virus" in txt or "curl" in txt or "mosaic" in txt or "greening" in txt or "huanglongbing" in txt:
        return "viral_or_systemic"
    if "bacterial" in txt:
        return "bacterial"
    if "early blight" in txt or "ಆರಂಭಿಕ ಬ್ಲೈಟ್" in txt:
        return "early blight"
    if "late blight" in txt or "ತಡವಾದ ಬ್ಲೈಟ್" in txt:
        return "late blight"
    if "powdery mildew" in txt or "ಬೂದಿ ರೋಗ" in txt:
        return "powdery mildew"
    if "apple scab" in txt or ("scab" in txt and "apple" in txt):
        return "apple scab"
    if "black rot" in txt:
        return "black rot"
    return txt


def get_verified_crop_treatment_guidance(
    scan_result: dict[str, Any],
    confirmed_crop: str,
    confirmed_location: str,
    language: str = "en",
) -> dict[str, Any]:
    """
    Return strictly verified Indian PPQS/CIB&RC + ICAR treatment guidance ONLY after
    crop and location are confirmed, and ONLY when registered label covers both
    the confirmed crop and identified disease.

    Never invents product names, doses, mixing instructions, or spray schedules.
    """
    is_kn = language == "kn"
    is_clear = bool(scan_result.get("is_clear_image"))
    conf = scan_result.get("confidence")
    is_uncertain = (
        (not is_clear)
        or bool(scan_result.get("is_uncertain"))
        or (conf is not None and int(conf) < 55)
        or str(scan_result.get("status_tone") or "") == "uncertain"
    )
    is_healthy = str(scan_result.get("status_tone") or "") == "healthy" or normalize_disease_key(
        scan_result.get("possible_disease", "")
    ) == "healthy"

    raw_disease = str(scan_result.get("possible_disease") or "").strip()
    short_expl = str(scan_result.get("summary") or "").strip()

    if is_uncertain:
        return {
            "status": "uncertain",
            "allow_products": False,
            "has_verified_label": False,
            "confirmed_crop": str(confirmed_crop or "").strip(),
            "confirmed_location": str(confirmed_location or "").strip(),
            "disease_name": raw_disease,
            "confidence": conf,
            "explanation": short_expl,
            "products": [],
            "cultural_tips": [],
            "headline": (
                "ಸ್ಕ್ಯಾನ್ ಅನಿಶ್ಚಿತವಾಗಿದೆ — ಕೀಟನಾಶಕ ಶಿಫಾರಸು ಮಾಡಲಾಗುವುದಿಲ್ಲ"
                if is_kn
                else "Scan uncertain — no pesticide suggested"
            ),
            "message": (
                "ಚಿತ್ರ ಅಸ್ಪಷ್ಟವಾಗಿದೆ ಅಥವಾ ವಿಶ್ವಾಸಾರ್ಹತೆ ಕಡಿಮೆಯಿದೆ. ದಯವಿಟ್ಟು ಹಗಲು ಬೆಳಕಿನಲ್ಲಿ ಸ್ಪಷ್ಟವಾದ ಎಲೆ ಫೋಟೋ ತೆಗೆಯಿರಿ ಅಥವಾ ಸ್ಥಳೀಯ ಕೃಷಿ ತಜ್ಞರು / ರೈತ ಸಂಪರ್ಕ ಕೇಂದ್ರದಿಂದ ದೃಢೀಕರಿಸಿ. ಅನಿಶ್ಚಿತ ಸ್ಕ್ಯಾನ್‌ಗೆ ಕೀಟನಾಶಕವನ್ನು ಶಿಫಾರಸು ಮಾಡಲಾಗುವುದಿಲ್ಲ."
                if is_kn
                else "The scan result is uncertain or the photo needs better clarity. Please capture a clearer daylight leaf photo or confirm with a local agricultural expert / Raitha Samparka Kendra. No pesticide is suggested for uncertain scans."
            ),
            "no_verified_message": (
                "ದೃಢೀಕೃತ ಕೀಟನಾಶಕ ಶಿಫಾರಸು ಲಭ್ಯವಿಲ್ಲ"
                if is_kn
                else "No verified pesticide recommendation available"
            ),
            "source_url": PPQS_MAJOR_USES_URL,
            "icar_url": ICAR_OFFICIAL_PORTAL_URL,
            "source_updated": PPQS_LIST_UPDATE_DATE,
        }

    if is_healthy:
        return {
            "status": "healthy",
            "allow_products": False,
            "has_verified_label": False,
            "confirmed_crop": str(confirmed_crop or "").strip(),
            "confirmed_location": str(confirmed_location or "").strip(),
            "disease_name": raw_disease,
            "confidence": conf,
            "explanation": short_expl,
            "products": [],
            "cultural_tips": [
                "ನಿಯಮಿತವಾಗಿ ಎಲೆಗಳನ್ನು ಗಮನಿಸಿ, ಸಮತೋಲಿತ ನೀರು ಮತ್ತು ಪೋಷಕಾಂಶ ನೀಡಿ."
                if is_kn
                else "No pesticide is needed. Continue regular field scouting, balanced irrigation, and crop nutrition."
            ],
            "headline": (
                "ಆರೋಗ್ಯಕರ ಸೂಚನೆ — ಕೀಟನಾಶಕದ ಅಗತ್ಯವಿಲ್ಲ"
                if is_kn
                else "Healthy finding — no pesticide needed"
            ),
            "message": (
                "ಪ್ರಮುಖ ರೋಗ ಲಕ್ಷಣಗಳು ಕಂಡುಬಂದಿಲ್ಲ. ಸಾಮಾನ್ಯ ಬೆಳೆ ಆರೈಕೆಯನ್ನು ಮುಂದುವರಿಸಿ."
                if is_kn
                else "No major disease symptoms detected. Maintain routine field care without applying pesticides."
            ),
            "no_verified_message": "",
            "source_url": ICAR_OFFICIAL_PORTAL_URL,
            "icar_url": ICAR_OFFICIAL_PORTAL_URL,
            "source_updated": PPQS_LIST_UPDATE_DATE,
        }

    crop_k = normalize_crop_key(confirmed_crop)
    dis_k = normalize_disease_key(raw_disease)
    entry = VERIFIED_PPQS_CROP_LABELS.get((crop_k, dis_k))

    if not entry:
        return {
            "status": "no_verified_label",
            "allow_products": False,
            "has_verified_label": False,
            "confirmed_crop": str(confirmed_crop or "").strip(),
            "confirmed_location": str(confirmed_location or "").strip(),
            "disease_name": raw_disease,
            "confidence": conf,
            "explanation": short_expl,
            "products": [],
            "cultural_tips": [
                "ಸೋಂಕಿತ ಎಲೆಗಳನ್ನು ಸುರಕ್ಷಿತವಾಗಿ ಪ್ರತ್ಯೇಕಿಸಿ ಮತ್ತು ಪಕ್ಕದ ಗಿಡಗಳನ್ನು ಪರೀಕ್ಷಿಸಿ."
                if is_kn
                else "Isolate severely damaged leaves safely and inspect neighboring plants.",
                "ದೃಢೀಕೃತ ಚಿಕಿತ್ಸೆಗಾಗಿ ಹತ್ತಿರದ ಕೃಷಿ ವಿಜ್ಞಾನ ಕೇಂದ್ರ (KVK) ಅಥವಾ ರೈತ ಸಂಪರ್ಕ ಕೇಂದ್ರದ ಕೃಷಿ ಅಧಿಕಾರಿಯನ್ನು ಸಂಪರ್ಕಿಸಿ."
                if is_kn
                else "Contact your nearest Krishi Vigyan Kendra (KVK) or Raitha Samparka Kendra agricultural expert for crop-specific guidance.",
            ],
            "headline": (
                "ದೃಢೀಕೃತ ಕೀಟನಾಶಕ ಶಿಫಾರಸು ಲಭ್ಯವಿಲ್ಲ"
                if is_kn
                else "No verified pesticide recommendation available"
            ),
            "no_verified_message": (
                "ದೃಢೀಕೃತ ಕೀಟನಾಶಕ ಶಿಫಾರಸು ಲಭ್ಯವಿಲ್ಲ"
                if is_kn
                else "No verified pesticide recommendation available"
            ),
            "message": (
                f"ದೃಢೀಕರಿಸಿದ '{confirmed_crop}' ಬೆಳೆ ಮತ್ತು '{raw_disease}' ಸಮಸ್ಯೆಗೆ ನಮ್ಮ ಪ್ರಸ್ತುತ ಅಧಿಕೃತ PPQS/CIB&RC ಮತ್ತು ICAR ದಾಖಲೆಗಳಲ್ಲಿ ಹೊಂದಾಣಿಕೆಯಾಗುವ ಲೇಬಲ್ ಶಿಫಾರಸು ಲಭ್ಯವಿಲ್ಲ. ಆದ್ದರಿಂದ ಯಾವುದೇ ಉತ್ಪನ್ನ ಅಥವಾ ಪ್ರಮಾಣವನ್ನು ನೀಡಲಾಗುವುದಿಲ್ಲ — ದಯವಿಟ್ಟು ಸ್ಥಳೀಯ ಕೃಷಿ ತಜ್ಞರನ್ನು ಸಂಪರ್ಕಿಸಿ."
                if is_kn
                else f"No verified PPQS/CIB&RC crop-and-target pesticide label entry matches confirmed crop '{confirmed_crop}' and '{raw_disease}'. No product names, doses, or schedules are generated — please contact a local agricultural expert (KVK / Raitha Samparka Kendra)."
            ),
            "source_url": PPQS_MAJOR_USES_URL,
            "icar_url": ICAR_OFFICIAL_PORTAL_URL,
            "source_updated": PPQS_LIST_UPDATE_DATE,
        }

    formatted_products = [
        {
            "active_ingredient": p["active_ingredient"],
            "approved_crop": p["approved_crop"],
            "approved_target": p["approved_target"],
            "phi": p["phi_kn"] if is_kn else p["phi_en"],
            "ppe": p["ppe_kn"] if is_kn else p["ppe_en"],
            "source_url": p["source_url"],
        }
        for p in entry["products"]
    ]

    return {
        "status": "verified",
        "allow_products": True,
        "has_verified_label": True,
        "confirmed_crop": str(confirmed_crop or "").strip(),
        "confirmed_location": str(confirmed_location or "").strip(),
        "disease_name": entry["disease_label_kn"] if is_kn else entry["disease_label_en"],
        "confidence": conf,
        "explanation": short_expl,
        "source_name": entry["source_name"],
        "source_url": entry["source_url"],
        "icar_url": entry["icar_url"],
        "source_updated": entry["source_updated"],
        "products": formatted_products,
        "cultural_tips": entry["cultural_kn"] if is_kn else entry["cultural_en"],
        "headline": (
            f"ಪರಿಶೀಲಿಸಿದ PPQS/CIB&RC ಹಾಗೂ ICAR ಮಾಹಿತಿ ({entry['crop_label_kn']})"
            if is_kn
            else f"Verified PPQS/CIB&RC & ICAR Label Info ({entry['crop_label_en']})"
        ),
        "no_label_dose_note": (
            "ಗಮನಿಸಿ: ಇಲ್ಲಿ ಯಾವುದೇ ಬ್ರ್ಯಾಂಡ್ ಹೆಸರು, ಪ್ರಮಾಣ (ml/g), ಮಿಶ್ರಣ ವಿಧಾನ ಅಥವಾ ಸಿಂಪಡಣೆ ವೇಳಾಪಟ್ಟಿ ನೀಡಲಾಗುವುದಿಲ್ಲ. ಬಾಟಲಿ ಲೇಬಲ್ ಮತ್ತು ಕೃಷಿ ಅಧಿಕಾರಿ ಸಲಹೆ ಪಾಲಿಸಿ."
            if is_kn
            else "Note: No brand names, doses, mixing instructions, or spray schedules are generated here. Always follow the printed product label and local agricultural officer advice."
        ),
        "no_verified_message": "",
    }


def build_treatment_and_nearby_spoken_text(
    guidance: dict[str, Any],
    supplies_res: dict[str, Any] | None = None,
    language: str = "en",
) -> str:
    """Short, farmer-friendly TTS readout covering diagnosis, verified guidance, and nearby shops."""
    is_kn = language == "kn"
    parts: list[str] = []
    dis = str(guidance.get("disease_name") or "").strip()
    conf = guidance.get("confidence")
    crop = str(guidance.get("confirmed_crop") or "").strip()
    loc = str(guidance.get("confirmed_location") or "").strip()

    if guidance.get("status") == "uncertain":
        return str(guidance.get("message") or "")

    if guidance.get("status") == "healthy":
        return str(guidance.get("message") or "")

    if is_kn:
        parts.append(f"ದೃಢೀಕರಿಸಿದ ಬೆಳೆ {crop}, ಸ್ಥಳ {loc}. ಸಂಭಾವ್ಯ ರೋಗ {dis}, ವಿಶ್ವಾಸಾರ್ಹತೆ {conf} ಶೇಕಡಾ.")
    else:
        parts.append(f"Confirmed crop {crop} in {loc}. Possible finding: {dis}, confidence {conf} percent.")

    if guidance.get("has_verified_label") and guidance.get("products"):
        ing_list = ", ".join(p["active_ingredient"] for p in guidance["products"])
        if is_kn:
            parts.append(
                f"ಪರಿಶೀಲಿಸಿದ ಭಾರತೀಯ CIB&RC ಲೇಬಲ್ ಸಕ್ರಿಯ ಘಟಕಗಳು: {ing_list}. ದಯವಿಟ್ಟು ಪ್ಯಾಕ್ ಲೇಬಲ್, ಕೊಯ್ಲು ಕಾಯುವ ಅವಧಿ ಮತ್ತು ಸುರಕ್ಷತಾ ಕವಚ ಪಾಲಿಸಿ."
            )
        else:
            parts.append(
                f"Verified Indian CIB&RC label active ingredients: {ing_list}. Check the product label, pre-harvest waiting period, and protective gear before use."
            )
    else:
        parts.append(
            "ದೃಢೀಕೃತ ಕೀಟನಾಶಕ ಶಿಫಾರಸು ಲಭ್ಯವಿಲ್ಲ. ದಯವಿಟ್ಟು ಸ್ಥಳೀಯ ಕೃಷಿ ತಜ್ಞರನ್ನು ಸಂಪರ್ಕಿಸಿ."
            if is_kn
            else "No verified pesticide recommendation available. Please contact a local agricultural expert."
        )

    if supplies_res and supplies_res.get("ok"):
        shops = supplies_res.get("shops") or []
        if shops:
            first = shops[0]
            parts.append(
                f"ಹತ್ತಿರದ ಅಂಗಡಿಗಳು {len(shops)} ಕಂಡುಬಂದಿವೆ. ಸಮೀಪದ ಅಂಗಡಿ {first['name']}, {first['distance_km']} ಕಿಲೋಮೀಟರ್ ದೂರ. ದಾಸ್ತಾನು ಮತ್ತು ಬೆಲೆ ತಿಳಿಯಲು ಫೋನ್ ಮಾಡಿ ಖಚಿತಪಡಿಸಿ."
                if is_kn
                else f"Found {len(shops)} nearby shops. Closest is {first['name']}, {first['distance_km']} kilometers away. Remember: shop availability does not mean a product suits your crop, and always call to confirm availability."
            )
        else:
            parts.append(
                "ಈ ವ್ಯಾಪ್ತಿಯಲ್ಲಿ ಯಾವುದೇ ನೋಂದಾಯಿತ ಕೃಷಿ ಅಂಗಡಿ ಕಂಡುಬಂದಿಲ್ಲ."
                if is_kn
                else "No registered farm shops were found within this search radius."
            )

    return " ".join(parts).strip()
