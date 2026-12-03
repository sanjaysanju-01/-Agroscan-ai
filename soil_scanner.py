"""
Soil Scanner & Fertility Check module for AGROSCAN AI (Streamlit).
- Distinguishes strictly between "user-entered", "sensor-measured", and "visual estimate".
- Never fabricates soil readings or recommends unsupported fertilizer amounts.
- Encourages laboratory or soil test kit verification when measurements are absent.
"""

from __future__ import annotations

import io
from typing import Any

import numpy as np
from PIL import Image

from agroguide import format_crop_kn, load_kaggle_disease_records, search_disease_records


SOIL_TYPE_LABELS = {
    "unknown": ("Unknown / Not tested", "ಗೊತ್ತಿಲ್ಲ / ಪರೀಕ್ಷಿಸಿಲ್ಲ"),
    "loamy": ("Loamy soil", "ಗೋಡು ಮಣ್ಣು (Loamy)"),
    "sandy": ("Sandy soil", "ಮರಳು ಮಿಶ್ರಿತ ಮಣ್ಣು (Sandy)"),
    "clay": ("Clay soil", "ಜೇಡಿ ಮಣ್ಣು (Clay)"),
    "silt": ("Silty soil", "ಮೆಕ್ಕಲು ಮಣ್ಣು (Silt)"),
    "red_laterite": ("Red / Lateritic soil", "ಕೆಂಪು / ಲ್ಯಾಟರೈಟ್ ಮಣ್ಣು"),
    "black_cotton": ("Black cotton soil", "ಕಪ್ಪು ಮಣ್ಣು (Black Cotton)"),
    "potting_mix": ("Container / Potting mix", "ಕುಂಡದ ಮಣ್ಣು ಮಿಶ್ರಣ"),
}


def validate_soil_inputs(inputs: dict[str, Any], language: str = "en") -> tuple[bool, dict[str, str], dict[str, Any]]:
    is_kn = language == "kn"
    errors: dict[str, str] = {}

    def _opt_float(key: str):
        val = inputs.get(key)
        if val is None or str(val).strip() == "":
            return None
        try:
            return float(str(val).strip())
        except ValueError:
            return float("nan")

    ph = _opt_float("ph")
    moisture = _opt_float("moisture")
    temperature = _opt_float("temperature")
    nitrogen = _opt_float("nitrogen")
    phosphorus = _opt_float("phosphorus")
    potassium = _opt_float("potassium")

    if ph is not None and (np.isnan(ph) or ph < 3.0 or ph > 10.0):
        errors["ph"] = "ಮಣ್ಣಿನ pH 3.0 ರಿಂದ 10.0 ಒಳಗೆ ಇರಬೇಕು." if is_kn else "Soil pH must be between 3.0 and 10.0."

    if moisture is not None and (np.isnan(moisture) or moisture < 0 or moisture > 100):
        errors["moisture"] = "ಮಣ್ಣಿನ ತೇವಾಂಶ 0% ರಿಂದ 100% ಒಳಗೆ ಇರಬೇಕು." if is_kn else "Moisture must be between 0% and 100%."

    if temperature is not None and (np.isnan(temperature) or temperature < -10 or temperature > 60):
        errors["temperature"] = "ತಾಪಮಾನ -10°C ರಿಂದ 60°C ಒಳಗೆ ಇರಬೇಕು." if is_kn else "Temperature must be between -10°C and 60°C."

    for key, max_v, en_lbl, kn_lbl in [
        ("nitrogen", 2000, "Nitrogen (N)", "ಸಾರಜನಕ (N)"),
        ("phosphorus", 1000, "Phosphorus (P)", "ರಂಜಕ (P)"),
        ("potassium", 2000, "Potassium (K)", "ಪೊಟ್ಯಾಸಿಯಮ್ (K)"),
    ]:
        val = {"nitrogen": nitrogen, "phosphorus": phosphorus, "potassium": potassium}[key]
        if val is not None and (np.isnan(val) or val < 0 or val > max_v):
            errors[key] = (
                f"{kn_lbl} 0 ರಿಂದ {max_v} ಒಳಗೆ ಇರಬೇಕು."
                if is_kn
                else f"{en_lbl} must be between 0 and {max_v}."
            )

    source_tag = "sensor-measured" if inputs.get("measurement_source") == "sensor-measured" else "user-entered"
    soil_type = inputs.get("soil_type") if inputs.get("soil_type") in SOIL_TYPE_LABELS else "unknown"
    npk_unit = "ppm" if inputs.get("npk_unit") == "ppm" else "kg/ha"

    parsed = {
        "ph": ph,
        "moisture": moisture,
        "temperature": temperature,
        "nitrogen": nitrogen,
        "phosphorus": phosphorus,
        "potassium": potassium,
        "npk_unit": npk_unit,
        "soil_type": soil_type,
        "crop": str(inputs.get("crop") or "").strip(),
        "location": str(inputs.get("location") or "").strip(),
        "measurement_source": source_tag,
    }
    return len(errors) == 0, errors, parsed


