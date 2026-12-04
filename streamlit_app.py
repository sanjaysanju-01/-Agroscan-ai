"""
AGROSCAN AI — Smart Farming, Healthy Crops.
Streamlit multi-section agriculture platform integrating:
1. Home Page
2. AgroScan AI (Trained PyTorch ResNet-34 Plant Disease Detection)
3. AgroGuide AI (agroguide.py Bilingual English & Kannada Assistant)
4. Kannada Voice Assistant (voice_assistant.py)
5. Weather & Field Check-In and Scan History
"""

from __future__ import annotations

import base64
import logging
import re
import time
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

ROOT_DIR = Path(__file__).resolve().parent

perf_logger = logging.getLogger("agroscan.perf")
if not perf_logger.handlers:
    logging.basicConfig(level=logging.INFO)

MODEL_CHECKPOINT_PATH = ROOT_DIR / "models" / "best_resnet34_plantdisease.pth"
MAX_UPLOAD_MB = 10
MAX_LEAF_UPLOAD_BYTES = MAX_UPLOAD_MB * 1024 * 1024


def _validate_leaf_upload(uploaded_file, is_kn: bool) -> tuple[bytes | None, str | None]:
    """Enforces a practical leaf-photo upload limit (10 MB) on top of server config."""
    if uploaded_file is None:
        return None, None
    raw = uploaded_file.getvalue()
    if len(raw) > MAX_LEAF_UPLOAD_BYTES:
        st.error(
            f"ಚಿತ್ರದ ಗಾತ್ರ ತುಂಬಾ ದೊಡ್ಡದಾಗಿದೆ ({len(raw) / (1024 * 1024):.1f} MB). ದಯವಿಟ್ಟು {MAX_UPLOAD_MB} MB ಗಿಂತ ಚಿಕ್ಕ ಎಲೆ ಫೋಟೋವನ್ನು ಅಪ್‌ಲೋಡ್ ಮಾಡಿ."
            if is_kn
            else f"File is too large ({len(raw) / (1024 * 1024):.1f} MB). Please upload a leaf photo under {MAX_UPLOAD_MB} MB."
        )
        return None, None
    return raw, uploaded_file.name

st.set_page_config(
    page_title="AGROSCAN AI — Smart Farming, Healthy Crops.",
    page_icon="🌿",
    layout="wide",
    initial_sidebar_state="collapsed",
)

HERO_IMAGE_PATH = ROOT_DIR / "public" / "images" / "hero-soil-seedling.jpg"
SAMPLE_IMAGES = [
    {
        "id": "early-blight",
        "label_en": "Sample: Tomato Early Blight",
        "label_kn": "ಮಾದರಿ: ಟೊಮೇಟೊ ಅರ್ಲಿ ಬ್ಲೈಟ್",
        "path": ROOT_DIR / "public" / "images" / "sample-early-blight.jpg",
    },
    {
        "id": "powdery-mildew",
        "label_en": "Sample: Squash Powdery Mildew",
        "label_kn": "ಮಾದರಿ: ಕುಂಬಳ ಬೂದಿ ರೋಗ",
        "path": ROOT_DIR / "public" / "images" / "sample-powdery-mildew.jpg",
    },
    {
        "id": "healthy",
        "label_en": "Sample: Healthy Garden Leaf",
        "label_kn": "ಮಾದರಿ: ಆರೋಗ್ಯಕರ ತೋಟದ ಎಲೆ",
        "path": ROOT_DIR / "public" / "images" / "sample-healthy-leaf.jpg",
    },
]

NAV_PAGES = [
    ("scan", "🔍 Plant Scanner", "🔍 ಸಸ್ಯ ಸ್ಕ್ಯಾನರ್"),
    ("traffic", "🚦 AgroTraffic", "🚦 ಆಗ್ರೋಟ್ರಾಫಿಕ್"),
    ("signal", "🧬 AgroSignal", "🧬 ಆಗ್ರೋಸಿಗ್ನಲ್"),
    ("invisible", "👁️ AgroInvisible AI", "👁️ ಆಗ್ರೋಇನ್‌ವಿಸಿಬಲ್ AI"),
    ("tracker", "🌦️ Weather & Fields", "🌦️ ಹವಾಮಾನ & ಜಮೀನು"),
    ("supplies", "🛒 Farm Supplies", "🛒 ಕೃಷಿ ಅಂಗಡಿಗಳು"),
    ("history", "🕒 Scan History", "🕒 ಸ್ಕ್ಯಾನ್ ಇತಿಹಾಸ"),
    ("voice", "🎙️ Voice Assistant", "🎙️ ಧ್ವನಿ ಸಹಾಯಕ"),
    ("learn", "🌿 Learn", "🌿 ಕಲಿಯಿರಿ"),
]


@st.cache_resource(show_spinner="Loading trained ResNet-34 leaf disease model...")
def get_cached_detector():
    from agroscan_ml import load_trained_detector

    return load_trained_detector()


@st.cache_data(show_spinner=False)
def _load_static_image_b64(path_str: str, max_width: int = 1280) -> str:
    p = Path(path_str)
    if not p.is_file():
        return ""
    try:
        import io
        from PIL import Image

        with Image.open(p) as img:
            rgb = img.convert("RGB")
            if rgb.width > max_width:
                ratio = max_width / float(rgb.width)
                rgb = rgb.resize((max_width, max(1, int(round(rgb.height * ratio)))), Image.Resampling.LANCZOS)
            buf = io.BytesIO()
            rgb.save(buf, format="JPEG", quality=72, optimize=True)
            return base64.b64encode(buf.getvalue()).decode("ascii")
    except Exception:
        return base64.b64encode(p.read_bytes()).decode("ascii")


def _image_to_base64(path: Path) -> str:
    """Cache static bundled background/theme images strictly by path (no user data)."""
    max_w = 1100 if "soil-close-up" in path.name else 1280
    return _load_static_image_b64(str(path), max_width=max_w)


@st.cache_data(ttl=3600, show_spinner=False)
def get_cached_kaggle_records() -> list[dict[str, str]]:
    """Cache public Kaggle plant-disease reference CSVs across page switches."""
    from agroguide import load_kaggle_disease_records

    return load_kaggle_disease_records()


def _sync_persisted_state(widget_key: str, store_key: str) -> None:
    """Preserve user-entered widget values across Streamlit page switches."""
    if widget_key in st.session_state:
        st.session_state[store_key] = st.session_state[widget_key]


