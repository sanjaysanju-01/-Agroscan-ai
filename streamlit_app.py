"""
AGROSCAN AI — Smart Farming, Healthy Crops.
Streamlit multi-section agriculture platform integrating:
1. Home Page
2. AgroScan AI (Trained PyTorch ResNet-34 Plant Disease Detection)
3. AgroGuide AI (agroguide.py Bilingual English & Kannada Assistant)
4. Kannada Voice Assistant (voice_assistant.py)
5. Farmer Dashboard (Recent History, Disease Info, Prevention & AgroGuide Access)
"""

from __future__ import annotations

import base64
from pathlib import Path

import streamlit as st

from agroguide import ROOT_DIR, ask_agroguide
from voice_assistant import render_voice_assistant

MODEL_CHECKPOINT_PATH = ROOT_DIR / "models" / "best_resnet34_plantdisease.pth"

st.set_page_config(
    page_title="AGROSCAN AI — Smart Farming, Healthy Crops.",
    page_icon="🌿",
    layout="wide",
    initial_sidebar_state="expanded",
)

HERO_IMAGE_PATH = ROOT_DIR / "public" / "images" / "hero-plant.jpg"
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
    ("home", "Home", "ಮುಖಪುಟ"),
    ("scan", "AgroScan AI", "ರೋಗ ಪತ್ತೆ (AgroScan)"),
    ("soil", "Soil Scanner", "ಮಣ್ಣು ಸ್ಕ್ಯಾನರ್"),
    ("guide", "AgroGuide AI", "ಕೃಷಿ ಸಹಾಯಕ (AgroGuide)"),
    ("voice", "Kannada Voice", "ಕನ್ನಡ ಧ್ವನಿ ಸಹಾಯಕ"),
    ("dashboard", "Farmer Dashboard", "ರೈತ ಡ್ಯಾಶ್‌ಬೋರ್ಡ್"),
]


@st.cache_resource(show_spinner="Loading trained ResNet-34 leaf disease model...")
def get_cached_detector():
    from agroscan_ml import load_trained_detector

    return load_trained_detector()


def _image_to_base64(path: Path) -> str:
    if not path.is_file():
        return ""
    return base64.b64encode(path.read_bytes()).decode("ascii")