def analyze_soil_photo_visual_features(image_bytes: bytes, language: str = "en") -> dict[str, Any] | None:
    """
    Describes visible soil surface texture/color only ('visual estimate').
    Never fabricates pH, moisture %, or NPK readings from a photograph.
    """
    is_kn = language == "kn"
    try:
        with Image.open(io.BytesIO(image_bytes)) as img:
            rgb = np.asarray(img.convert("RGB").resize((96, 96)), dtype=np.float32)
    except Exception:
        return None

    r, g, b = rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2]
    lum = 0.299 * r + 0.587 * g + 0.114 * b

    dark_ratio = float(np.mean(lum < 78))
    pale_ratio = float(np.mean((lum > 168) & (np.abs(r - b) < 35)))
    red_ratio = float(np.mean((r > g * 1.16) & (r > b * 1.28) & (lum >= 55) & (lum <= 185)))
    green_ratio = float(np.mean((g > r * 1.06) & (g > b * 1.12) & ((r - b) < 30)))
    glare_ratio = float(np.mean(lum > 238))
    mean_lum = float(np.mean(lum))

    observations = []
    if green_ratio > 0.42:
        observations.append(
            "ಚಿತ್ರದಲ್ಲಿ ಹೆಚ್ಚಾಗಿ ಹಸಿರು ಎಲೆಗಳು ಕಾಣಿಸುತ್ತಿವೆ; ಬರಿಯ ಮಣ್ಣಿನ ಮೇಲ್ಮೈ ತೋರಿಸುವ ಫೋಟೋ ತೆಗೆಯಿರಿ."
            if is_kn
            else "The image mostly shows green foliage rather than bare soil; part surface cover if inspecting soil."
        )
    elif red_ratio > 0.35:
        observations.append(
            "ಕೆಂಪು / ಕಬ್ಬಿಣಾಂಶದಂತಹ ಮಣ್ಣಿನ ಮೇಲ್ಮೈ ಬಣ್ಣ ಕಾಣಿಸುತ್ತಿದೆ (ದೃಶ್ಯ ಅಂದಾಜು)."
            if is_kn
            else "Surface appears warm reddish or iron-rich in tone (visual appearance only)."
        )
    elif dark_ratio > 0.52:
        observations.append(
            "ಗಾಢ ಬಣ್ಣದ ಮೇಲ್ಮೈ ಕಾಣಿಸುತ್ತಿದೆ—ಇದು ಸಾವಯವ ಪದಾರ್ಥ, ತೇವಾಂಶ ಅಥವಾ ನೆರಳಿನ ಕಾರಣವಿರಬಹುದು (ದೃಶ್ಯ ಅಂದಾಜು)."
            if is_kn
            else "Soil surface appears dark, which can reflect organic content, surface dampness, or shadow."
        )
    elif pale_ratio > 0.45 or mean_lum > 165:
        observations.append(
            "ತೆಳು / ಒಣಗಿದ ಅಥವಾ ಮರಳು ಮಿಶ್ರಿತ ಮೇಲ್ಮೈಯಂತೆ ಕಾಣುತ್ತಿದೆ (ದೃಶ್ಯ ಅಂದಾಜು)."
            if is_kn
            else "Top surface looks pale or dry/sandy; deeper root-zone moisture can differ."
        )
    else:
        observations.append(
            "ಮಧ್ಯಮ ಕಂದು ಬಣ್ಣದ ಮಣ್ಣಿನ ಮೇಲ್ಮೈ ಕಾಣಿಸುತ್ತಿದೆ (ದೃಶ್ಯ ಅಂದಾಜು)."
            if is_kn
            else "Surface shows a medium-brown soil texture (visual appearance only)."
        )

    if glare_ratio > 0.18 and green_ratio <= 0.42:
        observations.append(
            "ಮೇಲ್ಮೈಯಲ್ಲಿ ಹೊಳಪು/ಪ್ರತಿಫಲನ ಕಾಣಿಸುತ್ತಿದೆ—ನೀರು ನಿಂತಿದೆಯೇ ಎಂದು ನೇರವಾಗಿ ಪರೀಕ್ಷಿಸಿ."
            if is_kn
            else "Noticeable surface glare/sheen—check directly for standing moisture or crusting."
        )

    return {
        "source_tag": "visual estimate",
        "observations": observations,
        "limitation_note": (
            "ಫೋಟೋದಿಂದ ಮಣ್ಣಿನ ಮೇಲ್ಮೈ ನೋಟವನ್ನು ಮಾತ್ರ ವಿವರಿಸಬಹುದು; pH, ತೇವಾಂಶ ಅಥವಾ N-P-K ಪೋಷಕಾಂಶಗಳನ್ನು ನಿಖರವಾಗಿ ಅಳೆಯಲು ಸಾಧ್ಯವಿಲ್ಲ."
            if is_kn
            else "A photo may help describe visible soil features, but it cannot reliably measure pH, moisture, or NPK levels."
        ),
    }