def inject_theme_styles() -> None:
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,600;9..144,700&family=Noto+Sans+Kannada:wght@400;600;700&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

        :root,
        .stApp,
        [data-testid="stAppViewContainer"],
        section[data-testid="stMain"] {
            --primary-color: #2d7a47;
            --background-color: #ebe5d5;
            --secondary-background-color: #faf8f2;
            --text-color: #182218;
            color-scheme: light;
        }
        .stApp,
        [data-testid="stAppViewContainer"],
        section[data-testid="stMain"] {
            font-family: 'Plus Jakarta Sans', 'Noto Sans Kannada', system-ui, -apple-system, sans-serif;
            background: linear-gradient(180deg, #ede7d6 0%, #eae3d1 55%, #e5decb 100%) !important;
            color: #182218 !important;
        }
        section[data-testid="stMain"] .block-container,
        [data-testid="stMainBlockContainer"],
        .stMainBlockContainer,
        [data-testid="stAppViewBlockContainer"] {
            max-width: 100% !important;
            width: 100% !important;
            padding: 0 !important;
            margin: 0 !important;
        }
        [data-testid="stMainBlockContainer"] > div[data-testid="stVerticalBlock"],
        [data-testid="stAppViewBlockContainer"] > div[data-testid="stVerticalBlock"] {
            gap: 0 !important;
        }
        [data-testid="stDecoration"] {
            display: none !important;
        }
        [class*="st-key-agro_page_body"] {
            padding: 1.25rem clamp(1rem, 3vw, 2.8rem) 0.5rem clamp(1rem, 3vw, 2.8rem) !important;
        }
        [class*="st-key-agro_page_body"] > div[data-testid="stVerticalBlock"] {
            gap: 1rem !important;
        }
        /* Crisp dark forest-espresso Fraunces headings & body copy on warm oat/ivory canvas */
        h1:not(.agro-hero-title), h2, h3, h4, h5,
        [data-testid="stHeading"],
        [data-testid="stHeading"] h1,
        [data-testid="stHeading"] h2,
        [data-testid="stHeading"] h3,
        [data-testid="stHeading"] h4 {
            font-family: 'Fraunces', 'Noto Sans Kannada', Georgia, serif;
            letter-spacing: -0.02em;
            color: #162418 !important;
        }
        .stMarkdown p,
        .stMarkdown li,
        .stMarkdown span,
        .stMarkdown strong,
        [data-testid="stText"] {
            color: #273327 !important;
        }
        [data-testid="stMarkdownContainer"] code {
            background: #ede6d4;
            color: #1f4f2c !important;
            border: 1px solid #d5ccb7;
            padding: 0.14rem 0.42rem;
            border-radius: 6px;
        }
        [data-testid="stCaptionContainer"],
        [data-testid="stCaptionContainer"] p,
        [data-testid="stCaptionContainer"] span,
        .stCaption {
            color: #556153 !important;
            opacity: 1 !important;
        }
        [data-testid="stMarkdownContainer"] hr {
            border-color: rgba(24, 34, 24, 0.14);
        }
        /* Main canvas labels, checkboxes, radios, forms & taupe-sand inputs */
        section[data-testid="stMain"] [data-testid="stWidgetLabel"] label,
        section[data-testid="stMain"] [data-testid="stWidgetLabel"] p,
        section[data-testid="stMain"] [data-testid="stWidgetLabel"] span,
        section[data-testid="stMain"] [data-testid="stCheckbox"] label,
        section[data-testid="stMain"] [data-testid="stCheckbox"] p,
        section[data-testid="stMain"] [data-testid="stCheckbox"] span,
        section[data-testid="stMain"] [data-testid="stRadio"] label,
        section[data-testid="stMain"] [data-testid="stRadio"] p,
        section[data-testid="stMain"] [data-testid="stRadio"] span {
            color: #182218 !important;
            font-weight: 600;
        }
        [data-testid="stCheckbox"] [data-baseweb="checkbox"] > span {
            border-color: #2d7a47 !important;
            background-color: #faf8f2;
        }
        [data-testid="stForm"] {
            background: #faf8f2 !important;
            border: 1px solid #ded6c3 !important;
            border-radius: 20px;
            padding: 1.2rem 1.35rem;
            box-shadow: 0 12px 28px -18px rgba(24, 34, 24, 0.16);
        }
        [data-testid="stTextInput"] input,
        [data-testid="stNumberInput"] input,
        [data-testid="stDateInput"] input,
        [data-baseweb="select"] > div {
            background-color: #e7e0ce !important;
            color: #182218 !important;
            border: 1px solid #d2c8b2 !important;
            border-radius: 12px !important;
        }
        [data-testid="stNumberInput"] button {
            background-color: #ddd5c2 !important;
            color: #182218 !important;
            border-color: #c8bea7 !important;
        }
        [data-testid="stTextInput"] input::placeholder,
        [data-testid="stNumberInput"] input::placeholder,
        [data-testid="stDateInput"] input::placeholder {
            color: #6b6456 !important;
            opacity: 1 !important;
        }
        [data-baseweb="select"] span,
        [data-baseweb="select"] div,
        [data-baseweb="select"] svg {
            color: #182218 !important;
            fill: #2d7a47 !important;
        }
        [data-baseweb="popover"] ul,
        [data-baseweb="menu"] {
            background-color: #faf8f2 !important;
            border: 1px solid #ded6c3 !important;
        }
        [data-baseweb="menu"] li,
        [data-baseweb="menu"] li * {
            color: #182218 !important;
        }
        /* Tabs warm sand panel & leaf-green active pill */
        [data-baseweb="tab-list"] {
            background: #e6dfd0 !important;
            border: 1px solid #d5ccb7 !important;
            border-radius: 14px;
            padding: 0.35rem;
            gap: 0.35rem;
        }
        button[data-baseweb="tab"],
        button[data-baseweb="tab"] p,
        button[data-baseweb="tab"] span,
        button[data-baseweb="tab"] div {
            color: #1f3322 !important;
            background: transparent !important;
            font-weight: 600 !important;
        }
        button[data-baseweb="tab"] {
            border-radius: 10px !important;
            padding: 0.5rem 0.95rem !important;
        }
        button[data-baseweb="tab"]:hover {
            background: rgba(45, 122, 71, 0.12) !important;
        }
        button[data-baseweb="tab"][aria-selected="true"] {
            background: linear-gradient(135deg, #2b6e3f 0%, #3b8d55 100%) !important;
        }
        button[data-baseweb="tab"][aria-selected="true"],
        button[data-baseweb="tab"][aria-selected="true"] * {
            color: #ffffff !important;
            font-weight: 700 !important;
        }
        [data-baseweb="tab-highlight"] {
            background-color: #2d7a47 !important;
        }
        /* Expanders, JSON, alerts & chat cards in warm ivory */
        [data-testid="stExpander"] details {
            background: #faf8f2 !important;
            border: 1px solid #ded6c3 !important;
            border-radius: 18px !important;
            box-shadow: 0 8px 20px -14px rgba(24, 34, 24, 0.14);
        }
        [data-testid="stExpander"] summary,
        [data-testid="stExpander"] summary p,
        [data-testid="stExpander"] summary span {
            color: #162418 !important;
            font-weight: 700;
        }
        [data-testid="stExpander"] summary svg {
            fill: #2d7a47 !important;
        }
        [data-testid="stJson"] {
            background: #f2ede0 !important;
            color: #182218 !important;
            border: 1px solid #dcd4c0;
            border-radius: 12px;
            padding: 0.65rem;
        }
        [data-testid="stAlert"],
        div[role="alert"] {
            background: #faf8f2 !important;
            border: 1px solid #cde2cf !important;
            border-radius: 14px !important;
        }
        [data-testid="stAlert"] *,
        div[role="alert"] * {
            color: #182218 !important;
        }
        [data-testid="stChatMessage"] {
            background: #faf8f2 !important;
            border: 1px solid #ded6c3 !important;
            border-radius: 16px !important;
            padding: 0.75rem 1rem !important;
            margin-bottom: 0.55rem !important;
        }
        [data-testid="stChatMessage"] * {
            color: #182218 !important;
        }
        .agrosignal-subtle-notice {
            display: flex;
            align-items: center;
            flex-wrap: wrap;
            gap: 0.65rem;
            background: #faf8f2;
            border: 1px solid #ded6c3;
            border-left: 4px solid #2d7a47;
            border-radius: 12px;
            padding: 0.65rem 0.95rem;
            margin: 0.55rem 0 0.85rem 0;
            color: #273327 !important;
            font-size: 0.9rem;
            line-height: 1.48;
        }
        .agrosignal-subtle-notice span {
            color: #273327 !important;
        }
        .agrosignal-subtle-badge {
            display: inline-block;
            background: #e5f2e7;
            color: #1d5a32 !important;
            border: 1px solid #bddac2;
            border-radius: 999px;
            padding: 0.12rem 0.65rem;
            font-size: 0.76rem;
            font-weight: 700;
            white-space: nowrap;
        }
        /* Hide left sidebar entirely & use dark organic soil full-width top navigation bar */
        [data-testid="stSidebarNav"],
        section[data-testid="stSidebar"],
        [data-testid="stSidebarCollapseButton"],
        [data-testid="collapsedControl"],
        [data-testid="stSidebarCollapsedControl"],
        header[data-testid="stHeader"],
        [data-testid="stToolbar"] {
            display: none !important;
        }
        [class*="st-key-agro_topnav"] {
            background: linear-gradient(180deg, #12100d 0%, #171511 100%) !important;
            border-bottom: 1px solid rgba(216, 224, 212, 0.16) !important;
            padding: 0.42rem clamp(0.75rem, 2vw, 1.8rem) !important;
            margin: 0 !important;
            position: sticky;
            top: 0;
            z-index: 999;
        }
        [class*="st-key-agro_topnav"] [data-testid="stHorizontalBlock"] {
            align-items: center !important;
            gap: 0.35rem !important;
        }
        [class*="st-key-agro_topnav"] .stButton > button:not([kind="primary"]),
        [class*="st-key-agro_topnav"] button[data-testid="stBaseButton-secondary"] {
            background: rgba(255, 255, 255, 0.04) !important;
            border: 1px solid rgba(216, 224, 212, 0.10) !important;
            border-radius: 999px !important;
            padding: 0.28rem 0.55rem !important;
            min-height: 36px !important;
            box-shadow: none !important;
        }
        [class*="st-key-agro_topnav"] .stButton > button:not([kind="primary"]) *,
        [class*="st-key-agro_topnav"] button[data-testid="stBaseButton-secondary"] * {
            color: #e9e5d8 !important;
            font-size: 0.78rem !important;
            font-weight: 600 !important;
            white-space: nowrap !important;
        }
        [class*="st-key-agro_topnav"] .stButton > button:not([kind="primary"]):hover,
        [class*="st-key-agro_topnav"] button[data-testid="stBaseButton-secondary"]:hover {
            background: rgba(59, 141, 85, 0.22) !important;
            border-color: rgba(134, 239, 172, 0.45) !important;
        }
        [class*="st-key-agro_topnav"] [class*="st-key-top_nav_active_"] .stButton > button,
        [class*="st-key-agro_topnav"] [class*="st-key-top_nav_active_"] button[data-testid="stBaseButton-secondary"] {
            background: rgba(59, 141, 85, 0.28) !important;
            border: 1px solid rgba(134, 239, 172, 0.55) !important;
        }
        [class*="st-key-agro_topnav"] [class*="st-key-top_nav_active_"] .stButton > button * {
            color: #ffffff !important;
            font-weight: 700 !important;
        }
        [class*="st-key-agro_topnav"] [class*="st-key-top_nav_home"] .stButton > button * {
            font-family: 'Fraunces', 'Noto Sans Kannada', Georgia, serif !important;
            font-size: 0.94rem !important;
            font-weight: 700 !important;
            color: #ffffff !important;
        }
        [class*="st-key-agro_topnav"] .stButton > button[kind="primary"],
        [class*="st-key-agro_topnav"] button[data-testid="stBaseButton-primary"] {
            background: linear-gradient(135deg, #2b6e3f 0%, #3b8d55 100%) !important;
            border: 1px solid rgba(134, 239, 172, 0.35) !important;
            border-radius: 999px !important;
            padding: 0.3rem 0.75rem !important;
            min-height: 36px !important;
        }
        [class*="st-key-agro_topnav"] .stButton > button[kind="primary"] * {
            color: #ffffff !important;
            font-size: 0.8rem !important;
            font-weight: 700 !important;
            white-space: nowrap !important;
        }
        /* Warm Ivory Cards (matching reference screenshots 1-6) */
        .agro-card {
            background: #faf8f2 !important;
            color: #182218 !important;
            border: 1px solid #ded6c3;
            border-radius: 20px;
            padding: 1.35rem 1.45rem;
            box-shadow: 0 10px 24px -16px rgba(24, 34, 24, 0.14);
            margin-bottom: 1rem;
            transition: transform 0.2s ease, box-shadow 0.2s ease, border-color 0.2s ease;
        }
        .agro-card h1,
        .agro-card h2,
        .agro-card h3,
        .agro-card h4 {
            color: #162418 !important;
        }
        .agro-card p,
        .agro-card li,
        .agro-card strong,
        .agro-card span:not(.agro-badge-healthy):not(.agro-badge-warn):not(.agro-peach-pill):not(.agro-sage-pill):not(.agro-step-num) {
            color: #2c382b !important;
        }
        .agro-card:hover {
            transform: translateY(-2px);
            border-color: #9ec5a4;
            box-shadow: 0 18px 34px -18px rgba(24, 34, 24, 0.20);
        }
        /* Reference-matched Pills & Cards */
        .agro-sage-pill {
            display: inline-block;
            background: #e5f2e7;
            color: #1d5a32 !important;
            border: 1px solid #c2dec6;
            border-radius: 999px;
            padding: 0.22rem 0.72rem;
            font-size: 0.78rem;
            font-weight: 700;
            letter-spacing: 0.03em;
        }
        .agro-peach-pill {
            display: inline-block;
            background: #f3e4cd;
            color: #8d5a2b !important;
            border: 1px solid #e6cfa9;
            border-radius: 999px;
            padding: 0.22rem 0.7rem;
            font-size: 0.74rem;
            font-weight: 700;
            letter-spacing: 0.04em;
        }
        .agro-step-card {
            background: #faf8f2;
            border: 1px solid #ded6c3;
            border-radius: 20px;
            padding: 1.35rem 1.4rem;
            box-shadow: 0 10px 24px -16px rgba(24, 34, 24, 0.14);
            height: 100%;
            margin-bottom: 0.85rem;
        }
        .agro-step-head {
            display: flex;
            align-items: center;
            justify-content: space-between;
            margin-bottom: 0.9rem;
        }
        .agro-step-icon {
            width: 38px;
            height: 38px;
            border-radius: 12px;
            background: #edf5ee;
            border: 1px solid #c8e0cc;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            font-size: 1.15rem;
        }
        .agro-step-title {
            font-weight: 800;
            font-size: 1.02rem;
            color: #162418 !important;
            margin-bottom: 0.45rem;
        }
        .agro-step-body {
            font-size: 0.91rem;
            color: #465245 !important;
            line-height: 1.55;
            margin-bottom: 0.85rem;
        }
        .agro-step-foot {
            font-size: 0.82rem;
            font-weight: 700;
            color: #2d7a47 !important;
            border-top: 1px solid #e9e2d2;
            padding-top: 0.6rem;
        }
        .agro-lib-card {
            background: #faf8f2;
            border: 1px solid #ded6c3;
            border-radius: 18px;
            padding: 1.1rem 1.2rem;
            margin-bottom: 0.9rem;
            box-shadow: 0 8px 18px -14px rgba(24, 34, 24, 0.14);
        }
        .agro-lib-head {
            display: flex;
            align-items: center;
            justify-content: space-between;
            margin-bottom: 0.55rem;
        }
        .agro-lib-crop {
            font-size: 0.82rem;
            font-weight: 700;
            color: #2d7a47 !important;
        }
        .agro-lib-title {
            font-family: 'Fraunces', 'Noto Sans Kannada', Georgia, serif;
            font-size: 1.08rem;
            font-weight: 700;
            color: #162418 !important;
            margin-bottom: 0.45rem;
        }
        .agro-lib-line {
            font-size: 0.86rem;
            color: #364234 !important;
            line-height: 1.48;
            margin-bottom: 0.25rem;
        }
        .agro-care-list-card {
            background: #faf8f2;
            border: 1px solid #ded6c3;
            border-radius: 20px;
            padding: 1.2rem 1.3rem;
            margin-bottom: 0.9rem;
        }
        .agro-care-item {
            display: flex;
            align-items: flex-start;
            gap: 0.65rem;
            margin-bottom: 0.65rem;
        }
        .agro-step-num {
            flex-shrink: 0;
            width: 24px;
            height: 24px;
            border-radius: 999px;
            background: #e5f2e7;
            border: 1px solid #b8d8be;
            color: #2d7a47 !important;
            font-size: 0.78rem;
            font-weight: 800;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            margin-top: 0.1rem;
        }
        .agro-care-text {
            font-size: 0.91rem;
            color: #2c382b !important;
            line-height: 1.5;
        }
        .agro-metric-bar-card {
            background: #faf8f2;
            border: 1px solid #ded6c3;
            border-radius: 16px;
            padding: 0.95rem 1.05rem;
            margin-bottom: 0.75rem;
        }
        .agro-metric-bar-top {
            display: flex;
            justify-content: space-between;
            align-items: baseline;
            gap: 0.5rem;
            margin-bottom: 0.45rem;
        }
        .agro-metric-bar-label {
            font-size: 0.9rem;
            font-weight: 700;
            color: #162418 !important;
        }
        .agro-metric-bar-val {
            font-size: 0.86rem;
            font-weight: 800;
            color: #2d7a47 !important;
            white-space: nowrap;
        }
        .agro-metric-track {
            width: 100%;
            height: 6px;
            border-radius: 999px;
            background: #e6dfd0;
            overflow: hidden;
            margin-bottom: 0.45rem;
        }
        .agro-metric-fill {
            height: 100%;
            border-radius: 999px;
            background: linear-gradient(90deg, #2b6e3f, #3b8d55);
        }
        .agro-metric-desc {
            font-size: 0.8rem;
            color: #556153 !important;
            line-height: 1.42;
        }
        /* Full-screen Edge-to-Edge Hero Banner (dark soil + seedling backdrop matching Image 7) */
        .agro-hero {
            position: relative;
            width: 100%;
            min-height: calc(100vh - 54px);
            border-radius: 0;
            overflow: hidden;
            padding: clamp(2rem, 5vh, 4rem) clamp(1.2rem, 4vw, 3.5rem);
            color: #ffffff !important;
            border: 0;
            box-shadow: none;
            margin: 0 !important;
            background-size: cover;
            background-position: center;
            text-align: center;
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
        }
        .agro-hero-actions {
            display: flex;
            justify-content: center;
            align-items: center;
            flex-wrap: wrap;
            gap: 0.85rem;
            margin: 0.45rem 0 1.25rem 0;
        }
        .agro-hero-note-pill {
            display: inline-block;
            background: rgba(45, 122, 71, 0.92);
            color: #ffffff !important;
            border: 1px solid rgba(134, 239, 172, 0.42);
            border-radius: 999px;
            padding: 0.62rem 1.45rem;
            font-weight: 700;
            font-size: 0.95rem;
            text-decoration: none;
        }
        .agro-hero-ghost-pill {
            display: inline-block;
            background: rgba(24, 22, 18, 0.72);
            color: #f5f2e8 !important;
            border: 1px solid rgba(255, 255, 255, 0.25);
            border-radius: 999px;
            padding: 0.62rem 1.4rem;
            font-weight: 600;
            font-size: 0.95rem;
        }
        .stMarkdown .agro-hero .agro-hero-brand {
            display: inline-flex;
            align-items: center;
            justify-content: center;
            gap: 0.55rem;
            font-family: 'Fraunces', 'Noto Sans Kannada', Georgia, serif;
            font-size: clamp(1.55rem, 2.8vw, 2.2rem);
            font-weight: 700;
            color: #ffffff !important;
            margin-bottom: 0.35rem;
        }
        .stMarkdown .agro-hero .agro-hero-pill {
            display: inline-block;
            background: rgba(24, 22, 18, 0.72);
            backdrop-filter: blur(8px);
            border: 1px solid rgba(255, 255, 255, 0.16);
            color: #ebe7dc !important;
            padding: 0.4rem 1.15rem;
            border-radius: 999px;
            font-size: 0.82rem;
            font-weight: 500;
            letter-spacing: 0.02em;
            margin: 0.5rem auto 1.1rem auto;
        }
        .agro-hero .agro-hero-title,
        [data-testid="stMarkdownContainer"] .agro-hero .agro-hero-title {
            font-family: 'Fraunces', 'Noto Sans Kannada', Georgia, serif;
            font-weight: 700;
            color: #ffffff !important;
            font-size: clamp(2.1rem, 4.3vw, 3.4rem);
            margin: 0 auto 0.75rem auto !important;
            max-width: 17ch;
            line-height: 1.1;
            text-align: center !important;
            text-shadow: 0 6px 26px rgba(0, 0, 0, 0.75);
        }
        .stMarkdown .agro-hero .agro-hero-tagline {
            font-size: clamp(0.85rem, 1.3vw, 1rem);
            font-weight: 700;
            letter-spacing: 0.12em;
            text-transform: uppercase;
            color: #7ee797 !important;
            margin-bottom: 0.65rem;
            text-align: center !important;
        }
        .stMarkdown .agro-hero .agro-hero-copy {
            max-width: 60ch;
            margin: 0 auto 1.15rem auto !important;
            text-align: center !important;
            color: #ece8dd !important;
            text-shadow: 0 2px 14px rgba(0, 0, 0, 0.78);
            font-size: 1.02rem;
            line-height: 1.64;
        }
        .stMarkdown .agro-hero .agro-hero-checks {
            display: flex;
            justify-content: center;
            flex-wrap: wrap;
            gap: 1.1rem;
            font-size: 0.85rem;
            color: #d9dfd3 !important;
            margin-top: 0.5rem;
        }
        .stMarkdown .agro-hero .agro-hero-checks span {
            color: #d9dfd3 !important;
        }
        [data-testid="stProgress"] > div > div > div > div {
            background: linear-gradient(90deg, #2b6e3f, #3b8d55) !important;
        }
        .agro-badge-healthy {
            display: inline-block;
            background: #e5f2e7;
            color: #1d5a32 !important;
            border: 1px solid #b4d8ba;
            padding: 0.3rem 0.85rem;
            border-radius: 999px;
            font-size: 0.82rem;
            font-weight: 700;
        }
        .agro-badge-warn {
            display: inline-block;
            background: #f3e4cd;
            color: #8d5a2b !important;
            border: 1px solid #e6cfa9;
            padding: 0.3rem 0.85rem;
            border-radius: 999px;
            font-size: 0.82rem;
            font-weight: 700;
        }
        [data-testid="stMetric"] {
            background: #faf8f2 !important;
            color: #162418 !important;
            border: 1px solid #ded6c3;
            border-radius: 18px;
            padding: 0.95rem 1.05rem;
            box-shadow: 0 8px 20px -14px rgba(24, 34, 24, 0.12);
        }
        [data-testid="stMetric"] [data-testid="stMetricLabel"] * {
            color: #556153 !important;
        }
        [data-testid="stMetric"] [data-testid="stMetricValue"] * {
            color: #162418 !important;
        }
        [data-testid="stFileUploaderDropzone"] {
            background: #faf8f2 !important;
            color: #182218 !important;
            border: 1.5px dashed #3b8d55 !important;
            border-radius: 18px !important;
            padding: 1.05rem !important;
        }
        [data-testid="stFileUploaderDropzone"] span,
        [data-testid="stFileUploaderDropzone"] div,
        [data-testid="stFileUploaderDropzoneInstructions"] span {
            color: #162418 !important;
        }
        [data-testid="stFileUploaderDropzone"] small {
            color: #556153 !important;
        }
        [data-testid="stFileUploaderDropzone"] button {
            background: #2b6e3f !important;
            border: 0 !important;
            border-radius: 999px !important;
            font-weight: 700 !important;
        }
        [data-testid="stFileUploaderDropzone"] button,
        [data-testid="stFileUploaderDropzone"] button * {
            color: #ffffff !important;
        }
        [data-testid="stFileUploaderDropzone"] button:hover {
            background: #3b8d55 !important;
        }
        [data-testid="stFileUploaderFile"],
        [data-testid="stFileUploaderFile"] * {
            color: #182218 !important;
        }
        /* Main canvas warm cream secondary pills vs forest-green primary pills */
        .stButton > button:not([kind="primary"]),
        button[data-testid="stBaseButton-secondary"] {
            background: #faf8f2 !important;
            border-radius: 999px !important;
            font-weight: 600 !important;
            min-height: 44px;
            border: 1px solid #d2c8b2 !important;
            box-shadow: 0 4px 12px -8px rgba(24, 34, 24, 0.16);
            transition: transform 0.18s ease, box-shadow 0.18s ease, border-color 0.18s ease;
        }
        .stButton > button:not([kind="primary"]),
        .stButton > button:not([kind="primary"]) *,
        button[data-testid="stBaseButton-secondary"],
        button[data-testid="stBaseButton-secondary"] * {
            color: #1f3524 !important;
        }
        .stButton > button:not([kind="primary"]):hover,
        button[data-testid="stBaseButton-secondary"]:hover {
            transform: translateY(-1px);
            background: #f0ece0 !important;
            border-color: #2d7a47 !important;
        }
        .stButton > button[kind="primary"],
        button[data-testid="stBaseButton-primary"],
        [data-testid="stFormSubmitButton"] button {
            background: linear-gradient(135deg, #2b6e3f 0%, #3b8d55 100%) !important;
            border: 1px solid #2b6e3f !important;
            border-radius: 999px !important;
            font-weight: 700 !important;
            padding: 0.58rem 1.4rem;
            min-height: 44px;
            box-shadow: 0 10px 22px -12px rgba(43, 110, 63, 0.55);
            transition: transform 0.18s ease, box-shadow 0.18s ease;
        }
        .stButton > button[kind="primary"],
        .stButton > button[kind="primary"] *,
        button[data-testid="stBaseButton-primary"],
        button[data-testid="stBaseButton-primary"] *,
        [data-testid="stFormSubmitButton"] button,
        [data-testid="stFormSubmitButton"] button * {
            color: #ffffff !important;
        }
        .stButton > button[kind="primary"]:hover,
        button[data-testid="stBaseButton-primary"]:hover,
        [data-testid="stFormSubmitButton"] button:hover {
            transform: translateY(-1px);
            background: linear-gradient(135deg, #327e49 0%, #44a162 100%) !important;
            box-shadow: 0 14px 28px -12px rgba(43, 110, 63, 0.65);
        }
        .stButton > button:disabled,
        .stButton > button[disabled],
        [data-testid="stFormSubmitButton"] button:disabled {
            background: #e4ddd0 !important;
            border: 1px solid #d0c7b4 !important;
            opacity: 1 !important;
            box-shadow: none !important;
            cursor: not-allowed !important;
        }
        .stButton > button:disabled *,
        .stButton > button[disabled] *,
        [data-testid="stFormSubmitButton"] button:disabled * {
            color: #6b675c !important;
        }
        /* Nav bar & CTA utilities */
        .agro-traffic-card {
            background: #faf8f2;
            border: 1.5px solid #ded6c3;
            border-radius: 20px;
            padding: 1.1rem 1.25rem;
            margin: 0.75rem 0 1rem 0;
            box-shadow: 0 10px 24px -16px rgba(24, 34, 24, 0.16);
            display: flex;
            align-items: center;
            gap: 1.15rem;
            flex-wrap: wrap;
        }
        .agro-traffic-card.agro-traffic-green {
            background: linear-gradient(135deg, #eef8f0, #f7fbf7);
            border-color: #93cfa2;
        }
        .agro-traffic-card.agro-traffic-yellow {
            background: linear-gradient(135deg, #fff9ea, #fcfaf2);
            border-color: #e8c76b;
        }
        .agro-traffic-card.agro-traffic-red {
            background: linear-gradient(135deg, #fef1f1, #fdf8f6);
            border-color: #e9a3a3;
        }
        .agro-traffic-housing {
            background: #14120f;
            border: 1px solid rgba(255, 255, 255, 0.14);
            border-radius: 18px;
            padding: 0.65rem 0.75rem;
            display: inline-flex;
            gap: 0.6rem;
            align-items: center;
        }
        .agro-lamp {
            width: 28px;
            height: 28px;
            border-radius: 999px;
            display: inline-block;
            border: 2px solid rgba(255, 255, 255, 0.22);
        }
        .agro-traffic-pill {
            display: inline-block;
            border-radius: 999px;
            padding: 0.22rem 0.75rem;
            font-size: 0.76rem;
            font-weight: 800;
            letter-spacing: 0.04em;
            margin-bottom: 0.35rem;
        }
        .agro-traffic-pill-green { background: #dcfce7; color: #166534 !important; border: 1px solid #86efac; }
        .agro-traffic-pill-yellow { background: #fef3c7; color: #92400e !important; border: 1px solid #fcd34d; }
        .agro-traffic-pill-red { background: #fee2e2; color: #991b1b !important; border: 1px solid #fca5a5; }
        .agro-traffic-split {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
            gap: 0.7rem;
            margin-top: 0.65rem;
        }
        .agro-traffic-box {
            background: rgba(255, 255, 255, 0.78);
            border: 1px solid #ded6c3;
            border-radius: 12px;
            padding: 0.65rem 0.85rem;
            font-size: 0.86rem;
            color: #243023 !important;
        }
        .agro-lamp-red.is-dim { background: rgba(220, 38, 38, 0.24); }
        .agro-lamp-yellow.is-dim { background: rgba(245, 158, 11, 0.24); }
        .agro-lamp-green.is-dim { background: rgba(22, 163, 74, 0.24); }
        .agro-lamp-red.is-lit {
            background: #ef4444;
            box-shadow: 0 0 14px rgba(239, 68, 68, 0.85);
            border-color: #fee2e2;
        }
        .agro-lamp-yellow.is-lit {
            background: #f59e0b;
            box-shadow: 0 0 14px rgba(245, 158, 11, 0.85);
            border-color: #fef3c7;
        }
        .agro-lamp-green.is-lit {
            background: #22c55e;
            box-shadow: 0 0 14px rgba(34, 197, 94, 0.85);
            border-color: #dcfce7;
        }
        .agro-traffic-title {
            font-weight: 800;
            font-size: 1.02rem;
            color: #162418 !important;
            margin-bottom: 0.2rem;
        }
        .agro-traffic-action {
            color: #2c382b !important;
            font-size: 0.93rem;
            line-height: 1.45;
        }
        .agro-traffic-reasons {
            margin-top: 0.35rem;
            font-size: 0.86rem;
            color: #556153 !important;
        }
        /* Dark Soil Footer Banner (matching Image 6) */
        .agro-footer {
            margin: 2rem 0 0 0;
            border-radius: 0;
            overflow: hidden;
            border-top: 3px solid #2d7a47;
            padding: 1.8rem clamp(1.2rem, 3vw, 2.8rem);
            background-size: cover;
            background-position: center;
            color: #f5f2e8 !important;
            display: flex;
            justify-content: space-between;
            align-items: center;
            flex-wrap: wrap;
            gap: 1.2rem;
            box-shadow: 0 18px 36px -22px rgba(0, 0, 0, 0.72);
        }
        .agro-footer-brand {
            font-family: 'Fraunces', 'Noto Sans Kannada', Georgia, serif;
            font-size: 1.25rem;
            font-weight: 700;
            color: #ffffff !important;
            margin-bottom: 0.3rem;
        }
        .agro-footer-copy {
            font-size: 0.85rem;
            color: #d6dfd2 !important;
            max-width: 44ch;
            line-height: 1.5;
        }
        .agro-footer-note {
            font-size: 0.8rem;
            color: #c4cbbd !important;
            max-width: 46ch;
            line-height: 1.5;
            text-align: right;
        }
        /* Farmer-friendly Today's Weather Card (low-literacy clear icons & colors) */
        .agro-today-card {
            border-radius: 22px;
            padding: 1.35rem 1.45rem;
            margin: 0.85rem 0 0.75rem 0;
            border: 2px solid #c2dec6;
            display: flex;
            align-items: center;
            gap: 1.15rem;
            flex-wrap: wrap;
            box-shadow: 0 12px 28px -18px rgba(24, 34, 24, 0.20);
        }
        .agro-today-card.tone-good { background: #eaf6ec; border-color: #3b8d55; }
        .agro-today-card.tone-rain { background: #e8f1fb; border-color: #3b82f6; }
        .agro-today-card.tone-hot { background: #fef4e4; border-color: #d97706; }
        .agro-today-card.tone-wind { background: #f2efe4; border-color: #8d7b5b; }
        .agro-today-card.tone-unavailable { background: #faf8f2; border-color: #d2c8b2; }
        .agro-today-icon {
            font-size: 3.2rem;
            line-height: 1;
            flex-shrink: 0;
        }
        .agro-today-temp {
            font-family: 'Fraunces', 'Noto Sans Kannada', Georgia, serif;
            font-size: 2rem;
            font-weight: 800;
            color: #162418 !important;
            line-height: 1.1;
        }
        .agro-today-head {
            font-family: 'Fraunces', 'Noto Sans Kannada', Georgia, serif;
            font-size: 1.35rem;
            font-weight: 700;
            color: #162418 !important;
            margin: 0.15rem 0 0.25rem 0;
        }
        .agro-today-sug {
            font-size: 1rem;
            font-weight: 600;
            color: #1f3524 !important;
            line-height: 1.45;
        }
        @media (max-width: 768px) {
            .main .block-container {
                padding-top: 1rem;
                padding-left: 0.85rem;
                padding-right: 0.85rem;
            }
            .agro-card {
                padding: 1.1rem 1.1rem;
                border-radius: 18px;
            }
            .agro-hero {
                border-radius: 20px;
                padding: 1.45rem 1.2rem;
            }
            [data-testid="stHorizontalBlock"] {
                flex-wrap: wrap !important;
                gap: 0.75rem !important;
            }
            [data-testid="stHorizontalBlock"] > div[data-testid="stColumn"] {
                min-width: min(100%, 260px) !important;
            }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def init_session_state() -> None:
    defaults = {
        "active_page": "home",
        "language": "en",
        "mobile_nav_open": False,
        "latest_scan": None,
        "latest_image_bytes": None,
        "scan_history": [],
        "tracked_fields": [],
        "guide_messages": [],
        "voice_chat_history": [],
        "agroinvisible_latest": None,
        "agroinvisible_img1": None,
        "agroinvisible_img2": None,
        "agroinvisible_history": [],
        "agrosignal_latest": None,
        "agrosignal_img_bytes": None,
        "agrosignal_disease_pred": "",
        "agrosignal_compare": None,
        "latest_weather": None,
        "weather_query_location": "",
        "weather_loc_error": "",
        "selected_karnataka_district": "Mandya",
        "ka_districts_overview": None,
        "home_kaggle_lib_search_saved": "",
        "wf_ov_search_saved": "",
        "supplies_results": None,
        "supplies_coords": None,
        "supplies_location_label": "",
        "supplies_loc_error": "",
        "supplies_district_saved": "Mandya",
        "supplies_town_saved": "",
        "supplies_product_saved": "",
        "supplies_radius_saved": 30,
        "treat_flow_scan_sig": "",
        "treat_flow_confirmed": False,
        "treat_flow_confirmed_crop": "",
        "treat_flow_confirmed_loc": "",
        "treat_flow_confirmed_coords": None,
        "treat_flow_gps_coords": None,
        "treat_flow_gps_label": "",
        "treat_flow_loc_err": "",
        "treat_flow_shops_res": None,
        "ci_quick_obs": "",
        "scan_uploader_nonce": 0,
        "scan_input_mode": "upload",
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val

    # Handle browser GPS / voice query params cleanly for Weather & Fields, Farm Supplies, or Scan Treatment Flow
    try:
        qp = st.query_params
        qp_page = str(qp.get("page") or "").strip()
        if qp_page in {"tracker", "supplies", "scan"}:
            st.session_state["active_page"] = qp_page
        loc_err = str(qp.get("loc_err") or "").strip()
        gps_lat = str(qp.get("gps_lat") or "").strip()
        gps_lon = str(qp.get("gps_lon") or "").strip()
        spoken_loc = str(qp.get("spoken_loc") or "").strip()
        target_loc = f"{gps_lat},{gps_lon}" if (gps_lat and gps_lon) else spoken_loc

        if target_loc and qp_page == "scan":
            from weather_checkin import _parse_lat_lon, geocode_location

            st.session_state["active_page"] = "scan"
            st.session_state["treat_flow_loc_err"] = ""
            coords = _parse_lat_lon(target_loc)
            if coords is not None:
                st.session_state["treat_flow_gps_coords"] = coords
                st.session_state["treat_flow_gps_label"] = f"Phone GPS ({coords[0]:.3f}, {coords[1]:.3f})"
            else:
                geo = geocode_location(f"{target_loc}, Karnataka, India")
                if geo.get("ok") and geo.get("candidates"):
                    top = geo["candidates"][0]
                    st.session_state["treat_flow_gps_coords"] = (top["latitude"], top["longitude"])
                    st.session_state["treat_flow_gps_label"] = top["label"]
            qp.clear()
        elif target_loc and qp_page == "supplies":
            from farm_supplies import find_nearby_farm_shops
            from weather_checkin import _parse_lat_lon, geocode_location

            st.session_state["active_page"] = "supplies"
            st.session_state["supplies_loc_error"] = ""
            coords = _parse_lat_lon(target_loc)
            lang_now = st.session_state.get("language", "en")
            prod_q = st.session_state.get("supplies_product_saved", "")
            rad_km = int(st.session_state.get("supplies_radius_saved", 30))
            if coords is not None:
                lbl = f"Phone GPS ({coords[0]:.3f}, {coords[1]:.3f})"
                st.session_state["supplies_coords"] = coords
                st.session_state["supplies_location_label"] = lbl
                st.session_state["supplies_results"] = find_nearby_farm_shops(
                    coords[0], coords[1], location_label=lbl, radius_km=rad_km, product_query=prod_q, language=lang_now
                )
            else:
                st.session_state["supplies_town_saved"] = target_loc
                geo = geocode_location(f"{target_loc}, Karnataka, India")
                if geo.get("ok") and geo.get("candidates"):
                    top = geo["candidates"][0]
                    st.session_state["supplies_coords"] = (top["latitude"], top["longitude"])
                    st.session_state["supplies_location_label"] = top["label"]
                    st.session_state["supplies_results"] = find_nearby_farm_shops(
                        top["latitude"], top["longitude"], location_label=top["label"], radius_km=rad_km, product_query=prod_q, language=lang_now
                    )
            qp.clear()
        elif target_loc:
            from weather_checkin import fetch_weather_and_forecast

            st.session_state["active_page"] = "tracker"
            st.session_state["weather_loc_error"] = ""
            st.session_state["weather_query_location"] = target_loc
            st.session_state["latest_weather"] = fetch_weather_and_forecast(
                target_loc,
                language=st.session_state.get("language", "en"),
            )
            qp.clear()
        elif loc_err in {"gps_denied", "gps_timeout", "gps_unavailable"}:
            if qp_page == "supplies":
                st.session_state["active_page"] = "supplies"
                st.session_state["supplies_loc_error"] = loc_err
            elif qp_page == "scan":
                st.session_state["active_page"] = "scan"
                st.session_state["treat_flow_loc_err"] = loc_err
            else:
                st.session_state["active_page"] = "tracker"
                st.session_state["weather_loc_error"] = loc_err
            qp.clear()
    except Exception:
        pass


def go_to(page_key: str) -> None:
    st.session_state["active_page"] = page_key
    st.session_state["mobile_nav_open"] = False


def render_top_navigation(lang: str) -> None:
    """Renders AgroScan AI's sleek full-width dark-soil top navigation bar without any left sidebar."""
    is_kn = lang == "kn"
    active_page = st.session_state["active_page"]

    top_items = [
        ("scan", "Scanner", "ಸ್ಕ್ಯಾನರ್"),
        ("traffic", "AgroTraffic", "ಟ್ರಾಫಿಕ್"),
        ("signal", "AgroSignal", "ಸಿಗ್ನಲ್"),
        ("invisible", "Invisible", "ಅಗೋಚರ"),
        ("tracker", "Weather & Fields", "ಹವಾಮಾನ & ಜಮೀನು"),
        ("supplies", "Supplies", "ಅಂಗಡಿಗಳು"),
        ("guide", "Guide", "ಸಹಾಯಕ"),
        ("history", "History", "ಇತಿಹಾಸ"),
        ("voice", "Voice", "ಧ್ವನಿ"),
        ("learn", "Learn", "ಕಲಿಯಿರಿ"),
    ]

    with st.container(key="agro_topnav"):
        cols = st.columns([1.28, 0.72, 0.85, 0.82, 0.74, 1.12, 0.74, 0.68, 0.78, 0.66, 0.66, 0.84, 1.02])
        with cols[0]:
            if st.button("🌿 AgroScan AI", key="top_nav_home", use_container_width=True):
                go_to("home")
                st.rerun()

        for idx, (page_id, lbl_en, lbl_kn) in enumerate(top_items, start=1):
            label = lbl_kn if is_kn else lbl_en
            if page_id == "history" and st.session_state.get("scan_history"):
                label = f"{label} ({len(st.session_state['scan_history'])})"
            wrap_key = f"top_nav_active_{page_id}" if active_page == page_id else f"top_nav_idle_{page_id}"
            with cols[idx]:
                with st.container(key=wrap_key):
                    if st.button(label, key=f"top_nav_{page_id}", use_container_width=True):
                        go_to(page_id)
                        st.rerun()

        with cols[11]:
            lang_btn_lbl = "🌐 English" if is_kn else "🌐 ಕನ್ನಡ"
            if st.button(lang_btn_lbl, key="top_lang_toggle", use_container_width=True):
                st.session_state["language"] = "en" if is_kn else "kn"
                st.rerun()

        with cols[12]:
            cta_lbl = "ಸ್ಕ್ಯಾನ್ ಮಾಡಿ" if is_kn else "Scan a Plant"
            if st.button(cta_lbl, key="top_cta_scan", type="primary", use_container_width=True):
                go_to("scan")
                st.rerun()


def render_home_page(lang: str) -> None:
    is_kn = lang == "kn"
    hero_b64 = _image_to_base64(HERO_IMAGE_PATH)
    bg_css = (
        f"background-image: linear-gradient(180deg, rgba(16, 14, 11, 0.62) 0%, rgba(16, 14, 11, 0.52) 50%, rgba(16, 14, 11, 0.72) 100%), url('data:image/jpeg;base64,{hero_b64}');"
        if hero_b64
        else "background: linear-gradient(135deg, #151310, #1c1914);"
    )

    eyebrow = (
        "ಸಸ್ಯ ಸ್ಕ್ಯಾನರ್ · ಹವಾಮಾನ ಮತ್ತು ಜಮೀನು · ಕೃಷಿ ಸಹಾಯಕ · ಸ್ಕ್ಯಾನ್ ಇತಿಹಾಸ · ಧ್ವನಿ ಸಹಾಯಕ"
        if is_kn
        else "Plant Scanner · Weather & Field Check-In · Crop Guide · Scan History · Voice Assistant"
    )
    headline = (
        "ಬೆಳೆ ರೋಗಗಳನ್ನು ಬೇಗನೇ ಗುರುತಿಸಿ. ವಿಶ್ವಾಸದಿಂದ ಬೆಳೆಯಿರಿ."
        if is_kn
        else "Spot plant diseases early. Grow with confidence."
    )
    tagline = "SMART FARMING, HEALTHY CROPS." if not is_kn else "ಸ್ಮಾರ್ಟ್ ಕೃಷಿ, ಆರೋಗ್ಯಕರ ಬೆಳೆಗಳು."
    welcome_msg = (
        "AgroScan AI ಎಲೆಯ ಫೋಟೋದಿಂದ ಕಲೆ, ಒತ್ತಡ ಮತ್ತು ಶಿಲೀಂಧ್ರದ ಲಕ್ಷಣಗಳನ್ನು ಪರಿಶೀಲಿಸುತ್ತದೆ — ಹವಾಮಾನ ತಪಾಸಣೆ, AgroGuide AI ಮತ್ತು ಕನ್ನಡ ಧ್ವನಿ ಸಹಾಯಕದೊಂದಿಗೆ ರೈತರಿಗೆ ನೆರವಾಗುತ್ತದೆ."
        if is_kn
        else "AgroScan AI examines close-up leaf photos for visible spots, stress, or fungal growth—connecting farmers and gardeners with Field Weather checks, Crop Guides, and bilingual Kannada & English voice guidance."
    )
    check1 = "✓ ಲೈವ್ ಕ್ಯಾಮೆರಾ ಅಥವಾ ಫೋಟೋ ಅಪ್‌ಲೋಡ್" if is_kn else "✓ Live camera scan or photo upload"
    check2 = "✓ ಪರಿಶೀಲಿಸಿದ ಕೃಷಿ ಮಾರ್ಗದರ್ಶಿ ಮತ್ತು ಹವಾಮಾನ ತಪಾಸಣೆ" if is_kn else "✓ Verified Crop Guide & Weather Field Check-In"
    check3 = "✓ ಪ್ರಾಮಾಣಿಕ ದೃಶ್ಯ ಅಂದಾಜು, ಊಹಾಪೋಹವಲ್ಲ" if is_kn else "✓ Honest visual estimates, never guesswork"

    st.markdown(
        f"""
        <div class="agro-hero" style="{bg_css}">
            <div class="agro-hero-brand">🌿 AgroScan AI</div>
            <div class="agro-hero-tagline">{tagline}</div>
            <div><span class="agro-hero-pill">{eyebrow}</span></div>
            <div class="agro-hero-title" role="heading" aria-level="1">{headline}</div>
            <p class="agro-hero-copy">{welcome_msg}</p>
            <div class="agro-hero-checks">
                <span>{check1}</span>
                <span>{check2}</span>
                <span>{check3}</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    with st.container(key="agro_page_body_home"):
        cta_col1, cta_col2, cta_col3 = st.columns(3)
        if cta_col1.button(
            "ಪ್ರಾರಂಭಿಸಿ (Get Started)" if is_kn else "🚀 Get Started — Scan a Leaf",
            type="primary",
            use_container_width=True,
            key="home_get_started",
        ):
            go_to("scan")
            st.rerun()

        if cta_col2.button(
            "💬 AgroGuide AI ತೆರೆಯಿರಿ" if is_kn else "💬 Open AgroGuide AI",
            use_container_width=True,
            key="home_open_guide",
        ):
            go_to("guide")
            st.rerun()

        if cta_col3.button(
            "🎙️ ಕನ್ನಡ ಧ್ವನಿ ಸಹಾಯಕ" if is_kn else "🎙️ Kannada Voice Assistant",
            use_container_width=True,
            key="home_open_voice",
        ):
            go_to("voice")
            st.rerun()

        c1, c2 = st.columns(2)
        with c1:
            st.markdown(
                f"""
                <div class="agro-card">
                    <h3>🔍 {'AgroScan AI — ಸಸ್ಯ ಎಲೆ ರೋಗ ಪತ್ತೆ' if is_kn else 'AgroScan AI — Plant Disease Detection'}</h3>
                    <p>{'ನಮ್ಮ ತರಬೇತಿ ಪಡೆದ ResNet-34 ಮಾದರಿಯು ಎಲೆಯ ಫೋಟೋವನ್ನು ಪರಿಶೀಲಿಸಿ ಸಂಭಾವ್ಯ ರೋಗ, ವಿಶ್ವಾಸಾರ್ಹತೆ ಅಂದಾಜು, ರೋಗದ ಮಾಹಿತಿ ಮತ್ತು ಸುರಕ್ಷಿತ ತಡೆಗಟ್ಟುವಿಕೆ ಸಲಹೆಗಳನ್ನು ನೀಡುತ್ತದೆ.' if is_kn else 'Uses the existing trained PyTorch ResNet-34 plant disease model (39 PlantVillage classes) to predict possible diseases, show confidence scores, explain visible signs, and share safe prevention steps.'}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )

        with c2:
            st.markdown(
                f"""
                <div class="agro-card">
                    <h3>💬 {'AgroGuide AI & ಕನ್ನಡ ಧ್ವನಿ ಸಹಾಯಕ' if is_kn else 'AgroGuide AI & Kannada Voice Assistant'}</h3>
                    <p>{'ನಿಮ್ಮ ಸ್ಕ್ಯಾನ್ ಫಲಿತಾಂಶಗಳನ್ನು ನೇರವಾಗಿ AgroGuide AI ಗೆ ಸಂಪರ್ಕಿಸಲಾಗಿದೆ. ಕನ್ನಡ ಅಥವಾ ಇಂಗ್ಲಿಷ್‌ನಲ್ಲಿ ಟೈಪ್ ಮಾಡಿ ಅಥವಾ ಮೈಕ್ರೊಫೋನ್ ಮೂಲಕ ಕೇಳಿ ಸುರಕ್ಷಿತ ಕೃಷಿ ಸಲಹೆ ಪಡೆಯಿರಿ.' if is_kn else 'Connected directly to your scan results. Chat in English or Kannada, ask questions using the built-in Kannada microphone voice assistant, and get farmer-friendly advice.'}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )

        st.markdown(f"<span class='agro-sage-pill'>{'HOW IT WORKS' if not is_kn else 'ಕಾರ್ಯವಿಧಾನ'}</span>", unsafe_allow_html=True)
        st.subheader(
            "ಎಲೆಯ ಫೋಟೋದಿಂದ ಸ್ಪಷ್ಟ ಮುಂದಿನ ಹಂತಗಳಿಗೆ ಕೇವಲ ಮೂರು ಸರಳ ಹೆಜ್ಜೆಗಳು"
            if is_kn
            else "From leaf photo to clear next steps in three simple steps"
        )
        st.caption(
            "ರೈತರು ಮತ್ತು ತೋಟಗಾರರಿಗಾಗಿ ಸರಳ ವಿನ್ಯಾಸ — ಯಾವುದೇ ಸಂಕೀರ್ಣ ಪದಗಳಿಲ್ಲ."
            if is_kn
            else "Designed for busy farmers and home growers — no plant-science jargon required."
        )
        s1, s2, s3 = st.columns(3)
        steps_data = (
            [
                ("📷", "STEP 01", "ಎಲೆಯ ಫೋಟೋ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ", "ಬಾಧಿತ ಎಲೆಯ ಮೇಲ್ಮೈ ಕಾಣುವಂತೆ ಹಗಲು ಬೆಳಕಿನಲ್ಲಿ ಸ್ಪಷ್ಟ ಹತ್ತಿರದ ಫೋಟೋ ತೆಗೆಯಿರಿ.", "ಅತ್ಯುತ್ತಮ ಫಲಿತಾಂಶ: ನೆರಳಿಲ್ಲದೆ 1–2 ಎಲೆಗಳು."),
                ("🔎", "STEP 02", "AI ರೋಗದ ಲಕ್ಷಣಗಳನ್ನು ಪರಿಶೀಲಿಸುತ್ತದೆ", "ತರಬೇತಿ ಪಡೆದ ಮಾದರಿಯು ಎಲೆಯ ಬಣ್ಣ, ಕಲೆಗಳು, ಹಳದಿ ಗುರುತು ಮತ್ತು ಶಿಲೀಂಧ್ರದ ಮಾದರಿಗಳನ್ನು ಪರಿಶೀಲಿಸುತ್ತದೆ.", "ಶಿಲೀಂಧ್ರ, ಬ್ಯಾಕ್ಟೀರಿಯಾ ಮತ್ತು ಒತ್ತಡದ ಸೂಚನೆಗಳು."),
                ("📋", "STEP 03", "ಸಂಭಾವ್ಯ ಫಲಿತಾಂಶ ಮತ್ತು ಮುಂದಿನ ಕ್ರಮಗಳು", "ವಿಶ್ವಾಸಾರ್ಹತೆ ಅಂದಾಜು, ಕಣ್ಣಿಗೆ ಕಾಣುವ ಲಕ್ಷಣಗಳು ಮತ್ತು ಸುರಕ್ಷಿತ ಆರೈಕೆ ಸಲಹೆಗಳನ್ನು ಪಡೆಯಿರಿ.", "ಅಗತ್ಯವಿದ್ದಾಗ ತಜ್ಞರ ನೆರವಿನ ಸಲಹೆಯೊಂದಿಗೆ."),
            ]
            if is_kn
            else [
                ("📷", "STEP 01", "Take or upload a photo of a plant leaf", "Snap a sharp close-up in natural daylight showing the affected leaf surface, then drag it in or select it from your device.", "Best results: focus on 1–2 leaves without harsh shadows."),
                ("🔎", "STEP 02", "AI checks for visible signs of disease", "The screening tool scans leaf color, spot shapes, yellowing halos, and powdery surface patches to flag patterns worth noting.", "Checks common fungal, bacterial, and care-stress cues."),
                ("📋", "STEP 03", "Review possible results and next steps", "Get an easy-to-read summary with estimated confidence, visible symptoms to verify in person, and practical care actions.", "Always paired with a reminder when expert help is wise."),
            ]
        )
        for col, (s_ico, s_tag, st_title, st_body, st_foot) in zip((s1, s2, s3), steps_data):
            col.markdown(
                f"""
                <div class="agro-step-card">
                    <div class="agro-step-head">
                        <span class="agro-step-icon">{s_ico}</span>
                        <span class="agro-peach-pill">{s_tag}</span>
                    </div>
                    <div class="agro-step-title">{st_title}</div>
                    <div class="agro-step-body">{st_body}</div>
                    <div class="agro-step-foot">{st_foot}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        st.markdown("---")
        render_kaggle_library_section(lang)


def render_kaggle_library_section(lang: str) -> None:
    """Render searchable Kaggle Plant Disease Library cards matching the reference 3x2 card UI."""
    from html import escape

    is_kn = lang == "kn"
    st.markdown(f"<span class='agro-sage-pill'>{'KAGGLE PLANT DISEASE LIBRARY' if not is_kn else 'ಕ್ಯಾಗಲ್ ಸಸ್ಯ ರೋಗ ಗ್ರಂಥಾಲಯ'}</span>", unsafe_allow_html=True)
    h_col, s_col = st.columns([1.6, 1])
    h_col.subheader("ಕ್ಯಾಗಲ್ ಸಸ್ಯ ರೋಗ ಗ್ರಂಥಾಲಯವನ್ನು ಹುಡುಕಿ" if is_kn else "Search the Kaggle plant disease library")
    h_col.caption(
        "ಡೌನ್‌ಲೋಡ್ ಮಾಡಿದ ಕ್ಯಾಗಲ್ ಡೇಟಾಸೆಟ್‌ಗಳಿಂದ ಬೆಳೆಗಳು, ರೋಗ ಲಕ್ಷಣಗಳು ಮತ್ತು ಸುರಕ್ಷಿತ ನಿಯಂತ್ರಣ ಕ್ರಮಗಳನ್ನು ಹುಡುಕಿ."
        if is_kn
        else "Look up crops, symptoms, and low-risk controls directly from the downloaded Kaggle datasets."
    )
    query = s_col.text_input(
        "Search disease library",
        value=st.session_state.get("home_kaggle_lib_search_saved", ""),
        label_visibility="collapsed",
        placeholder="Search e.g. Tomato, Rice, Blight, Rust...",
        key="home_kaggle_lib_search",
        on_change=_sync_persisted_state,
        args=("home_kaggle_lib_search", "home_kaggle_lib_search_saved"),
    )

    records = get_cached_kaggle_records()
    if query.strip():
        q_low = query.strip().lower()
        filtered = [
            r
            for r in records
            if q_low in f"{r.get('crop_type', '')} {r.get('disease_name', '')} {r.get('disease_category', '')} {r.get('symptoms', '')}".lower()
        ]
    else:
        filtered = records

    shown = filtered[:6]
    if not shown:
        st.info("No matching Kaggle disease records found for that search term." if not is_kn else "ಆ ಹುಡುಕಾಟಕ್ಕೆ ಯಾವುದೇ ದಾಖಲೆ ಕಂಡುಬಂದಿಲ್ಲ.")
        return

    for row_start in range(0, len(shown), 3):
        cols = st.columns(3)
        for idx, rec in enumerate(shown[row_start : row_start + 3]):
            cat = (rec.get("disease_category") or "DISEASE").upper()
            crop = rec.get("crop_type") or "Crop"
            dname = rec.get("disease_name") or "Condition"
            syms = (rec.get("symptoms") or "Check leaf pattern closely.").strip()
            bio = (rec.get("biological_control") or rec.get("advisory_note") or "Remove damaged foliage cleanly.").strip()
            prev = (rec.get("prevention_method") or "Maintain airflow & base watering.").strip()
            cols[idx].markdown(
                f"""
                <div class="agro-lib-card">
                    <div class="agro-lib-head">
                        <span class="agro-peach-pill">{escape(cat)}</span>
                        <span class="agro-lib-crop">{escape(crop)}</span>
                    </div>
                    <div class="agro-lib-title">{escape(dname)}</div>
                    <div class="agro-lib-line"><strong>Symptoms:</strong> {escape(syms)}</div>
                    <div class="agro-lib-line"><strong>Low-risk / Bio:</strong> {escape(bio)}</div>
                    <div class="agro-lib-line"><strong>Prevention:</strong> {escape(prev)}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )


def render_stress_fingerprint_section(
    fp_res: dict | None,
    lang: str,
    context_key: str = "latest_scan",
    disease_pred: str = "",
    default_plant_name: str = "",
    default_file_name: str = "leaf.jpg",
    scan_history: list[dict] | None = None,
    current_timestamp: str | None = None,
    compact_if_invalid: bool = False,
) -> None:
    """
    Shared AgroSignal AI – Plant Stress Fingerprint renderer used directly inside
    AgroScan AI's scan result screen, scan history cards, and AgroSignal tab.
    """
    if not fp_res:
        return

    is_kn = lang == "kn"
    is_history_card = str(context_key).startswith("hist_")
    try:
        from datetime import date

        from agrosignal import (
            CATEGORY_CHANGED,
            CATEGORY_IMPROVED,
            CATEGORY_SIMILAR,
            FEATURE_META,
            FEATURE_NAMES,
            compare_fingerprints,
            list_observations,
            save_observation,
        )
    except Exception as exc:
        st.caption(f"AgroSignal Plant Stress Fingerprint unavailable ({exc}).")
        return

    st.markdown("---")
    st.markdown(
        f"### 🧬 {'AgroSignal AI — ಸಸ್ಯ ಒತ್ತಡ ಫಿಂಗರ್‌ಪ್ರಿಂಟ್ (ಪ್ರಾಯೋಗಿಕ ದೃಶ್ಯ ಸೂಚಕಗಳು)' if is_kn else 'AgroSignal AI — Plant Stress Fingerprint (Experimental Visual Indicators)'}"
    )
    st.caption(
        "ಪ್ರಾಯೋಗಿಕ ದೃಶ್ಯ ಸೂಚಕಗಳು ಮಾತ್ರ: ಇವು ದೃಢೀಕೃತ ರೋಗನಿರ್ಣಯ ಅಥವಾ ಸಸ್ಯ ಶರೀರವಿಜ್ಞಾನದ ಅಳತೆಯಲ್ಲ. ಬೆಳಕು, ಕ್ಯಾಮೆರಾ, ಎಲೆಯ ಕೋನ, ಸಸ್ಯದ ಜಾತಿ ಮತ್ತು ಹಿನ್ನೆಲೆ ಈ ಮೌಲ್ಯಗಳನ್ನು ಬದಲಾಯಿಸಬಹುದು."
        if is_kn
        else "Experimental visual indicators only — not a disease diagnosis or direct plant physiology measurement. Lighting, camera white balance, leaf angle, plant species, and background can shift these values."
    )

    quality = fp_res.get("quality") or {}
    leaf_detected = bool(quality.get("leaf_detected", fp_res.get("status") == "ok"))
    blur_val = quality.get("blur_score", 0.0)
    light_status = quality.get("lighting_status", "unknown")
    cov_pct = (quality.get("leaf_coverage") or 0.0) * 100.0
    green_ref = quality.get("green_ratio")

    if fp_res.get("status") != "ok":
        st.warning(fp_res["message_kn"] if is_kn else fp_res["message_en"])
        with st.expander("🔬 " + ("ಹೆಚ್ಚಿನ ವಿವರಗಳು (ಚಿತ್ರದ ಗುಣಮಟ್ಟ)" if is_kn else "More details (Image Quality Check)"), expanded=False):
            q1, q2, q3 = st.columns(3)
            q1.metric("ಎಲೆ ಪತ್ತೆ / ವ್ಯಾಪ್ತಿ" if is_kn else "Leaf Detected / Coverage", f"{'Yes' if leaf_detected else 'No'} ({cov_pct:.1f}%)")
            q2.metric("ತೀಕ್ಷ್ಣತೆ (Blur Score)" if is_kn else "Sharpness (Blur Score)", f"{blur_val}")
            q3.metric("ಬೆಳಕಿನ ಸ್ಥಿತಿ" if is_kn else "Lighting Status", str(light_status).replace("_", " ").title())
        return

    feats = fp_res.get("features") or {}
    feature_icons = {
        "yellow_ratio": "🟡",
        "brown_ratio": "🟤",
        "spot_coverage": "🔍",
        "texture_variation": "🧩",
        "edge_irregularity": "🌿",
        "colour_variation": "🎨",
    }

    c_row = st.columns(3)
    for idx, name in enumerate(FEATURE_NAMES):
        meta = FEATURE_META[name]
        val = feats.get(name)
        pct_w = max(0, min(100, int(round(float(val) * 100)))) if isinstance(val, (int, float)) else 0
        disp = f"{pct_w:.1f}% ({val:.3f})" if isinstance(val, (int, float)) else "N/A"
        icon = feature_icons.get(name, "•")
        with c_row[idx % 3]:
            st.markdown(
                f"""
                <div class="agro-metric-bar-card">
                    <div class="agro-metric-bar-top">
                        <span class="agro-metric-bar-label">{icon} {meta['label_kn'] if is_kn else meta['label_en']}</span>
                        <span class="agro-metric-bar-val">{disp}</span>
                    </div>
                    <div class="agro-metric-track"><div class="agro-metric-fill" style="width:{pct_w}%;"></div></div>
                    <div class="agro-metric-desc">{meta['desc_kn'] if is_kn else meta['desc_en']}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    if not is_history_card:
        import pandas as pd
        import plotly.express as px
        import plotly.graph_objects as go

        labels = [FEATURE_META[n]["label_kn" if is_kn else "label_en"] for n in FEATURE_NAMES]
        values = [float(feats.get(n) or 0.0) for n in FEATURE_NAMES]
        df_bar = pd.DataFrame({"Visual Feature": labels, "Score (0–1)": values})
        fig_bar = px.bar(
            df_bar,
            x="Score (0–1)",
            y="Visual Feature",
            orientation="h",
            range_x=[0, 1],
            color_discrete_sequence=["#2b6e3f"],
            title="Visual Leaf Characteristics (0 = low, 1 = high)" if not is_kn else "ಎಲೆಯ ದೃಶ್ಯ ಲಕ್ಷಣಗಳ ಚಾರ್ಟ್ (0 = ಕಡಿಮೆ, 1 = ಹೆಚ್ಚು)",
        )
        fig_bar.update_layout(
            height=310,
            margin=dict(l=10, r=10, t=42, b=10),
            paper_bgcolor="#faf8f2",
            plot_bgcolor="#faf8f2",
            font=dict(color="#162418"),
            title_font=dict(color="#162418"),
        )
        fig_bar.update_xaxes(gridcolor="rgba(24,34,24,0.12)", tickfont=dict(color="#2c382b"), title_font=dict(color="#162418"))
        fig_bar.update_yaxes(tickfont=dict(color="#2c382b"), title_font=dict(color="#162418"))
        st.plotly_chart(fig_bar, use_container_width=True, key=f"asig_bar_{context_key}")

        with st.expander("🔬 " + ("ಹೆಚ್ಚಿನ ವಿವರಗಳು (ತಾಂತ್ರಿಕ ಫಿಂಗರ್‌ಪ್ರಿಂಟ್ ವೆಕ್ಟರ್ ಮತ್ತು ಗುಣಮಟ್ಟ)" if is_kn else "More details (Technical Fingerprint Vector, Radar & Quality Metrics)"), expanded=False):
            q1, q2, q3 = st.columns(3)
            q1.metric("ಎಲೆ ಪತ್ತೆ / ವ್ಯಾಪ್ತಿ" if is_kn else "Leaf Detected / Coverage", f"{'Yes' if leaf_detected else 'No'} ({cov_pct:.1f}%)")
            q2.metric("ತೀಕ್ಷ್ಣತೆ (Blur Score)" if is_kn else "Sharpness (Blur Score)", f"{blur_val}")
            q3.metric("ಬೆಳಕಿನ ಸ್ಥಿತಿ" if is_kn else "Lighting Status", str(light_status).replace("_", " ").title())
            if green_ref is not None:
                st.caption(
                    f"{'ಪತ್ತೆಯಾದ ಎಲೆಯಲ್ಲಿ ಹಸಿರು ಬಣ್ಣದ ಪಾಲು (ಸಂದರ್ಭ):' if is_kn else 'Detected leaf green-area reference:'} **{green_ref:.3f}** · "
                    f"{'ಆವೃತ್ತಿ:' if is_kn else 'Feature version:'} `{fp_res.get('feature_version', '1.0')}` · `{fp_res.get('backend', '')}`"
                )
            st.write("**Digital Fingerprint Vector:**", f"`{fp_res.get('vector', [])}`")
            fig_radar = go.Figure(
                data=[
                    go.Scatterpolar(
                        r=values + [values[0]],
                        theta=labels + [labels[0]],
                        fill="toself",
                        line=dict(color="#2d6636", width=2.5),
                        fillcolor="rgba(63, 132, 73, 0.25)",
                        name="Fingerprint",
                    )
                ]
            )
            fig_radar.update_layout(
                polar=dict(
                    bgcolor="#faf8f2",
                    radialaxis=dict(visible=True, range=[0, 1], gridcolor="rgba(24,34,24,0.14)", tickfont=dict(color="#2c382b")),
                    angularaxis=dict(gridcolor="rgba(24,34,24,0.14)", tickfont=dict(color="#2c382b")),
                ),
                showlegend=False,
                height=320,
                margin=dict(l=35, r=35, t=42, b=20),
                paper_bgcolor="#faf8f2",
                font=dict(color="#162418"),
                title="Stress Fingerprint Radar" if not is_kn else "ಫಿಂಗರ್‌ಪ್ರಿಂಟ್ ರೇಡಾರ್ ಚಾರ್ಟ್",
                title_font=dict(color="#162418"),
            )
            st.plotly_chart(fig_radar, use_container_width=True, key=f"asig_radar_{context_key}")
            st.json(
                {
                    "featureVersion": fp_res.get("feature_version", "1.0"),
                    "status": "available",
                    "features": feats,
                    "vector": fp_res.get("vector", []),
                    "quality": quality,
                    "backend": fp_res.get("backend", ""),
                }
            )

    if is_history_card:
        return

    # ---- Compare against earlier scans of the SAME plant (session scan_history + SQLite) ----
    candidates: list[dict] = []
    for idx, item in enumerate(scan_history or []):
        if current_timestamp and item.get("timestamp") == current_timestamp:
            continue
        hist_fp = item.get("stress_fingerprint")
        if hist_fp and hist_fp.get("status") == "ok":
            candidates.append(
                {
                    "label": f"[Session Scan #{idx + 1}] {item.get('file_name', 'leaf')} · {item.get('plant_name', '')}",
                    "fp": hist_fp,
                }
            )

    sql_hist = list_observations(limit=15)
    if sql_hist.get("ok"):
        for rec in sql_hist.get("records") or []:
            candidates.append(
                {
                    "label": f"[Saved SQLite] {rec['plant_id']} · {rec['crop_name'] or 'Crop'} · {rec['image_date']}",
                    "fp": {"status": "ok", "features": rec["features"]},
                }
            )

    st.markdown(f"#### 🔄 {'ಇದೇ ಸಸ್ಯದ ಹಿಂದಿನ ಸ್ಕ್ಯಾನ್ ಜೊತೆ ಹೋಲಿಸಿ' if is_kn else 'Compare Over Time (Same Plant, Similar Photo Conditions)'}")
    if not candidates:
        st.info(
            "ಸಮಯದೊಂದಿಗೆ ಹೋಲಿಸಲು ಇದೇ ಸಸ್ಯದ ಕನಿಷ್ಠ ಎರಡು ಸ್ಪಷ್ಟ ಸ್ಕ್ಯಾನ್‌ಗಳು ಬೇಕಾಗುತ್ತವೆ. ಸಸ್ಯವನ್ನು ಮತ್ತೊಮ್ಮೆ ಸ್ಕ್ಯಾನ್ ಮಾಡಿ ಅಥವಾ ಕೆಳಗೆ ಉಳಿಸಿ."
            if is_kn
            else "Scan another photo of this same plant (or save this baseline below) to compare changes over time under similar lighting."
        )
    else:
        st.caption(
            "ಹೋಲಿಕೆಯು ಒಂದೇ ಸಸ್ಯದ ಮತ್ತು ಒಂದೇ ರೀತಿಯ ಬೆಳಕಿನ ಪರಿಸ್ಥಿತಿಯ ಫೋಟೋಗಳಿಗೆ ಮಾತ್ರ ಅರ್ಥಪೂರ್ಣವಾಗಿರುತ್ತದೆ."
            if is_kn
            else "Meaningful only when comparing two photos of the SAME plant captured under similar lighting and framing."
        )
        option_labels = [c["label"] for c in candidates]
        chosen_idx = st.selectbox(
            "ಹೋಲಿಸಲು ಹಿಂದಿನ ದಾಖಲೆಯನ್ನು ಆರಿಸಿ" if is_kn else "Select earlier scan of this same plant to compare",
            options=list(range(len(option_labels))),
            format_func=lambda i: option_labels[i],
            key=f"asig_cmp_select_{context_key}",
        )
        cmp = compare_fingerprints(candidates[chosen_idx]["fp"], fp_res)
        cat = cmp["category"]
        cat_disp = cmp["category_kn"] if is_kn else cat
        if cat == CATEGORY_SIMILAR:
            st.success(f"**{cat_disp}** — {cmp['summary_kn'] if is_kn else cmp['summary_en']}")
        elif cat == CATEGORY_CHANGED:
            st.error(f"**{cat_disp}** — {cmp['summary_kn'] if is_kn else cmp['summary_en']}")
        else:
            st.warning(f"**{cat_disp}** — {cmp['summary_kn'] if is_kn else cmp['summary_en']}")

        if cmp.get("comparable"):
            changed = cmp.get("changed_features") or []
            if changed:
                st.markdown("**" + ("ಗಮನಾರ್ಹವಾಗಿ ಬದಲಾದ ಲಕ್ಷಣಗಳು:" if is_kn else "Characteristics that changed noticeably:") + "**")
                for ch in changed:
                    lbl_ch = ch["label_kn"] if is_kn else ch["label_en"]
                    dir_ch = ch["direction_kn"] if is_kn else ch["direction_en"]
                    st.markdown(f"- **{lbl_ch}** {dir_ch} ({ch['previous']:.2f} → {ch['current']:.2f})")

            prev_feats = candidates[chosen_idx]["fp"].get("features") or {}
            with st.expander("🔬 " + ("ಹೆಚ್ಚಿನ ವಿವರಗಳು (ಹೋಲಿಕೆ ಅಂಕಿ-ಅಂಶ)" if is_kn else "More details (Previous vs. Current Numeric Table)"), expanded=False):
                import pandas as pd

                rows = [
                    {
                        "Feature": FEATURE_META[n]["label_kn" if is_kn else "label_en"],
                        "Earlier": prev_feats.get(n),
                        "This Scan": feats.get(n),
                        "Change (This - Earlier)": f"{cmp['deltas'][n]:+.3f}",
                    }
                    for n in FEATURE_NAMES
                ]
                st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

    # ---- Save to SQLite Plant History ----
    with st.expander("💾 " + ("ಸಸ್ಯದ ಇತಿಹಾಸಕ್ಕೆ (SQLite) ಉಳಿಸಿ" if is_kn else "Save Fingerprint to Plant History (SQLite)"), expanded=False):
        with st.form(f"asig_save_form_{context_key}"):
            s1, s2, s3 = st.columns(3)
            plant_id_in = s1.text_input(
                "ಸಸ್ಯದ ಗುರುತು (Plant ID)" if is_kn else "Plant Identifier",
                placeholder="e.g., NorthPlot-Tomato-01",
                key=f"asig_pid_{context_key}",
            )
            crop_name_in = s2.text_input(
                "ಬೆಳೆ ಹೆಸರು" if is_kn else "Crop Name",
                value=default_plant_name or "",
                placeholder="e.g., Tomato",
                key=f"asig_crop_{context_key}",
            )
            obs_date_in = s3.date_input(
                "ಚಿತ್ರದ ದಿನಾಂಕ" if is_kn else "Image Date",
                value=date.today(),
                key=f"asig_date_{context_key}",
            )
            save_clicked = st.form_submit_button(
                "SQLite ಗೆ ಉಳಿಸಿ (Save Observation)" if is_kn else "Save Observation to SQLite",
                type="primary",
            )

        if save_clicked:
            prev_lookup = list_observations(plant_id=plant_id_in, limit=1)
            save_res = save_observation(
                plant_id=plant_id_in,
                crop_name=crop_name_in,
                image_date=obs_date_in,
                fingerprint_result=fp_res,
                disease_prediction=disease_pred,
                file_name=default_file_name or "leaf.jpg",
            )
            if not save_res["ok"]:
                st.error(save_res["error"])
            else:
                st.success(f"Observation #{save_res['id']} saved for plant `{plant_id_in.strip()}`!")
                if prev_lookup.get("ok") and prev_lookup.get("records"):
                    prev_rec = prev_lookup["records"][0]
                    auto_cmp = compare_fingerprints({"status": "ok", "features": prev_rec["features"]}, fp_res)
                    st.info(
                        f"**Auto-compared with previous saved scan ({prev_rec['image_date']}):** "
                        f"**{auto_cmp['category']}** — {auto_cmp['summary_kn'] if is_kn else auto_cmp['summary_en']}"
                    )


def _match_crop_option(plant_name: str, options_en: list[str]) -> str:
    """Map model plant label cleanly into confirmed farmer crop dropdown."""
    raw = str(plant_name or "").strip().lower()
    if "tomato" in raw:
        return "Tomato"
    if "potato" in raw:
        return "Potato"
    if "bell" in raw or "capsicum" in raw:
        return "Pepper Bell"
    if "chilli" in raw or "chili" in raw:
        return "Chilli"
    if "grape" in raw:
        return "Grapes"
    if "apple" in raw:
        return "Apple"
    if "squash" in raw:
        return "Squash"
    if "orange" in raw or "citrus" in raw:
        return "Orange"
    if "corn" in raw or "maize" in raw:
        return "Maize / Corn"
    if "strawberry" in raw:
        return "Strawberry"
    if "peach" in raw:
        return "Peach"
    if "cherry" in raw:
        return "Cherry"
    for opt in options_en:
        if opt.lower() == raw:
            return opt
    return "Other / Not Listed"


def render_treatment_and_find_nearby_flow(result: dict, lang: str, card_key: str) -> None:
    """
    Guided farmer-friendly post-scan flow:
      1. Guard uncertain / healthy scans (no pesticide suggested).
      2. Require crop + Karnataka location confirmation before showing treatment details.
      3. Show verified Indian PPQS/CIB&RC + ICAR crop-target labels (with active ingredient,
         approved crop/target, PHI, PPE, and source link) OR exact 'No verified pesticide recommendation available'.
      4. Clearly separate treatment information from nearby real OpenStreetMap shop listings.
      5. Provide Kannada / English audio 'Listen' button.
    """
    from farm_supplies import (
        CONFIRMED_CROP_OPTIONS,
        ICAR_OFFICIAL_PORTAL_URL,
        PPQS_LIST_UPDATE_DATE,
        PPQS_MAJOR_USES_URL,
        build_treatment_and_nearby_spoken_text,
        find_nearby_farm_shops,
        get_verified_crop_treatment_guidance,
    )
    from weather_checkin import (
        KARNATAKA_DISTRICTS,
        build_location_helper_widget_html,
        build_weather_speech_widget_html,
        geocode_location,
        resolve_district_hq,
    )

    is_kn = lang == "kn"
    st.markdown("---")
    st.markdown(f"### 🩺 {'ಚಿಕಿತ್ಸೆ ಮತ್ತು ಹತ್ತಿರದ ಅಂಗಡಿಗಳು (Treatment & Find Nearby)' if is_kn else 'Treatment and Find Nearby'}")

    conf = result.get("confidence")
    is_uncertain = (
        (not result.get("is_clear_image"))
        or bool(result.get("is_uncertain"))
        or (conf is not None and int(conf) < 55)
        or str(result.get("status_tone") or "") == "uncertain"
    )
    is_healthy = str(result.get("status_tone") or "") == "healthy"

    # Guard 1: Uncertain or low-confidence scan -> NO pesticide suggested
    if is_uncertain:
        unc_guidance = get_verified_crop_treatment_guidance(
            result,
            confirmed_crop=str(result.get("plant_name") or ""),
            confirmed_location="",
            language=lang,
        )
        st.warning(f"⚠️ **{unc_guidance['headline']}**\n\n{unc_guidance['message']}")
        spoken_unc = build_treatment_and_nearby_spoken_text(unc_guidance, None, language=lang)
        components.html(
            build_weather_speech_widget_html(
                spoken_unc,
                language=lang,
                button_label="🔊 ಕೇಳಿ (Listen)" if is_kn else "🔊 Listen",
            ),
            height=68,
        )
        return

    # Guard 2: Healthy leaf -> NO pesticide needed
    if is_healthy:
        hl_guidance = get_verified_crop_treatment_guidance(
            result,
            confirmed_crop=str(result.get("plant_name") or ""),
            confirmed_location="",
            language=lang,
        )
        st.success(f"🟢 **{hl_guidance['headline']}**\n\n{hl_guidance['message']}")
        spoken_hl = build_treatment_and_nearby_spoken_text(hl_guidance, None, language=lang)
        components.html(
            build_weather_speech_widget_html(
                spoken_hl,
                language=lang,
                button_label="🔊 ಕೇಳಿ (Listen)" if is_kn else "🔊 Listen",
            ),
            height=68,
        )
        return

    # Reset flow cleanly when a brand-new scan is produced
    scan_sig = f"{result.get('timestamp', '')}|{result.get('file_name', '')}|{result.get('possible_disease', '')}"
    if st.session_state.get("treat_flow_scan_sig") != scan_sig:
        st.session_state["treat_flow_scan_sig"] = scan_sig
        st.session_state["treat_flow_confirmed"] = False
        st.session_state["treat_flow_confirmed_crop"] = ""
        st.session_state["treat_flow_confirmed_loc"] = ""
        st.session_state["treat_flow_confirmed_coords"] = None
        st.session_state["treat_flow_shops_res"] = None

    crop_keys = [c[0] for c in CONFIRMED_CROP_OPTIONS]
    crop_label_map = {c[0]: (c[1] if is_kn else c[0]) for c in CONFIRMED_CROP_OPTIONS}
    default_crop_opt = _match_crop_option(result.get("plant_name", ""), crop_keys)

    district_names = [d["district_en"] for d in KARNATAKA_DISTRICTS]
    dist_map = {d["district_en"]: d for d in KARNATAKA_DISTRICTS}
    def_dist = st.session_state.get("selected_karnataka_district", "Mandya")
    if def_dist not in dist_map:
        def_dist = "Mandya"

    st.info(
        "ಹಂತ 1: ಪರಿಶೀಲಿಸಿದ ಭಾರತೀಯ (PPQS/CIB&RC ಮತ್ತು ICAR) ಮಾರ್ಗದರ್ಶಿ ನೋಡುವ ಮೊದಲು ದಯವಿಟ್ಟು ನಿಮ್ಮ ಬೆಳೆ ಮತ್ತು ಸ್ಥಳವನ್ನು ದೃಢೀಕರಿಸಿ."
        if is_kn
        else "Step 1: Confirm your crop and Karnataka location before viewing verified Indian treatment guidance (PPQS/CIB&RC & ICAR)."
    )

    c_crop, c_dist, c_town = st.columns([1.2, 1.2, 1.0])
    chosen_crop_opt = c_crop.selectbox(
        "🌱 " + ("ನಿಮ್ಮ ಬೆಳೆ ದೃಢೀಕರಿಸಿ" if is_kn else "Confirm Crop"),
        options=crop_keys,
        index=crop_keys.index(default_crop_opt),
        format_func=lambda k: crop_label_map.get(k, k),
        key=f"treat_crop_sel_{card_key}",
    )
    custom_crop = ""
    if chosen_crop_opt == "Other / Not Listed":
        custom_crop = c_crop.text_input(
            "ಬೆಳೆಯ ಹೆಸರು ಬರೆಯಿರಿ" if is_kn else "Type your crop name",
            value=str(result.get("plant_name") or ""),
            key=f"treat_custom_crop_{card_key}",
        )
    effective_crop = (custom_crop.strip() or chosen_crop_opt) if chosen_crop_opt == "Other / Not Listed" else chosen_crop_opt

    chosen_dist = c_dist.selectbox(
        "📍 " + ("ಕರ್ನಾಟಕ ಜಿಲ್ಲೆ" if is_kn else "Karnataka District"),
        options=district_names,
        index=district_names.index(def_dist),
        format_func=lambda d_en: (
            f"{dist_map[d_en]['district_kn']} ({d_en})" if is_kn else f"{d_en} (HQ: {dist_map[d_en]['hq_town_en']})"
        ),
        key=f"treat_dist_sel_{card_key}",
    )
    town_txt = c_town.text_input(
        "ಊರು / ತಾಲೂಕು (ಐಚ್ಛಿಕ)" if is_kn else "Town / Taluk (optional)",
        value="",
        placeholder="e.g., Maddur" if not is_kn else "ಉದಾ: ಮದ್ದೂರು",
        key=f"treat_town_in_{card_key}",
    )

    gps_coords = st.session_state.get("treat_flow_gps_coords")
    gps_label = st.session_state.get("treat_flow_gps_label", "")
    loc_display = gps_label if gps_coords else (f"{town_txt.strip()}, {chosen_dist}" if town_txt.strip() else chosen_dist)

    btn_col, gps_col = st.columns([1.3, 1.7])
    confirm_clicked = btn_col.button(
        "✓ ಬೆಳೆ ಮತ್ತು ಸ್ಥಳ ದೃಢೀಕರಿಸಿ" if is_kn else "✓ Confirm Crop & Location",
        type="primary",
        key=f"btn_confirm_treat_{card_key}",
        use_container_width=True,
    )
    with gps_col:
        components.html(build_location_helper_widget_html(language=lang, target_page="scan"), height=76)

    if st.session_state.get("treat_flow_loc_err"):
        st.caption(
            "📍 GPS ಲಭ್ಯವಾಗದಿದ್ದರೆ ಮೇಲಿನ ಜಿಲ್ಲೆ ಮತ್ತು ಊರನ್ನು ಆಯ್ಕೆ ಮಾಡಿ ದೃಢೀಕರಿಸಿ."
            if is_kn
            else "📍 If GPS permission was declined, pick your Karnataka district or town above and tap Confirm."
        )

    if confirm_clicked:
        st.session_state["treat_flow_confirmed"] = True
        st.session_state["treat_flow_confirmed_crop"] = effective_crop
        st.session_state["treat_flow_confirmed_loc"] = loc_display
        st.session_state["treat_flow_confirmed_coords"] = gps_coords
        st.session_state["treat_flow_shops_res"] = None

    # Require confirmation of current inputs before showing product guidance
    is_confirmed_current = (
        bool(st.session_state.get("treat_flow_confirmed"))
        and st.session_state.get("treat_flow_confirmed_crop") == effective_crop
        and st.session_state.get("treat_flow_confirmed_loc") == loc_display
    )

    if not is_confirmed_current:
        if st.session_state.get("treat_flow_confirmed"):
            st.caption(
                "ನೀವು ಬೆಳೆ ಅಥವಾ ಸ್ಥಳವನ್ನು ಬದಲಾಯಿಸಿದ್ದೀರಿ — ನವೀಕರಿಸಿದ ಚಿಕಿತ್ಸೆ ನೋಡಲು 'ದೃಢೀಕರಿಸಿ' ಒತ್ತಿ."
                if is_kn
                else "You changed crop or location — tap 'Confirm Crop & Location' to view verified guidance for your new choice."
            )
        return

    guidance = get_verified_crop_treatment_guidance(
        result,
        confirmed_crop=st.session_state["treat_flow_confirmed_crop"],
        confirmed_location=st.session_state["treat_flow_confirmed_loc"],
        language=lang,
    )

    # Box 1: Treatment Information (strictly separated from Nearby Shops)
    with st.container(border=True):
        st.markdown(
            f"#### 1️⃣ {'ಚಿಕಿತ್ಸಾ ಮಾಹಿತಿ — ಅಧಿಕೃತ PPQS/CIB&RC ಹಾಗೂ ICAR' if is_kn else 'Treatment Information — Verified Indian Sources (PPQS/CIB&RC & ICAR)'}"
        )
        st.caption(
            f"**{'ದೃಢೀಕರಿಸಿದ ಬೆಳೆ:' if is_kn else 'Confirmed crop:'}** {guidance['confirmed_crop']} · "
            f"**{'ಸ್ಥಳ:' if is_kn else 'Location:'}** {guidance['confirmed_location']} · "
            f"**{'ಸಂಭಾವ್ಯ ರೋಗ:' if is_kn else 'Finding:'}** {guidance['disease_name']} ({guidance['confidence']}%)"
        )
        if guidance.get("explanation"):
            st.write(guidance["explanation"])

        if guidance.get("has_verified_label"):
            st.success(f"📜 {guidance['headline']}")
            for idx, prod in enumerate(guidance["products"], 1):
                st.markdown(
                    f"""
<div style="background:rgba(43,110,63,0.10); border:1px solid rgba(43,110,63,0.35); border-radius:12px; padding:12px 14px; margin:8px 0;">
  <div style="font-weight:800; font-size:16px;">#{idx} {prod['active_ingredient']}</div>
  <div style="margin-top:4px; font-size:14px;">
    <strong>{'ಅನುಮೋದಿತ ಬೆಳೆ ಮತ್ತು ಗುರಿ:' if is_kn else 'Label-approved crop & target:'}</strong> {prod['approved_crop']} → {prod['approved_target']}
  </div>
  <div style="margin-top:4px; font-size:14px;">
    <strong>{'ಕೊಯ್ಲು ಪೂರ್ವ ಕಾಯುವ ಅವಧಿ (PHI):' if is_kn else 'Pre-Harvest Interval (PHI):'}</strong> {prod['phi']}
  </div>
  <div style="margin-top:4px; font-size:13px;">
    <strong>{'ಸುರಕ್ಷತಾ ಕವಚ (PPE & Label Safety):' if is_kn else 'Protective Equipment (PPE) & Safety:'}</strong> {prod['ppe']}
  </div>
  <div style="margin-top:6px; font-size:13px;">
    🔗 <a href="{prod['source_url']}" target="_blank">{'PPQS / CIB&RC ಅಧಿಕೃತ ಮೂಲ' if is_kn else 'Official PPQS / CIB&RC Major Uses of Pesticides'}</a>
    · Updated: {guidance['source_updated']}
  </div>
</div>
""",
                    unsafe_allow_html=True,
                )

            st.info(f"⚖️ {guidance['no_label_dose_note']}")
            if guidance.get("cultural_tips"):
                st.markdown(
                    f"**🌾 {'ICAR ರಾಸಾಯನಿಕರಹಿತ ಮತ್ತು ಬೆಳೆ ಆರೈಕೆ:' if is_kn else 'ICAR Non-Chemical & Cultural Practices:'}**"
                )
                for tip in guidance["cultural_tips"]:
                    st.markdown(f"- {tip}")
            st.markdown(
                f"🔗 [PPQS/CIB&RC Official Portal]({PPQS_MAJOR_USES_URL}) · [ICAR India Portal]({guidance.get('icar_url', ICAR_OFFICIAL_PORTAL_URL)})"
            )
        else:
            # Explicit exact fallback when no verified crop-target label matches
            st.error(f"🚫 **{guidance['no_verified_message']}**")
            st.write(guidance["message"])
            for tip in guidance.get("cultural_tips", []):
                st.markdown(f"- {tip}")
            st.markdown(
                f"🔗 [PPQS/CIB&RC Official Portal]({PPQS_MAJOR_USES_URL}) · [ICAR Official Portal]({ICAR_OFFICIAL_PORTAL_URL})"
            )

        spoken_now = build_treatment_and_nearby_spoken_text(
            guidance,
            st.session_state.get("treat_flow_shops_res"),
            language=lang,
        )
        components.html(
            build_weather_speech_widget_html(
                spoken_now,
                language=lang,
                button_label="🔊 ಕೇಳಿ (Listen)" if is_kn else "🔊 Listen",
            ),
            height=68,
        )

    # Box 2: Find Nearby Agricultural Input Shops — ONLY shown after a verified option is displayed
    if guidance.get("has_verified_label"):
        st.markdown("")
        with st.container(border=True):
            st.markdown(
                f"#### 2️⃣ {'ಹತ್ತಿರದ ಕೃಷಿ ಅಂಗಡಿಗಳು — ನೈಜ ಪಟ್ಟಿಗಳು ಮಾತ್ರ' if is_kn else 'Available Nearby — Real Agricultural Input Shops'}"
            )
            st.warning(
                "**ಪ್ರತ್ಯೇಕ ಸೂಚನೆ:** 'ಹತ್ತಿರದಲ್ಲಿ ಲಭ್ಯವಿದೆ' ಎಂದರೆ ಆ ಉತ್ಪನ್ನವು ನಿಮ್ಮ ಬೆಳೆ ಮತ್ತು ಸಮಸ್ಯೆಗೆ ಸೂಕ್ತವಾಗಿದೆ ಎಂದರ್ಥವಲ್ಲ. "
                "ಚಿಕಿತ್ಸೆಯ ಸಲಹೆ ಮತ್ತು ಅಂಗಡಿ ಪಟ್ಟಿಗಳು ಸಂಪೂರ್ಣವಾಗಿ ಪ್ರತ್ಯೇಕವಾಗಿವೆ; ಕೃಷಿ ಅಧಿಕಾರಿ ಮತ್ತು ಲೇಬಲ್‌ನೊಂದಿಗೆ ದೃಢೀಕರಿಸಿ."
                if is_kn
                else "**Separate Notice:** *Available nearby* does NOT mean a product is suitable for your crop. "
                "Treatment guidance above and shop listings below are strictly separate — verify label crop & target suitability with a local agricultural officer."
            )

            find_shops_clicked = st.button(
                "🛒 ಹತ್ತಿರದ ಕೃಷಿ ಅಂಗಡಿಗಳನ್ನು ಹುಡುಕಿ (30 km)" if is_kn else "🛒 Find Nearby Agricultural Input Shops (30 km)",
                type="primary",
                key=f"btn_treat_find_shops_{card_key}",
                use_container_width=True,
            )
            if find_shops_clicked:
                first_ing = guidance["products"][0]["active_ingredient"] if guidance.get("products") else ""
                with st.spinner("ಹತ್ತಿರದ ಕೃಷಿ ಅಂಗಡಿಗಳನ್ನು ಹುಡುಕಲಾಗುತ್ತಿದೆ..." if is_kn else "Searching verified OpenStreetMap shop listings..."):
                    coords = st.session_state.get("treat_flow_confirmed_coords")
                    loc_lbl = st.session_state.get("treat_flow_confirmed_loc", "")
                    if coords is None:
                        if town_txt.strip():
                            geo = geocode_location(f"{town_txt.strip()}, {chosen_dist}, Karnataka, India")
                            if geo.get("ok") and geo.get("candidates"):
                                top = geo["candidates"][0]
                                coords = (top["latitude"], top["longitude"])
                                loc_lbl = top["label"]
                        if coords is None:
                            hq = resolve_district_hq(chosen_dist)
                            if hq.get("ok"):
                                coords = (hq["latitude"], hq["longitude"])
                                loc_lbl = f"{chosen_dist} (HQ: {hq['hq_town_en']})"
                    if coords is not None:
                        st.session_state["treat_flow_shops_res"] = find_nearby_farm_shops(
                            coords[0],
                            coords[1],
                            location_label=loc_lbl,
                            radius_km=30,
                            product_query=first_ing,
                            language=lang,
                        )
                    else:
                        st.session_state["treat_flow_shops_res"] = {
                            "ok": False,
                            "error_type": "location_unresolved",
                            "error": "ಈ ಸ್ಥಳದ ನಿರ್ದೇಶಾಂಕಗಳು ಸಿಗಲಿಲ್ಲ." if is_kn else "Could not resolve coordinates for this location.",
                            "shops": [],
                            "map_search_url": f"https://www.google.com/maps/search/?api=1&query=agricultural+input+shop+near+{chosen_dist}+Karnataka",
                        }

            shops_res = st.session_state.get("treat_flow_shops_res")
            if isinstance(shops_res, dict):
                if not shops_res.get("ok"):
                    st.error(shops_res.get("error") or ("ಅಂಗಡಿ ಪಟ್ಟಿ ಲೋಡ್ ಮಾಡಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ." if is_kn else "Could not load nearby shop listings right now."))
                    if shops_res.get("map_search_url"):
                        st.link_button("🗺️ Open Google Maps Shop Search", shops_res["map_search_url"], use_container_width=True)
                else:
                    shops = shops_res.get("shops") or []
                    if not shops:
                        st.info(
                            "ಈ 30 km ವ್ಯಾಪ್ತಿಯಲ್ಲಿ ಯಾವುದೇ ನೋಂದಾಯಿತ ಕೃಷಿ ಅಂಗಡಿ ಕಂಡುಬಂದಿಲ್ಲ (ನಕಲಿ ಅಂಗಡಿಗಳನ್ನು ತೋರಿಸಲಾಗುವುದಿಲ್ಲ)."
                            if is_kn
                            else "No registered agricultural input shops were found within 30 km in OpenStreetMap (no fabricated shops are shown)."
                        )
                        st.link_button("🗺️ Search Nearby Shops on Google Maps", shops_res["map_search_url"], use_container_width=True)
                    else:
                        st.caption(
                            f"📍 {shops_res.get('location_label')} · {len(shops)} {'ನೈಜ ಅಂಗಡಿಗಳು' if is_kn else 'real OSM listings'} · "
                            + ("ದಾಸ್ತಾನು ಲೈವ್ ಅಂಗಡಿಯಿಂದ ದೃಢೀಕರಿಸಿದಾಗ ಮಾತ್ರ ತೋರಿಸಲಾಗುತ್ತದೆ." if is_kn else "Stock & price are shown ONLY when confirmed by a connected live shop source.")
                        )
                        for idx, sh in enumerate(shops[:6]):
                            inv = sh.get("inventory") or {}
                            with st.container(border=True):
                                s1, s2 = st.columns([2.2, 1.0])
                                s1.markdown(f"**🏪 {sh['name']}** — `{sh['distance_km']} km`")
                                if sh.get("address"):
                                    s1.caption(sh["address"])
                                if inv.get("connected") and not inv.get("stale"):
                                    s1.success(f"{inv['stock_label']} · Price: Call shop to confirm")
                                else:
                                    s1.warning("📞 Call to confirm availability." if not is_kn else "📞 ದಾಸ್ತಾನು ಮತ್ತು ಬೆಲೆ ತಿಳಿಯಲು ಫೋನ್ ಮಾಡಿ ಖಚಿತಪಡಿಸಿ (Call to confirm availability).")

                                if sh.get("phone"):
                                    tel_clean = re.sub(r"[^0-9+]", "", str(sh["phone"]))
                                    s2.link_button(f"📞 {sh['phone']}", f"tel:{tel_clean}", use_container_width=True)
                                else:
                                    s2.caption("No phone listed in OSM" if not is_kn else "ಫೋನ್ ಸಂಖ್ಯೆ ಲಭ್ಯವಿಲ್ಲ")
                                s2.link_button("🧭 Directions" if not is_kn else "🧭 ದಿಕ್ಕು", sh["directions_url"], use_container_width=True)


def render_scan_result_card(
    result: dict,
    image_bytes: bytes | None,
    lang: str,
    card_key: str = "latest",
    scan_history: list[dict] | None = None,
) -> None:
    is_kn = lang == "kn"
    col_img, col_info = st.columns([1, 1.6])

    with col_img:
        if image_bytes:
            st.image(image_bytes, caption=result.get("file_name", ""), use_container_width=True)

    with col_info:
        if not result.get("is_clear_image"):
            st.warning(result.get("possible_disease"))
            st.caption(
                f"**{'ಚಿತ್ರದ ಗುಣಮಟ್ಟದ ಸ್ಥಿತಿ:' if is_kn else 'Image Quality Status:'}** "
                f"{result.get('image_quality_issue', 'unclear')}"
            )
            st.write(result.get("image_quality_note"))
            st.info(
                "ಸಹಜ ಹಗಲು ಬೆಳಕಿನಲ್ಲಿ 1–2 ಎಲೆಗಳು ಫ್ರೇಮ್ ತುಂಬುವಂತೆ ಹತ್ತಿರದ ಫೋಟೋ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ."
                if is_kn
                else "Tip: Upload a sharp daylight close-up where 1–2 actual plant leaves fill most of the frame."
            )
            if result.get("stress_fingerprint"):
                render_stress_fingerprint_section(
                    result.get("stress_fingerprint"),
                    lang=lang,
                    context_key=card_key,
                    default_file_name=result.get("file_name", "leaf.jpg"),
                    scan_history=scan_history,
                    current_timestamp=result.get("timestamp"),
                    compact_if_invalid=True,
                )
            render_traffic_light_panel(
                lang=lang,
                scan_result=result,
                fingerprint_result=result.get("stress_fingerprint") or st.session_state.get("agrosignal_latest"),
                image_bytes=image_bytes,
                card_key=card_key,
            )
            if card_key == "latest_scan":
                render_treatment_and_find_nearby_flow(result, lang=lang, card_key=card_key)
            return

        tone = result.get("status_tone")
        tone_cls = "agro-badge-healthy" if tone == "healthy" else "agro-badge-warn"
        badge_txt = (
            "ಆರೋಗ್ಯಕರ ಸೂಚನೆ"
            if tone == "healthy" and is_kn
            else "Looks Healthy (Estimate)"
            if tone == "healthy"
            else "ಮಾದರಿ ಅನಿಶ್ಚಿತ (ಕಡಿಮೆ ವಿಶ್ವಾಸಾರ್ಹತೆ)"
            if tone == "uncertain" and is_kn
            else "Model Uncertain — Better Photo Recommended"
            if tone == "uncertain"
            else "ಸಂಭಾವ್ಯ ರೋಗ ಲಕ್ಷಣ (ದೃಶ್ಯ ಅಂದಾಜು)"
            if is_kn
            else "Possible Disease Match (Visual Estimate)"
        )
        st.markdown(f'<span class="{tone_cls}">{badge_txt}</span>', unsafe_allow_html=True)
        render_traffic_light_panel(
            lang=lang,
            scan_result=result,
            fingerprint_result=result.get("stress_fingerprint") or st.session_state.get("agrosignal_latest"),
            image_bytes=image_bytes,
            card_key=card_key,
        )
        st.caption(
            f"**{'ಚಿತ್ರದ ಗುಣಮಟ್ಟದ ಸ್ಥಿತಿ:' if is_kn else 'Image Quality Status:'}** "
            f"{'ಸ್ಪಷ್ಟ ಎಲೆಯ ಚಿತ್ರ (Clear)' if is_kn else 'Clear leaf photo (usable)'}"
        )
        st.subheader(result.get("possible_disease", ""))
        st.caption(
            f"{'ಅಂದಾಜು ಸಸ್ಯ:' if is_kn else 'Suspected crop:'} **{result.get('plant_name', '')}**"
        )

        conf = result.get("confidence")
        if conf is not None:
            st.write(f"**{'ವಿಶ್ವಾಸಾರ್ಹತೆ ಅಂದಾಜು:' if is_kn else 'Confidence score:'}** {conf}%")
            st.progress(max(0, min(100, int(conf))) / 100.0)

        st.write(result.get("summary", ""))

        if result.get("alternatives"):
            st.caption(
                f"{'ಇತರ ಸಾಧ್ಯತೆಗಳು:' if is_kn else 'Other visual candidates:'} "
                + " · ".join(result["alternatives"])
            )

    if not result.get("is_clear_image"):
        return

    st.markdown("---")
    st.markdown(f"### 💊 {'ಚಿಕಿತ್ಸೆ ಮತ್ತು ಆರೈಕೆ (Treatment and Care)' if is_kn else 'Treatment and Care'}")
    st.caption(
        "ಎಲ್ಲಾ ಫಲಿತಾಂಶಗಳು ಸಂಭಾವ್ಯ ದೃಶ್ಯ ರೋಗನಿರ್ಣಯಗಳೇ ಹೊರತು ಖಚಿತ ಪ್ರಯೋಗಾಲಯ ದೃಢೀಕರಣವಲ್ಲ. ಇಲ್ಲಿ ಯಾವುದೇ ಔಷಧಿ ಹೆಸರುಗಳು, ಪ್ರಮಾಣಗಳು, ವೇಳಾಪಟ್ಟಿ ಅಥವಾ ಗುಣಪಡಿಸುವ ಖಾತರಿಯನ್ನು ನೀಡಲಾಗುವುದಿಲ್ಲ."
        if is_kn
        else "Findings are presented as possible diagnoses, not confirmed diagnoses. No medicine names, dosages, spray schedules, or cure guarantees are invented here."
    )

    is_uncertain = bool(result.get("is_uncertain")) or (conf is not None and int(conf) < 55)
    has_verified = bool(result.get("has_verified_treatment")) and not is_uncertain

    if not has_verified or is_uncertain:
        st.warning(
            "ಪ್ರಮಾಣೀಕೃತ ಚಿಕಿತ್ಸಾ ಮಾಹಿತಿ ಲಭ್ಯವಿಲ್ಲ ಅಥವಾ ಈ ಸ್ಕ್ಯಾನ್ ಫಲಿತಾಂಶ ಅನಿಶ್ಚಿತವಾಗಿದೆ — ಬದಲಿಗೆ ಕೆಳಗಿನ ಸುರಕ್ಷಿತ ಸಾಮಾನ್ಯ ಬೆಳೆ ಆರೈಕೆ ಕ್ರಮಗಳನ್ನು ತೋರಿಸಲಾಗಿದೆ."
            if is_kn
            else "Verified disease-specific treatment information is unavailable or this scan result is uncertain. Showing safe, general care steps instead."
        )
    elif result.get("verified_source"):
        st.success(
            f"{'ಪರಿಶೀಲಿಸಿದ ಡೇಟಾಸೆಟ್ ಉಲ್ಲೇಖ:' if is_kn else 'Verified crop reference source:'} `{result['verified_source']}`"
        )

    d1, d2 = st.columns(2)
    with d1:
        from html import escape as _esc_care

        sym_items = "".join(
            f"<div class='agro-care-item'><span class='agro-step-num'>{i}</span><div class='agro-care-text'>{_esc_care(str(s))}</div></div>"
            for i, s in enumerate(result.get("symptoms", []), 1)
        )
        imm_items = "".join(
            f"<div class='agro-care-item'><span class='agro-step-num'>{i}</span><div class='agro-care-text'>{_esc_care(str(s))}</div></div>"
            for i, s in enumerate(result.get("immediate_steps", []), 1)
        )
        st.markdown(
            f"<div class='agro-care-list-card'><h4>✨ {'1. ರೋಗದ ಲಕ್ಷಣಗಳು ಮತ್ತು ತಕ್ಷಣದ ಕ್ರಮಗಳು' if is_kn else '1. Immediate steps & visible signs'}</h4>{imm_items}{sym_items}</div>",
            unsafe_allow_html=True,
        )

    with d2:
        from html import escape as _esc_prev

        prev_items = "".join(
            f"<div class='agro-care-item'><span class='agro-step-num'>{i}</span><div class='agro-care-text'>{_esc_prev(str(s))}</div></div>"
            for i, s in enumerate(result.get("prevention_steps", []), 1)
        )
        st.markdown(
            f"<div class='agro-care-list-card'><h4>🌿 {'2. ಕಡಿಮೆ ಅಪಾಯದ ಆರೈಕೆ ಮತ್ತು ತಡೆಗಟ್ಟುವಿಕೆ' if is_kn else '2. Low-risk treatment & care options first'}</h4>{prev_items}</div>",
            unsafe_allow_html=True,
        )

        if card_key != "latest_scan" and has_verified and result.get("product_options"):
            st.markdown(
                f"#### {'ಪರಿಶೀಲಿಸಿದ ನಿಯಂತ್ರಣ ವರ್ಗ (ಲೇಬಲ್ ಗಮನಿಸಿ)' if is_kn else 'Verified Control Category (Check Label Only)'}"
            )
            for opt in result["product_options"]:
                st.markdown(f"- {opt.get('category', '')}")
            st.caption(
                "ಉತ್ಪನ್ನದ ಲೇಬಲ್ ಮತ್ತು ಸ್ಥಳೀಯ ಕೃಷಿ ನಿಯಮಗಳನ್ನು ತಪ್ಪದೇ ಪಾಲಿಸಿ; ಇಲ್ಲಿ ಡೋಸೇಜ್ ನೀಡಲಾಗುವುದಿಲ್ಲ."
                if is_kn
                else "Always follow official product labels and local rules; no doses or schedules are provided here."
            )

        safety = result.get("safety_guidance") or {}
        st.markdown(f"#### {'ಸುರಕ್ಷತಾ ಸೂಚನೆಗಳು' if is_kn else 'Safety Reminders'}")
        if safety.get("people"):
            st.markdown(f"- **{'ಜನರು:' if is_kn else 'People:'}** {safety['people']}")
        if safety.get("edible_crops"):
            st.markdown(f"- **{'ಆಹಾರ ಬೆಳೆ:' if is_kn else 'Edible crops:'}** {safety['edible_crops']}")

    st.caption(
        "ಗಮನಿಸಿ: ಇದು AI ದೃಶ್ಯ ತಪಾಸಣೆಯ ಸಂಭಾವ್ಯ ಅಂದಾಜು ಮಾತ್ರ. ಖಚಿತ ರೋಗನಿರ್ಣಯ ಮತ್ತು ಚಿಕಿತ್ಸಾ ಸಲಹೆಗಾಗಿ ಸ್ಥಳೀಯ ಕೃಷಿ ವಿಸ್ತರಣಾ ಕೇಂದ್ರವನ್ನು ಸಂಪರ್ಕಿಸಿ."
        if is_kn
        else "Notice: Visual screening provides a possible diagnosis estimate only—confirm serious crop issues with your local agricultural extension service."
    )

    if card_key == "latest_scan":
        render_treatment_and_find_nearby_flow(result, lang=lang, card_key=card_key)

    fp_res = result.get("stress_fingerprint")
    if fp_res is None and image_bytes:
        try:
            from agrosignal import generate_stress_fingerprint

            fp_res = generate_stress_fingerprint(image_bytes)
        except Exception:
            fp_res = None

    if fp_res is not None:
        pred_summary = f"{result.get('plant_name', '')}: {result.get('possible_disease', '')} ({result.get('confidence')}%)"
        render_stress_fingerprint_section(
            fp_res=fp_res,
            lang=lang,
            context_key=card_key,
            disease_pred=pred_summary,
            default_plant_name=result.get("plant_name", ""),
            default_file_name=result.get("file_name", "leaf.jpg"),
            scan_history=scan_history,
            current_timestamp=result.get("timestamp"),
        )

    act_nav1, act_nav2 = st.columns(2)
    if act_nav1.button(
        "ಈ ಫಲಿತಾಂಶದ ಬಗ್ಗೆ AgroGuide AI ಕೇಳಿ" if is_kn else "Ask AgroGuide AI about this scan",
        type="primary",
        key=f"btn_jump_scan_to_guide_{card_key}",
        use_container_width=True,
    ):
        go_to("guide")
        st.rerun()
    if act_nav2.button(
        "🛒 ಹತ್ತಿರದ ಕೃಷಿ ಅಂಗಡಿಗಳನ್ನು ನೋಡಿ" if is_kn else "🛒 Find Farm Supplies Nearby",
        key=f"btn_jump_scan_to_supplies_{card_key}",
        use_container_width=True,
    ):
        go_to("supplies")
        st.rerun()


def render_scan_page(lang: str) -> None:
    is_kn = lang == "kn"
    st.header("🔍 " + ("AgroScan AI — ಸಸ್ಯ ಎಲೆ ರೋಗ ಪತ್ತೆ" if is_kn else "AgroScan AI — Plant Disease Detection"))
    st.write(
        "ಸಸ್ಯದ ಎಲೆಯ ಫೋಟೋವನ್ನು ಅಪ್‌ಲೋಡ್ ಮಾಡಿ ಅಥವಾ ಸಾಧನದ ಕ್ಯಾಮೆರಾದಿಂದ ಸೆರೆಹಿಡಿಯಿರಿ. ತರಬೇತಿ ಪಡೆದ PyTorch ResNet-34 ಮಾದರಿಯು ಫೋಟೋವನ್ನು ಪರಿಶೀಲಿಸುತ್ತದೆ."
        if is_kn
        else "Upload a JPG, PNG, or WEBP leaf photo or capture one with your device camera. Predictions come directly from the trained PyTorch ResNet-34 model."
    )

    nonce = st.session_state.get("scan_uploader_nonce", 0)
    input_mode = st.radio(
        "📸 " + ("ಫೋಟೋ ಆಯ್ಕೆ ವಿಧಾನ" if is_kn else "Choose photo input method"),
        options=["upload", "camera"],
        format_func=lambda m: (
            ("📁 ಫೋಟೋ ಅಪ್‌ಲೋಡ್ (JPG, PNG, WEBP)" if is_kn else "📁 Upload photo (JPG, PNG, WEBP)")
            if m == "upload"
            else ("📷 ಸಾಧನದ ಕ್ಯಾಮೆರಾ ಬಳಸಿ (Use camera)" if is_kn else "📷 Use device camera")
        ),
        horizontal=True,
        key="scan_input_mode",
    )

    up_bytes: bytes | None = None
    up_name: str | None = None
    if input_mode == "upload":
        uploaded = st.file_uploader(
            "ಎಲೆಯ ಫೋಟೋ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ (JPG, PNG, WEBP · ಗರಿಷ್ಠ 10 MB)"
            if is_kn
            else f"Upload a leaf photo (JPG, PNG, WEBP · max {MAX_UPLOAD_MB} MB)",
            type=["jpg", "jpeg", "png", "webp"],
            help=f"Accepted formats: JPG, PNG, WEBP (up to {MAX_UPLOAD_MB} MB).",
            key=f"leaf_uploader_{nonce}",
        )
        up_bytes, up_name = _validate_leaf_upload(uploaded, is_kn)
    else:
        st.caption(
            "ಕ್ಯಾಮೆರಾ ಅನುಮತಿ ಕೇಳಿದರೆ Allow ಒತ್ತಿ; ಕ್ಯಾಮೆರಾ ಲಭ್ಯವಿಲ್ಲದಿದ್ದರೆ ಮೇಲಿನ Upload ಆಯ್ಕೆಯನ್ನು ಬಳಸಿ."
            if is_kn
            else "Allow camera access when prompted to frame 1–2 leaves cleanly. If camera access is unavailable or blocked, switch to Upload photo above."
        )
        cam_shot = st.camera_input(
            "ಎಲೆಯ ಫೋಟೋ ಸೆರೆಹಿಡಿಯಿರಿ" if is_kn else "Capture leaf photo with camera",
            key=f"leaf_camera_{nonce}",
        )
        if cam_shot is not None:
            up_bytes, up_name = _validate_leaf_upload(cam_shot, is_kn)

    st.caption("ಅಥವಾ ಮಾದರಿ ಎಲೆಯನ್ನು ಪರೀಕ್ಷಿಸಿ:" if is_kn else "Or test quickly with a sample leaf:")
    s_cols = st.columns(len(SAMPLE_IMAGES))
    chosen_sample_bytes = None
    chosen_sample_name = None
    for idx, sample in enumerate(SAMPLE_IMAGES):
        lbl = sample["label_kn"] if is_kn else sample["label_en"]
        if sample["path"].is_file() and s_cols[idx].button(lbl, key=f"sample_{sample['id']}", use_container_width=True):
            chosen_sample_bytes = sample["path"].read_bytes()
            chosen_sample_name = sample["path"].name

    active_bytes = up_bytes if up_bytes is not None else chosen_sample_bytes
    active_name = up_name if up_name is not None else chosen_sample_name

    if active_bytes is not None and active_name:
        if up_bytes is not None:
            st.markdown("#### " + ("ಚಿತ್ರದ ಪೂರ್ವವೀಕ್ಷಣೆ (Preview)" if is_kn else "Selected Photo Preview"))
            st.image(active_bytes, caption=active_name, width=340)
            act_c1, act_c2, _ = st.columns([1.2, 1.1, 2])
            run_now = act_c1.button(
                "🔍 ಸಸ್ಯ ವಿಶ್ಲೇಷಿಸಿ (Analyze plant)" if is_kn else "🔍 Analyze plant",
                type="primary",
                use_container_width=True,
                key="analyze_uploaded_btn",
            )
            if act_c2.button(
                "🗑️ ಫೋಟೋ ತೆಗೆಯಿರಿ / ಬದಲಿಸಿ" if is_kn else "🗑️ Remove / Replace photo",
                use_container_width=True,
                key="remove_uploaded_btn",
            ):
                st.session_state["scan_uploader_nonce"] = nonce + 1
                st.session_state["latest_scan"] = None
                st.session_state["latest_image_bytes"] = None
                st.rerun()
        else:
            run_now = True

        if run_now:
            t_scan0 = time.perf_counter()
            with st.spinner("ResNet-34 ಮಾದರಿ ಪರಿಶೀಲಿಸುತ್ತಿದೆ..." if is_kn else "Analyzing plant leaf with trained ResNet-34 model..."):
                from agroscan_ml import analyze_uploaded_leaf

                try:
                    model, class_names = get_cached_detector()
                    result = analyze_uploaded_leaf(
                        image_bytes=active_bytes,
                        file_name=active_name,
                        model=model,
                        class_names=class_names,
                        language=lang,
                    )
                except FileNotFoundError:
                    st.error(
                        "ವಿಶ್ಲೇಷಣೆ ಲಭ್ಯವಿಲ್ಲ: ತರಬೇತಿ ಪಡೆದ ಸಸ್ಯ ರೋಗ ಮಾದರಿ ಫೈಲ್‌ಗಳು ಕಂಡುಬಂದಿಲ್ಲ (ನಕಲಿ ಫಲಿತಾಂಶ ತೋರಿಸಲಾಗುವುದಿಲ್ಲ)."
                        if is_kn
                        else "Analysis unavailable: the trained plant disease model checkpoint could not be found. No fake diagnosis will be shown."
                    )
                    return
                except Exception as exc:
                    st.error(
                        f"ಸಸ್ಯ ವಿಶ್ಲೇಷಣೆ ಈಗ ಲಭ್ಯವಿಲ್ಲ ({exc})."
                        if is_kn
                        else f"Plant analysis is currently unavailable ({exc})."
                    )
                    return

                try:
                    from agrosignal import generate_stress_fingerprint

                    result["stress_fingerprint"] = generate_stress_fingerprint(active_bytes)
                except Exception:
                    result["stress_fingerprint"] = None

                try:
                    from agrotraffic import highlight_affected_leaf_areas

                    result["affected_highlight"] = (
                        highlight_affected_leaf_areas(active_bytes)
                        if result.get("status_tone") != "healthy"
                        else {"ok": True, "has_affected_areas": False, "overlay_png_bytes": None, "affected_pct": 0.0}
                    )
                except Exception:
                    result["affected_highlight"] = None

            perf_logger.info("leaf_photo_analysis file=%s ms=%.1f", active_name, (time.perf_counter() - t_scan0) * 1000)
            st.session_state["latest_scan"] = result
            st.session_state["latest_image_bytes"] = active_bytes
            if result.get("is_clear_image"):
                history = list(st.session_state["scan_history"])
                history.insert(0, {**result, "image_bytes": active_bytes})
                st.session_state["scan_history"] = history[:20]
            st.rerun()

    if st.session_state.get("latest_scan"):
        st.markdown("### " + ("ವಿಶ್ಲೇಷಣೆ ಫಲಿತಾಂಶ" if is_kn else "Detection Result"))
        render_scan_result_card(
            st.session_state["latest_scan"],
            st.session_state.get("latest_image_bytes"),
            lang,
            card_key="latest_scan",
            scan_history=st.session_state.get("scan_history", []),
        )


def render_guide_page(lang: str) -> None:
    is_kn = lang == "kn"
    st.header("💬 " + ("AgroGuide AI — ರೈತ ಕೃಷಿ ಸಹಾಯಕ" if is_kn else "AgroGuide AI — Farmer Assistant"))

    guide_lang = st.radio(
        "Assistant Language / ಸಹಾಯಕ ಭಾಷೆ",
        options=["en", "kn"],
        index=0 if lang == "en" else 1,
        format_func=lambda c: "English" if c == "en" else "ಕನ್ನಡ (Kannada)",
        horizontal=True,
        key="agroguide_lang_radio",
    )
    is_g_kn = guide_lang == "kn"

    latest_scan = st.session_state.get("latest_scan")
    if latest_scan and latest_scan.get("is_clear_image"):
        st.success(
            (
                f"ಸಂಪರ್ಕಿತ ಸ್ಕ್ಯಾನ್ ಫಲಿತಾಂಶ: **{latest_scan.get('plant_name')}** — "
                f"**{latest_scan.get('possible_disease')}** ({latest_scan.get('confidence')}%)"
                if is_g_kn
                else f"Connected to latest AgroScan result: **{latest_scan.get('plant_name')}** — "
                f"**{latest_scan.get('possible_disease')}** ({latest_scan.get('confidence')}%)"
            )
        )
    else:
        st.info(
            "ಇನ್ನೂ ಯಾವುದೇ ಸ್ಪಷ್ಟ ಎಲೆ ಸ್ಕ್ಯಾನ್ ಸಂಪರ್ಕವಾಗಿಲ್ಲ — ಸಾಮಾನ್ಯ ಕೃಷಿ ಪ್ರಶ್ನೆಗಳನ್ನು ಕೇಳಿ ಅಥವಾ AgroScan AI ನಲ್ಲಿ ಎಲೆ ಸ್ಕ್ಯಾನ್ ಮಾಡಿ."
            if is_g_kn
            else "No active leaf scan yet — ask general crop-care questions or scan a leaf in AgroScan AI first."
        )

    prompts = (
        [
            "ನನ್ನ ಬೆಳೆಯ ರೋಗಕ್ಕೆ ಸುರಕ್ಷಿತ ಆರೈಕೆ ಏನು?",
            "ಈ ರೋಗ ಹರಡದಂತೆ ತಡೆಯುವುದು ಹೇಗೆ?",
            "ಜೇನುನೊಣಗಳು ಮತ್ತು ಆಹಾರ ಬೆಳೆಗೆ ಸುರಕ್ಷತೆ ಹೇಗೆ?",
        ]
        if is_g_kn
        else [
            "What care steps fit my scan result?",
            "How can I prevent this from spreading?",
            "What safety steps apply for pollinators and edible crops?",
        ]
    )
    p_cols = st.columns(3)
    clicked_q = None
    for idx, p_text in enumerate(prompts):
        if p_cols[idx].button(p_text, key=f"guide_prompt_{idx}", use_container_width=True):
            clicked_q = p_text

    with st.form("agroguide_text_form", clear_on_submit=True):
        typed_q = st.text_input(
            "ನಿಮ್ಮ ಪ್ರಶ್ನೆಯನ್ನು ಇಲ್ಲಿ ಟೈಪ್ ಮಾಡಿ" if is_g_kn else "Ask AgroGuide AI a question",
            placeholder=(
                "ಉದಾ: ಟೊಮೇಟೊ ಎಲೆ ಚುಕ್ಕೆಗೆ ಏನು ಮಾಡಬೇಕು?"
                if is_g_kn
                else "e.g., How do I manage early blight safely?"
            ),
        )
        asked = st.form_submit_button("ಕಳುಹಿಸಿ (Send)" if is_g_kn else "Ask AgroGuide AI", type="primary")

    chat_prompt = st.chat_input(
        "ನಿಮ್ಮ ಪ್ರಶ್ನೆಯನ್ನು ಇಲ್ಲಿ ಬರೆಯಿರಿ (ಕನ್ನಡ / English)..." if is_g_kn else "Type any crop, disease, soil, watering, or pest question...",
        key="agroguide_chat_input",
    )

    final_q = clicked_q or (typed_q if asked else "") or (chat_prompt or "")
    if final_q.strip():
        from agroguide import ask_agroguide

        reply = ask_agroguide(final_q, scan_result=latest_scan, language=guide_lang)
        msgs = list(st.session_state["guide_messages"])
        msgs.append({"role": "user", "text": final_q.strip()})
        msgs.append({"role": "assistant", "text": reply["answer"], "provider": reply["provider"]})
        st.session_state["guide_messages"] = msgs[-12:]
        st.rerun()

    if st.session_state.get("guide_messages"):
        if st.button("🗑️ " + ("ಚಾಟ್ ತೆರವುಗೊಳಿಸಿ" if is_g_kn else "Clear Conversation"), key="clear_guide_chat"):
            st.session_state["guide_messages"] = []
            st.rerun()

    for msg in st.session_state.get("guide_messages", []):
        with st.chat_message("user" if msg["role"] == "user" else "assistant"):
            st.write(msg["text"])


def render_voice_page(lang: str) -> None:
    from voice_assistant import render_voice_assistant

    is_kn = lang == "kn"
    st.markdown(f"<span class='agro-sage-pill'>● {'VOICE & TEXT ASSISTANT' if not is_kn else 'ಧ್ವನಿ ಮತ್ತು ಪಠ್ಯ ಸಹಾಯಕ'}</span>", unsafe_allow_html=True)
    st.header("ಕನ್ನಡ ಮತ್ತು ಇಂಗ್ಲಿಷ್‌ನಲ್ಲಿ ಕೇಳಿ" if is_kn else "Ask AgroScan AI aloud or by text")
    render_voice_assistant(
        scan_result=st.session_state.get("latest_scan"),
        default_language="kn" if is_kn else "kn",
    )


def render_history_page(lang: str) -> None:
    is_kn = lang == "kn"
    st.header("🕒 " + ("ಸ್ಕ್ಯಾನ್ ಇತಿಹಾಸ" if is_kn else "Scan History"))

    history = st.session_state.get("scan_history", [])
    if not history:
        st.info(
            "ಈ ಅವಧಿಯಲ್ಲಿ ಇನ್ನೂ ಯಾವುದೇ ಎಲೆ ಸ್ಕ್ಯಾನ್ ದಾಖಲಾಗಿಲ್ಲ. ನಿಮ್ಮ ಸ್ಕ್ಯಾನ್ ಇತಿಹಾಸವನ್ನು ನೋಡಲು ಸಸ್ಯದ ಎಲೆಯನ್ನು ಸ್ಕ್ಯಾನ್ ಮಾಡಿ."
            if is_kn
            else "No disease detection history recorded yet in this session. Scan a leaf in Plant Scanner to save results here."
        )
        if st.button("ಸಸ್ಯ ಸ್ಕ್ಯಾನರ್ ತೆರೆಯಿರಿ" if is_kn else "Go to Plant Scanner", type="primary", key="hist_to_scan"):
            go_to("scan")
            st.rerun()
        return

    st.subheader("ಇತ್ತೀಚಿನ ರೋಗ ಪತ್ತೆ ಇತಿಹಾಸ" if is_kn else "Recent Disease Detection History")
    for idx, item in enumerate(history):
        with st.expander(
            f"{item.get('file_name')} — {item.get('possible_disease')} ({item.get('confidence')}%)",
            expanded=(idx == 0),
        ):
            render_scan_result_card(
                item,
                item.get("image_bytes"),
                lang,
                card_key=f"hist_{idx}",
                scan_history=history,
            )


def render_agroinvisible_page(lang: str) -> None:
    from datetime import date, timedelta

    from agroinvisible import (
        OUTCOME_EARLY_STRESS,
        OUTCOME_INSUFFICIENT_QUALITY,
        OUTCOME_NO_MAJOR_CHANGE,
        compare_plant_images,
    )

    is_kn = lang == "kn"
    st.header(
        "🧬 "
        + (
            "AgroInvisible AI — ಆರಂಭಿಕ ಸಸ್ಯ ಒತ್ತಡ ಪತ್ತೆ (ದೃಶ್ಯ ಹೋಲಿಕೆ)"
            if is_kn
            else "AgroInvisible AI — Early Plant Stress Detection"
        )
    )
    st.write(
        "ಬೇರೆ ಬೇರೆ ದಿನಗಳಲ್ಲಿ ತೆಗೆದ ಒಂದೇ ಸಸ್ಯದ ಎರಡು ಎಲೆ ಫೋಟೋಗಳನ್ನು ಅಕ್ಕಪಕ್ಕ ಹೋಲಿಸಿ ಬಣ್ಣ, ಮೇಲ್ಮೈ ವಿನ್ಯಾಸ ಮತ್ತು ಗೋಚರ ಬದಲಾವಣೆಗಳನ್ನು ಪರಿಶೀಲಿಸಿ."
        if is_kn
        else "Compare a baseline plant leaf photo with a follow-up photo from another day to track visible shifts in leaf color, texture, and spotting."
    )

    st.info(
        "ಪಾರದರ್ಶಕ ಮಾಹಿತಿ: ಸಾಮಾನ್ಯ ಕ್ಯಾಮೆರಾ (RGB) ಫೋಟೋಗಳ ಹೋಲಿಕೆಯು ಕಣ್ಣಿಗೆ ಕಾಣುವ ಮೇಲ್ಮೈ ಬದಲಾವಣೆಗಳನ್ನು ಮಾತ್ರ ಪತ್ತೆಹಚ್ಚಬಲ್ಲದು — ಅಗೋಚರ ಆಂತರಿಕ ರೋಗ ಲಕ್ಷಣಗಳನ್ನು (multispectral/thermal ಸಂವೇದಕಗಳಿಲ್ಲದೆ) ಗುರುತಿಸಲು ಸಾಧ್ಯವಿಲ್ಲ."
        if is_kn
        else "Honest Transparency Notice: Standard RGB camera comparison detects visible changes in leaf color, texture, and spotting over time—it cannot detect truly invisible pre-symptomatic stress without multispectral or thermal sensors."
    )

    # --- 1. Plant Image Monitoring (Two-day upload + side-by-side display) ---
    st.subheader("1. " + ("ಸಸ್ಯ ಚಿತ್ರ ಮೇಲ್ವಿಚಾರಣೆ (Plant Image Monitoring)" if is_kn else "Plant Image Monitoring"))

    m1, m2, m3 = st.columns([1.4, 1, 1])
    plant_label = m1.text_input(
        "ಸಸ್ಯ / ಜಮೀನಿನ ಹೆಸರು" if is_kn else "Plant or Plot Label",
        placeholder="ಉದಾ: ಟೊಮೇಟೊ ಸಾಲು 2" if is_kn else "e.g., Tomato Row 2",
        key="ai_inv_plant_label",
    )
    date1_val = m2.date_input(
        "ಮೊದಲ ಚಿತ್ರದ ದಿನಾಂಕ (Day 1)" if is_kn else "First Image Date (Baseline)",
        value=date.today() - timedelta(days=3),
        key="ai_inv_date1",
    )
    date2_val = m3.date_input(
        "ಎರಡನೇ ಚಿತ್ರದ ದಿನಾಂಕ (Day 2)" if is_kn else "Second Image Date (Follow-up)",
        value=date.today(),
        key="ai_inv_date2",
    )

    u1, u2 = st.columns(2)
    with u1:
        up1 = st.file_uploader(
            "ಮೊದಲ ಎಲೆ ಚಿತ್ರ (ಹಿಂದಿನ ದಿನದ ಬೇಸ್‌ಲೈನ್ · JPG/PNG/WEBP)"
            if is_kn
            else "Upload First Leaf Image (Baseline Day 1 · JPG/PNG/WEBP)",
            type=["jpg", "jpeg", "png", "webp"],
            key="ai_inv_upload_1",
        )
    with u2:
        up2 = st.file_uploader(
            "ಎರಡನೇ ಎಲೆ ಚಿತ್ರ (ನಂತರದ ದಿನ · JPG/PNG/WEBP)"
            if is_kn
            else "Upload Second Leaf Image (Follow-up Day · JPG/PNG/WEBP)",
            type=["jpg", "jpeg", "png", "webp"],
            key="ai_inv_upload_2",
        )

    st.caption(
        "ಅಥವಾ ಮಾದರಿ ಎಲೆ ಜೋಡಿಗಳೊಂದಿಗೆ ತಕ್ಷಣ ಪರೀಕ್ಷಿಸಿ:"
        if is_kn
        else "Or test immediately with built-in sample leaf pairs:"
    )
    sp1, sp2 = st.columns(2)
    healthy_path = ROOT_DIR / "public" / "images" / "sample-healthy-leaf.jpg"
    blight_path = ROOT_DIR / "public" / "images" / "sample-early-blight.jpg"

    sample_pair_triggered = False
    img1_bytes = up1.getvalue() if up1 is not None else None
    img1_name = up1.name if up1 is not None else "baseline.jpg"
    img2_bytes = up2.getvalue() if up2 is not None else None
    img2_name = up2.name if up2 is not None else "followup.jpg"

    if healthy_path.is_file() and sp1.button(
        "ಮಾದರಿ 1: ಆರೋಗ್ಯಕರ ಎಲೆ vs ಆರೋಗ್ಯಕರ ಎಲೆ (ಬದಲಾವಣೆ ಇಲ್ಲ)"
        if is_kn
        else "Sample Pair 1: Healthy Baseline Check (No Major Change)",
        key="ai_inv_sample_healthy",
        use_container_width=True,
    ):
        img1_bytes = healthy_path.read_bytes()
        img1_name = "day1-healthy.jpg"
        img2_bytes = healthy_path.read_bytes()
        img2_name = "day4-healthy.jpg"
        sample_pair_triggered = True

    if healthy_path.is_file() and blight_path.is_file() and sp2.button(
        "ಮಾದರಿ 2: ಆರೋಗ್ಯಕರ ಎಲೆ vs ಆರಂಭಿಕ ಚುಕ್ಕೆ ಒತ್ತಡ (ಬದಲಾವಣೆ ಪತ್ತೆ)"
        if is_kn
        else "Sample Pair 2: Healthy vs. Early Blight Visible Change",
        key="ai_inv_sample_stress",
        use_container_width=True,
    ):
        img1_bytes = healthy_path.read_bytes()
        img1_name = "day1-healthy.jpg"
        img2_bytes = blight_path.read_bytes()
        img2_name = "day5-early-blight.jpg"
        sample_pair_triggered = True

    if img1_bytes and img2_bytes and not sample_pair_triggered:
        pv1, pv2 = st.columns(2)
        pv1.image(img1_bytes, caption=f"{img1_name} ({date1_val})", use_container_width=True)
        pv2.image(img2_bytes, caption=f"{img2_name} ({date2_val})", use_container_width=True)

    run_compare = sample_pair_triggered or st.button(
        "🔍 ಆರಂಭಿಕ ಒತ್ತಡಕ್ಕಾಗಿ ಚಿತ್ರಗಳನ್ನು ಹೋಲಿಸಿ"
        if is_kn
        else "🔍 Compare Images for Early Visual Stress",
        type="primary",
        use_container_width=True,
        key="ai_inv_compare_btn",
    )

    if run_compare:
        if not img1_bytes or not img2_bytes:
            res = compare_plant_images(
                img1_bytes,
                img2_bytes,
                file1_name=img1_name,
                file2_name=img2_name,
                plant_label=plant_label or ("ಮಾದರಿ ಸಸ್ಯ" if is_kn else "Monitored Plant"),
                date1_label=str(date1_val),
                date2_label=str(date2_val),
            )
            st.session_state["agroinvisible_latest"] = res
            st.session_state["agroinvisible_img1"] = img1_bytes
            st.session_state["agroinvisible_img2"] = img2_bytes
        else:
            with st.spinner(
                "ಬಣ್ಣ, ವಿನ್ಯಾಸ ಮತ್ತು ಎಲೆ ಬದಲಾವಣೆಗಳನ್ನು ವಿಶ್ಲೇಷಿಸಲಾಗುತ್ತಿದೆ..."
                if is_kn
                else "Analyzing color, surface texture, and spatial leaf shifts..."
            ):
                res = compare_plant_images(
                    img1_bytes,
                    img2_bytes,
                    file1_name=img1_name,
                    file2_name=img2_name,
                    plant_label=plant_label or ("ಮಾದರಿ ಸಸ್ಯ" if is_kn else "Monitored Plant"),
                    date1_label=str(date1_val),
                    date2_label=str(date2_val),
                )
            st.session_state["agroinvisible_latest"] = res
            st.session_state["agroinvisible_img1"] = img1_bytes
            st.session_state["agroinvisible_img2"] = img2_bytes
            if res.get("is_assessable"):
                hist = list(st.session_state.get("agroinvisible_history", []))
                hist.insert(
                    0,
                    {
                        **res,
                        "img1_bytes": img1_bytes,
                        "img2_bytes": img2_bytes,
                    },
                )
                st.session_state["agroinvisible_history"] = hist[:15]
            st.rerun()

    # --- 2 & 3. Early Stress Comparison & AI Result Dashboard ---
    latest = st.session_state.get("agroinvisible_latest")
    if latest:
        st.markdown("---")
        st.subheader("2. " + ("AI ಫಲಿತಾಂಶ ಡ್ಯಾಶ್‌ಬೋರ್ಡ್ ಮತ್ತು ಹೋಲಿಕೆ" if is_kn else "AI Result Dashboard & Visual Comparison"))

        outcome = latest["outcome"]
        if outcome == OUTCOME_NO_MAJOR_CHANGE:
            st.success(f"**{outcome}**")
        elif outcome == OUTCOME_EARLY_STRESS:
            st.warning(f"**{outcome}**")
        elif outcome == OUTCOME_INSUFFICIENT_QUALITY:
            st.warning(f"**{outcome}**")
        else:
            st.error(f"**{outcome}**")

        s_img1 = st.session_state.get("agroinvisible_img1")
        s_img2 = st.session_state.get("agroinvisible_img2")
        heatmap = latest.get("heatmap_png_bytes")

        if s_img1 and s_img2:
            if heatmap:
                c_a, c_b, c_h = st.columns(3)
                c_a.image(s_img1, caption=f"Day 1: {latest.get('file1_name')} ({latest.get('date1_label')})", use_container_width=True)
                c_b.image(s_img2, caption=f"Follow-up: {latest.get('file2_name')} ({latest.get('date2_label')})", use_container_width=True)
                c_h.image(heatmap, caption="Visual Change Map (RGB delta)" if not is_kn else "ದೃಶ್ಯ ಬದಲಾವಣೆ ನಕ್ಷೆ", use_container_width=True)
            else:
                c_a, c_b = st.columns(2)
                c_a.image(s_img1, caption=f"Day 1: {latest.get('file1_name')}", use_container_width=True)
                c_b.image(s_img2, caption=f"Follow-up: {latest.get('file2_name')}", use_container_width=True)

        metrics = latest.get("metrics") or {}
        if metrics:
            k1, k2, k3, k4 = st.columns(4)
            k1.metric("Overall RGB Change" if not is_kn else "ಒಟ್ಟು RGB ವ್ಯತ್ಯಾಸ", f"{metrics['mean_rgb_diff_pct']:.1f}%")
            k2.metric("Peak Patch Shift" if not is_kn else "ಗರಿಷ್ಠ ಭಾಗದ ಬದಲಾವಣೆ", f"{metrics['max_patch_diff_pct']:.1f}%")
            k3.metric("Texture Difference" if not is_kn else "ಮೇಲ್ಮೈ ವಿನ್ಯಾಸ ವ್ಯತ್ಯಾಸ", f"{metrics['texture_diff_pct']:.1f}%")
            k4.metric("Green Foliage Shift" if not is_kn else "ಹಸಿರು ಬದಲಾವಣೆ", f"{metrics['green_delta_pct']:+.1f}%")

            st.markdown("#### " + ("ಗಮನಿಸಿದ ದೃಶ್ಯ ಬದಲಾವಣೆಗಳು" if is_kn else "Detected Visible Changes (RGB Processing)"))
            for item in (latest["visual_changes_kn"] if is_kn else latest["visual_changes_en"]):
                st.markdown(f"- {item}")

        # --- 4. Farmer-Friendly Bilingual Explanation (English + Kannada always clear) ---
        st.markdown("---")
        st.subheader("3. " + ("ರೈತ ಸ್ನೇಹಿ ವಿವರಣೆ (English & ಕನ್ನಡ)" if is_kn else "Farmer-Friendly Explanation (English & Kannada)"))
        exp_en, exp_kn = st.columns(2)
        with exp_en:
            st.markdown(
                f"<div class='agro-card'><h4>🇬🇧 Simple English Guidance</h4>"
                f"<p>{latest['explanation_en']}</p><ul>"
                + "".join(f"<li>{r}</li>" for r in latest["recommendations_en"])
                + "</ul></div>",
                unsafe_allow_html=True,
            )
        with exp_kn:
            st.markdown(
                f"<div class='agro-card'><h4>🇮🇳 ಕನ್ನಡ ವಿವರಣೆ (Kannada)</h4>"
                f"<p>{latest['explanation_kn']}</p><ul>"
                + "".join(f"<li>{r}</li>" for r in latest["recommendations_kn"])
                + "</ul></div>",
                unsafe_allow_html=True,
            )

        if st.button(
            "🔍 ಇತ್ತೀಚಿನ ಎಲೆ ಫೋಟೋವನ್ನು ಸಸ್ಯ ಸ್ಕ್ಯಾನರ್‌ನಲ್ಲಿ ಪರಿಶೀಲಿಸಿ"
            if is_kn
            else "🔍 Check Latest Leaf Photo in Plant Disease Scanner",
            key="ai_inv_to_scanner",
        ):
            go_to("scan")
            st.rerun()

    # --- 5. Advanced Sensor Integration (Future Hardware Integration Only) ---
    st.markdown("---")
    st.subheader("4. " + ("ಮುಂದುವರಿದ ಸಂವೇದಕ ಸಂಯೋಜನೆ (ಭವಿಷ್ಯದ ತಂತ್ರಜ್ಞಾನ)" if is_kn else "Advanced Sensor Integration (Future Hardware Roadmap)"))
    s1, s2 = st.columns(2)
    with s1:
        st.markdown(
            f"""
            <div class="agro-card">
                <span class="agro-badge-warn">{'ಭವಿಷ್ಯದ ಸಂಯೋಜನೆ · ಸಂಪರ್ಕಗೊಂಡಿಲ್ಲ' if is_kn else 'Future Integration · Not Connected'}</span>
                <h4 style="margin-top:0.65rem">{'📡 ಮಲ್ಟಿಸ್ಪೆಕ್ಟ್ರಲ್ ಸಂವೇದಕಗಳು (Multispectral / NDVI)' if is_kn else '📡 Multispectral Sensors (NDVI & Red-Edge)'}</h4>
                <p>{'ಸಾಮಾನ್ಯ ಕ್ಯಾಮೆರಾ ಕೇವಲ ಕೆಂಪು-ಹಸಿರು-ನೀಲಿ (RGB) ಬೆಳಕನ್ನು ನೋಡುತ್ತದೆ. ನಿಜವಾದ ಅಗೋಚರ ಪತ್ರಹರಿತ್ತಿನ (chlorophyll) ಒತ್ತಡವನ್ನು ಅಳೆಯಲು NIR ಮತ್ತು Red-Edge ಬ್ಯಾಂಡ್‌ಗಳಿರುವ ಮಲ್ಟಿಸ್ಪೆಕ್ಟ್ರಲ್ ಕ್ಯಾಮೆರಾ ಅಗತ್ಯವಿರುತ್ತದೆ.' if is_kn else 'Standard smartphone RGB cameras see only visible wavelengths. Measuring true pre-symptomatic chlorophyll stress requires Near-Infrared (NIR) and Red-Edge multispectral sensors to compute NDVI/NDRE.'}</p>
                <p><strong>{'ಪ್ರಸ್ತುತ ಸ್ಥಿತಿ:' if is_kn else 'Current Status:'}</strong> {'ಯಾವುದೇ ಮಲ್ಟಿಸ್ಪೆಕ್ಟ್ರಲ್ ಹಾರ್ಡ್‌ವೇರ್ ಸಂಪರ್ಕಗೊಂಡಿಲ್ಲ (ನಕಲಿ ಡೇಟಾ ಸೃಷ್ಟಿಸಲಾಗುವುದಿಲ್ಲ).' if is_kn else 'No multispectral sensor hardware connected (no simulated measurements generated).'}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with s2:
        st.markdown(
            f"""
            <div class="agro-card">
                <span class="agro-badge-warn">{'ಭವಿಷ್ಯದ ಸಂಯೋಜನೆ · ಸಂಪರ್ಕಗೊಂಡಿಲ್ಲ' if is_kn else 'Future Integration · Not Connected'}</span>
                <h4 style="margin-top:0.65rem">{'🌡️ ಥರ್ಮಲ್ ಇನ್‌ಫ್ರಾರೆಡ್ ಸಂವೇದಕಗಳು (Thermal Canopy Temp)' if is_kn else '🌡️ Thermal Infrared Canopy Sensors'}</h4>
                <p>{'ನೀರಿನ ಒತ್ತಡ ಅಥವಾ ಬೇರಿನ ತೊಂದರೆ ಕಣ್ಣಿಗೆ ಕಾಣುವ ಮೊದಲೇ ಎಲೆಯ ಉಷ್ಣಾಂಶ ಸ್ವಲ್ಪ ಹೆಚ್ಚಾಗಬಹುದು. LWIR ಥರ್ಮಲ್ ಕ್ಯಾಮೆರಾ ಹಾರ್ಡ್‌ವೇರ್ ಸಂಯೋಜನೆಗೆ ಈ ವಿಭಾಗವನ್ನು ಮೀಸಲಿಡಲಾಗಿದೆ.' if is_kn else 'Canopy temperature shifts slightly before visible wilting when leaf transpiration slows. This integration slot is reserved for calibrated Long-Wave Infrared (LWIR) thermal sensors.'}</p>
                <p><strong>{'ಪ್ರಸ್ತುತ ಸ್ಥಿತಿ:' if is_kn else 'Current Status:'}</strong> {'ಯಾವುದೇ ಥರ್ಮಲ್ ಸೆನ್ಸರ್ ಸಂಪರ್ಕಗೊಂಡಿಲ್ಲ (ನಕಲಿ ತಾಪಮಾನ ತೋರಿಸಲಾಗುವುದಿಲ್ಲ).' if is_kn else 'No thermal camera connected (no simulated temperature values generated).'}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # --- 6. Monitoring History ---
    st.markdown("---")
    st.subheader("5. " + ("ಮೇಲ್ವಿಚಾರಣಾ ಇತಿಹಾಸ (Monitoring History)" if is_kn else "Monitoring History"))
    inv_history = st.session_state.get("agroinvisible_history", [])
    if not inv_history:
        st.caption(
            "ಇನ್ನೂ ಯಾವುದೇ ಎಲೆ ಹೋಲಿಕೆ ದಾಖಲಾಗಿಲ್ಲ. ಮೇಲೆ ಎರಡು ಫೋಟೋಗಳನ್ನು ಹೋಲಿಸಿದಾಗ ಇತಿಹಾಸ ಇಲ್ಲಿ ಕಾಣಿಸುತ್ತದೆ."
            if is_kn
            else "No plant stress comparisons saved in this session yet. Compare two photos above to build your timeline."
        )
        return

    if st.button("ಇತಿಹಾಸ ತೆರವುಗೊಳಿಸಿ" if is_kn else "Clear Monitoring History", key="ai_inv_clear_hist"):
        st.session_state["agroinvisible_history"] = []
        st.rerun()

    for idx, entry in enumerate(inv_history):
        m = entry.get("metrics") or {}
        title = (
            f"{entry.get('plant_label') or 'Plant'} ({entry.get('date1_label')} → {entry.get('date2_label')}) "
            f"— {entry.get('outcome')} · RGB {m.get('mean_rgb_diff_pct', 0):.1f}%"
        )
        with st.expander(title, expanded=(idx == 0)):
            h1, h2, h3 = st.columns(3)
            if entry.get("img1_bytes"):
                h1.image(entry["img1_bytes"], caption=entry.get("file1_name"), use_container_width=True)
            if entry.get("img2_bytes"):
                h2.image(entry["img2_bytes"], caption=entry.get("file2_name"), use_container_width=True)
            if entry.get("heatmap_png_bytes"):
                h3.image(entry["heatmap_png_bytes"], caption="Visual Change Map", use_container_width=True)
            st.write(entry["explanation_kn"] if is_kn else entry["explanation_en"])


def render_agrosignal_page(lang: str) -> None:
    """
    Renders AgroSignal AI – Plant Stress Fingerprint inside a guarded error boundary
    so unexpected dependency or database errors never crash AgroScan AI.
    """
    is_kn = lang == "kn"
    try:
        from datetime import date, timedelta

        from agrosignal import (
            CATEGORY_CHANGED,
            CATEGORY_IMPROVED,
            CATEGORY_SIMILAR,
            FEATURE_META,
            FEATURE_NAMES,
            check_runtime_dependencies,
            compare_fingerprints,
            delete_observation,
            generate_stress_fingerprint,
            list_observations,
            save_observation,
        )
    except Exception as exc:
        st.error(
            f"AgroSignal module could not load cleanly ({exc}). Other AgroScan AI features remain unaffected."
        )
        return

    st.header(
        "🧬 "
        + (
            "AgroSignal AI – ಸಸ್ಯ ಒತ್ತಡ ಫಿಂಗರ್‌ಪ್ರಿಂಟ್ (Plant Stress Fingerprint)"
            if is_kn
            else "AgroSignal AI – Plant Stress Fingerprint"
        )
    )
    st.write(
        "ಎಲೆಯ ಫೋಟೋವನ್ನು 6 ಪ್ರಮಾಣೀಕೃತ ದೃಶ್ಯ ಸಂಖ್ಯೆಗಳಾಗಿ (0.0–1.0) ಪರಿವರ್ತಿಸಿ, ಬಣ್ಣ ಮತ್ತು ವಿನ್ಯಾಸದ ಮಾದರಿಯನ್ನು ಸಮಯದೊಂದಿಗೆ ಹೋಲಿಸಿ."
        if is_kn
        else "Convert a plant leaf photo into 6 normalised visual indicators (0.000–1.000), visualise patterns, save to SQLite history, and compare across dates."
    )

    deps = check_runtime_dependencies()
    if deps.get("missing_optional"):
        notice_badge = "ಬ್ಯಾಕ್‌ಎಂಡ್: NumPy + Pillow" if is_kn else "Image Engine: NumPy + Pillow"
        notice_copy = (
            "ಐಚ್ಛಿಕ <code>opencv-python</code> ಪ್ಯಾಕೇಜ್ ಇನ್‌ಸ್ಟಾಲ್ ಆಗಿಲ್ಲ — ಪ್ರಸ್ತುತ NumPy + Pillow ಬ್ಯಾಕ್‌ಎಂಡ್ ಸ್ವಯಂಚಾಲಿತವಾಗಿ ಸುರಕ್ಷಿತವಾಗಿ ಕಾರ್ಯನಿರ್ವಹಿಸುತ್ತಿದೆ."
            if is_kn
            else "Optional <code>opencv-python</code> is not installed in this environment — AgroSignal is running normally using its built-in NumPy + Pillow fallback."
        )
        st.markdown(
            f"<div class='agrosignal-subtle-notice'><span class='agrosignal-subtle-badge'>{notice_badge}</span>"
            f"<span>{notice_copy}</span></div>",
            unsafe_allow_html=True,
        )

    st.caption(
        "Workflow: Upload leaf image → Extract 6 visual features → Display bars & radar chart → Save SQLite observation → Compare same plant across dates."
    )

    tab_single, tab_compare, tab_history = st.tabs(
        [
            "1. Extract & Save Fingerprint" if not is_kn else "1. ಫಿಂಗರ್‌ಪ್ರಿಂಟ್ ಪಡೆಯಿರಿ ಮತ್ತು ಉಳಿಸಿ",
            "2. Compare Two Dates" if not is_kn else "2. ಎರಡು ದಿನಗಳನ್ನು ಹೋಲಿಸಿ",
            "3. SQLite Plant History" if not is_kn else "3. SQLite ಸಸ್ಯ ಇತಿಹಾಸ",
        ]
    )

    # ---- TAB 1: SINGLE LEAF FINGERPRINT + VISUALISATION + SAVE ----
    with tab_single:
        up = st.file_uploader(
            "ಎಲೆಯ ಚಿತ್ರವನ್ನು ಅಪ್‌ಲೋಡ್ ಮಾಡಿ (JPG, PNG, WEBP · ಗರಿಷ್ಠ 10 MB)"
            if is_kn
            else f"Upload a plant leaf photo (JPG, PNG, WEBP · max {MAX_UPLOAD_MB} MB)",
            type=["jpg", "jpeg", "png", "webp"],
            help=f"Accepted formats: JPG, PNG, WEBP (up to {MAX_UPLOAD_MB} MB).",
            key="asig_uploader",
        )
        up_bytes, up_name = _validate_leaf_upload(up, is_kn)
        run_model_too = st.checkbox(
            "ಈಗಿರುವ AgroScan ResNet-34 ರೋಗ ತಪಾಸಣೆಯನ್ನೂ ಜೊತೆಯಲ್ಲಿ ಚಲಾಯಿಸಿ (ಐಚ್ಛಿಕ)"
            if is_kn
            else "Also attach existing AgroScan leaf disease screening (optional)",
            value=True,
            key="asig_run_existing_model",
        )

        st.caption("ಅಥವಾ ಮಾದರಿ ಎಲೆಯ ಫೋಟೋದೊಂದಿಗೆ ಪರೀಕ್ಷಿಸಿ:" if is_kn else "Or test with sample leaf images:")
        scols = st.columns(len(SAMPLE_IMAGES))
        picked_sample_bytes = None
        picked_sample_name = None
        for idx, sample in enumerate(SAMPLE_IMAGES):
            lbl = sample["label_kn"] if is_kn else sample["label_en"]
            if sample["path"].is_file() and scols[idx].button(lbl, key=f"asig_sample_{sample['id']}", use_container_width=True):
                picked_sample_bytes = sample["path"].read_bytes()
                picked_sample_name = sample["path"].name

        active_bytes = up_bytes if up_bytes is not None else picked_sample_bytes
        active_name = up_name if up_name is not None else picked_sample_name

        if active_bytes is not None and active_name:
            if up_bytes is not None:
                st.image(active_bytes, caption=active_name, width=300)
                trigger_extract = st.button(
                    "ಫಿಂಗರ್‌ಪ್ರಿಂಟ್ ಲೆಕ್ಕಾಚಾರ ಮಾಡಿ" if is_kn else "Generate Plant Stress Fingerprint",
                    type="primary",
                    key="asig_generate_btn",
                )
            else:
                trigger_extract = True

            if trigger_extract:
                fp_res = generate_stress_fingerprint(active_bytes)
                pred_text = ""
                if run_model_too and fp_res.get("status") == "ok":
                    try:
                        from agroscan_ml import analyze_uploaded_leaf

                        model, class_names = get_cached_detector()
                        ml_out = analyze_uploaded_leaf(active_bytes, active_name, model, class_names, language=lang)
                        if ml_out.get("is_clear_image"):
                            pred_text = f"{ml_out.get('plant_name')}: {ml_out.get('possible_disease')} ({ml_out.get('confidence')}%)"
                    except FileNotFoundError:
                        pred_text = "Existing disease model files missing (skipped cleanly)"
                    except Exception as ml_exc:
                        pred_text = f"Disease model skipped ({ml_exc})"

                st.session_state["agrosignal_latest"] = {**fp_res, "file_name": active_name}
                st.session_state["agrosignal_img_bytes"] = active_bytes
                st.session_state["agrosignal_disease_pred"] = pred_text
                st.rerun()

        latest_fp = st.session_state.get("agrosignal_latest")
        if latest_fp:
            linked_pred = st.session_state.get("agrosignal_disease_pred", "")
            if linked_pred and latest_fp.get("status") == "ok":
                st.info(
                    f"**{'ಪ್ರಸ್ತುತ AgroScan ದೃಶ್ಯ ಅಂದಾಜು (ಪ್ರತ್ಯೇಕ):' if is_kn else 'Existing AgroScan Screening (Kept Separate):'}** {linked_pred}"
                )
            render_stress_fingerprint_section(
                fp_res=latest_fp,
                lang=lang,
                context_key="standalone_tab1",
                disease_pred=linked_pred,
                default_file_name=latest_fp.get("file_name", "leaf.jpg"),
                scan_history=st.session_state.get("scan_history", []),
            )

    # ---- TAB 2: COMPARE AGAINST SAVED PLANT ID OR TWO PHOTOS ----
    with tab_compare:
        st.write(
            "ಹಿಂದೆ SQLite ನಲ್ಲಿ ಉಳಿಸಿದ ಸಸ್ಯದ ಗುರುತು (Plant ID) ಜೊತೆ ಹೊಸ ಫೋಟೋವನ್ನು ಹೋಲಿಸಿ, ಅಥವಾ ಎರಡು ಫೋಟೋಗಳನ್ನು ನೇರವಾಗಿ ಹೋಲಿಸಿ."
            if is_kn
            else "Compare a new leaf photo of the SAME plant against an earlier saved Plant ID in SQLite, or compare two leaf photos side by side."
        )

        cmp_mode = st.radio(
            "ಹೋಲಿಕೆ ವಿಧಾನ" if is_kn else "Choose comparison mode",
            options=["saved_plant", "two_photos"],
            format_func=lambda m: (
                ("ಉಳಿಸಿದ Plant ID ಜೊತೆ ಹೊಸ ಫೋಟೋ ಹೋಲಿಸಿ (SQLite)" if is_kn else "Compare new photo against saved Plant ID (SQLite)")
                if m == "saved_plant"
                else ("ಎರಡು ಫೋಟೋಗಳನ್ನು ಅಕ್ಕಪಕ್ಕದಲ್ಲಿ ಹೋಲಿಸಿ" if is_kn else "Compare two uploaded leaf photos side by side")
            ),
            horizontal=True,
            key="asig_cmp_mode",
        )

        h_path = ROOT_DIR / "public" / "images" / "sample-healthy-leaf.jpg"
        eb_path = ROOT_DIR / "public" / "images" / "sample-early-blight.jpg"

        if cmp_mode == "saved_plant":
            saved_list = list_observations(limit=30)
            records = saved_list.get("records") or [] if saved_list.get("ok") else []
            if not records:
                st.info(
                    "ಇನ್ನೂ ಯಾವುದೇ Plant ID SQLite ನಲ್ಲಿ ಉಳಿಸಲಾಗಿಲ್ಲ. ಮೊದಲು '1. Extract & Save Fingerprint' ನಲ್ಲಿ ಫೋಟೋ ಉಳಿಸಿ, ಅಥವಾ ಪಕ್ಕದ 'Compare two uploaded leaf photos side by side' ಆಯ್ಕೆಯನ್ನು ಬಳಸಿ."
                    if is_kn
                    else "No saved Plant IDs found in SQLite yet. Save a scan in Tab 1 first, or switch above to compare two photos side by side."
                )
            else:
                rec_idx = st.selectbox(
                    "ಹಿಂದಿನ ಸಸ್ಯ ದಾಖಲೆ (Plant ID) ಆರಿಸಿ" if is_kn else "Select earlier saved Plant ID record",
                    options=list(range(len(records))),
                    format_func=lambda i: f"{records[i]['plant_id']} · {records[i]['crop_name'] or 'Crop'} · {records[i]['image_date']}",
                    key="asig_cmp_saved_rec",
                )
                up_new = st.file_uploader(
                    f"{'ಇದೇ ಸಸ್ಯದ ಹೊಸ ಎಲೆಯ ಫೋಟೋ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ' if is_kn else 'Upload new leaf photo of this SAME plant'} (max {MAX_UPLOAD_MB} MB)",
                    type=["jpg", "jpeg", "png", "webp"],
                    help=f"Accepted formats: JPG, PNG, WEBP (up to {MAX_UPLOAD_MB} MB).",
                    key="asig_cmp_new_saved",
                )
                new_b, _ = _validate_leaf_upload(up_new, is_kn)
                if new_b and st.button(
                    "ಉಳಿಸಿದ ಫಿಂಗರ್‌ಪ್ರಿಂಟ್ ಜೊತೆ ಹೋಲಿಸಿ" if is_kn else "Compare with Saved Fingerprint",
                    type="primary",
                    key="asig_cmp_saved_btn",
                ):
                    chosen_rec = records[rec_idx]
                    fp_prev_saved = {"status": "ok", "features": chosen_rec["features"], "vector": chosen_rec["vector"]}
                    fp_curr_new = generate_stress_fingerprint(new_b)
                    cmp_res = compare_fingerprints(fp_prev_saved, fp_curr_new)
                    st.session_state["agrosignal_compare"] = {
                        "prev_bytes": None,
                        "curr_bytes": new_b,
                        "prev_label": f"{chosen_rec['plant_id']} ({chosen_rec['image_date']})",
                        "curr_label": "New Photo",
                        "fp_prev": fp_prev_saved,
                        "fp_curr": fp_curr_new,
                        "cmp": cmp_res,
                    }
                    st.rerun()
        else:
            c1, c2 = st.columns(2)
            with c1:
                up_prev = st.file_uploader(
                    f"Previous Date Leaf Photo (max {MAX_UPLOAD_MB} MB)",
                    type=["jpg", "jpeg", "png", "webp"],
                    help=f"Accepted formats: JPG, PNG, WEBP (up to {MAX_UPLOAD_MB} MB).",
                    key="asig_cmp_prev",
                )
            with c2:
                up_curr = st.file_uploader(
                    f"Current Date Leaf Photo (max {MAX_UPLOAD_MB} MB)",
                    type=["jpg", "jpeg", "png", "webp"],
                    help=f"Accepted formats: JPG, PNG, WEBP (up to {MAX_UPLOAD_MB} MB).",
                    key="asig_cmp_curr",
                )

            st.caption("Or run an instant sample comparison:")
            qb1, qb2 = st.columns(2)

            prev_b, _ = _validate_leaf_upload(up_prev, is_kn)
            curr_b, _ = _validate_leaf_upload(up_curr, is_kn)
            run_cmp = False

            if h_path.is_file() and qb1.button("Sample: Healthy vs. Healthy (Similar)", key="asig_cmp_same", use_container_width=True):
                prev_b, curr_b, run_cmp = h_path.read_bytes(), h_path.read_bytes(), True
            if h_path.is_file() and eb_path.is_file() and qb2.button("Sample: Healthy vs. Spotted Leaf (Changed)", key="asig_cmp_diff", use_container_width=True):
                prev_b, curr_b, run_cmp = h_path.read_bytes(), eb_path.read_bytes(), True

            if prev_b and curr_b and not run_cmp:
                run_cmp = st.button("Compare Two Fingerprints", type="primary", key="asig_cmp_btn")

            if run_cmp and prev_b and curr_b:
                fp_prev = generate_stress_fingerprint(prev_b)
                fp_curr = generate_stress_fingerprint(curr_b)
                cmp_res = compare_fingerprints(fp_prev, fp_curr)
                st.session_state["agrosignal_compare"] = {
                    "prev_bytes": prev_b,
                    "curr_bytes": curr_b,
                    "prev_label": "Previous Photo",
                    "curr_label": "Current Photo",
                    "fp_prev": fp_prev,
                    "fp_curr": fp_curr,
                    "cmp": cmp_res,
                }
                st.rerun()

        cmp_state = st.session_state.get("agrosignal_compare")
        if cmp_state:
            if cmp_state.get("prev_bytes") and cmp_state.get("curr_bytes"):
                i1, i2 = st.columns(2)
                i1.image(cmp_state["prev_bytes"], caption=cmp_state.get("prev_label", "Previous Date Leaf"), use_container_width=True)
                i2.image(cmp_state["curr_bytes"], caption=cmp_state.get("curr_label", "Current Date Leaf"), use_container_width=True)
            elif cmp_state.get("curr_bytes"):
                st.image(cmp_state["curr_bytes"], caption=f"New photo compared against {cmp_state.get('prev_label', 'Saved Plant')}", width=280)

            cmp = cmp_state["cmp"]
            cat = cmp["category"]
            cat_disp = cmp["category_kn"] if is_kn else cat
            if cat == CATEGORY_SIMILAR:
                st.success(f"**{cat_disp}** — {cmp['summary_kn'] if is_kn else cmp['summary_en']}")
            elif cat == CATEGORY_CHANGED:
                st.error(f"**{cat_disp}** — {cmp['summary_kn'] if is_kn else cmp['summary_en']}")
            else:
                st.warning(f"**{cat_disp}** — {cmp['summary_kn'] if is_kn else cmp['summary_en']}")

            st.caption(cmp["caveat_kn"] if is_kn else cmp["caveat_en"])

            if cmp.get("comparable"):
                f_prev = cmp_state["fp_prev"]["features"]
                f_curr = cmp_state["fp_curr"]["features"]

                changed = cmp.get("changed_features") or []
                if changed:
                    st.markdown("**" + ("ಯಾವ ದೃಶ್ಯ ಲಕ್ಷಣಗಳು ಬದಲಾಗಿವೆ:" if is_kn else "Visual characteristics that changed:") + "**")
                    for ch in changed:
                        lbl_ch = ch["label_kn"] if is_kn else ch["label_en"]
                        dir_ch = ch["direction_kn"] if is_kn else ch["direction_en"]
                        st.markdown(f"- **{lbl_ch}** {dir_ch} ({ch['previous']:.2f} → {ch['current']:.2f})")
                else:
                    st.info("ಯಾವುದೇ ದೃಶ್ಯ ಲಕ್ಷಣಗಳಲ್ಲಿ ದೊಡ್ಡ ವ್ಯತ್ಯಾಸ ಕಂಡುಬಂದಿಲ್ಲ." if is_kn else "All six visual characteristics remained steady.")

                # Simple farmer-friendly side-by-side bar comparison chart
                import pandas as pd
                import plotly.express as px
                import plotly.graph_objects as go

                comp_rows = []
                for name in FEATURE_NAMES:
                    lbl_f = FEATURE_META[name]["label_kn" if is_kn else "label_en"]
                    comp_rows.append({"Feature": lbl_f, "Score": f_prev[name], "Scan": "Earlier" if not is_kn else "ಹಿಂದಿನದು"})
                    comp_rows.append({"Feature": lbl_f, "Score": f_curr[name], "Scan": "Current" if not is_kn else "ಪ್ರಸ್ತುತ"})
                fig_bar_cmp = px.bar(
                    pd.DataFrame(comp_rows),
                    x="Score",
                    y="Feature",
                    color="Scan",
                    barmode="group",
                    range_x=[0, 1],
                    color_discrete_sequence=["#8c7a6b", "#2d6636"],
                    title="Previous vs. Current Fingerprint Comparison" if not is_kn else "ಹಿಂದಿನ ಮತ್ತು ಪ್ರಸ್ತುತ ಫಿಂಗರ್‌ಪ್ರಿಂಟ್ ಹೋಲಿಕೆ",
                )
                fig_bar_cmp.update_layout(
                    height=340,
                    paper_bgcolor="#faf8f2",
                    plot_bgcolor="#faf8f2",
                    font=dict(color="#162418"),
                    title_font=dict(color="#162418"),
                    legend=dict(font=dict(color="#162418")),
                )
                fig_bar_cmp.update_xaxes(gridcolor="rgba(24,34,24,0.12)", tickfont=dict(color="#2c382b"), title_font=dict(color="#162418"))
                fig_bar_cmp.update_yaxes(tickfont=dict(color="#2c382b"), title_font=dict(color="#162418"))
                st.plotly_chart(fig_bar_cmp, use_container_width=True)

                with st.expander("🔬 " + ("ಹೆಚ್ಚಿನ ವಿವರಗಳು (ರೇಡಾರ್ ಮತ್ತು ನಿಖರ ಸಂಖ್ಯೆಗಳು)" if is_kn else "More details (Radar Overlay & Exact Numeric Table)"), expanded=False):
                    rows = []
                    for name in FEATURE_NAMES:
                        rows.append(
                            {
                                "Feature": FEATURE_META[name]["label_kn" if is_kn else "label_en"],
                                "Previous": f_prev[name],
                                "Current": f_curr[name],
                                "Difference (Curr - Prev)": f"{cmp['deltas'][name]:+.3f}",
                            }
                        )
                    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

                    theta = [FEATURE_META[n]["label_en"] for n in FEATURE_NAMES]
                    r_prev = [f_prev[n] for n in FEATURE_NAMES]
                    r_curr = [f_curr[n] for n in FEATURE_NAMES]
                    fig_cmp = go.Figure()
                    fig_cmp.add_trace(go.Scatterpolar(r=r_prev + [r_prev[0]], theta=theta + [theta[0]], fill="toself", name="Previous"))
                    fig_cmp.add_trace(go.Scatterpolar(r=r_curr + [r_curr[0]], theta=theta + [theta[0]], fill="toself", name="Current"))
                    fig_cmp.update_layout(
                        polar=dict(
                            bgcolor="#faf8f2",
                            radialaxis=dict(visible=True, range=[0, 1], gridcolor="rgba(24,34,24,0.14)", tickfont=dict(color="#2c382b")),
                            angularaxis=dict(gridcolor="rgba(24,34,24,0.14)", tickfont=dict(color="#2c382b")),
                        ),
                        height=360,
                        paper_bgcolor="#faf8f2",
                        font=dict(color="#162418"),
                        title="Previous vs Current Fingerprint Overlay",
                        title_font=dict(color="#162418"),
                        legend=dict(font=dict(color="#162418")),
                    )
                    st.plotly_chart(fig_cmp, use_container_width=True)

    # ---- TAB 3: SQLITE HISTORICAL RECORDS ----
    with tab_history:
        filter_id = st.text_input(
            "Filter by Plant ID (leave blank to show all)" if not is_kn else "ಸಸ್ಯದ ID ಮೂಲಕ ಹುಡುಕಿ",
            key="asig_hist_filter",
        )
        hist = list_observations(plant_id=filter_id or None, limit=30)
        if not hist["ok"]:
            st.error(hist["error"])
        elif not hist["records"]:
            st.info(
                "No SQLite observations saved yet. Extract a fingerprint in Tab 1 and save it."
                if not is_kn
                else "ಇನ್ನೂ ಯಾವುದೇ SQLite ದಾಖಲೆಗಳಿಲ್ಲ. ಮೊದಲ ಟ್ಯಾಬ್‌ನಲ್ಲಿ ಫಿಂಗರ್‌ಪ್ರಿಂಟ್ ಉಳಿಸಿ."
            )
        else:
            for rec in hist["records"]:
                title = f"{rec['plant_id']} · {rec['crop_name'] or 'Crop'} · {rec['image_date']}"
                with st.expander(title, expanded=False):
                    if rec["disease_prediction"]:
                        st.write(f"**Disease prediction:** {rec['disease_prediction']}")
                    st.json(rec["features"])
                    if st.button("Delete Record", key=f"asig_del_{rec['id']}"):
                        delete_observation(rec["id"])
                        st.rerun()


def render_field_tracker_page(lang: str) -> None:
    """
    Farmer-first Weather & Field Check-In page:
    - Large Kannada / English selector buttons
    - Simple "Today's weather" card with large icon, clear color, few words, and aloud TTS button
    - Zero-typing location options: Saved Fields, Device GPS, Speak Town Mic, plus simple manual fallback
    - Technical API setup tucked strictly inside collapsed Admin/Developer area
    - Simple Check-In flow with 1-tap observation chips + Record field check-in form + date-ordered log
    """
    from datetime import date
    from html import escape
    import streamlit.components.v1 as components

    from weather_checkin import (
        CROP_STAGE_KN,
        CROP_STAGES,
        DISTRICT_VARIATION_NOTE_EN,
        DISTRICT_VARIATION_NOTE_KN,
        KARNATAKA_DISTRICTS,
        OPEN_METEO_ATTRIBUTION,
        OPEN_METEO_LICENSE_NOTE_EN,
        OPEN_METEO_LICENSE_NOTE_KN,
        REMINDER_FREQUENCIES,
        build_location_helper_widget_html,
        build_weather_speech_widget_html,
        clear_weather_cache,
        delete_monitored_field,
        fetch_all_karnataka_districts_weather,
        fetch_karnataka_district_weather,
        fetch_weather_and_forecast,
        fetch_weather_for_coordinates,
        format_weather_snapshot,
        get_weather_api_config,
        is_checkin_due,
        list_field_checkins,
        list_monitored_fields,
        log_field_checkin,
        save_monitored_field,
        update_field_monitoring,
    )

    is_kn = lang == "kn"
    st.header("🌦️ " + ("ಹವಾಮಾನ ಮತ್ತು ಜಮೀನು ತಪಾಸಣೆ" if is_kn else "Today's Weather & Field Check-In"))

    # Large clearly labeled Language buttons right at the top
    l1, l2, _ = st.columns([1, 1, 1.4])
    if l1.button(
        "🇮🇳 ಕನ್ನಡ (Kannada)",
        key="wf_lang_kn",
        type="primary" if is_kn else "secondary",
        use_container_width=True,
    ):
        if not is_kn:
            st.session_state["language"] = "kn"
            st.rerun()
    if l2.button(
        "🇬🇧 English",
        key="wf_lang_en",
        type="primary" if not is_kn else "secondary",
        use_container_width=True,
    ):
        if is_kn:
            st.session_state["language"] = "en"
            st.rerun()

    fields_res = list_monitored_fields()
    saved_fields = fields_res.get("records") or [] if fields_res.get("ok") else []

    if not saved_fields and st.session_state.get("tracked_fields"):
        for legacy in st.session_state["tracked_fields"]:
            if legacy.get("name") and legacy.get("crop") and legacy.get("location"):
                save_monitored_field(legacy["name"], legacy["crop"], legacy["location"])
        saved_fields = list_monitored_fields().get("records") or []

    due_fields = [f for f in saved_fields if is_checkin_due(f)]
    if due_fields:
        due_names = ", ".join(f["field_name"] for f in due_fields[:3])
        st.warning(
            f"🔔 **{'ಇಂದು ಜಮೀನು ನೋಡುವ ಸಮಯ:' if is_kn else 'Time to check field:'}** {due_names}"
        )

    # ==========================================================
    # STEP 1: PICK A KARNATAKA DISTRICT OR PLACE & SEE TODAY'S WEATHER
    # ==========================================================
    st.subheader("1. " + ("ಕರ್ನಾಟಕದ ಜಿಲ್ಲೆ ಅಥವಾ ಊರಿನ ಹವಾಮಾನ ನೋಡಿ" if is_kn else "Pick a Karnataka District or Town & See Today's Weather"))

    district_names = [d["district_en"] for d in KARNATAKA_DISTRICTS]
    district_meta_map = {d["district_en"]: d for d in KARNATAKA_DISTRICTS}
    current_dist = st.session_state.get("selected_karnataka_district", "Mandya")
    if current_dist not in district_meta_map:
        current_dist = "Mandya"

    dc1, dc2 = st.columns([1.75, 1])
    chosen_district = dc1.selectbox(
        "ಕರ್ನಾಟಕ ಜಿಲ್ಲೆ ಹುಡುಕಿ ಮತ್ತು ಆರಿಸಿ (ಎಲ್ಲಾ 31 ಜಿಲ್ಲೆಗಳು)" if is_kn else "Search & select a Karnataka district (all 31 districts)",
        options=district_names,
        index=district_names.index(current_dist),
        format_func=lambda d_en: (
            f"{district_meta_map[d_en]['district_kn']} ({d_en} · ಕೇಂದ್ರ: {district_meta_map[d_en]['hq_town_kn']})"
            if is_kn
            else f"{d_en} (HQ: {district_meta_map[d_en]['hq_town_en']})"
        ),
        key="wf_district_select",
        on_change=_sync_persisted_state,
        args=("wf_district_select", "selected_karnataka_district"),
    )
    if dc2.button(
        "🌦️ ಜಿಲ್ಲಾ ಹವಾಮಾನ ನೋಡಿ" if is_kn else "🌦️ See District Weather",
        type="primary",
        key="wf_district_btn",
        use_container_width=True,
    ):
        st.session_state["weather_loc_error"] = ""
        st.session_state["selected_karnataka_district"] = chosen_district
        st.session_state["weather_query_location"] = district_meta_map[chosen_district]["hq_town_en"]
        with st.spinner("ಜಿಲ್ಲಾ ಕೇಂದ್ರದ ಹವಾಮಾನ ತರಲಾಗುತ್ತಿದೆ..." if is_kn else f"Loading live weather for {chosen_district} HQ..."):
            st.session_state["latest_weather"] = fetch_karnataka_district_weather(chosen_district, language=lang)
        st.rerun()

    if saved_fields:
        st.caption("ಉಳಿಸಿದ ಜಮೀನು ಒತ್ತಿ (1 ಟ್ಯಾಪ್):" if is_kn else "Tap a saved field:")
        sf_cols = st.columns(min(4, len(saved_fields)))
        for idx, sf in enumerate(saved_fields[:4]):
            if sf_cols[idx].button(
                f"🌱 {sf['field_name']} ({sf['location']})",
                key=f"wf_quick_field_{sf['id']}",
                use_container_width=True,
            ):
                st.session_state["weather_loc_error"] = ""
                st.session_state["weather_query_location"] = sf["location"]
                with st.spinner("ಹವಾಮಾನ ತರಲಾಗುತ್ತಿದೆ..." if is_kn else "Checking weather..."):
                    st.session_state["latest_weather"] = fetch_weather_and_forecast(sf["location"], language=lang)
                st.rerun()

    # Zero-typing device GPS + voice village selector
    components.html(build_location_helper_widget_html(language=lang), height=92)

    loc_err_code = st.session_state.get("weather_loc_error", "")
    if loc_err_code:
        if loc_err_code == "gps_denied":
            err_msg = (
                "📍 ಫೋನ್ ಸ್ಥಳ ಅನುಮತಿ ಸಿಗಲಿಲ್ಲ. ದಯವಿಟ್ಟು ಕೆಳಗೆ ನಿಮ್ಮ ಊರಿನ ಹೆಸರು ಬರೆಯಿರಿ ಅಥವಾ ಉಳಿಸಿದ ಜಮೀನು ಆರಿಸಿ."
                if is_kn
                else "📍 Phone location permission was turned off. Please tap a saved field or type your village below."
            )
        elif loc_err_code == "gps_timeout":
            err_msg = (
                "📍 ಫೋನ್ ಸ್ಥಳ ಹುಡುಕಲು ಸಮಯ ಹಿಡಿಯಿತು. ದಯವಿಟ್ಟು ನಿಮ್ಮ ಊರಿನ ಹೆಸರು ಬರೆಯಿರಿ."
                if is_kn
                else "📍 Phone GPS took too long to respond. Please type your village or town below."
            )
        else:
            err_msg = (
                "📍 ಈ ಸಾಧನದಲ್ಲಿ ಫೋನ್ ಸ್ಥಳ ಲಭ್ಯವಿಲ್ಲ. ದಯವಿಟ್ಟು ನಿಮ್ಮ ಊರಿನ ಹೆಸರು ಬರೆಯಿರಿ."
                if is_kn
                else "📍 Phone location is not supported on this device. Please type your village or town below."
            )
        st.info(err_msg)

    # Simple optional manual fallback input + large Check Weather button
    mc1, mc2 = st.columns([1.6, 1])
    manual_loc = mc1.text_input(
        "ಅಥವಾ ಊರಿನ ಹೆಸರು ಬರೆಯಿರಿ (ಐಚ್ಛಿಕ)" if is_kn else "Or type your village / town (optional)",
        value=st.session_state.get("weather_query_location", ""),
        placeholder="e.g., Mandya" if not is_kn else "ಉದಾ: ಮಂಡ್ಯ / Mandya",
        key="wf_manual_loc_input",
        on_change=_sync_persisted_state,
        args=("wf_manual_loc_input", "weather_query_location"),
    )
    if mc2.button(
        "☀️ ಇಂದಿನ ಹವಾಮಾನ ನೋಡಿ" if is_kn else "☀️ See Today's Weather",
        type="primary",
        key="wf_check_btn",
        use_container_width=True,
    ):
        st.session_state["weather_loc_error"] = ""
        st.session_state["weather_query_location"] = manual_loc.strip()
        with st.spinner("ಹವಾಮಾನ ತರಲಾಗುತ್ತಿದೆ..." if is_kn else "Getting today's weather..."):
            st.session_state["latest_weather"] = fetch_weather_and_forecast(manual_loc, language=lang)
        st.rerun()

    w_res = st.session_state.get("latest_weather")
    if w_res:
        if not w_res.get("ok"):
            # Farmer-friendly message ONLY (technical logs stay server-side / dev expander)
            err_type = w_res.get("error_type", "")
            if err_type == "no_matching_place":
                unavail_title = "ಆ ಹೆಸರಿನ ಊರು ಸಿಗಲಿಲ್ಲ" if is_kn else "Could not find that village or town"
                unavail_sub = (
                    "ದಯವಿಟ್ಟು ಹತ್ತಿರದ ದೊಡ್ಡ ಊರು ಅಥವಾ ತಾಲೂಕು ಹೆಸರು ಬರೆಯಿರಿ (ಉದಾ: Mandya)."
                    if is_kn
                    else "Please check the spelling or try a nearby town name (e.g., Mandya)."
                )
            elif err_type == "timeout":
                unavail_title = "ಹವಾಮಾನ ಸೇವೆಗೆ ತುಂಬಾ ಸಮಯ ಹಿಡಿಯಿತು" if is_kn else "Weather check took too long"
                unavail_sub = (
                    "ದಯವಿಟ್ಟು 'ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ' ಒತ್ತಿ ಅಥವಾ ಕೆಳಗೆ ಜಮೀನು ತಪಾಸಣೆ ದಾಖಲಿಸಿ."
                    if is_kn
                    else "Please tap Try again, or use Step 2 below to record your field check-in."
                )
            elif err_type == "api_network_error":
                unavail_title = "ಇಂಟರ್ನೆಟ್ ಅಥವಾ ಹವಾಮಾನ ಸಂಪರ್ಕ ಲಭ್ಯವಿಲ್ಲ" if is_kn else "Weather is not available right now"
                unavail_sub = (
                    "ಇಂಟರ್ನೆಟ್ ಸಂಪರ್ಕ ಪರಿಶೀಲಿಸಿ ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ, ಅಥವಾ ಕೆಳಗೆ ತಪಾಸಣೆ ದಾಖಲಿಸಿ."
                    if is_kn
                    else "Could not reach the weather service. Please check your internet and tap Try again."
                )
            elif err_type == "empty_location":
                unavail_title = "ಮೊದಲು ಸ್ಥಳ ಅಥವಾ ಊರು ಆರಿಸಿ" if is_kn else "Pick a place or town first"
                unavail_sub = (
                    "ಉಳಿಸಿದ ಜಮೀನು ಒತ್ತಿ, ಫೋನ್ ಸ್ಥಳ ಬಳಸಿ, ಅಥವಾ ಊರಿನ ಹೆಸರು ಬರೆಯಿರಿ."
                    if is_kn
                    else "Tap a saved field, use phone location, or enter a village/town name."
                )
            else:
                unavail_title = "ಈಗ ಹವಾಮಾನ ಮಾಹಿತಿ ಲಭ್ಯವಿಲ್ಲ" if is_kn else "Weather is not available right now"
                unavail_sub = (
                    "ದಯವಿಟ್ಟು ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ ಅಥವಾ ಕೆಳಗೆ ನೇರವಾಗಿ ಜಮೀನು ತಪಾಸಣೆ ದಾಖಲಿಸಿ."
                    if is_kn
                    else "Please tap Try again, or scroll to Step 2 to record your field check-in."
                )
            st.markdown(
                f"""
                <div class="agro-today-card tone-unavailable">
                    <div class="agro-today-icon">⛅</div>
                    <div>
                        <div class="agro-today-head">{escape(unavail_title)}</div>
                        <div class="agro-today-sug">{escape(unavail_sub)}</div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            r1, r2 = st.columns(2)
            if r1.button("🔄 ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ" if is_kn else "🔄 Try again", key="wf_retry_btn", use_container_width=True):
                retry_dist = w_res.get("district_en")
                retry_loc = st.session_state.get("weather_query_location") or manual_loc
                st.session_state["weather_loc_error"] = ""
                with st.spinner("ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಲಾಗುತ್ತಿದೆ..." if is_kn else "Trying again..."):
                    if retry_dist:
                        st.session_state["latest_weather"] = fetch_karnataka_district_weather(
                            retry_dist,
                            language=lang,
                            use_cache=False,
                        )
                    else:
                        st.session_state["latest_weather"] = fetch_weather_and_forecast(
                            retry_loc,
                            language=lang,
                            use_cache=False,
                        )
                st.rerun()
            r2.info("📝 " + ("ಕೆಳಗೆ ಹಂತ 2 ರಲ್ಲಿ ತಪಾಸಣೆ ದಾಖಲಿಸಿ" if is_kn else "Use Step 2 below to record check-in without weather"))
        else:
            from weather_checkin import build_farmer_weather_summary

            candidates = w_res.get("candidates") or []
            if len(candidates) > 1:
                st.caption(
                    "ಒಂದಕ್ಕಿಂತ ಹೆಚ್ಚು ಊರುಗಳು ಸಿಕ್ಕಿವೆ — ನಿಮ್ಮ ಊರು ಆರಿಸಿ:"
                    if is_kn
                    else "Found multiple matching places — tap yours if needed:"
                )
                c_cols = st.columns(min(4, len(candidates)))
                for c_idx, cand in enumerate(candidates[:4]):
                    is_active_cand = (
                        abs(float(cand.get("latitude", 0.0)) - float(w_res.get("latitude", 999.0))) < 0.02
                        and abs(float(cand.get("longitude", 0.0)) - float(w_res.get("longitude", 999.0))) < 0.02
                    )
                    if c_cols[c_idx].button(
                        ("✓ " if is_active_cand else "📍 ") + str(cand.get("label", "")),
                        key=f"wf_cand_{c_idx}",
                        type="primary" if is_active_cand else "secondary",
                        use_container_width=True,
                    ):
                        st.session_state["weather_loc_error"] = ""
                        st.session_state["weather_query_location"] = cand["label"]
                        with st.spinner("ಹವಾಮಾನ ತರಲಾಗುತ್ತಿದೆ..." if is_kn else "Loading place weather..."):
                            chosen_wx = fetch_weather_for_coordinates(
                                cand["latitude"],
                                cand["longitude"],
                                location_label=cand["label"],
                                language=lang,
                            )
                            if chosen_wx.get("ok"):
                                chosen_wx["candidates"] = candidates
                            st.session_state["latest_weather"] = chosen_wx
                        st.rerun()

            fs = w_res.get("farmer_summary") or build_farmer_weather_summary(w_res)
            tone_cls = f"tone-{fs.get('tone', 'good')}"
            head_txt = fs["headline_kn"] if is_kn else fs["headline_en"]
            cond_txt = fs.get("cond_kn", "") if is_kn else fs.get("cond_en", "")
            rain_txt = fs.get("rain_line_kn", "") if is_kn else fs.get("rain_line_en", "")
            sug_txt = fs["suggestion_kn"] if is_kn else fs["suggestion_en"]
            tmrw_txt = fs["tomorrow_short_kn"] if is_kn else fs["tomorrow_short_en"]
            loc_short = w_res.get("location") or fs.get("location_short") or ""
            if w_res.get("district_en"):
                dist_disp = w_res["district_kn"] if is_kn else w_res["district_en"]
                hq_disp = w_res.get("hq_town_kn") if is_kn else w_res.get("hq_town_en")
                res_place = w_res.get("resolved_place") or ""
                loc_short = (
                    f"{dist_disp} · ಕೇಂದ್ರ: {hq_disp}"
                    if is_kn
                    else f"{dist_disp} District · HQ town: {hq_disp}"
                )
                if res_place and res_place.lower() not in hq_disp.lower():
                    loc_short += f" ({res_place})"
            updated_txt = w_res.get("last_updated") or w_res.get("fetched_at") or ""

            st.markdown(
                f"""
                <div class="agro-today-card {tone_cls}">
                    <div class="agro-today-icon">{fs['icon']}</div>
                    <div style="flex:1; min-width:210px;">
                        <div class="agro-sage-pill">{escape(loc_short)} · {escape(cond_txt)}</div>
                        <div class="agro-today-head">{escape(fs['temp_display'])} — {escape(head_txt)}</div>
                        <div class="agro-today-sug">{escape(rain_txt)} · {escape(tmrw_txt)}</div>
                        <div class="agro-today-sug" style="margin-top:0.28rem;"><strong>{escape(sug_txt)}</strong></div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            # Big "Hear today's weather" audio readout button
            spoken = fs["spoken_kn"] if is_kn else fs["spoken_en"]
            components.html(build_weather_speech_widget_html(spoken, language=lang), height=76)

            variation_line = DISTRICT_VARIATION_NOTE_KN if is_kn else DISTRICT_VARIATION_NOTE_EN
            license_line = OPEN_METEO_LICENSE_NOTE_KN if is_kn else OPEN_METEO_LICENSE_NOTE_EN
            meta_line = (
                f"ಕೊನೆಯ ಬಾರಿ ನವೀಕರಿಸಿದ್ದು: {updated_txt} · ಹವಾಮಾನ ಮಾಹಿತಿ: Open-Meteo (open-meteo.com)"
                if is_kn
                else f"Last updated: {updated_txt} · {OPEN_METEO_ATTRIBUTION}"
            )
            st.caption(
                f"📍 {variation_line if w_res.get('district_en') else ('ಸ್ಥಳೀಯ ಹವಾಮಾನವು ಹಳ್ಳಿಗಳ ನಡುವೆ ಸ್ವಲ್ಪ ಬದಲಾಗಬಹುದು.' if is_kn else 'Weather can vary locally across nearby villages.')}  \n"
                f"🕒 {meta_line}  \n"
                f"ℹ️ {license_line}  \n"
                + (
                    "ಸೂಚನೆ: ಹವಾಮಾನವು ಕೇವಲ ಜಮೀನು ನೋಡಲು ನೆನಪು ಮಾತ್ರ — ಇದು ರೋಗವನ್ನು ಖಚಿತಪಡಿಸುವುದಿಲ್ಲ ಅಥವಾ ಔಷಧಿ ಸೂಚಿಸುವುದಿಲ್ಲ."
                    if is_kn
                    else "Gentle reminder only — weather does not confirm a disease or suggest any spray or medicine."
                )
            )

            with st.expander("📋 " + ("ಹೆಚ್ಚಿನ ವಿವರಗಳು (ಮುಂದಿನ ದಿನಗಳು)" if is_kn else "More details (next few days)"), expanded=False):
                fc_list = w_res.get("forecast") or []
                if fc_list:
                    fcols = st.columns(len(fc_list))
                    for fcol, fday in zip(fcols, fc_list):
                        fcol.markdown(
                            f"""
                            <div class="agro-lib-card">
                                <div class="agro-lib-head">
                                    <span class="agro-peach-pill">{escape(fday['date'])}</span>
                                    <span class="agro-lib-crop">💧 {fday['rain_chance_pct']}% · {fday.get('rain_mm', 0)} mm</span>
                                </div>
                                <div class="agro-lib-title">{fday['temp_min_c']}° – {fday['temp_max_c']}°C</div>
                                <div class="agro-lib-line">{escape(fday['condition'])}</div>
                            </div>
                            """,
                            unsafe_allow_html=True,
                        )

    # ==========================================================
    # ALL 31 KARNATAKA DISTRICTS OVERVIEW (EASY-TO-SCAN GRID)
    # ==========================================================
    st.markdown("---")
    st.subheader(
        "🗺️ "
        + (
            "ಕರ್ನಾಟಕದ ಎಲ್ಲಾ 31 ಜಿಲ್ಲೆಗಳ ಹವಾಮಾನ ಅವಲೋಕನ (ಜಿಲ್ಲಾ ಕೇಂದ್ರಗಳು)"
            if is_kn
            else "All 31 Karnataka Districts — Headquarters Weather Overview"
        )
    )
    st.caption(
        (
            "ಅಧಿಕೃತ ಕರ್ನಾಟಕ ಜಿಲ್ಲಾ ಪಟ್ಟಿಯ (karnataka.gov.in) ಎಲ್ಲಾ 31 ಜಿಲ್ಲಾ ಕೇಂದ್ರಗಳ ನೇರ ಹವಾಮಾನ. "
            + DISTRICT_VARIATION_NOTE_KN
        )
        if is_kn
        else (
            "Official 31 Karnataka districts (karnataka.gov.in) via Open-Meteo Geocoding & Forecast APIs. "
            + DISTRICT_VARIATION_NOTE_EN
        )
    )

    if st.session_state.get("ka_districts_overview") is None:
        st.info(
            "ಎಲ್ಲಾ 31 ಕರ್ನಾಟಕ ಜಿಲ್ಲೆಗಳ ನೈಜ-ಸಮಯದ ಹವಾಮಾನವನ್ನು ನೋಡಲು ಕೆಳಗಿನ ಬಟನ್ ಒತ್ತಿ (ಪುಟ ಬದಲಾಯಿಸುವ ವೇಗಕ್ಕಾಗಿ ಬೇಡಿಕೆಯ ಮೇರೆಗೆ ಲೋಡ್ ಆಗುತ್ತದೆ)."
            if is_kn
            else "Tap the button below to load live Open-Meteo weather across all 31 official Karnataka district headquarters (cached briefly once loaded)."
        )
        if st.button(
            "🗺️ ಎಲ್ಲಾ 31 ಜಿಲ್ಲೆಗಳ ಹವಾಮಾನ ತೋರಿಸಿ" if is_kn else "🗺️ Load All 31 Karnataka Districts Weather",
            type="primary",
            key="wf_all31_refresh_btn",
            use_container_width=True,
        ):
            t_all0 = time.perf_counter()
            with st.spinner("ಎಲ್ಲಾ 31 ಜಿಲ್ಲೆಗಳ ಹವಾಮಾನ ತರಲಾಗುತ್ತಿದೆ..." if is_kn else "Loading live weather for all 31 Karnataka districts..."):
                st.session_state["ka_districts_overview"] = fetch_all_karnataka_districts_weather(
                    language=lang,
                    use_cache=True,
                )
            perf_logger.info("weather_all_31_districts ms=%.1f", (time.perf_counter() - t_all0) * 1000)
            st.rerun()
        ov_data = None
    else:
        ov_data = st.session_state.get("ka_districts_overview") or {}
        f1, f2, f3 = st.columns([1.4, 1.0, 0.9])
        ov_search = f1.text_input(
            "ಜಿಲ್ಲೆ ಅಥವಾ ಕೇಂದ್ರ ಊರು ಹುಡುಕಿ" if is_kn else "Filter districts or HQ town",
            value=st.session_state.get("wf_ov_search_saved", ""),
            placeholder="e.g., Belagavi, Ramanagara, Udupi..." if not is_kn else "ಉದಾ: ಬೆಳಗಾವಿ, ರಾಮನಗರ, ಉಡುಪಿ...",
            key="wf_ov_search",
            on_change=_sync_persisted_state,
            args=("wf_ov_search", "wf_ov_search_saved"),
        )
        ov_filter = f2.selectbox(
            "ಸ್ಥಿತಿ" if is_kn else "Condition filter",
            options=["all", "rain", "warm"],
            format_func=lambda mode: (
                ("ಎಲ್ಲಾ 31 ಜಿಲ್ಲೆಗಳು" if is_kn else "All 31 districts")
                if mode == "all"
                else (("ಮಳೆ ಸಾಧ್ಯತೆ" if is_kn else "Rain likely today") if mode == "rain" else ("ಬಿಸಿಲು (≥30°C)" if is_kn else "Warm (≥30°C)"))
            ),
            key="wf_ov_filter",
        )
        if f3.button(
            "🔄 ಎಲ್ಲಾ 31 ನವೀಕರಿಸಿ" if is_kn else "🔄 Refresh all 31",
            key="wf_all31_refresh_btn",
            use_container_width=True,
        ):
            t_all0 = time.perf_counter()
            with st.spinner("ಎಲ್ಲಾ 31 ಜಿಲ್ಲೆಗಳನ್ನು ನವೀಕರಿಸಲಾಗುತ್ತಿದೆ..." if is_kn else "Refreshing all 31 districts..."):
                st.session_state["ka_districts_overview"] = fetch_all_karnataka_districts_weather(
                    language=lang,
                    use_cache=False,
                )
            perf_logger.info("weather_all_31_districts_refresh ms=%.1f", (time.perf_counter() - t_all0) * 1000)
            st.rerun()

    if ov_data is not None and not ov_data.get("ok"):
        st.warning(
            ov_data.get("error")
            or ("ಈಗ ಎಲ್ಲಾ ಜಿಲ್ಲೆಗಳ ಹವಾಮಾನ ಲಭ್ಯವಿಲ್ಲ." if is_kn else "District overview weather is not available right now.")
        )
        if st.button("🔄 ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ" if is_kn else "🔄 Try again (All 31 Districts)", key="wf_all31_retry_btn"):
            with st.spinner("ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಲಾಗುತ್ತಿದೆ..." if is_kn else "Retrying Open-Meteo for all 31 districts..."):
                st.session_state["ka_districts_overview"] = fetch_all_karnataka_districts_weather(
                    language=lang,
                    use_cache=False,
                )
            st.rerun()
    elif ov_data is not None:
        all_rows = ov_data.get("districts") or []
        q_norm = ov_search.strip().lower()
        filtered_rows = []
        for r in all_rows:
            if q_norm:
                hay = " ".join(
                    [
                        str(r.get("district_en", "")),
                        str(r.get("district_kn", "")),
                        str(r.get("hq_town_en", "")),
                        str(r.get("hq_town_kn", "")),
                        str(r.get("resolved_place", "")),
                    ]
                ).lower()
                if q_norm not in hay:
                    continue
            if ov_filter == "rain" and not r.get("rain_likely"):
                continue
            if ov_filter == "warm" and float(r.get("temp_c") or 0.0) < 30.0:
                continue
            filtered_rows.append(r)

        st.caption(
            (
                f"ತೋರಿಸುತ್ತಿರುವ ಜಿಲ್ಲೆಗಳು: {len(filtered_rows)} / {ov_data.get('loaded_count', len(all_rows))} · "
                f"ಕೊನೆಯ ನವೀಕರಣ: {ov_data.get('last_updated', '')} · {OPEN_METEO_ATTRIBUTION}"
            )
            if is_kn
            else (
                f"Showing {len(filtered_rows)} of {ov_data.get('loaded_count', len(all_rows))} districts · "
                f"Last updated: {ov_data.get('last_updated', '')} · {OPEN_METEO_ATTRIBUTION}"
            )
        )

        if not filtered_rows:
            st.info("ಹುಡುಕಾಟಕ್ಕೆ ಹೊಂದುವ ಜಿಲ್ಲೆಗಳು ಕಂಡುಬಂದಿಲ್ಲ." if is_kn else "No districts matched that filter.")
        else:
            for row_start in range(0, len(filtered_rows), 3):
                chunk = filtered_rows[row_start : row_start + 3]
                cols3 = st.columns(3)
                for col, d_row in zip(cols3, chunk):
                    dist_title = d_row["district_kn"] if is_kn else d_row["district_en"]
                    hq_lbl = d_row["hq_town_kn"] if is_kn else d_row["hq_town_en"]
                    with col:
                        if not d_row.get("ok"):
                            st.markdown(
                                f"""
                                <div class="agro-lib-card">
                                    <div class="agro-lib-head">
                                        <span class="agro-peach-pill">{escape(dist_title)}</span>
                                    </div>
                                    <div class="agro-lib-title">⛅ {escape(hq_lbl)}</div>
                                    <div class="agro-lib-line">{escape(str(d_row.get('error', 'Unavailable')))}</div>
                                </div>
                                """,
                                unsafe_allow_html=True,
                            )
                        else:
                            cond_lbl = d_row["condition_kn"] if is_kn else d_row["condition_en"]
                            tip_lbl = d_row["short_tip_kn"] if is_kn else d_row["short_tip_en"]
                            res_p = d_row.get("resolved_place") or ""
                            hq_full = f"HQ: {hq_lbl}"
                            if res_p and res_p.lower() not in hq_lbl.lower():
                                hq_full += f" ({res_p})"
                            st.markdown(
                                f"""
                                <div class="agro-lib-card">
                                    <div class="agro-lib-head">
                                        <span class="agro-peach-pill">{escape(dist_title)}</span>
                                        <span class="agro-lib-crop">💧 {d_row['rain_chance_pct']}% · {d_row['rain_mm']} mm</span>
                                    </div>
                                    <div class="agro-lib-title">{d_row['icon']} {d_row['temp_c']}°C · {escape(cond_lbl)}</div>
                                    <div class="agro-lib-line"><strong>{escape(hq_full)}</strong> · {d_row['temp_min_c']}°–{d_row['temp_max_c']}°C</div>
                                    <div class="agro-lib-line">{escape(tip_lbl)}</div>
                                </div>
                                """,
                                unsafe_allow_html=True,
                            )
                            if st.button(
                                ("🔍 ವಿವರ ನೋಡಿ" if is_kn else f"🔍 Forecast: {d_row['district_en']}"),
                                key=f"wf_ov_pick_{d_row['district_en']}",
                                use_container_width=True,
                            ):
                                st.session_state["selected_karnataka_district"] = d_row["district_en"]
                                st.session_state["weather_query_location"] = d_row["hq_town_en"]
                                with st.spinner("ಜಿಲ್ಲಾ ಮುನ್ಸೂಚನೆ ತರಲಾಗುತ್ತಿದೆ..." if is_kn else f"Loading 4-day forecast for {d_row['district_en']}..."):
                                    st.session_state["latest_weather"] = fetch_karnataka_district_weather(
                                        d_row["district_en"],
                                        language=lang,
                                    )
                                st.rerun()

        st.caption(OPEN_METEO_LICENSE_NOTE_KN if is_kn else OPEN_METEO_LICENSE_NOTE_EN)

    st.markdown("---")

    # ==========================================================
    # STEP 2: SIMPLE FIELD CHECK-IN (LARGE TAP BUTTONS + FORM)
    # ==========================================================
    st.subheader("2. " + ("ಜಮೀನು ತಪಾಸಣೆ ದಾಖಲಿಸಿ (Record Field Check-In)" if is_kn else "Record Field Check-In"))
    st.caption(
        "ಎಲೆಗಳು ಹೇಗೆ ಕಾಣುತ್ತಿವೆ ಎಂಬುದನ್ನು ಒಂದು ಬಟನ್ ಒತ್ತಿ ಆರಿಸಿ ಮತ್ತು ಉಳಿಸಿ."
        if is_kn
        else "Tap what you see in the field, then tap Save."
    )

    quick_obs_map = (
        [
            ("🟢 ಎಲೆಗಳು ಚೆನ್ನಾಗಿವೆ", "ಎಲೆಗಳು ಆರೋಗ್ಯಕರವಾಗಿ ಮತ್ತು ಸ್ಥಿರವಾಗಿವೆ"),
            ("🟡 ಹಳದಿ / ಚುಕ್ಕೆ ಕಂಡಿದೆ", "ಕೆಲವು ಕಲೆಗಳು ಅಥವಾ ಹಳದಿ ಬಣ್ಣ ಕಂಡಿದೆ"),
            ("🌧️ ಮಳೆ ನಂತರ ನೋಡಿದೆ", "ಮಳೆ ನಿಂತ ನಂತರ ಎಲೆಗಳನ್ನು ಪರಿಶೀಲಿಸಲಾಗಿದೆ"),
            ("💧 ಮಣ್ಣು ಒಣಗಿದೆ", "ಗಿಡದ ಬುಡದ ಮಣ್ಣು ಒಣಗಿದೆ"),
        ]
        if is_kn
        else [
            ("🟢 Leaves look good", "Leaves look healthy & steady"),
            ("🟡 Spots / yellow leaves", "Spotted yellowing or leaf spots on lower leaves"),
            ("🌧️ Checked after rain", "Checked leaves after wet weather"),
            ("💧 Soil feels dry", "Soil around roots feels dry"),
        ]
    )

    q_cols = st.columns(4)
    for idx, (btn_lbl, obs_val) in enumerate(quick_obs_map):
        is_sel = st.session_state.get("ci_quick_obs") == obs_val
        if q_cols[idx].button(
            btn_lbl,
            key=f"ci_tap_obs_{idx}",
            type="primary" if is_sel else "secondary",
            use_container_width=True,
        ):
            st.session_state["ci_quick_obs"] = obs_val
            st.rerun()

    ci_field_opts = ["__new__"] + [f"{f['id']}::{f['field_name']} ({f['location']})" for f in saved_fields]
    chosen_ci_field = st.selectbox(
        "ಜಮೀನು ಆರಿಸಿ ಅಥವಾ ಹೊಸ ಹೆಸರು ಬರೆಯಿರಿ" if is_kn else "Choose saved field or enter new field",
        options=ci_field_opts,
        format_func=lambda opt: (
            ("➕ ಹೊಸ ಜಮೀನು ಬರೆಯಿರಿ" if is_kn else "➕ Enter field name & town")
            if opt == "__new__"
            else opt.split("::", 1)[1]
        ),
        key="ci_target_field_select",
    )

    with st.form("record_field_checkin_form", clear_on_submit=True):
        if chosen_ci_field == "__new__":
            nf1, nf2, nf3 = st.columns(3)
            ci_new_name = nf1.text_input("ಜಮೀನಿನ ಹೆಸರು *" if is_kn else "Field name *", placeholder="North Plot")
            ci_new_crop = nf2.text_input("ಬೆಳೆ" if is_kn else "Crop", placeholder="Tomato")
            ci_new_loc = nf3.text_input(
                "ಊರು / ಸ್ಥಳ *" if is_kn else "Village or town *",
                value=st.session_state.get("weather_query_location", ""),
                placeholder="Mandya",
            )
        else:
            ci_new_name, ci_new_crop, ci_new_loc = "", "", ""

        d_col, s_col = st.columns(2)
        ci_date = d_col.date_input("ದಿನಾಂಕ" if is_kn else "Date", value=date.today(), max_value=date.today())
        ci_stage = s_col.selectbox(
            "ಬೆಳೆಯ ಹಂತ" if is_kn else "Crop stage",
            options=CROP_STAGES,
            format_func=lambda stg: CROP_STAGE_KN.get(stg, stg) if is_kn else stg,
        )

        default_obs = st.session_state.get("ci_quick_obs") or quick_obs_map[0][1]
        obs_choices = [o[1] for o in quick_obs_map]
        ci_obs_list = st.multiselect(
            "ಗಮನಿಸಿದ ಅಂಶಗಳು" if is_kn else "What you saw",
            options=obs_choices,
            default=[default_obs] if default_obs in obs_choices else [obs_choices[0]],
        )
        ci_note = st.text_input(
            "ಸಣ್ಣ ಟಿಪ್ಪಣಿ (ಐಚ್ಛಿಕ)" if is_kn else "Short note (optional)",
            placeholder="Optional short note..." if not is_kn else "ಸಣ್ಣ ಟಿಪ್ಪಣಿ...",
        )
        ci_photo = st.file_uploader(
            "ಐಚ್ಛಿಕ ಫೋಟೋ (JPG, PNG, WEBP)" if is_kn else f"Optional photo (JPG, PNG, WEBP · max {MAX_UPLOAD_MB} MB)",
            type=["jpg", "jpeg", "png", "webp"],
            key="ci_optional_photo",
        )
        submitted_ci = st.form_submit_button(
            "✅ ತಪಾಸಣೆ ಉಳಿಸಿ (Save Check-In)" if is_kn else "✅ Record field check-in",
            type="primary",
            use_container_width=True,
        )

    if submitted_ci:
        obs_joined = " · ".join(ci_obs_list).strip()
        photo_bytes, photo_name = _validate_leaf_upload(ci_photo, is_kn)
        target_fid = None if chosen_ci_field == "__new__" else int(chosen_ci_field.split("::", 1)[0])
        wx_sum, wx_json = format_weather_snapshot(st.session_state.get("latest_weather"))
        ci_out = log_field_checkin(
            field_id=target_fid,
            leaf_observation=obs_joined,
            crop_stage=ci_stage,
            note=ci_note,
            weather_summary=wx_sum,
            weather_snapshot_json=wx_json,
            checkin_date=ci_date.isoformat(),
            field_name=ci_new_name,
            crop_name=ci_new_crop,
            location=ci_new_loc,
            photo_bytes=photo_bytes,
            photo_name=photo_name or "checkin.jpg",
        )
        if not ci_out.get("ok"):
            st.error(ci_out.get("error", "Could not save check-in."))
        else:
            st.session_state["ci_quick_obs"] = ""
            st.success("ತಪಾಸಣೆ ಉಳಿಸಲಾಗಿದೆ!" if is_kn else "Field check-in saved!")
            st.rerun()

    st.markdown("---")

    # ==========================================================
    # STEP 3: PAST CHECK-INS IN DATE ORDER
    # ==========================================================
    st.subheader("3. " + ("ಹಿಂದಿನ ಜಮೀನು ತಪಾಸಣೆಗಳು" if is_kn else "Past Field Check-Ins"))
    sort_col, filter_col = st.columns([1, 1.3])
    sort_order = sort_col.radio(
        "ದಿನಾಂಕದ ಕ್ರಮ" if is_kn else "Date order",
        options=["newest", "oldest"],
        format_func=lambda s: ("ಹೊಸದು ಮೊದಲು" if is_kn else "Newest first") if s == "newest" else ("ಹಳೆಯದು ಮೊದಲು" if is_kn else "Oldest first"),
        horizontal=True,
        key="ci_log_sort_order",
    )
    log_filter_opts = ["__all__"] + [f"{f['id']}::{f['field_name']}" for f in saved_fields]
    selected_log_field = filter_col.selectbox(
        "ಜಮೀನು ಆರಿಸಿ" if is_kn else "Filter field",
        options=log_filter_opts,
        format_func=lambda opt: ("ಎಲ್ಲಾ ಜಮೀನುಗಳು" if is_kn else "All fields") if opt == "__all__" else opt.split("::", 1)[1],
        key="ci_log_field_filter",
    )
    filter_fid = None if selected_log_field == "__all__" else int(selected_log_field.split("::", 1)[0])
    checkins = list_field_checkins(field_id=filter_fid, limit=25, ascending=(sort_order == "oldest")).get("records") or []

    if not checkins:
        st.caption("ಇನ್ನೂ ಯಾವುದೇ ತಪಾಸಣೆ ದಾಖಲಾಗಿಲ್ಲ." if is_kn else "No check-ins recorded yet.")
    else:
        for ci in checkins:
            stage_raw = ci.get("crop_stage") or ""
            stage_disp = CROP_STAGE_KN.get(stage_raw, stage_raw) if (is_kn and stage_raw) else stage_raw
            wx_disp = ci.get("weather_summary") or ("Weather not saved" if not is_kn else "ಹವಾಮಾನ ದಾಖಲಾಗಿಲ್ಲ")
            photo_rel = (ci.get("photo_path") or "").strip()
            photo_abs = (ROOT_DIR / photo_rel) if photo_rel else None

            if photo_abs and photo_abs.is_file():
                tc1, tc2 = st.columns([2.2, 1])
            else:
                tc1, tc2 = st.container(), None

            with tc1:
                st.markdown(
                    f"""
                    <div class="agro-card">
                        <div class="agro-lib-head">
                            <span class="agro-peach-pill">{escape(str(ci.get('checkin_date') or ''))}</span>
                            <span class="agro-sage-pill">{escape(stage_disp) if stage_disp else 'Check-In'}</span>
                        </div>
                        <div class="agro-lib-title">{escape(str(ci.get('field_name') or 'Field'))} · {escape(str(ci.get('location') or ''))}</div>
                        <div class="agro-lib-line"><strong>Observation:</strong> {escape(str(ci.get('leaf_observation') or ''))}</div>
                        {f"<div class='agro-lib-line'><strong>Note:</strong> {escape(str(ci['note']))}</div>" if ci.get("note") else ""}
                        <div class="agro-lib-line"><strong>Weather:</strong> {escape(str(wx_disp))}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
            if tc2 is not None and photo_abs is not None:
                tc2.image(str(photo_abs), caption=f"{ci.get('checkin_date')}", use_container_width=True)

    # ==========================================================
    # COLLAPSED SAVED FIELDS MANAGER & DEVELOPER ADMIN SETUP
    # ==========================================================
    with st.expander("🌱 " + ("ಜಮೀನು ಮತ್ತು ನೆನಪುಗಳನ್ನು ನಿರ್ವಹಿಸಿ" if is_kn else "Manage Saved Fields & Check-In Reminders"), expanded=False):
        with st.form("wf_add_field_form", clear_on_submit=True):
            f1, f2, f3 = st.columns(3)
            f_name = f1.text_input("ಜಮೀನಿನ ಹೆಸರು" if is_kn else "Field name", placeholder="South Plot")
            f_crop = f2.text_input("ಬೆಳೆ" if is_kn else "Crop planted", placeholder="Chilli")
            f_loc = f3.text_input("ಸ್ಥಳ" if is_kn else "Town / Village", placeholder="Mandya")
            o1, o2, o3 = st.columns(3)
            mon_on = o1.checkbox("ಮೇಲ್ವಿಚಾರಣೆ ಸಕ್ರಿಯ" if is_kn else "Monitor field", value=True)
            rem_on = o2.checkbox("ನೆನಪುಗಳು ಬೇಕು" if is_kn else "Send reminders", value=True)
            rem_freq = o3.selectbox("ಆವರ್ತನ" if is_kn else "Schedule", options=REMINDER_FREQUENCIES, index=1)
            created = st.form_submit_button("🌱 ಜಮೀನು ಉಳಿಸಿ" if is_kn else "🌱 Save Field", type="primary")
        if created:
            save_out = save_monitored_field(f_name, f_crop, f_loc, mon_on, rem_on, rem_freq)
            if save_out.get("ok"):
                st.success("ಉಳಿಸಲಾಗಿದೆ!" if is_kn else "Saved!")
                st.rerun()
            else:
                st.error(save_out.get("error", "Could not save field."))

        for fld in saved_fields:
            fid = fld["id"]
            st.markdown(f"**{fld['field_name']}** ({fld['crop_name']}) · {fld['location']}")
            b1, b2, b3 = st.columns(3)
            new_mon = b1.checkbox("Monitor", value=fld["monitoring_enabled"], key=f"wf_mon_{fid}")
            new_rem = b2.checkbox("Reminders", value=fld["reminders_enabled"], key=f"wf_rem_{fid}")
            new_freq = b3.selectbox("Schedule", options=REMINDER_FREQUENCIES, index=REMINDER_FREQUENCIES.index(fld["reminder_frequency"]) if fld["reminder_frequency"] in REMINDER_FREQUENCIES else 1, key=f"wf_freq_{fid}")
            a1, a2 = st.columns(2)
            if a1.button("💾 Save", key=f"wf_upd_{fid}"):
                update_field_monitoring(fid, new_mon, new_rem, reminder_frequency=new_freq)
                st.rerun()
            if a2.button("🗑️ Remove", key=f"wf_del_{fid}"):
                delete_monitored_field(fid)
                st.rerun()

    with st.expander("🛠️ Developer / Admin: Server Weather Setup & Logs", expanded=False):
        cfg = get_weather_api_config()
        st.success(
            f"Server weather provider active: `{cfg.get('provider', 'Open-Meteo')}` "
            "(free keyless Geocoding + Forecast APIs, 8s timeout, 10-minute server cache)."
        )
        if st.button("🧹 Clear server weather cache", key="wf_clear_cache_btn"):
            clear_weather_cache()
            st.toast("Weather cache cleared.")
        if w_res and not w_res.get("ok"):
            st.caption(
                f"Last provider diagnostic ({w_res.get('error_type', 'error')}): "
                f"{w_res.get('technical_detail') or w_res.get('error', '')}"
            )
        elif w_res and w_res.get("ok"):
            st.caption(
                f"Coordinates: ({w_res.get('latitude')}, {w_res.get('longitude')}) · "
                f"Cached: {bool(w_res.get('cached'))} · Fetched: {w_res.get('fetched_at', '')}"
            )


def render_traffic_light_panel(
    lang: str,
    scan_result: dict | None = None,
    fingerprint_result: dict | None = None,
    image_bytes: bytes | None = None,
    card_key: str = "panel",
) -> dict:
    """Render AgroTraffic – Three-Colour Plant Health Indicator (Green / Yellow / Red)."""
    from html import escape

    from agrotraffic import (
        HEALTHY_PLANT_SVG,
        compute_agro_traffic_light,
        highlight_affected_leaf_areas,
    )

    is_kn = lang == "kn"
    tl = compute_agro_traffic_light(
        scan_result=scan_result,
        fingerprint_result=fingerprint_result,
        language=lang,
    )
    active = tl["color"]
    red_cls = "is-lit" if active == "red" else "is-dim"
    yel_cls = "is-lit" if active == "yellow" else "is-dim"
    grn_cls = "is-lit" if active == "green" else "is-dim"
    card_tone_cls = f"agro-traffic-{active}"
    pill_cls = f"agro-traffic-pill-{active}"
    heading = "🚦 AgroTraffic — ಸಸ್ಯ ಆರೋಗ್ಯ ಸೂಚಕ" if is_kn else "🚦 AgroTraffic — Visual Plant Health Indicator"
    illus_html = f"<div style='flex-shrink:0;'>{HEALTHY_PLANT_SVG}</div>" if active == "green" else ""

    pred_title = "🤖 AI ಮಾದರಿ ಅಂದಾಜು (Model Prediction)" if is_kn else "🤖 Model Prediction (AI Screening)"
    guide_title = "🌿 ಸಾಮಾನ್ಯ ಸಸ್ಯ ಆರೋಗ್ಯ ಮಾರ್ಗದರ್ಶನ" if is_kn else "🌿 General Plant-Health Guidance"
    steps_bullets = "".join(f"<div>• {escape(s)}</div>" for s in tl["next_steps"][:3])
    reasons_line = " · ".join(escape(r) for r in tl["reasons"][:2])

    st.markdown(
        f"""
        <div class="agro-traffic-card {card_tone_cls}">
            <div style="display:flex; align-items:center; gap:0.75rem;">
                <div class="agro-traffic-housing" role="img" aria-label="{escape(tl['badge'])}">
                    <span class="agro-lamp agro-lamp-red {red_cls}" title="Red"></span>
                    <span class="agro-lamp agro-lamp-yellow {yel_cls}" title="Yellow"></span>
                    <span class="agro-lamp agro-lamp-green {grn_cls}" title="Green"></span>
                </div>
                {illus_html}
            </div>
            <div style="flex:1; min-width: 220px;">
                <div class="agro-traffic-pill {pill_cls}">{tl['icon']} {escape(tl['badge'])}</div>
                <div class="agro-traffic-title">{heading}</div>
                <div style="font-size:1.05rem; font-weight:800; color:#162418; margin:0.15rem 0 0.25rem 0;">{escape(tl['headline'])}</div>
                <div class="agro-traffic-reasons">{reasons_line}</div>
                <div class="agro-traffic-split">
                    <div class="agro-traffic-box">
                        <div style="font-weight:800; margin-bottom:0.2rem;">{pred_title}</div>
                        <div>{escape(tl['model_prediction'])}</div>
                    </div>
                    <div class="agro-traffic-box">
                        <div style="font-weight:800; margin-bottom:0.2rem;">{guide_title}</div>
                        <div>{escape(tl['action'])}</div>
                        <div style="margin-top:0.25rem; font-size:0.82rem;">{steps_bullets}</div>
                    </div>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if active in {"yellow", "red"} and image_bytes and not str(card_key).startswith("hist_"):
        hl = (scan_result or {}).get("affected_highlight")
        if hl is None:
            hl = highlight_affected_leaf_areas(image_bytes)
            if isinstance(scan_result, dict):
                scan_result["affected_highlight"] = hl
        if hl.get("ok") and hl.get("has_affected_areas") and hl.get("overlay_png_bytes"):
            with st.expander(
                f"🔍 {'ಬಾಧಿತ ಎಲೆ ಭಾಗಗಳನ್ನು ಗುರುತಿಸಲಾಗಿದೆ' if is_kn else 'Highlighted affected leaf areas'} ({hl['affected_pct']}%)",
                expanded=(active == "yellow" and tl["sub_mode"] == "monitor"),
            ):
                st.image(
                    hl["overlay_png_bytes"],
                    caption=(
                        f"ಹಳದಿ/ಕಂದು/ಪುಡಿ ಕಲೆಗಳು ಹೈಲೈಟ್ ಆಗಿವೆ (~{hl['affected_pct']}%)"
                        if is_kn
                        else f"Affected spots/yellowing/powdery zones highlighted (~{hl['affected_pct']}% of detected leaf)"
                    ),
                    width=320,
                )
    return tl


def render_farm_supplies_page(lang: str) -> None:
    """
    Find Farm Supplies Nearby (Karnataka) — non-prescriptive nearby agricultural
    shop finder + official PPQS/CIBRC registration & banned/restricted checker.
    """
    from html import escape
    import streamlit.components.v1 as components

    from farm_supplies import (
        PPQS_OFFICIAL_PORTAL_URL,
        PPQS_OFFICIAL_SOURCE_LABEL,
        build_supplies_spoken_summary,
        check_ppqs_product_status,
        find_nearby_farm_shops,
    )
    from weather_checkin import (
        KARNATAKA_DISTRICTS,
        build_location_helper_widget_html,
        build_weather_speech_widget_html,
        geocode_location,
        resolve_district_hq,
    )

    is_kn = lang == "kn"
    st.header("🛒 " + ("ಹತ್ತಿರದ ಕೃಷಿ ಸಾಮಗ್ರಿ ಅಂಗಡಿಗಳು (Find Farm Supplies Nearby)" if is_kn else "Find Farm Supplies Nearby (Karnataka)"))

    # Large language toggle buttons
    l1, l2, _ = st.columns([1, 1, 1.4])
    if l1.button("🇮🇳 ಕನ್ನಡ (Kannada)", key="sup_lang_kn", type="primary" if is_kn else "secondary", use_container_width=True):
        if not is_kn:
            st.session_state["language"] = "kn"
            st.rerun()
    if l2.button("🇬🇧 English", key="sup_lang_en", type="primary" if not is_kn else "secondary", use_container_width=True):
        if is_kn:
            st.session_state["language"] = "en"
            st.rerun()

    # Honest non-prescription & crop-context notice
    latest_scan = st.session_state.get("latest_scan")
    if latest_scan and latest_scan.get("is_clear_image"):
        crop_ctx = str(latest_scan.get("plant_name") or "").strip()
        dis_ctx = str(latest_scan.get("possible_disease") or "").strip()
        st.warning(
            (
                f"**ಸ್ಕ್ಯಾನ್ ಸಂದರ್ಭ:** {crop_ctx} — {dis_ctx}\n\n"
                "**ಮುಖ್ಯ ಸೂಚನೆ:** ಹತ್ತಿರದ ಅಂಗಡಿಯಲ್ಲಿ ಉತ್ಪನ್ನ ಲಭ್ಯವಿರುವುದು ಆ ಉತ್ಪನ್ನವು ನಿಮ್ಮ ಬೆಳೆಗೆ ಸೂಕ್ತವಾಗಿದೆ ಎಂದರ್ಥವಲ್ಲ. "
                "AgroScan AI ಕೀಟನಾಶಕಗಳನ್ನು ಸೂಚಿಸುವುದಿಲ್ಲ — ದೃಢೀಕೃತ ಬೆಳೆ ಮಾರ್ಗದರ್ಶನ, ಉತ್ಪನ್ನ ಲೇಬಲ್ ಮತ್ತು ಕೃಷಿ ಅಧಿಕಾರಿಯ ಸಲಹೆ ಪಾಲಿಸಿ."
            )
            if is_kn
            else (
                f"**Linked leaf scan context:** {crop_ctx} — {dis_ctx}\n\n"
                "**Important:** *Available nearby* is NOT the same as *recommended for this crop and problem*. "
                "AgroScan AI does not prescribe pesticides — check verified crop-specific guidance below, follow the product label, and consult a local agriculture officer."
            )
        )
        # Show verified crop-specific preventive guidance (never chemical prescriptions)
        crop_clean = crop_ctx.split("(")[0].strip().lower()
        kb_rows = get_cached_kaggle_records()
        matched_kb = [r for r in kb_rows if crop_clean and crop_clean in r.get("crop_type", "").lower()]
        if matched_kb:
            with st.expander("📋 " + ("ಬೆಳೆ-ನಿರ್ದಿಷ್ಟ ದೃಢೀಕೃತ ತಡೆಗಟ್ಟುವಿಕೆ ಮಾರ್ಗದರ್ಶಿ" if is_kn else "Verified Crop-Specific Preventive Guidance (Non-Chemical First)"), expanded=False):
                for rec in matched_kb[:3]:
                    st.markdown(f"- **{rec.get('crop_type')} — {rec.get('disease_name')}:** Bio/Prevention: {rec.get('biological_control') or rec.get('prevention_method')}")
                st.caption("Source: Global Crop Disease Risk Library (Kaggle). Follow local Karnataka Raitha Samparka Kendra guidance before choosing any agrochemical.")
    else:
        st.info(
            "ಹತ್ತಿರದ ಕೃಷಿ ಅಂಗಡಿಗಳನ್ನು ಹುಡುಕಿ ಮತ್ತು ಕೀಟನಾಶಕಗಳ ಅಧಿಕೃತ PPQS/CIBRC ಅನುಮೋದನೆ ಸ್ಥಿತಿಯನ್ನು ಪರಿಶೀಲಿಸಿ. ಅಂಗಡಿಗಳಲ್ಲಿ ದಾಸ್ತಾನು ಖಚಿತಪಡಿಸಲು ಫೋನ್ ಮಾಡಿ."
            if is_kn
            else "Search nearby farm-input shops across Karnataka and verify Indian PPQS/CIB&RC registration or ban status before buying. AgroScan AI does not prescribe pesticides."
        )

    # Step 1: Location selector (District / Town / Phone GPS) + Product / Active Ingredient filter
    st.subheader("1. " + ("ಸ್ಥಳ ಮತ್ತು ಉತ್ಪನ್ನ ಆಯ್ಕೆ ಮಾಡಿ" if is_kn else "Choose Location & Check Product Status"))

    district_names = [d["district_en"] for d in KARNATAKA_DISTRICTS]
    dist_map = {d["district_en"]: d for d in KARNATAKA_DISTRICTS}
    cur_dist = st.session_state.get("supplies_district_saved", "Mandya")
    if cur_dist not in dist_map:
        cur_dist = "Mandya"

    c1, c2, c3 = st.columns([1.4, 1.2, 0.8])
    chosen_dist = c1.selectbox(
        "ಕರ್ನಾಟಕ ಜಿಲ್ಲೆ (ಎಲ್ಲಾ 31 ಜಿಲ್ಲೆಗಳು)" if is_kn else "Karnataka District (all 31 districts)",
        options=district_names,
        index=district_names.index(cur_dist),
        format_func=lambda d_en: (
            f"{dist_map[d_en]['district_kn']} ({d_en} · {dist_map[d_en]['hq_town_kn']})"
            if is_kn
            else f"{d_en} (HQ: {dist_map[d_en]['hq_town_en']})"
        ),
        key="sup_district_select",
        on_change=_sync_persisted_state,
        args=("sup_district_select", "supplies_district_saved"),
    )
    town_override = c2.text_input(
        "ಅಥವಾ ಊರು / ತಾಲೂಕು ಬರೆಯಿರಿ (ಐಚ್ಛಿಕ)" if is_kn else "Or type town / taluk (optional)",
        value=st.session_state.get("supplies_town_saved", ""),
        placeholder="e.g., Maddur, Shivamogga..." if not is_kn else "ಉದಾ: ಮದ್ದೂರು, ಶಿವಮೊಗ್ಗ...",
        key="sup_town_input",
        on_change=_sync_persisted_state,
        args=("sup_town_input", "supplies_town_saved"),
    )
    radius_km = c3.selectbox(
        "ದೂರ (Radius)" if is_kn else "Search Radius",
        options=[15, 30, 50],
        index=[15, 30, 50].index(int(st.session_state.get("supplies_radius_saved", 30))),
        format_func=lambda km: f"{km} km",
        key="sup_radius_select",
        on_change=_sync_persisted_state,
        args=("sup_radius_select", "supplies_radius_saved"),
    )

    p1, p2 = st.columns([1.6, 1])
    product_query = p1.text_input(
        "ಉತ್ಪನ್ನ ಅಥವಾ ಸಕ್ರಿಯ ಘಟಕ ಹುಡುಕಿ (PPQS/CIBRC ಪರಿಶೀಲನೆ)" if is_kn else "Search product name or active ingredient (PPQS/CIBRC check)",
        value=st.session_state.get("supplies_product_saved", ""),
        placeholder="e.g., Mancozeb, Azoxystrobin, Neem, Paraquat, Monocrotophos..." if not is_kn else "ಉದಾ: Mancozeb, Neem, Paraquat, Monocrotophos...",
        key="sup_product_input",
        on_change=_sync_persisted_state,
        args=("sup_product_input", "supplies_product_saved"),
    )
    search_clicked = p2.button(
        "🛒 ಹತ್ತಿರದ ಅಂಗಡಿಗಳನ್ನು ಹುಡುಕಿ" if is_kn else "🛒 Find Farm Supplies Nearby",
        type="primary",
        key="sup_search_btn",
        use_container_width=True,
    )

    # Quick-tap common ingredient chips (helps farmers who prefer tapping over typing)
    chip_items = ["Mancozeb", "Neem", "Copper Oxychloride", "Paraquat", "Monocrotophos"]
    st.caption("ತಕ್ಷಣ ಪರೀಕ್ಷಿಸಲು ಒತ್ತಿ:" if is_kn else "Quick product status check (1 tap):")
    chip_cols = st.columns(len(chip_items))
    for ch_col, ch_name in zip(chip_cols, chip_items):
        if ch_col.button(ch_name, key=f"sup_chip_{ch_name}", use_container_width=True):
            st.session_state["supplies_product_saved"] = ch_name
            if st.session_state.get("supplies_coords"):
                lat_c, lon_c = st.session_state["supplies_coords"]
                st.session_state["supplies_results"] = find_nearby_farm_shops(
                    lat_c, lon_c,
                    location_label=st.session_state.get("supplies_location_label", ""),
                    radius_km=int(radius_km),
                    product_query=ch_name,
                    language=lang,
                )
            st.rerun()

    # Phone GPS + Voice Town button targeting ?page=supplies
    components.html(build_location_helper_widget_html(language=lang, target_page="supplies"), height=92)

    sup_loc_err = st.session_state.get("supplies_loc_error", "")
    if sup_loc_err:
        if sup_loc_err == "gps_denied":
            st.info("📍 ಫೋನ್ ಸ್ಥಳ ಅನುಮತಿ ನಿರಾಕರಿಸಲಾಗಿದೆ — ಮೇಲಿನ ಜಿಲ್ಲೆ ಅಥವಾ ಊರು ಆರಿಸಿ." if is_kn else "📍 Phone location permission denied — pick a Karnataka district or enter your town above.")
        elif sup_loc_err == "gps_timeout":
            st.info("📍 ಫೋನ್ GPS ಹುಡುಕಾಟ ತಡವಾಯಿತು — ಮೇಲಿನ ಜಿಲ್ಲೆ ಆರಿಸಿ." if is_kn else "📍 Phone GPS timed out — select a district or town above.")
        else:
            st.info("📍 ಈ ಸಾಧನದಲ್ಲಿ GPS ಲಭ್ಯವಿಲ್ಲ — ಮೇಲಿನ ಜಿಲ್ಲೆ ಆರಿಸಿ." if is_kn else "📍 Device GPS unavailable here — pick a district or town above.")

    if search_clicked:
        st.session_state["supplies_loc_error"] = ""
        st.session_state["supplies_district_saved"] = chosen_dist
        st.session_state["supplies_town_saved"] = town_override.strip()
        st.session_state["supplies_product_saved"] = product_query.strip()
        st.session_state["supplies_radius_saved"] = int(radius_km)

        with st.spinner("ಹತ್ತಿರದ ಕೃಷಿ ಅಂಗಡಿಗಳನ್ನು ಹುಡುಕಲಾಗುತ್ತಿದೆ..." if is_kn else "Searching nearby farm supply shops..."):
            target_coords = None
            target_lbl = ""
            if town_override.strip():
                geo = geocode_location(f"{town_override.strip()}, Karnataka, India")
                if geo.get("ok") and geo.get("candidates"):
                    top = geo["candidates"][0]
                    target_coords = (top["latitude"], top["longitude"])
                    target_lbl = top["label"]
                else:
                    st.session_state["supplies_results"] = {
                        "ok": False,
                        "error_type": geo.get("error_type", "no_matching_place"),
                        "error": geo.get("error_kn" if is_kn else "error_en"),
                        "shops": [],
                        "ppqs": check_ppqs_product_status(product_query.strip(), language=lang),
                    }
                    st.rerun()
            else:
                hq = resolve_district_hq(chosen_dist, use_cache=True)
                if hq.get("ok"):
                    target_coords = (hq["latitude"], hq["longitude"])
                    target_lbl = (
                        f"{hq['district_kn']} ಜಿಲ್ಲೆ — {hq['hq_town_kn']}"
                        if is_kn
                        else f"{hq['district_en']} District — {hq['hq_town_en']} HQ"
                    )
                else:
                    st.session_state["supplies_results"] = {
                        "ok": False,
                        "error_type": hq.get("error_type", "api_network_error"),
                        "error": hq.get("error_kn" if is_kn else "error_en"),
                        "shops": [],
                        "ppqs": check_ppqs_product_status(product_query.strip(), language=lang),
                    }
                    st.rerun()

            if target_coords is not None:
                st.session_state["supplies_coords"] = target_coords
                st.session_state["supplies_location_label"] = target_lbl
                st.session_state["supplies_results"] = find_nearby_farm_shops(
                    target_coords[0],
                    target_coords[1],
                    location_label=target_lbl,
                    radius_km=int(radius_km),
                    product_query=product_query.strip(),
                    language=lang,
                )
        st.rerun()

    # Always show live PPQS/CIB&RC check if user searched/tapped a product even before shop search
    sup_res = st.session_state.get("supplies_results")
    active_prod_q = st.session_state.get("supplies_product_saved", "").strip()
    ppqs_info = (sup_res or {}).get("ppqs") or (check_ppqs_product_status(active_prod_q, language=lang) if active_prod_q else None)

    if ppqs_info and ppqs_info.get("status") != "none":
        st.markdown("### 🛡️ " + ("PPQS / CIB&RC ಅಧಿಕೃತ ಉತ್ಪನ್ನ ಸ್ಥಿತಿ ಪರಿಶೀಲನೆ" if is_kn else "Official PPQS / CIB&RC Registration & Restriction Check"))
        st_code = ppqs_info.get("status")
        if not ppqs_info.get("found"):
            st.warning(ppqs_info.get("message", ""))
        else:
            for m in ppqs_info.get("matches", []):
                st_type = m["status"]
                if st_type == "banned":
                    st.error(f"⛔ **{m['active_ingredient']} — {m['category']}**  \n{m['summary']}  \nSource: {m['official_doc']}")
                elif st_type == "restricted":
                    st.warning(f"⚠️ **{m['active_ingredient']} — {m['category']}**  \n{m['summary']}  \nSource: {m['official_doc']}")
                else:
                    st.success(f"✅ **{m['active_ingredient']} — {m['category']}**  \n{m['summary']}  \nSource: {m['official_doc']}")
        st.caption(
            f"ಅಧಿಕೃತ ಮೂಲ: {ppqs_info['source_label']} ({PPQS_OFFICIAL_PORTAL_URL}) · ಪಟ್ಟಿ ನವೀಕರಣ ದಿನಾಂಕ: **{ppqs_info['updated_date']}**"
            if is_kn
            else f"Official regulatory source: {ppqs_info['source_label']} ({PPQS_OFFICIAL_PORTAL_URL}) · List update date: **{ppqs_info['updated_date']}**"
        )

    if not sup_res:
        return

    st.markdown("---")
    spoken = build_supplies_spoken_summary(sup_res, language=lang)
    components.html(build_weather_speech_widget_html(spoken, language=lang), height=76)

    if not sup_res.get("ok"):
        st.warning(sup_res.get("error") or ("ಹತ್ತಿರದ ಅಂಗಡಿಗಳ ಮಾಹಿತಿ ತರಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ." if is_kn else "Could not load nearby shops right now."))
        rc1, rc2 = st.columns(2)
        if rc1.button("🔄 ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ" if is_kn else "🔄 Try again", key="sup_retry_btn", use_container_width=True):
            if st.session_state.get("supplies_coords"):
                lat_c, lon_c = st.session_state["supplies_coords"]
                with st.spinner("ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಲಾಗುತ್ತಿದೆ..." if is_kn else "Retrying nearby shop search..."):
                    st.session_state["supplies_results"] = find_nearby_farm_shops(
                        lat_c, lon_c,
                        location_label=st.session_state.get("supplies_location_label", ""),
                        radius_km=int(radius_km),
                        product_query=active_prod_q,
                        language=lang,
                        use_cache=False,
                    )
                st.rerun()
        if sup_res.get("map_search_url"):
            rc2.link_button("🗺️ " + ("Google ನಕ್ಷೆಯಲ್ಲಿ ಹುಡುಕಿ" if is_kn else "Search on Google Maps"), sup_res["map_search_url"], use_container_width=True)
        return

    shops = sup_res.get("shops") or []
    st.subheader(
        f"📍 {sup_res.get('location_label', '')} — {len(shops)} "
        + ("ಹತ್ತಿರದ ಅಂಗಡಿಗಳು / ಕೇಂದ್ರಗಳು" if is_kn else "Agricultural Input Locations Found")
    )
    h1, h2 = st.columns([2, 1])
    h1.caption(
        (
            f"ಮೂಲ: {sup_res.get('provider', 'OpenStreetMap')} · ಕೊನೆಯ ನವೀಕರಣ: {sup_res.get('last_updated', '')} · "
            "ದಾಸ್ತಾನು ಮತ್ತು ಬೆಲೆ ತಿಳಿಯಲು ದಯವಿಟ್ಟು ಅಂಗಡಿಗೆ ಫೋನ್ ಮಾಡಿ."
        )
        if is_kn
        else (
            f"Shop location source: {sup_res.get('provider', 'OpenStreetMap')} · Last updated: {sup_res.get('last_updated', '')} · "
            "Available nearby does NOT prescribe suitability — always follow product label & local agricultural advice."
        )
    )
    if h2.button("🔄 Refresh Shops", key="sup_refresh_btn", use_container_width=True):
        if st.session_state.get("supplies_coords"):
            lat_c, lon_c = st.session_state["supplies_coords"]
            with st.spinner("ನವೀಕರಿಸಲಾಗುತ್ತಿದೆ..." if is_kn else "Refreshing nearby shops..."):
                st.session_state["supplies_results"] = find_nearby_farm_shops(
                    lat_c, lon_c,
                    location_label=st.session_state.get("supplies_location_label", ""),
                    radius_km=int(radius_km),
                    product_query=active_prod_q,
                    language=lang,
                    use_cache=False,
                )
            st.rerun()

    if not shops:
        st.info(
            f"{radius_km} km ವ್ಯಾಪ್ತಿಯಲ್ಲಿ OpenStreetMap ನಲ್ಲಿ ನೋಂದಾಯಿತ ಕೃಷಿ ಅಂಗಡಿಗಳು ಸಿಗಲಿಲ್ಲ. ವ್ಯಾಪ್ತಿಯನ್ನು 50 km ಗೆ ಹೆಚ್ಚಿಸಿ ಅಥವಾ ನಕ್ಷೆಯಲ್ಲಿ ಹುಡುಕಿ."
            if is_kn
            else f"No agricultural input shops were found in OpenStreetMap within {radius_km} km, and no connected shop inventory is integrated yet. Try increasing radius to 50 km or open Google Maps search."
        )
        if sup_res.get("map_search_url"):
            st.link_button("🗺️ " + ("Google ನಕ್ಷೆಯಲ್ಲಿ ಕೃಷಿ ಅಂಗಡಿ ಹುಡುಕಿ" if is_kn else "Open Google Maps Nearby Search"), sup_res["map_search_url"])
    else:
        import pandas as pd

        map_df = pd.DataFrame([{"lat": s["latitude"], "lon": s["longitude"], "name": s["name"]} for s in shops])
        st.map(map_df, use_container_width=True)

        for row_i in range(0, len(shops), 2):
            scols = st.columns(2)
            for col, sh in zip(scols, shops[row_i : row_i + 2]):
                inv = sh.get("inventory") or {}
                stock_lbl = inv.get("stock_label") or ("Call to confirm" if not is_kn else "ಫೋನ್ ಮಾಡಿ ಖಚಿತಪಡಿಸಿ")
                phone_str = sh.get("phone") or ""
                phone_html = (
                    f"<a href='tel:{escape(phone_str)}' style='color:#2d7a47; font-weight:700;'>📞 {escape(phone_str)}</a>"
                    if phone_str
                    else ("📞 " + ("ಫೋನ್ ಸಂಖ್ಯೆ ಲಭ್ಯವಿಲ್ಲ (ದಾರಿ ನೋಡಿ)" if is_kn else "Phone not listed in OpenStreetMap"))
                )
                with col:
                    st.markdown(
                        f"""
                        <div class="agro-lib-card">
                            <div class="agro-lib-head">
                                <span class="agro-peach-pill">{sh['distance_km']} km</span>
                                <span class="agro-lib-crop">{escape(sh.get('source', 'OpenStreetMap'))}</span>
                            </div>
                            <div class="agro-lib-title">{escape(sh['name'])}</div>
                            <div class="agro-lib-line">📍 {escape(sh['address'])}</div>
                            <div class="agro-lib-line">{phone_html}</div>
                            <div class="agro-lib-line"><strong>{'📦 ದಾಸ್ತಾನು:' if is_kn else '📦 Stock / Price:'}</strong> {escape(stock_lbl)}</div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                    d_col1, d_col2 = st.columns(2)
                    d_col1.link_button("🧭 " + ("ದಾರಿ (Directions)" if is_kn else "Directions"), sh["directions_url"], use_container_width=True)
                    if phone_str:
                        d_col2.link_button("📞 Call Shop", f"tel:{phone_str}", use_container_width=True)
                    elif sup_res.get("map_search_url"):
                        d_col2.link_button("🗺️ Map Search", sup_res["map_search_url"], use_container_width=True)

    with st.expander("🛠️ Developer / Data Sources & Shop Inventory Adapter", expanded=False):
        st.markdown(
            f"- **Shop Locations Source:** `{sup_res.get('provider', 'OpenStreetMap Nominatim')}` (server-side; optional `GOOGLE_PLACES_API_KEY` supported in `.env`).\n"
            f"- **Regulatory Verification Source:** `{PPQS_OFFICIAL_SOURCE_LABEL}` ([ppqs.gov.in]({PPQS_OFFICIAL_PORTAL_URL}), list updated `{ppqs_info['updated_date'] if ppqs_info else '31.10.2026'}`).\n"
            f"- **Connected Shop Inventory:** Reads verified local SQLite `shop_inventory` records (`last_confirmed_at`); defaults strictly to `Call to confirm` when unavailable or >48h stale."
        )
        if sup_res.get("technical_detail"):
            st.caption(f"Diagnostic: {sup_res['technical_detail']}")


def render_agrotraffic_page(lang: str) -> None:
    """Dedicated AgroTraffic – Visual Plant Health Indicator page reusing existing scanner outputs."""
    from html import escape

    from agrotraffic import (
        HIGH_CONCERN_CONFIDENCE,
        MIN_CONFIDENT_CONFIDENCE,
        highlight_affected_leaf_areas,
    )

    is_kn = lang == "kn"
    st.header("🚦 " + ("AgroTraffic — ದೃಶ್ಯ ಸಸ್ಯ ಆರೋಗ್ಯ ಸೂಚಕ" if is_kn else "AgroTraffic — Visual Plant Health Indicator"))
    st.write(
        "ನಿಮ್ಮ ಅಸ್ತಿತ್ವದಲ್ಲಿರುವ ಸಸ್ಯ ರೋಗ ಸ್ಕ್ಯಾನರ್‌ನ ನಿಜವಾದ AI ಫಲಿತಾಂಶಗಳನ್ನು ರೈತರಿಗೆ ಸುಲಭವಾಗಿ ಅರ್ಥವಾಗುವ ಹಸಿರು / ಹಳದಿ / ಕೆಂಪು ಬಣ್ಣಗಳ ಸೂಚಕವಾಗಿ ತೋರಿಸುತ್ತದೆ."
        if is_kn
        else "Turns the real output of AgroScan AI's trained plant disease detector into a quick three-colour visual guide alongside your leaf photo."
    )

    history = st.session_state.get("scan_history", [])
    active_scan = st.session_state.get("latest_scan")
    active_bytes = st.session_state.get("latest_image_bytes")

    # Let farmer switch across already scanned photos without duplicating upload workflows
    if len(history) > 1:
        opts = list(range(len(history)))
        chosen_idx = st.selectbox(
            "ಈಗಾಗಲೇ ಸ್ಕ್ಯಾನ್ ಮಾಡಿದ ಎಲೆಯನ್ನು ಆರಿಸಿ" if is_kn else "Choose an already-scanned leaf result",
            options=opts,
            format_func=lambda idx: f"{history[idx].get('file_name', 'leaf')} — {history[idx].get('possible_disease', '')}",
            key="traffic_history_pick",
        )
        active_scan = history[chosen_idx]
        active_bytes = active_scan.get("image_bytes") or active_bytes

    if not active_scan:
        st.info(
            "ಇನ್ನೂ ಯಾವುದೇ ಎಲೆಯನ್ನು ಸ್ಕ್ಯಾನ್ ಮಾಡಲಾಗಿಲ್ಲ. ನೈಜ AgroTraffic ಆರೋಗ್ಯ ಸೂಚಕವನ್ನು ನೋಡಲು ಸಸ್ಯ ಸ್ಕ್ಯಾನರ್‌ನಲ್ಲಿ ಫೋಟೋ ಸ್ಕ್ಯಾನ್ ಮಾಡಿ."
            if is_kn
            else "No plant leaf has been scanned yet. Scan a leaf in Plant Scanner to see the live Green / Yellow / Red AgroTraffic indicator beside your photo."
        )
        if st.button(
            "🔍 ಸಸ್ಯ ಸ್ಕ್ಯಾನರ್ ತೆರೆಯಿರಿ" if is_kn else "🔍 Open Plant Scanner to Scan a Leaf",
            type="primary",
            key="traffic_go_scan",
        ):
            go_to("scan")
            st.rerun()

        st.markdown("### " + ("ಮೂರು ಬಣ್ಣಗಳ ಅರ್ಥ" if is_kn else "How AgroTraffic Works (Three Colours)"))
        g1, g2, g3 = st.columns(3)
        g1.markdown(
            f"<div class='agro-traffic-card agro-traffic-green'><div><div class='agro-traffic-pill agro-traffic-pill-green'>🟢 GREEN – Healthy</div><div class='agro-lib-title'>{'No major visible symptoms detected.' if not is_kn else 'ಯಾವುದೇ ಪ್ರಮುಖ ಗೋಚರ ಲಕ್ಷಣಗಳು ಕಂಡುಬಂದಿಲ್ಲ.'}</div></div></div>",
            unsafe_allow_html=True,
        )
        g2.markdown(
            f"<div class='agro-traffic-card agro-traffic-yellow'><div><div class='agro-traffic-pill agro-traffic-pill-yellow'>🟡 YELLOW – Needs Attention</div><div class='agro-lib-title'>{'Attention needed. Monitor this plant.' if not is_kn else 'ಗಮನ ಅಗತ್ಯವಿದೆ. ಈ ಸಸ್ಯವನ್ನು ನಿಯಮಿತವಾಗಿ ಗಮನಿಸಿ.'}</div></div></div>",
            unsafe_allow_html=True,
        )
        g3.markdown(
            f"<div class='agro-traffic-card agro-traffic-red'><div><div class='agro-traffic-pill agro-traffic-pill-red'>🔴 RED – High Concern</div><div class='agro-lib-title'>{'Important: This plant needs further attention.' if not is_kn else 'ಮುಖ್ಯ: ಈ ಸಸ್ಯಕ್ಕೆ ಹೆಚ್ಚಿನ ಗಮನ ಅಗತ್ಯವಿದೆ.'}</div></div></div>",
            unsafe_allow_html=True,
        )
        return

    # Side-by-side responsive layout: Leaf image (+ highlighted areas) beside large 3-colour result
    img_col, res_col = st.columns([1, 1.55])
    with img_col:
        if active_bytes:
            st.image(active_bytes, caption=active_scan.get("file_name", "Scanned leaf"), use_container_width=True)
            if active_scan.get("status_tone") != "healthy":
                hl = active_scan.get("affected_highlight")
                if hl is None:
                    hl = highlight_affected_leaf_areas(active_bytes)
                    active_scan["affected_highlight"] = hl
                if hl.get("ok") and hl.get("has_affected_areas") and hl.get("overlay_png_bytes"):
                    st.image(
                        hl["overlay_png_bytes"],
                        caption=(
                            f"ಬಾಧಿತ ಎಲೆ ಭಾಗ (~{hl['affected_pct']}%)"
                            if is_kn
                            else f"Affected leaf areas highlighted (~{hl['affected_pct']}%)"
                        ),
                        use_container_width=True,
                    )
        else:
            st.warning(
                "ಈ ಸ್ಕ್ಯಾನ್‌ಗೆ ಚಿತ್ರದ ಪ್ರಿವ್ಯೂ ಲಭ್ಯವಿಲ್ಲ — ಹೊಸ ಎಲೆ ಫೋಟೋವನ್ನು ಸ್ಕ್ಯಾನ್ ಮಾಡಿ."
                if is_kn
                else "Leaf photo unavailable for this record — scan again in Plant Scanner."
            )

    with res_col:
        tl = render_traffic_light_panel(
            lang=lang,
            scan_result=active_scan,
            fingerprint_result=active_scan.get("stress_fingerprint") or st.session_state.get("agrosignal_latest"),
            image_bytes=None,
            card_key="traffic_page",
        )

        if tl["color"] == "red":
            st.error(
                f"**{'ಗುರುತಿಸಿದ ರೋಗ:' if is_kn else 'Detected Disease:'}** {active_scan.get('possible_disease', '')}  \n"
                + "\n".join(f"- {step}" for step in tl["next_steps"])
            )
        elif tl["color"] == "yellow" and tl["is_uncertain_state"]:
            st.warning(tl["headline"])
            if st.button("📷 " + ("ಮತ್ತೆ ಸ್ಕ್ಯಾನ್ ಮಾಡಿ" if is_kn else "Scan Again in Plant Scanner"), key="traffic_rescan_btn", type="primary"):
                go_to("scan")
                st.rerun()

    if st.button("🔍 " + ("ಮತ್ತೊಂದು ಎಲೆಯನ್ನು ಸ್ಕ್ಯಾನ್ ಮಾಡಿ" if is_kn else "Scan Another Leaf in Plant Scanner"), key="traffic_new_scan_btn"):
        go_to("scan")
        st.rerun()

    if active_scan.get("is_clear_image"):
        with st.expander("📋 " + ("ವಿವರವಾದ ರೋಗ ವರದಿ (Detailed Disease Report)" if is_kn else "Detailed Disease Information & Next Steps"), expanded=False):
            st.markdown(f"**{'ಸಸ್ಯ:' if is_kn else 'Crop:'}** {escape(str(active_scan.get('plant_name', '')))}")
            st.markdown(f"**{'ಫಲಿತಾಂಶ:' if is_kn else 'Model Output:'}** {escape(str(active_scan.get('possible_disease', '')))}")
            if active_scan.get("confidence") is not None:
                st.markdown(f"**{'ವಿಶ್ವಾಸಾರ್ಹತೆ:' if is_kn else 'Confidence:'}** {active_scan['confidence']}%")
            st.write(active_scan.get("summary", ""))
            for sec_lbl, sec_key in [
                ("Symptoms" if not is_kn else "ಗೋಚರ ಲಕ್ಷಣಗಳು", "symptoms"),
                ("Immediate Care" if not is_kn else "ತಕ್ಷಣದ ಕ್ರಮಗಳು", "immediate_steps"),
                ("Prevention" if not is_kn else "ತಡೆಗಟ್ಟುವಿಕೆ", "prevention_steps"),
            ]:
                items = active_scan.get(sec_key) or []
                if items:
                    st.markdown(f"**{sec_lbl}:**")
                    for it in items:
                        st.markdown(f"- {it}")

    st.caption(
        (
            f"ದೃಢೀಕೃತ ಮಿತಿಗಳು: <{MIN_CONFIDENT_CONFIDENCE}% ಅನಿಶ್ಚಿತ (ಹಳದಿ), {MIN_CONFIDENT_CONFIDENCE}–{HIGH_CONCERN_CONFIDENCE-1}% ಗಮನ (ಹಳದಿ), "
            f"≥{HIGH_CONCERN_CONFIDENCE}% ಹೆಚ್ಚಿನ ಕಾಳಜಿ (ಕೆಂಪು). AI ಅಂದಾಜು ಮತ್ತು ಸಾಮಾನ್ಯ ಆರೈಕೆ ಸಲಹೆಯನ್ನು ಪ್ರತ್ಯೇಕವಾಗಿ ತೋರಿಸಲಾಗಿದೆ."
        )
        if is_kn
        else (
            f"Documented model thresholds: <{MIN_CONFIDENT_CONFIDENCE}% or unclear photo → Yellow (Unable to determine), "
            f"{MIN_CONFIDENT_CONFIDENCE}–{HIGH_CONCERN_CONFIDENCE-1}% disease match → Yellow (Monitor), ≥{HIGH_CONCERN_CONFIDENCE}% clear disease match → Red (High Concern), "
            f"healthy leaf ≥{MIN_CONFIDENT_CONFIDENCE}% → Green. Model predictions are shown separately from general care guidance."
        )
    )


def render_learn_page(lang: str) -> None:
    is_kn = lang == "kn"
    st.header("🌿 " + ("ಕಲಿಯಿರಿ ಮತ್ತು ತಡೆಗಟ್ಟಿ (Learn & Prevent)" if is_kn else "Learn & Prevent"))
    cards = (
        [
            ("💧 ಎಲೆಗಳಿಗೆ ಅಲ್ಲ, ಬುಡಕ್ಕೆ ನೀರು ಹಾಕಿ", "ಬೆಳಿಗ್ಗೆ ಮಣ್ಣಿನ ಬುಡಕ್ಕೆ ನೀರು ಹಾಕುವುದರಿಂದ ಎಲೆಗಳು ಒಣಗಿರುತ್ತವೆ ಮತ್ತು ಶಿಲೀಂಧ್ರ ಹರಡುವಿಕೆ ಕಡಿಮೆಯಾಗುತ್ತದೆ."),
            ("🌬️ ಗಿಡಗಳ ನಡುವೆ ಗಾಳಿ ಸಂಚಾರವಿರಲಿ", "ದಟ್ಟವಾದ ಕೊಂಬೆಗಳನ್ನು ಸ್ವಲ್ಪ ಕತ್ತರಿಸುವುದರಿಂದ ತೇವಾಂಶ ಕಡಿಮೆಯಾಗುತ್ತದೆ."),
            ("✂️ ಶುದ್ಧ ಕತ್ತರಿ ಬಳಸಿ", "ಹಾನಿಗೊಳಗಾದ ಎಲೆಗಳನ್ನು ಕತ್ತರಿಸಿದ ನಂತರ ಕತ್ತರಿಯನ್ನು ಸ್ವಚ್ಛಗೊಳಿಸಿ."),
        ]
        if is_kn
        else [
            ("💧 Water at the soil line", "Morning base watering keeps lower leaves dry and limits fungal spore splash."),
            ("🌬️ Keep airflow moving", "Space plants generously and trim crowded inner shoots so moisture dries quickly."),
            ("✂️ Sanitize tools cleanly", "Wipe pruner blades with rubbing alcohol after trimming spotted leaves."),
        ]
    )
    cols = st.columns(len(cards))
    for i, (title, body) in enumerate(cards):
        cols[i].markdown(f"<div class='agro-card'><h4>{title}</h4><p>{body}</p></div>", unsafe_allow_html=True)


def render_app_footer(lang: str) -> None:
    is_kn = lang == "kn"
    soil_b64 = _image_to_base64(ROOT_DIR / "public" / "images" / "soil-close-up.jpg")
    bg_css = (
        f"background-image: linear-gradient(180deg, rgba(16, 14, 11, 0.80) 0%, rgba(16, 14, 11, 0.88) 100%), url('data:image/jpeg;base64,{soil_b64}');"
        if soil_b64
        else "background: linear-gradient(135deg, #14120f, #1c1914);"
    )
    copy_txt = (
        "ರೈತರು ಮತ್ತು ತೋಟಗಾರರಿಗಾಗಿ ಸರಳ ಎಲೆ ರೋಗ ಪತ್ತೆ, ಹವಾಮಾನ ತಪಾಸಣೆ ಮತ್ತು ಕನ್ನಡ ಮಾರ್ಗದರ್ಶನ."
        if is_kn
        else "Calm, beginner-friendly leaf screening, weather field check-ins, and bilingual care guidance for farmers and home growers."
    )
    note_txt = (
        "ಶೈಕ್ಷಣಿಕ ಮತ್ತು ಮಾಹಿತಿ ಉದ್ದೇಶಕ್ಕೆ ಮಾತ್ರ. ಗಂಭೀರ ಬೆಳೆ ರೋಗಗಳನ್ನು ಸ್ಥಳೀಯ ಕೃಷಿ ತಜ್ಞರಿಂದ ದೃಢಪಡಿಸಿ."
        if is_kn
        else "Educational & informational screening only. Always confirm serious crop or garden diseases with a local agricultural extension office or certified plant specialist."
    )
    st.markdown(
        f"""
        <div class="agro-footer" style="{bg_css}">
            <div>
                <div class="agro-footer-brand">🌿 AgroScan AI</div>
                <div class="agro-footer-copy">{copy_txt}</div>
            </div>
            <div class="agro-footer-note">{note_txt}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def main() -> None:
    t_total0 = time.perf_counter()
    init_session_state()
    t_init = (time.perf_counter() - t_total0) * 1000

    t_css0 = time.perf_counter()
    inject_theme_styles()
    t_css = (time.perf_counter() - t_css0) * 1000

    lang = st.session_state["language"]
    t_nav0 = time.perf_counter()
    render_top_navigation(lang)
    t_nav = (time.perf_counter() - t_nav0) * 1000

    page = st.session_state["active_page"]
    t_body0 = time.perf_counter()
    if page == "home":
        render_home_page(lang)
    else:
        with st.container(key="agro_page_body"):
            if page == "scan":
                render_scan_page(lang)
            elif page == "traffic":
                render_agrotraffic_page(lang)
            elif page == "signal":
                render_agrosignal_page(lang)
            elif page == "invisible":
                render_agroinvisible_page(lang)
            elif page == "tracker":
                render_field_tracker_page(lang)
            elif page == "supplies":
                render_farm_supplies_page(lang)
            elif page == "guide":
                render_guide_page(lang)
            elif page == "voice":
                render_voice_page(lang)
            elif page == "history":
                render_history_page(lang)
            elif page == "learn":
                render_learn_page(lang)
    t_body = (time.perf_counter() - t_body0) * 1000

    t_foot0 = time.perf_counter()
    render_app_footer(lang)
    t_foot = (time.perf_counter() - t_foot0) * 1000
    t_total = (time.perf_counter() - t_total0) * 1000
    perf_logger.info(
        "page_render page=%s total_ms=%.1f init_ms=%.1f css_ms=%.1f nav_ms=%.1f body_ms=%.1f footer_ms=%.1f",
        page,
        t_total,
        t_init,
        t_css,
        t_nav,
        t_body,
        t_foot,
    )


if __name__ == "__main__":
    main()