def inject_theme_styles() -> None:
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,600;9..144,700&family=Noto+Sans+Kannada:wght@400;600;700&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

        .stApp {
            font-family: 'Plus Jakarta Sans', 'Noto Sans Kannada', system-ui, -apple-system, sans-serif;
            background:
                radial-gradient(circle at 8% 0%, rgba(16, 185, 129, 0.14), transparent 36%),
                radial-gradient(circle at 92% 8%, rgba(20, 83, 45, 0.08), transparent 40%),
                radial-gradient(rgba(5, 150, 105, 0.07) 1px, transparent 1px),
                linear-gradient(180deg, #f4faf6 0%, #eaf4ee 100%);
            background-size: 100% 100%, 100% 100%, 24px 24px, 100% 100%;
            color: #0f291a;
        }
        .main .block-container {
            max-width: 1220px;
            padding-top: 1.4rem;
            padding-bottom: 3rem;
            padding-left: clamp(1rem, 3vw, 2.2rem);
            padding-right: clamp(1rem, 3vw, 2.2rem);
        }
        h1, h2, h3, .agro-hero h1 {
            font-family: 'Fraunces', 'Noto Sans Kannada', Georgia, serif;
            letter-spacing: -0.02em;
        }
        [data-testid="stSidebar"] {
            background: linear-gradient(180deg, #072315 0%, #0d3b24 55%, #14532d 100%);
            color: #ecfdf5;
            border-right: 1px solid rgba(134, 239, 172, 0.18);
        }
        [data-testid="stSidebar"] * {
            color: #ecfdf5 !important;
        }
        [data-testid="stSidebar"] .stButton > button {
            background: rgba(255, 255, 255, 0.11);
            color: #ffffff !important;
            border: 1px solid rgba(134, 239, 172, 0.3);
            border-radius: 999px;
            font-weight: 700;
            min-height: 44px;
            transition: transform 0.18s ease, background 0.18s ease, box-shadow 0.18s ease;
        }
        [data-testid="stSidebar"] .stButton > button:hover {
            background: rgba(255, 255, 255, 0.22);
            transform: translateY(-1px);
            box-shadow: 0 8px 18px rgba(0, 0, 0, 0.16);
        }
        .agro-card {
            background: rgba(255, 255, 255, 0.96);
            backdrop-filter: blur(10px);
            border: 1px solid rgba(5, 150, 105, 0.18);
            border-radius: 22px;
            padding: 1.45rem 1.55rem;
            box-shadow:
                0 12px 30px -12px rgba(10, 46, 26, 0.12),
                0 2px 6px rgba(10, 46, 26, 0.04);
            margin-bottom: 1rem;
            transition: transform 0.2s ease, box-shadow 0.2s ease, border-color 0.2s ease;
        }
        .agro-card:hover {
            transform: translateY(-2px);
            border-color: rgba(5, 150, 105, 0.32);
            box-shadow:
                0 20px 40px -16px rgba(10, 46, 26, 0.18),
                0 4px 10px rgba(10, 46, 26, 0.05);
        }
        .agro-hero {
            position: relative;
            border-radius: 26px;
            overflow: hidden;
            padding: clamp(1.7rem, 4vw, 3.25rem);
            color: #ffffff;
            border: 1.5px solid rgba(134, 239, 172, 0.55);
            box-shadow: 0 22px 48px -18px rgba(10, 46, 26, 0.34);
            margin-bottom: 1.45rem;
            background-size: cover;
            background-position: center;
        }
        .agro-hero-pill {
            display: inline-block;
            background: rgba(255, 255, 255, 0.16);
            backdrop-filter: blur(8px);
            border: 1px solid rgba(187, 247, 208, 0.55);
            color: #dcfce7;
            padding: 0.34rem 0.95rem;
            border-radius: 999px;
            font-size: 0.8rem;
            font-weight: 700;
            letter-spacing: 0.05em;
            text-transform: uppercase;
            margin-bottom: 0.8rem;
        }
        .agro-hero h1 {
            color: #ffffff !important;
            font-size: clamp(1.9rem, 3.8vw, 3.05rem);
            margin: 0 0 0.45rem 0;
            line-height: 1.12;
        }
        .agro-hero-tagline {
            font-size: clamp(1rem, 2vw, 1.18rem);
            font-weight: 700;
            color: #bbf7d0;
            margin-bottom: 0.75rem;
        }
        .agro-hero-copy {
            max-width: 62ch;
            color: #ecfdf5;
            font-size: 1rem;
            line-height: 1.62;
        }
        .agro-badge-healthy {
            display: inline-block;
            background: #dcfce7;
            color: #14532d;
            border: 1px solid #86efac;
            padding: 0.3rem 0.85rem;
            border-radius: 999px;
            font-size: 0.82rem;
            font-weight: 700;
        }
        .agro-badge-warn {
            display: inline-block;
            background: #fef3c7;
            color: #78350f;
            border: 1px solid #fcd34d;
            padding: 0.3rem 0.85rem;
            border-radius: 999px;
            font-size: 0.82rem;
            font-weight: 700;
        }
        [data-testid="stMetric"] {
            background: rgba(255, 255, 255, 0.94);
            border: 1px solid rgba(5, 150, 105, 0.18);
            border-radius: 18px;
            padding: 0.95rem 1.05rem;
            box-shadow: 0 8px 20px -12px rgba(10, 46, 26, 0.14);
        }
        [data-testid="stFileUploaderDropzone"] {
            background: rgba(255, 255, 255, 0.9);
            border: 1.5px dashed rgba(5, 150, 105, 0.36);
            border-radius: 18px;
        }
        .stButton > button[kind="primary"] {
            background: linear-gradient(135deg, #0b4f2e 0%, #059669 58%, #16a34a 100%);
            border: 0;
            color: #ffffff;
            border-radius: 999px;
            font-weight: 700;
            padding: 0.58rem 1.4rem;
            min-height: 44px;
            box-shadow: 0 10px 22px -10px rgba(5, 150, 105, 0.55);
            transition: transform 0.18s ease, box-shadow 0.18s ease;
        }
        .stButton > button[kind="primary"]:hover {
            transform: translateY(-1px);
            box-shadow: 0 14px 28px -10px rgba(5, 150, 105, 0.65);
        }
        .stButton > button {
            border-radius: 999px;
            font-weight: 600;
            min-height: 44px;
            border: 1px solid rgba(5, 150, 105, 0.22);
            transition: transform 0.18s ease, box-shadow 0.18s ease;
        }
        .stButton > button:hover {
            transform: translateY(-1px);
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
        "latest_scan": None,
        "latest_image_bytes": None,
        "scan_history": [],
        "guide_messages": [],
        "voice_chat_history": [],
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val


def go_to(page_key: str) -> None:
    st.session_state["active_page"] = page_key


def render_top_navigation(lang: str) -> None:
    is_kn = lang == "kn"
    with st.sidebar:
        st.markdown("## 🌿 AGROSCAN AI")
        st.caption("Smart Farming, Healthy Crops.")
        selected_lang = st.radio(
            "Language / ಭಾಷೆ",
            options=["en", "kn"],
            index=0 if lang == "en" else 1,
            format_func=lambda c: "English" if c == "en" else "ಕನ್ನಡ (Kannada)",
            key="sidebar_lang_radio",
        )
        if selected_lang != st.session_state["language"]:
            st.session_state["language"] = selected_lang
            st.rerun()

        st.markdown("---")
        for page_id, label_en, label_kn in NAV_PAGES:
            label = label_kn if is_kn else label_en
            prefix = "▸ " if st.session_state["active_page"] == page_id else ""
            if st.button(f"{prefix}{label}", key=f"side_nav_{page_id}", use_container_width=True):
                go_to(page_id)
                st.rerun()

        st.markdown("---")
        model_ok = MODEL_CHECKPOINT_PATH.is_file()
        st.caption(
            f"Model: {'ResNet-34 Ready' if model_ok else 'Missing Checkpoint'}\n"
            f"Saved Scans: {len(st.session_state['scan_history'])}"
        )

    # Top horizontal navigation strip for quick desktop & mobile switching
    cols = st.columns(len(NAV_PAGES))
    for idx, (page_id, label_en, label_kn) in enumerate(NAV_PAGES):
        btn_type = "primary" if st.session_state["active_page"] == page_id else "secondary"
        label = label_kn if is_kn else label_en
        if cols[idx].button(label, key=f"top_nav_{page_id}", type=btn_type, use_container_width=True):
            go_to(page_id)
            st.rerun()


def render_home_page(lang: str) -> None:
    is_kn = lang == "kn"
    hero_b64 = _image_to_base64(HERO_IMAGE_PATH)
    bg_css = (
        f"background-image: linear-gradient(120deg, rgba(11, 46, 25, 0.90), rgba(20, 83, 45, 0.72)), url('data:image/jpeg;base64,{hero_b64}');"
        if hero_b64
        else "background: linear-gradient(120deg, #0d331d, #166534);"
    )

    eyebrow = "AI ಸ್ಮಾರ್ಟ್ ಕೃಷಿ ವೇದಿಕೆ" if is_kn else "AI Agriculture & Crop Care Platform"
    welcome_title = "AGROSCAN AI"
    tagline = "Smart Farming, Healthy Crops. · ಸ್ಮಾರ್ಟ್ ಕೃಷಿ, ಆರೋಗ್ಯಕರ ಬೆಳೆಗಳು." if is_kn else "Smart Farming, Healthy Crops."
    welcome_msg = (
        "ರೈತರಿಗಾಗಿ ಸಸ್ಯ ಎಲೆಯ ರೋಗ ಪತ್ತೆ, ಸುರಕ್ಷಿತ ತಡೆಗಟ್ಟುವಿಕೆ ಮಾರ್ಗದರ್ಶನ ಮತ್ತು ಕನ್ನಡ ಹಾಗೂ ಇಂಗ್ಲಿಷ್ ಧ್ವನಿ/ಪಠ್ಯ ಕೃಷಿ ಸಹಾಯಕ."
        if is_kn
        else "Welcome, farmers! Upload a close-up plant leaf photo to run visual disease screening with our trained ResNet-34 model, and ask AgroGuide AI your questions in English or Kannada."
    )

    st.markdown(
        f"""
        <div class="agro-hero" style="{bg_css}">
            <span class="agro-hero-pill">{eyebrow}</span>
            <h1>{welcome_title}</h1>
            <div class="agro-hero-tagline">{tagline}</div>
            <p class="agro-hero-copy">{welcome_msg}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    cta_col1, cta_col2, cta_col3 = st.columns([1.2, 1.2, 2])
    if cta_col1.button(
        "ಪ್ರಾರಂಭಿಸಿ (Get Started)" if is_kn else "Get Started — Scan Leaf",
        type="primary",
        use_container_width=True,
        key="home_get_started",
    ):
        go_to("scan")
        st.rerun()

    if cta_col2.button(
        "AgroGuide AI ತೆರೆಯಿರಿ" if is_kn else "Open AgroGuide AI",
        use_container_width=True,
        key="home_open_guide",
    ):
        go_to("guide")
        st.rerun()

    c1, c2 = st.columns(2)
    with c1:
        st.markdown(
            f"""
            <div class="agro-card">
                <h3>🔍 {'AgroScan AI — ಎಲೆ ರೋಗ ಪತ್ತೆ' if is_kn else 'AgroScan AI — Plant Disease Detection'}</h3>
                <p>{'ನಮ್ಮ ತರಬೇತಿ ಪಡೆದ PlantVillage ResNet-34 ಮಾದರಿಯು ಎಲೆಯ ಫೋಟೋವನ್ನು ಪರಿಶೀಲಿಸಿ ಸಂಭಾವ್ಯ ರೋಗ, ವಿಶ್ವಾಸಾರ್ಹತೆ ಅಂದಾಜು, ಲಕ್ಷಣಗಳು ಮತ್ತು ಸುರಕ್ಷಿತ ತಡೆಗಟ್ಟುವಿಕೆ ಸಲಹೆಗಳನ್ನು ನೀಡುತ್ತದೆ.' if is_kn else 'Uses the existing trained PyTorch ResNet-34 model (39 PlantVillage classes) with interior leaf lesion analysis to screen uploaded leaf photos honestly and highlight safe prevention steps.'}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with c2:
        st.markdown(
            f"""
            <div class="agro-card">
                <h3>💬 {'AgroGuide AI & ಕನ್ನಡ ಧ್ವನಿ ಸಹಾಯಕ' if is_kn else 'AgroGuide AI & Kannada Voice Assistant'}</h3>
                <p>{'ನಿಮ್ಮ ಸ್ಕ್ಯಾನ್ ಫಲಿತಾಂಶಗಳನ್ನು ನೇರವಾಗಿ AgroGuide AI ಗೆ ಸಂಪರ್ಕಿಸಲಾಗಿದೆ. ಕನ್ನಡ ಅಥವಾ ಇಂಗ್ಲಿಷ್‌ನಲ್ಲಿ ಟೈಪ್ ಮಾಡಿ ಅಥವಾ ಮೈಕ್ರೊಫೋನ್ ಮೂಲಕ ಕೇಳಿ ಸುರಕ್ಷಿತ ಕೃಷಿ ಸಲಹೆ ಪಡೆಯಿರಿ.' if is_kn else 'Connected directly to your latest scan results and Kaggle crop reference library. Ask questions by text or Kannada/English voice microphone and listen to spoken care answers.'}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )


def render_scan_result_card(result: dict, image_bytes: bytes | None, lang: str) -> None:
    is_kn = lang == "kn"
    col_img, col_info = st.columns([1, 1.6])

    with col_img:
        if image_bytes:
            st.image(image_bytes, caption=result.get("file_name", ""), use_container_width=True)

    with col_info:
        if not result.get("is_clear_image"):
            st.warning(result.get("possible_disease"))
            st.write(result.get("image_quality_note"))
            st.info(
                "ಸಹಜ ಹಗಲು ಬೆಳಕಿನಲ್ಲಿ 1–2 ಎಲೆಗಳು ಫ್ರೇಮ್ ತುಂಬುವಂತೆ ಹತ್ತಿರದ ಫೋಟೋ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ."
                if is_kn
                else "Tip: Upload a sharp daylight close-up where 1–2 actual plant leaves fill most of the frame."
            )
            return

        tone_cls = "agro-badge-healthy" if result.get("status_tone") == "healthy" else "agro-badge-warn"
        badge_txt = (
            "ಆರೋಗ್ಯಕರ ಸೂಚನೆ"
            if result.get("status_tone") == "healthy" and is_kn
            else "Looks Healthy (Estimate)"
            if result.get("status_tone") == "healthy"
            else "ಸಂಭಾವ್ಯ ರೋಗ ಲಕ್ಷಣ (ದೃಶ್ಯ ಅಂದಾಜು)"
            if is_kn
            else "Possible Disease Match (Visual Estimate)"
        )
        st.markdown(f'<span class="{tone_cls}">{badge_txt}</span>', unsafe_allow_html=True)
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
        st.markdown(f"#### {'ರೋಗದ ಲಕ್ಷಣಗಳು' if is_kn else 'Visible Symptoms (Possible Signs)'}")
        for sym in result.get("symptoms", []):
            st.markdown(f"- {sym}")

        st.markdown(f"#### {'ತಕ್ಷಣದ ಸಾಮಾನ್ಯ ಆರೈಕೆ ಕ್ರಮಗಳು' if is_kn else 'Practical Immediate Care Steps'}")
        for step in result.get("immediate_steps", []):
            st.markdown(f"- {step}")

    with d2:
        st.markdown(f"#### {'ಸುರಕ್ಷಿತ ತಡೆಗಟ್ಟುವಿಕೆ ಸಲಹೆಗಳು' if is_kn else 'Safe Crop Care & Prevention'}")
        for prev in result.get("prevention_steps", []):
            st.markdown(f"- {prev}")

        if has_verified and result.get("product_options"):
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

    if st.button(
        "ಈ ಫಲಿತಾಂಶದ ಬಗ್ಗೆ AgroGuide AI ಕೇಳಿ" if is_kn else "Ask AgroGuide AI about this scan",
        type="primary",
        key="btn_jump_scan_to_guide",
    ):
        go_to("guide")
        st.rerun()


def render_scan_page(lang: str) -> None:
    is_kn = lang == "kn"
    st.header("🔍 " + ("AgroScan AI — ಸಸ್ಯ ಎಲೆ ರೋಗ ಪತ್ತೆ" if is_kn else "AgroScan AI — Plant Disease Detection"))
    st.write(
        "ಸಸ್ಯದ ಎಲೆಯ ಫೋಟೋವನ್ನು ಅಪ್‌ಲೋಡ್ ಮಾಡಿ. ನಮ್ಮ ತರಬೇತಿ ಪಡೆದ PyTorch ResNet-34 ಮಾದರಿಯು ಫೋಟೋವನ್ನು ಪರಿಶೀಲಿಸುತ್ತದೆ."
        if is_kn
        else "Upload a close-up plant leaf photo or test with a sample leaf below. Predictions come directly from the trained PyTorch ResNet-34 model."
    )

    uploaded = st.file_uploader(
        "ಎಲೆಯ ಫೋಟೋ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ (JPG, PNG, WEBP)"
        if is_kn
        else "Upload a leaf photo (JPG, PNG, WEBP)",
        type=["jpg", "jpeg", "png", "webp"],
        key="leaf_uploader",
    )

    st.caption("ಅಥವಾ ಮಾದರಿ ಎಲೆಯನ್ನು ಪರೀಕ್ಷಿಸಿ:" if is_kn else "Or test quickly with a sample leaf:")
    s_cols = st.columns(len(SAMPLE_IMAGES))
    chosen_sample_bytes = None
    chosen_sample_name = None
    for idx, sample in enumerate(SAMPLE_IMAGES):
        lbl = sample["label_kn"] if is_kn else sample["label_en"]
        if sample["path"].is_file() and s_cols[idx].button(lbl, key=f"sample_{sample['id']}", use_container_width=True):
            chosen_sample_bytes = sample["path"].read_bytes()
            chosen_sample_name = sample["path"].name

    active_bytes = uploaded.getvalue() if uploaded is not None else chosen_sample_bytes
    active_name = uploaded.name if uploaded is not None else chosen_sample_name

    if active_bytes is not None and active_name:
        if uploaded is not None:
            st.image(active_bytes, caption=active_name, width=320)
            run_now = st.button(
                "ರೋಗ ವಿಶ್ಲೇಷಿಸಿ (Analyze Leaf)" if is_kn else "Analyze Leaf Photo",
                type="primary",
                key="analyze_uploaded_btn",
            )
        else:
            run_now = True

        if run_now:
            with st.spinner("ResNet-34 ಮಾದರಿ ಪರಿಶೀಲಿಸುತ್ತಿದೆ..." if is_kn else "Running trained ResNet-34 model..."):
                from agroscan_ml import analyze_uploaded_leaf

                model, class_names = get_cached_detector()
                result = analyze_uploaded_leaf(
                    image_bytes=active_bytes,
                    file_name=active_name,
                    model=model,
                    class_names=class_names,
                    language=lang,
                )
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

    final_q = clicked_q or (typed_q if asked else "")
    if final_q.strip():
        reply = ask_agroguide(final_q, scan_result=latest_scan, language=guide_lang)
        msgs = list(st.session_state["guide_messages"])
        msgs.append({"role": "user", "text": final_q.strip()})
        msgs.append({"role": "assistant", "text": reply["answer"], "provider": reply["provider"]})
        st.session_state["guide_messages"] = msgs[-12:]
        st.rerun()

    for msg in st.session_state.get("guide_messages", []):
        with st.chat_message("user" if msg["role"] == "user" else "assistant"):
            st.write(msg["text"])


def render_voice_page(lang: str) -> None:
    is_kn = lang == "kn"
    st.header("🎙️ " + ("ಕನ್ನಡ ಧ್ವನಿ ಸಹಾಯಕ" if is_kn else "Kannada & English Voice Assistant"))
    render_voice_assistant(
        scan_result=st.session_state.get("latest_scan"),
        default_language="kn" if is_kn else "kn",
    )


def render_dashboard_page(lang: str) -> None:
    is_kn = lang == "kn"
    st.header("📊 " + ("ರೈತ ಡ್ಯಾಶ್‌ಬೋರ್ಡ್" if is_kn else "Farmer Dashboard"))

    history = st.session_state.get("scan_history", [])
    if not history:
        st.info(
            "ಇನ್ನೂ ಯಾವುದೇ ಸ್ಕ್ಯಾನ್ ಇತಿಹಾಸವಿಲ್ಲ. ಮೊದಲ ಎಲೆ ಸ್ಕ್ಯಾನ್ ಮಾಡಲು AgroScan AI ತೆರೆಯಿರಿ."
            if is_kn
            else "No disease detection history recorded yet in this session. Scan a leaf in AgroScan AI to populate your dashboard."
        )
        if st.button("AgroScan AI ತೆರೆಯಿರಿ" if is_kn else "Go to AgroScan AI", type="primary"):
            go_to("scan")
            st.rerun()
        return

    confs = [int(h["confidence"]) for h in history if h.get("confidence") is not None]
    avg_conf = round(sum(confs) / len(confs)) if confs else 0
    latest = history[0]

    m1, m2, m3 = st.columns(3)
    m1.metric("ಒಟ್ಟು ಸ್ಕ್ಯಾನ್‌ಗಳು" if is_kn else "Session Scans", len(history))
    m2.metric("ಸರಾಸರಿ ವಿಶ್ವಾಸಾರ್ಹತೆ" if is_kn else "Avg. Visual Confidence", f"{avg_conf}%")
    m3.metric("ಇತ್ತೀಚಿನ ಫಲಿತಾಂಶ" if is_kn else "Latest Possible Finding", latest.get("possible_disease", "")[:34])

    chart_rows = [
        {
            "File": h.get("file_name", "leaf"),
            "Confidence (%)": h.get("confidence") or 0,
            "Possible Diagnosis": h.get("possible_disease", ""),
        }
        for h in history[:8]
    ]
    if chart_rows:
        import pandas as pd
        import plotly.express as px

        df = pd.DataFrame(chart_rows)
        fig = px.bar(
            df,
            x="File",
            y="Confidence (%)",
            color="Possible Diagnosis",
            color_discrete_sequence=["#15803d", "#16a34a", "#0d9488", "#d97706"],
            title="Recent Scan Confidence Overview (Visual Estimates)",
        )
        fig.update_layout(height=300, margin=dict(l=10, r=10, t=40, b=10))
        st.plotly_chart(fig, use_container_width=True)

    st.subheader("ಇತ್ತೀಚಿನ ರೋಗ ಪತ್ತೆ ಇತಿಹಾಸ" if is_kn else "Recent Disease Detection History")
    for idx, item in enumerate(history):
        with st.expander(
            f"{item.get('file_name')} — {item.get('possible_disease')} ({item.get('confidence')}%)",
            expanded=(idx == 0),
        ):
            render_scan_result_card(item, item.get("image_bytes"), lang)


def render_soil_page(lang: str) -> None:
    from soil_scanner import SOIL_TYPE_LABELS, evaluate_soil_check

    is_kn = lang == "kn"
    st.header("🌱 " + ("ಮಣ್ಣು ಸ್ಕ್ಯಾನರ್ ಮತ್ತು ಫಲವತ್ತತೆ ಪರಿಶೀಲನೆ" if is_kn else "Soil Scanner & Fertility Check"))
    st.write(
        "ಮಣ್ಣು ಪರೀಕ್ಷೆ ಅಥವಾ ಸೆನ್ಸರ್ ಮೌಲ್ಯಗಳನ್ನು ನಮೂದಿಸಿ ಮತ್ತು ಬೇಕಿದ್ದರೆ ಮಣ್ಣಿನ ಫೋಟೋ ಸೇರಿಸಿ. ಊಹೆಯ ಸಂಖ್ಯೆಗಳಿಲ್ಲದೆ ಸ್ಪಷ್ಟ ಮಾಹಿತಿ ಪಡೆಯಿರಿ."
        if is_kn
        else "Enter soil measurements manually (or sensor readings) and optionally add a soil photo. Understand soil details honestly without invented readings."
    )

    st.warning(
        "ಫೋಟೋ ಏನನ್ನು ತಿಳಿಸಬಲ್ಲದು ಮತ್ತು ತಿಳಿಸಲಾರದು: ಮಣ್ಣಿನ ಫೋಟೋದಿಂದ ಮೇಲ್ಮೈ ನೋಟವನ್ನು ಮಾತ್ರ ವಿವರಿಸಬಹುದು (ದೃಶ್ಯ ಅಂದಾಜು)—ಇದರಿಂದ pH, ತೇವಾಂಶ % ಅಥವಾ NPK ಪೋಷಕಾಂಶಗಳನ್ನು ಅಳೆಯಲು ಸಾಧ್ಯವಿಲ್ಲ."
        if is_kn
        else "What a photo can & cannot tell: A photo may help describe visible surface features only (visual estimate)—it cannot reliably measure pH, moisture %, or NPK nutrient levels."
    )

    with st.form("soil_scanner_form"):
        c1, c2 = st.columns(2)
        crop = c1.text_input(
            "ಬೆಳೆಯುವ ಬೆಳೆ (ಗೊತ್ತಿದ್ದರೆ)" if is_kn else "Crop (if known)",
            placeholder="ಉದಾ: ಟೊಮೇಟೊ, ಭತ್ತ" if is_kn else "e.g., Tomato, Rice, Potato",
            key="st_soil_crop",
        )
        location = c2.text_input(
            "ಸ್ಥಳ / ಪ್ರದೇಶ (ಗೊತ್ತಿದ್ದರೆ)" if is_kn else "Location (if known)",
            placeholder="ಉದಾ: ಬೆಂಗಳೂರು, ಮಲೆನಾಡು" if is_kn else "e.g., Bengaluru, Karnataka",
            key="st_soil_location",
        )

        measurement_source = st.radio(
            "ಅಳತೆಗಳನ್ನು ಹೇಗೆ ಪಡೆಯಲಾಗಿದೆ?" if is_kn else "Measurement source for numeric readings",
            options=["user-entered", "sensor-measured"],
            format_func=lambda s: (
                ("ಬಳಕೆದಾರರು-ನಮೂದಿಸಿದ (ಮಣ್ಣು ವರದಿ / ಕೈಯಿಂದ)" if is_kn else "User-entered (manual / lab report)")
                if s == "user-entered"
                else ("ಸೆನ್ಸರ್-ಅಳತೆ (ಮೀಟರ್ / ಪ್ರೋಬ್)" if is_kn else "Sensor-measured (probe / sensor)")
            ),
            horizontal=True,
            key="st_soil_source",
        )

        r1, r2, r3, r4 = st.columns(4)
        ph = r1.text_input("Soil pH (3.0–10.0 pH)", placeholder="6.5", key="st_soil_ph")
        moisture = r2.text_input("Moisture (% VWC, 0–100)" if not is_kn else "ತೇವಾಂಶ (% 0–100)", placeholder="32", key="st_soil_moisture")
        temperature = r3.text_input("Temp (-10 to 60 °C)" if not is_kn else "ತಾಪಮಾನ (°C)", placeholder="21", key="st_soil_temp")
        soil_type = r4.selectbox(
            "ಮಣ್ಣಿನ ವಿಧ" if is_kn else "Soil type",
            options=list(SOIL_TYPE_LABELS.keys()),
            format_func=lambda k: SOIL_TYPE_LABELS[k][1] if is_kn else SOIL_TYPE_LABELS[k][0],
            key="st_soil_type",
        )

        npk_unit = st.radio(
            "NPK ಘಟಕ (Unit)" if is_kn else "NPK Unit",
            options=["kg/ha", "ppm"],
            format_func=lambda u: "kg/ha (Soil Health Card)" if u == "kg/ha" else "mg/kg (ppm)",
            horizontal=True,
            key="st_soil_npk_unit",
        )
        n1, n2, n3 = st.columns(3)
        nitrogen = n1.text_input(f"{'ಸಾರಜನಕ' if is_kn else 'Nitrogen'} N ({npk_unit})", key="st_soil_n")
        phosphorus = n2.text_input(f"{'ರಂಜಕ' if is_kn else 'Phosphorus'} P ({npk_unit})", key="st_soil_p")
        potassium = n3.text_input(f"{'ಪೊಟ್ಯಾಸಿಯಮ್' if is_kn else 'Potassium'} K ({npk_unit})", key="st_soil_k")

        p1, p2 = st.columns(2)
        uploaded_soil = p1.file_uploader(
            "ಐಚ್ಛಿಕ ಮಣ್ಣಿನ ಫೋಟೋ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ" if is_kn else "Optional: Upload soil photo",
            type=["jpg", "jpeg", "png", "webp"],
            key="st_soil_upload",
        )
        captured_soil = p2.camera_input(
            "ಅಥವಾ ಕ್ಯಾಮೆರಾದಲ್ಲಿ ಮಣ್ಣಿನ ಫೋಟೋ ತೆಗೆಯಿರಿ" if is_kn else "Or take a soil photo",
            key="st_soil_camera",
        )

        submitted_soil = st.form_submit_button(
            "ಮಣ್ಣನ್ನು ಪರಿಶೀಲಿಸಿ (Check soil)" if is_kn else "Check soil",
            type="primary",
            use_container_width=True,
        )

    if submitted_soil:
        photo_bytes = (
            captured_soil.getvalue()
            if captured_soil is not None
            else uploaded_soil.getvalue()
            if uploaded_soil is not None
            else None
        )
        with st.spinner("ಮಣ್ಣಿನ ವಿವರಗಳನ್ನು ಪರಿಶೀಲಿಸಲಾಗುತ್ತಿದೆ..." if is_kn else "Evaluating soil details..."):
            res = evaluate_soil_check(
                {
                    "crop": crop,
                    "location": location,
                    "measurement_source": measurement_source,
                    "ph": ph,
                    "moisture": moisture,
                    "temperature": temperature,
                    "soil_type": soil_type,
                    "npk_unit": npk_unit,
                    "nitrogen": nitrogen,
                    "phosphorus": phosphorus,
                    "potassium": potassium,
                },
                photo_bytes=photo_bytes,
                language=lang,
            )

        if not res["valid"]:
            st.error("ದಯವಿಟ್ಟು ನಮೂದಿಸಿದ ಮೌಲ್ಯಗಳನ್ನು ಪರಿಶೀಲಿಸಿ:" if is_kn else "Please fix these input values:")
            for msg in res["errors"].values():
                st.write(f"- {msg}")
        else:
            st.session_state["soil_report"] = res["report"]
            st.session_state["soil_photo_bytes"] = photo_bytes

    report = st.session_state.get("soil_report")
    if report:
        st.markdown("---")
        st.subheader("📋 " + ("ಮಣ್ಣಿನ ಪರಿಶೀಲನೆ ಸಾರಾಂಶ" if is_kn else "Soil Summary (Edit fields above & re-run Check soil anytime)"))
        st.write(report["summary"])

        if report["needs_lab_notice"]:
            st.info(
                "ಮಣ್ಣಿನ ಫಲವತ್ತತೆ ಫಲಿತಾಂಶಗಳಿಗೆ ಮಣ್ಣು ಪರೀಕ್ಷಾ ಪ್ರಯೋಗಾಲಯ ಅಥವಾ ಮಣ್ಣು ಪರೀಕ್ಷಾ ಕಿಟ್ ಅಗತ್ಯವಿದೆ."
                if is_kn
                else "A laboratory soil test or calibrated soil test kit is needed to evaluate soil fertility."
            )

        if report.get("photo_estimate"):
            pe = report["photo_estimate"]
            with st.container(border=True):
                col_img, col_obs = st.columns([1, 2])
                if st.session_state.get("soil_photo_bytes"):
                    col_img.image(st.session_state["soil_photo_bytes"], use_container_width=True)
                with col_obs:
                    st.markdown(f"**{'ಮಣ್ಣಿನ ಫೋಟೋ ಮೇಲ್ಮೈ ಗಮನಿಕೆ' if is_kn else 'Soil Photo Observation'}** · `{'ದೃಶ್ಯ ಅಂದಾಜು' if is_kn else 'visual estimate'}`")
                    for o in pe["observations"]:
                        st.markdown(f"- {o}")
                    st.caption(pe["limitation_note"])

        if report["parameters"]:
            st.markdown("#### " + ("ಮೌಲ್ಯಮಾಪನ ಮಾಡಿದ ವಿವರಗಳು" if is_kn else "Evaluated Soil Parameters"))
            cols = st.columns(min(3, len(report["parameters"])))
            for idx, param in enumerate(report["parameters"]):
                badge = (
                    "ಸೆನ್ಸರ್-ಅಳತೆ"
                    if param["source_tag"] == "sensor-measured" and is_kn
                    else "ಬಳಕೆದಾರರು-ನಮೂದಿಸಿದ"
                    if is_kn
                    else param["source_tag"]
                )
                with cols[idx % len(cols)]:
                    st.markdown(
                        f"<div class='agro-card'><strong>{param['label']}</strong> · <code>{badge}</code>"
                        f"<h3 style='margin:6px 0'>{param['value']}</h3><p>{param['explanation']}</p></div>",
                        unsafe_allow_html=True,
                    )

        d1, d2 = st.columns(2)
        with d1:
            st.markdown("#### " + ("ಸಂಭಾವ್ಯ ಕಾಳಜಿಗಳು" if is_kn else "Possible Concerns"))
            if report["concerns"]:
                for c in report["concerns"]:
                    st.markdown(f"- {c}")
            else:
                st.caption("No threshold concerns flagged from provided readings." if not is_kn else "ನಮೂದಿಸಿದ ಮೌಲ್ಯಗಳಲ್ಲಿ ದೊಡ್ಡ ಕಾಳಜಿ ಕಂಡುಬಂದಿಲ್ಲ.")
        with d2:
            st.markdown("#### " + ("ಲಭ್ಯವಿಲ್ಲದ ಮಾಹಿತಿ" if is_kn else "Missing Information"))
            if report["missing_fields"]:
                for m in report["missing_fields"]:
                    st.markdown(f"- {m}")
            else:
                st.caption("All core parameters supplied." if not is_kn else "ಎಲ್ಲಾ ಪ್ರಮುಖ ವಿವರಗಳನ್ನು ನೀಡಲಾಗಿದೆ.")

        if report["crop_guidance"]:
            st.markdown("#### " + ("ಸಾಮಾನ್ಯ ಬೆಳೆ ಮತ್ತು ಸ್ಥಳ ಮಾರ್ಗದರ್ಶನ" if is_kn else "General Crop & Location Guidance"))
            for cg in report["crop_guidance"]:
                st.markdown(f"- {cg}")

        st.warning(report["fertilizer_note"])


def main() -> None:
    init_session_state()
    inject_theme_styles()

    lang = st.session_state["language"]
    render_top_navigation(lang)

    page = st.session_state["active_page"]
    if page == "home":
        render_home_page(lang)
    elif page == "scan":
        render_scan_page(lang)
    elif page == "soil":
        render_soil_page(lang)
    elif page == "guide":
        render_guide_page(lang)
    elif page == "voice":
        render_voice_page(lang)
    elif page == "dashboard":
        render_dashboard_page(lang)


if __name__ == "__main__":
    main()