def _classify_npk(val: float, key: str, unit: str) -> str:
    factor = (1.0 / 2.24) if unit == "ppm" else 1.0
    limits = {
        "nitrogen": (280.0 * factor, 560.0 * factor),
        "phosphorus": (11.0 * factor, 25.0 * factor),
        "potassium": (110.0 * factor, 280.0 * factor),
    }[key]
    if val < limits[0]:
        return "low"
    if val > limits[1]:
        return "high"
    return "optimal"


def evaluate_soil_check(
    inputs: dict[str, Any],
    photo_bytes: bytes | None = None,
    language: str = "en",
) -> dict[str, Any]:
    is_kn = language == "kn"
    valid, errors, p = validate_soil_inputs(inputs, language=language)
    if not valid:
        return {"valid": False, "errors": errors, "report": None}

    photo_estimate = (
        analyze_soil_photo_visual_features(photo_bytes, language=language)
        if photo_bytes
        else None
    )

    source_tag = p["measurement_source"]
    parameters = []
    missing_fields = []
    concerns = []

    if p["ph"] is not None:
        if p["ph"] < 5.5:
            st_level = "low"
            expl = (
                f"ಆಮ್ಲೀಯ ಮಣ್ಣು (pH {p['ph']}): ರಂಜಕ ಮತ್ತು ಕ್ಯಾಲ್ಸಿಯಂ ಲಭ್ಯತೆ ಕಡಿಮೆಯಾಗಬಹುದು."
                if is_kn
                else f"Strongly acidic (pH {p['ph']}): Phosphorus and calcium uptake can drop below 5.5."
            )
            concerns.append(expl)
        elif p["ph"] < 6.0:
            st_level = "caution"
            expl = (
                f"ಸ್ವಲ್ಪ ಆಮ್ಲೀಯ ಮಣ್ಣು (pH {p['ph']}): ಹೆಚ್ಚಿನ ಬೆಳೆಗಳಿಗೆ 6.0–7.5 ವ್ಯಾಪ್ತಿ ಸೂಕ್ತ."
                if is_kn
                else f"Slightly acidic (pH {p['ph']}): Most garden and field crops favor pH 6.0–7.5."
            )
        elif p["ph"] <= 7.5:
            st_level = "optimal"
            expl = (
                f"ಸಮತೋಲಿತ ಮಣ್ಣಿನ pH ({p['ph']}): ಪೋಷಕಾಂಶ ಲಭ್ಯತೆಗೆ ಉತ್ತಮ ವ್ಯಾಪ್ತಿ."
                if is_kn
                else f"Optimal / neutral range (pH {p['ph']}): Supports steady nutrient uptake."
            )
        else:
            st_level = "high" if p["ph"] > 8.2 else "caution"
            expl = (
                f"ಕ್ಷಾರೀಯ ಮಣ್ಣು (pH {p['ph']}): ಕಬ್ಬಿಣ ಮತ್ತು ಸತುವಿನ ಲಭ್ಯತೆ ಕಡಿಮೆಯಾಗಬಹುದು."
                if is_kn
                else f"Alkaline range (pH {p['ph']}): Micronutrient availability (iron, zinc) can decline above 7.5."
            )
            concerns.append(expl)

        parameters.append(
            {
                "label": "ಮಣ್ಣಿನ pH" if is_kn else "Soil pH",
                "value": f"{p['ph']} pH",
                "status": st_level,
                "source_tag": source_tag,
                "explanation": expl,
            }
        )
    else:
        missing_fields.append("ಮಣ್ಣಿನ pH" if is_kn else "Soil pH")

    if p["moisture"] is not None:
        if p["moisture"] < 18:
            st_level = "low"
            expl = (
                f"ಕಡಿಮೆ ತೇವಾಂಶ ({p['moisture']}%): ಬೇರುಗಳಿಗೆ ನೀರಿನ ಒತ್ತಡ ಉಂಟಾಗಬಹುದು."
                if is_kn
                else f"Dry soil ({p['moisture']}%): Moisture below ~18% can cause early water stress."
            )
            concerns.append(expl)
        elif p["moisture"] <= 45:
            st_level = "optimal"
            expl = (
                f"ಮಧ್ಯಮ ತೇವಾಂಶ ({p['moisture']}%): ಬೇರುಗಳ ಚಟುವಟಿಕೆಗೆ ಪೂರಕವಾಗಿದೆ."
                if is_kn
                else f"Moderate moisture ({p['moisture']}%): Generally supportive when soil drains properly."
            )
        else:
            st_level = "high"
            expl = (
                f"ಹೆಚ್ಚಿನ ತೇವಾಂಶ ({p['moisture']}%): ನೀರು ನಿಂತು ಬೇರು ಕೊಳೆಯುವ ಅಪಾಯ ತಪ್ಪಿಸಲು ಬಸಿಗಾಲುವೆ ನೋಡಿ."
                if is_kn
                else f"Very wet ({p['moisture']}%): High moisture can limit root oxygen and raise root-rot risk."
            )
            concerns.append(expl)

        parameters.append(
            {
                "label": "ಮಣ್ಣಿನ ತೇವಾಂಶ" if is_kn else "Soil Moisture",
                "value": f"{p['moisture']}%",
                "status": st_level,
                "source_tag": source_tag,
                "explanation": expl,
            }
        )
    else:
        missing_fields.append("ಮಣ್ಣಿನ ತೇವಾಂಶ (%)" if is_kn else "Soil moisture (%)")

    if p["temperature"] is not None:
        if p["temperature"] < 12:
            st_level = "low"
            expl = (
                f"ತಂಪಾದ ಮಣ್ಣು ({p['temperature']}°C): ಮೊಳಕೆಯೊಡೆಯುವುದು ನಿಧಾನವಾಗಬಹುದು."
                if is_kn
                else f"Cool soil ({p['temperature']}°C): Germination slows below 12°C."
            )
            concerns.append(expl)
        elif p["temperature"] <= 32:
            st_level = "optimal"
            expl = (
                f"ಸೂಕ್ತ ತಾಪಮಾನ ({p['temperature']}°C)."
                if is_kn
                else f"Moderate temperature ({p['temperature']}°C)."
            )
        else:
            st_level = "high"
            expl = (
                f"ಬಿಸಿಯಾದ ಮಣ್ಣು ({p['temperature']}°C): ತೇವಾಂಶ ಉಳಿಸಲು ಮಲ್ಚ್ ಸಹಾಯಕ."
                if is_kn
                else f"Warm soil ({p['temperature']}°C): Mulching helps buffer root heat and evaporation."
            )
            concerns.append(expl)

        parameters.append(
            {
                "label": "ಮಣ್ಣಿನ ತಾಪಮಾನ" if is_kn else "Soil Temperature",
                "value": f"{p['temperature']} °C",
                "status": st_level,
                "source_tag": source_tag,
                "explanation": expl,
            }
        )
    else:
        missing_fields.append("ಮಣ್ಣಿನ ತಾಪಮಾನ (°C)" if is_kn else "Soil temperature (°C)")

    if p["soil_type"] != "unknown":
        lbl_en, lbl_kn = SOIL_TYPE_LABELS[p["soil_type"]]
        parameters.append(
            {
                "label": "ಮಣ್ಣಿನ ವಿಧ" if is_kn else "Soil Type",
                "value": lbl_kn if is_kn else lbl_en,
                "status": "info",
                "source_tag": "user-entered",
                "explanation": (
                    "ಮಣ್ಣಿನ ವಿಧವು ನೀರು ಬಸಿದುಹೋಗುವಿಕೆ ಮತ್ತು ಸಾವಯವ ಪದಾರ್ಥದ ಅಗತ್ಯವನ್ನು ತಿಳಿಸುತ್ತದೆ."
                    if is_kn
                    else "Soil texture influences drainage speed and nutrient-holding capacity."
                ),
            }
        )
    else:
        missing_fields.append("ಮಣ್ಣಿನ ವಿಧ" if is_kn else "Soil type")

    for key, en_name, kn_name in [
        ("nitrogen", "Nitrogen (N)", "ಸಾರಜನಕ (N)"),
        ("phosphorus", "Phosphorus (P)", "ರಂಜಕ (P)"),
        ("potassium", "Potassium (K)", "ಪೊಟ್ಯಾಸಿಯಮ್ (K)"),
    ]:
        val = p[key]
        if val is not None:
            level = _classify_npk(val, key, p["npk_unit"])
            if level == "low":
                expl = (
                    f"{kn_name} ({val} {p['npk_unit']}) ಕಡಿಮೆ ವ್ಯಾಪ್ತಿಯಲ್ಲಿದೆ."
                    if is_kn
                    else f"{en_name} ({val} {p['npk_unit']}) falls in a lower general range."
                )
                concerns.append(expl)
            elif level == "high":
                expl = (
                    f"{kn_name} ({val} {p['npk_unit']}) ಹೆಚ್ಚಾಗಿದೆ — ಹೆಚ್ಚುವರಿ ಗೊಬ್ಬರ ತಪ್ಪಿಸಿ."
                    if is_kn
                    else f"{en_name} ({val} {p['npk_unit']}) appears high—avoid unnecessary extra supplementation."
                )
                concerns.append(expl)
            else:
                expl = (
                    f"{kn_name} ({val} {p['npk_unit']}) ಮಧ್ಯಮ ವ್ಯಾಪ್ತಿಯಲ್ಲಿದೆ."
                    if is_kn
                    else f"{en_name} ({val} {p['npk_unit']}) falls in a moderate general range."
                )
            parameters.append(
                {
                    "label": kn_name if is_kn else en_name,
                    "value": f"{val} {p['npk_unit']}",
                    "status": "optimal" if level == "optimal" else "caution",
                    "source_tag": source_tag,
                    "explanation": expl,
                }
            )
        else:
            missing_fields.append(f"{kn_name} ({p['npk_unit']})" if is_kn else f"{en_name} ({p['npk_unit']})")

    num_count = sum(
        1 for v in [p["ph"], p["moisture"], p["temperature"], p["nitrogen"], p["phosphorus"], p["potassium"]] if v is not None
    )
    needs_lab_notice = num_count == 0

    crop_guidance = []
    if p["crop"]:
        records = load_kaggle_disease_records()
        matches = search_disease_records(records, p["crop"], limit=3)
        if matches:
            combined = " ".join(f"{m['disease_name']} {m['affected_plant_part']} {m['prevention_method']}" for m in matches).lower()
            if any(k in combined for k in ("root", "wilt", "rot", "drainage")):
                crop_guidance.append(
                    f"{format_crop_kn(p['crop'])} ದಾಖಲೆಗಳಲ್ಲಿ ಬೇರು/ಬಾಡುವಿಕೆ ಅಪಾಯ ಕಂಡುಬಂದಿದೆ—ನೀರು ನಿಲ್ಲದಂತೆ ಬಸಿಗಾಲುವೆ ಸರಿಪಡಿಸಿ."
                    if is_kn
                    else f"Kaggle records for {matches[0]['crop_type']} include root/wilt issues—prioritize clean soil drainage."
                )
            if "nitrogen" in combined:
                crop_guidance.append(
                    f"{format_crop_kn(p['crop'])} ಬೆಳೆಗೆ ಅತಿಯಾದ ಸಾರಜನಕ ತಪ್ಪಿಸಿ ಸಮತೋಲಿತ ಪೋಷಣೆ ಕಾಪಾಡಿ."
                    if is_kn
                    else f"Reference prevention notes for {matches[0]['crop_type']} caution against excess nitrogen fertilizer."
                )
        if not crop_guidance:
            crop_guidance.append(
                f"{format_crop_kn(p['crop']) if is_kn else p['crop']} ಬಿತ್ತನೆಗೆ ಮುನ್ನ ಸ್ಥಳೀಯ ಕೃಷಿ ಕೇಂದ್ರದಿಂದ ಮಣ್ಣು ಪರೀಕ್ಷೆಯ ಆಧಾರದ ಸಲಹೆ ಪಡೆಯಿರಿ."
                if is_kn
                else f"Confirm target soil pH and nutrient ranges for {p['crop']} with your local agricultural advisor before applying inputs."
            )

    if p["location"]:
        crop_guidance.append(
            f"{p['location']} ಪ್ರದೇಶದ ಹವಾಮಾನ ಮತ್ತು ಮಣ್ಣಿನ ಪ್ರಕಾರಕ್ಕೆ ಅನುಗುಣವಾಗಿ ಸ್ಥಳೀಯ ಕೃಷಿ ತಜ್ಞರ ಸಲಹೆ ಪಡೆಯಿರಿ."
            if is_kn
            else f"Verify practices for {p['location']} with your local agricultural extension office."
        )

    summary = (
        (
            "ಯಾವುದೇ ಪ್ರಯೋಗಾಲಯ ಅಥವಾ ಸೆನ್ಸರ್ ಮಣ್ಣಿನ ಅಳತೆಗಳನ್ನು ನೀಡಿಲ್ಲ. ಮಣ್ಣಿನ ಫಲವತ್ತತೆ ಫಲಿತಾಂಶಗಳಿಗೆ ಮಣ್ಣು ಪರೀಕ್ಷಾ ಪ್ರಯೋಗಾಲಯ ಅಥವಾ ಕಿಟ್ ಅಗತ್ಯವಿದೆ."
            if is_kn
            else "No measurements or sensor readings were entered. A laboratory soil test or soil test kit is required for fertility results."
        )
        if needs_lab_notice
        else (
            f"{num_count} ಮಣ್ಣಿನ ಅಳತೆಗಳನ್ನು ({'ಸೆನ್ಸರ್-ಅಳತೆ' if source_tag == 'sensor-measured' else 'ಬಳಕೆದಾರರು-ನಮೂದಿಸಿದ'}) ಪರಿಶೀಲಿಸಲಾಗಿದೆ."
            if is_kn
            else f"Evaluated {num_count} soil reading(s) marked as {source_tag}."
        )
    )

    fertilizer_note = (
        "ರಸಗೊಬ್ಬರ ಶಿಫಾರಸುಗಳು ನಿಖರ ಮಣ್ಣು ಪರೀಕ್ಷಾ ಮೌಲ್ಯಗಳು, ಬೆಳೆ ಮತ್ತು ಸ್ಥಳೀಯ ಪರಿಸ್ಥಿತಿಗಳ ಮೇಲೆ ಅವಲಂಬಿತವಾಗಿರುತ್ತವೆ. ಇಲ್ಲಿ ಯಾವುದೇ ಅಂದಾಜು ಪ್ರಮಾಣ ಅಥವಾ ಇಳುವರಿ ಖಾತರಿಯನ್ನು ನೀಡುವುದಿಲ್ಲ—ಮಣ್ಣು ಪರೀಕ್ಷೆ ಅಥವಾ ಸ್ಥಳೀಯ ಕೃಷಿ ತಜ್ಞರ ಸಲಹೆ ಪಡೆಯಿರಿ."
        if is_kn
        else "Fertilizer recommendations depend on accurate measurements, crop needs, and local conditions. Unsupported amounts or yield guarantees are not provided—confirm major decisions with a soil test or local agricultural advisor."
    )

    return {
        "valid": True,
        "errors": {},
        "report": {
            "needs_lab_notice": needs_lab_notice,
            "summary": summary,
            "parameters": parameters,
            "photo_estimate": photo_estimate,
            "missing_fields": missing_fields,
            "concerns": concerns,
            "crop_guidance": crop_guidance,
            "fertilizer_note": fertilizer_note,
            "crop": p["crop"],
            "location": p["location"],
            "measurement_source": source_tag,
        },
    }
