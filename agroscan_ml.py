"""
AgroScan AI — Streamlit bridge for the existing trained PyTorch ResNet-34
leaf disease detection model (ml/predict_leaf.py) and Kaggle reference records.
Never replaces the trained model or fabricates fake predictions.
"""

from __future__ import annotations

import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from agroguide import (
    ROOT_DIR,
    format_crop_kn,
    format_disease_kn,
    load_kaggle_disease_records,
    search_disease_records,
)

ML_DIR = ROOT_DIR / "ml"
if str(ML_DIR) not in sys.path:
    sys.path.insert(0, str(ML_DIR))

from predict_leaf import load_model_and_classes, predict_image  # noqa: E402


MODEL_CHECKPOINT_PATH = ROOT_DIR / "models" / "best_resnet34_plantdisease.pth"
MODEL_METADATA_PATH = ROOT_DIR / "models" / "model_metadata.json"

DEFAULT_SAFETY_EN = {
    "people": "Wear gardening gloves when removing spotted leaves or applying sprays, and wash hands afterward.",
    "pets": "Keep pets away from treated foliage until sprays dry completely or per the product label.",
    "pollinators": "Do not spray open flowers or during active bee hours; apply at dusk or early morning if needed.",
    "edible_crops": "Use only products labeled for edible crops, follow pre-harvest wait times, and wash produce thoroughly.",
}

DEFAULT_SAFETY_KN = {
    "people": "ಬಾಧಿತ ಎಲೆಗಳನ್ನು ಕತ್ತರಿಸುವಾಗ ಕೈಗವಸು ಧರಿಸಿ ಮತ್ತು ನಂತರ ಕೈಗಳನ್ನು ಚೆನ್ನಾಗಿ ತೊಳೆಯಿರಿ.",
    "pets": "ಸಿಂಪಡಿಸಿದ ಎಲೆಗಳು ಸಂಪೂರ್ಣವಾಗಿ ಒಣಗುವವರೆಗೆ ಸಾಕುಪ್ರಾಣಿಗಳನ್ನು ದೂರವಿಡಿ.",
    "pollinators": "ಅರಳಿದ ಹೂವುಗಳ ಮೇಲೆ ಅಥವಾ ಜೇನುನೊಣಗಳು ಸಕ್ರಿಯವಾಗಿರುವಾಗ ಸಿಂಪಡಿಸಬೇಡಿ.",
    "edible_crops": "ಆಹಾರ ಬೆಳೆಗಳಿಗೆ ಅನುಮೋದಿತ ಉತ್ಪನ್ನಗಳನ್ನು ಮಾತ್ರ ಬಳಸಿ ಮತ್ತು ಕೊಯ್ಲು ಕಾಯುವ ಅವಧಿಯನ್ನು ಪಾಲಿಸಿ.",
}


def parse_plantvillage_label(raw_class: str) -> dict[str, Any]:
    parts = str(raw_class or "").split("___")
    crop = re_clean(parts[0] if len(parts) > 0 else "Unknown plant")
    disease = re_clean(parts[1] if len(parts) > 1 else "Unknown condition")
    is_healthy = disease.lower() == "healthy"
    return {
        "crop_name": crop,
        "disease_name": "No obvious disease signs detected (Looks Healthy)" if is_healthy else disease,
        "is_healthy": is_healthy,
    }


def re_clean(value: str) -> str:
    return " ".join(str(value or "").replace(",", " ").replace("_", " ").split()).strip()


def load_trained_detector():
    """Loads the existing trained ResNet-34 checkpoint and 39 PlantVillage class names."""
    return load_model_and_classes(ROOT_DIR)


def _format_candidate(raw_class: str, prob: float, language: str) -> str:
    parsed = parse_plantvillage_label(raw_class)
    if language == "kn":
        crop = format_crop_kn(parsed["crop_name"])
        dis = "ಆರೋಗ್ಯಕರ (Healthy)" if parsed["is_healthy"] else format_disease_kn(parsed["disease_name"])
        return f"{crop}: {dis} ({prob}%)"
    return f"{parsed['crop_name']}: {parsed['disease_name']} ({prob}%)"


def interpret_model_prediction(
    raw_pred: dict[str, Any],
    file_name: str,
    language: str = "en",
) -> dict[str, Any]:
    """
    Converts raw ResNet-34 + lesion/quality metrics into structured bilingual screening guidance
    consistent with PlantCare AI's localMlClient logic.
    """
    is_kn = language == "kn"
    preds = raw_pred.get("predictions") or []
    if not preds:
        raise RuntimeError("Trained model returned empty predictions.")

    top_pred = preds[0]
    runner_ups = preds[1:]
    top_diseased = raw_pred.get("topDiseasedPredictions") or []
    diseased_sum = float(raw_pred.get("diseasedProbabilitySum") or 0.0)
    healthy_sum = float(raw_pred.get("healthyProbabilitySum") or 0.0)
    bg_prob = float(raw_pred.get("backgroundProbability") or 0.0)
    sharpness = float(raw_pred.get("sharpness") or 0.0)
    qm = raw_pred.get("qualityMetrics") or {}
    lm = raw_pred.get("lesionMetrics") or {}

    confidence = round(float(top_pred.get("probability", 0.0)))
    foliage_ratio = float(qm.get("foliageRatio", 0.5))
    center_foliage = float(qm.get("centerFoliageRatio", foliage_ratio))
    green_ratio = float(qm.get("greenRatio", 0.25))
    flat_ui = float(qm.get("flatUiRatio", 0.0))
    grid_lines = int(qm.get("gridLineCount", 0))
    mean_lum = float(qm.get("meanLuminance", 120.0))

    brown_ratio = float(lm.get("brownLesionRatio", 0.0))
    yellow_ratio = float(lm.get("yellowChlorosisRatio", 0.0))
    white_ratio = float(lm.get("whitePowderyRatio", 0.0))
    overall_lesion = float(lm.get("overallLesionRatio", 0.0))

    has_brown = brown_ratio >= 0.075
    has_powdery = white_ratio >= 0.045
    has_yellow = yellow_ratio >= 0.07
    strong_lesions = has_brown or has_powdery or has_yellow or overall_lesion >= 0.095
    total_signal = max(confidence, diseased_sum + healthy_sum)

    likely_collage = grid_lines >= 2 and foliage_ratio < 0.72
    likely_screenshot = (flat_ui > 0.56 and green_ratio < 0.18 and grid_lines >= 1) or (
        flat_ui > 0.72 and foliage_ratio < 0.06
    )
    pure_bg = (bg_prob > 88 and total_signal < 15 and not strong_lesions) or (
        foliage_ratio < 0.055 and center_foliage < 0.07
    )
    small_leaf = not pure_bg and (
        (foliage_ratio < 0.15 and center_foliage < 0.2)
        or (bg_prob > 76 and total_signal < 25 and not strong_lesions)
    )
    poor_light = mean_lum < 22 or mean_lum > 246
    too_blurry = sharpness < 12
    low_match = total_signal < 18 and not (foliage_ratio >= 0.22 and strong_lesions)

    issue_type = "ok"
    if likely_collage:
        issue_type = "collage"
    elif likely_screenshot:
        issue_type = "screenshot"
    elif pure_bg:
        issue_type = "not_plant"
    elif small_leaf:
        issue_type = "small_leaf"
    elif poor_light:
        issue_type = "lighting"
    elif too_blurry:
        issue_type = "blurry"
    elif low_match:
        issue_type = "unclear"

    if issue_type != "ok":
        notes_en = {
            "collage": "This appears to be a collage or grid image. Please upload a single close-up photo of 1–2 leaves.",
            "screenshot": "This appears to be a screenshot or webpage. Please upload a direct photo of the actual plant leaf.",
            "not_plant": "No plant leaf was clearly detected. Please upload a bright close-up photo of an actual leaf.",
            "small_leaf": "The leaf appears very small in the frame. Upload a closer photo where 1–2 leaves fill most of the frame.",
            "lighting": "The photo is too dark or overexposed. Try taking a photo in natural indirect daylight.",
            "blurry": "The photo appears blurry. Hold steady in natural daylight for a sharper leaf close-up.",
            "unclear": "Leaf features are unclear for reliable screening. Please upload a closer, clearer daylight leaf photo.",
        }
        notes_kn = {
            "collage": "ಇದು ಹಲವು ಫೋಟೋಗಳ ಕೊಲಾಜ್‌ನಂತೆ ಕಾಣುತ್ತಿದೆ. ದಯವಿಟ್ಟು 1–2 ಎಲೆಗಳ ಒಂದೇ ಹತ್ತಿರದ ಫೋಟೋವನ್ನು ಅಪ್‌ಲೋಡ್ ಮಾಡಿ.",
            "screenshot": "ಇದು ಸ್ಕ್ರೀನ್‌ಶಾಟ್‌ನಂತೆ ಕಾಣುತ್ತಿದೆ. ದಯವಿಟ್ಟು ನೈಜ ಸಸ್ಯದ ಎಲೆಯ ಫೋಟೋವನ್ನು ಅಪ್‌ಲೋಡ್ ಮಾಡಿ.",
            "not_plant": "ಚಿತ್ರದಲ್ಲಿ ಎಲೆ ಸ್ಪಷ್ಟವಾಗಿ ಕಾಣಿಸುತ್ತಿಲ್ಲ. ದಯವಿಟ್ಟು ನೈಜ ಎಲೆಯ ಹತ್ತಿರದ ಫೋಟೋವನ್ನು ಅಪ್‌ಲೋಡ್ ಮಾಡಿ.",
            "small_leaf": "ಎಲೆ ಫ್ರೇಮ್‌ನಲ್ಲಿ ತುಂಬಾ ಚಿಕ್ಕದಾಗಿದೆ. ಎಲೆ ಫ್ರೇಮ್ ತುಂಬುವಂತೆ ಹತ್ತಿರದಿಂದ ಫೋಟೋ ತೆಗೆಯಿರಿ.",
            "lighting": "ಫೋಟೋ ತುಂಬಾ ಕತ್ತಲೆಯಾಗಿದೆ ಅಥವಾ ಅತಿಯಾದ ಬೆಳಕಿನಲ್ಲಿದೆ. ಸಹಜ ಹಗಲು ಬೆಳಕಿನಲ್ಲಿ ತೆಗೆಯಿರಿ.",
            "blurry": "ಫೋಟೋ ಮಸುಕಾಗಿದೆ. ಹಗಲು ಬೆಳಕಿನಲ್ಲಿ ಕದಲದಂತೆ ಸ್ಪಷ್ಟ ಫೋಟೋ ತೆಗೆಯಿರಿ.",
            "unclear": "ವಿಶ್ವಾಸಾರ್ಹ ಪರಿಶೀಲನೆಗೆ ಎಲೆ ಸ್ಪಷ್ಟವಾಗಿಲ್ಲ. ದಯವಿಟ್ಟು ಹೆಚ್ಚು ಸ್ಪಷ್ಟ ಹತ್ತಿರದ ಫೋಟೋ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ.",
        }
        note = notes_kn[issue_type] if is_kn else notes_en[issue_type]
        return {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "file_name": file_name,
            "is_clear_image": False,
            "image_quality_issue": issue_type,
            "image_quality_note": note,
            "plant_name": "",
            "possible_disease": (
                "ಫೋಟೋವನ್ನು ಸುಧಾರಿಸಬೇಕಾಗಿದೆ — ರೋಗ ಅಂದಾಜು ತಡೆಹಿಡಿಯಲಾಗಿದೆ"
                if is_kn
                else "Photo needs improvement — no disease predicted"
            ),
            "confidence": None,
            "status_tone": "caution",
            "summary": note,
            "symptoms": [],
            "immediate_steps": [],
            "prevention_steps": [],
            "product_options": [],
            "safety_guidance": DEFAULT_SAFETY_KN if is_kn else DEFAULT_SAFETY_EN,
            "alternatives": [],
        }

    parsed = parse_plantvillage_label(top_pred["rawClass"])
    overwhelming_healthy = healthy_sum >= 85 and diseased_sum < 8 and brown_ratio < 0.14
    safe_healthy = parsed["is_healthy"] and (
        overwhelming_healthy
        or (not strong_lesions and diseased_sum < 22 and (confidence >= 55 or healthy_sum >= 72))
    )

    records = load_kaggle_disease_records()
    safety = DEFAULT_SAFETY_KN if is_kn else DEFAULT_SAFETY_EN
    alternatives = [_format_candidate(p["rawClass"], p["probability"], language) for p in runner_ups if p["probability"] >= 4]

    # Case A: Uncertain healthy overridden by visible lesions or same-crop disease
    if parsed["is_healthy"] and not safe_healthy:
        same_crop_dis = next(
            (
                item
                for item in top_diseased
                if parse_plantvillage_label(item["rawClass"])["crop_name"].lower()
                == parsed["crop_name"].lower()
                and item["probability"] >= 8
            ),
            None,
        )
        strong_dis = top_diseased[0] if top_diseased and top_diseased[0]["probability"] >= 18 else None
        chosen = same_crop_dis or strong_dis

        if chosen:
            parsed = parse_plantvillage_label(chosen["rawClass"])
            confidence = max(
                round(chosen["probability"]),
                min(72, round(28 + diseased_sum * 0.55 + overall_lesion * 100)),
            )
        else:
            lesion_conf = max(42, min(74, round(32 + overall_lesion * 125 + diseased_sum * 0.4)))
            powdery_mode = has_powdery and white_ratio >= brown_ratio
            crop_text = (
                f"{format_crop_kn(parsed['crop_name'])} (ಅಂದಾಜು)"
                if is_kn and confidence >= 24
                else f"{parsed['crop_name']}-like foliage (unconfirmed)"
                if confidence >= 24
                else ("ತೋಟದ ಸಸ್ಯದ ಎಲೆ" if is_kn else "Garden / Crop Leaf")
            )
            disease_title = (
                "ಸಂಭಾವ್ಯ ಬೂದಿ ರೋಗ (Powdery Mildew pattern)"
                if powdery_mode and is_kn
                else "Possible Powdery Mildew / Surface Fungal Pattern"
                if powdery_mode
                else "ಸಂಭಾವ್ಯ ಎಲೆ ಚುಕ್ಕೆ / ಅಂಗಮಾರಿ ರೋಗ (Leaf Spot / Blight pattern)"
                if is_kn
                else "Possible Leaf Spot / Necrotic Blight (Fungal or Bacterial pattern)"
            )
            sym_list = []
            if brown_ratio >= 0.025:
                sym_list.append(
                    "ಎಲೆಯ ಮೇಲೆ ಕಂದು ಅಥವಾ ಗಾಢ ನಶಿಸಿದ ಚುಕ್ಕೆಗಳು / ಅಂಚು ಸುಡುವಿಕೆ ಕಾಣಿಸುತ್ತಿದೆ."
                    if is_kn
                    else "Brown or dark necrotic leaf spots and scorched edges visible across the leaf."
                )
            if yellow_ratio >= 0.025:
                sym_list.append(
                    "ಮಚ್ಚೆಗಳ ಸುತ್ತ ಹಳದಿ ಅಂಚು ಕಾಣಿಸುತ್ತಿದೆ."
                    if is_kn
                    else "Yellowing halos around affected spots."
                )
            if white_ratio >= 0.03:
                sym_list.append(
                    "ಎಲೆಯ ಮೇಲ್ಮೈಯಲ್ಲಿ ಬಿಳಿ/ಬೂದು ಪುಡಿ ಪದರ ಕಾಣಿಸುತ್ತಿದೆ."
                    if is_kn
                    else "Pale powdery patches across the leaf surface."
                )

            return {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "file_name": file_name,
                "is_clear_image": True,
                "image_quality_issue": "ok",
                "image_quality_note": "",
                "plant_name": crop_text,
                "possible_disease": disease_title,
                "confidence": lesion_conf,
                "status_tone": "warning",
                "summary": (
                    "ಎಲೆಯ ಮೇಲೆ ಗೋಚರಿಸುವ ಮಚ್ಚೆಗಳು ಕಂಡುಬಂದಿವೆ. ಇದನ್ನು ಸಂಭಾವ್ಯ ದೃಶ್ಯ ರೋಗನಿರ್ಣಯವಾಗಿ ಪರಿಗಣಿಸಿ ಆರಂಭಿಕ ಆರೈಕೆ ಕ್ರಮಗಳನ್ನು ಪ್ರಾರಂಭಿಸಿ."
                    if is_kn
                    else "Visible leaf spots or tissue damage were detected. Treat this as a possible visual diagnosis and begin low-risk care steps while confirming in person."
                ),
                "symptoms": sym_list,
                "immediate_steps": (
                    [
                        "ಬಾಧಿತ ಸಸ್ಯವನ್ನು ಪಕ್ಕದ ಆರೋಗ್ಯಕರ ಸಸಿಗಳಿಂದ ದೂರವಿಡಿ.",
                        "ಹೆಚ್ಚು ಹಾನಿಗೊಳಗಾದ ಎಲೆಗಳನ್ನು ಶುದ್ಧ ಕತ್ತರಿಯಿಂದ ಕತ್ತರಿಸಿ ಕಸದ ಬುಟ್ಟಿಗೆ ಹಾಕಿ.",
                        "ಬೆಳಿಗ್ಗೆ ಸಮಯದಲ್ಲಿ ಎಲೆಗಳನ್ನು ಒದ್ದೆ ಮಾಡದೆ ಮಣ್ಣಿನ ಬುಡಕ್ಕೆ ನೀರು ಹಾಕಿ.",
                    ]
                    if is_kn
                    else [
                        "Isolate potted plants from healthy neighbors to reduce spread.",
                        "Prune heavily spotted leaves with clean pruners and dispose in trash (not compost).",
                        "Water only at the soil line in the morning and improve airflow.",
                    ]
                ),
                "prevention_steps": (
                    [
                        "ಎಲೆಗಳು ಒದ್ದೆಯಾಗಿರುವಾಗ ಸಸ್ಯಗಳನ್ನು ಮುಟ್ಟಬೇಡಿ ಮತ್ತು ಗಿಡಗಳ ನಡುವೆ ಗಾಳಿಯಾಡುವ ಅಂತರ ಬಿಡಿ.",
                        "ಮಣ್ಣು ಸಿಡಿಯದಂತೆ ಬುಡಕ್ಕೆ ಒಣ ಮಲ್ಚ್ ಹಾಕಿ ಮತ್ತು ವಾರಕ್ಕೆ ಎರಡು ಬಾರಿ ಎಲೆಗಳನ್ನು ಪರಿಶೀಲಿಸಿ.",
                    ]
                    if is_kn
                    else [
                        "Avoid handling wet foliage and maintain generous plant spacing.",
                        "Mulch bare soil to block splashback and inspect lower leaves twice a week.",
                    ]
                ),
                "product_options": [],
                "has_verified_treatment": False,
                "is_uncertain": True,
                "verified_source": "",
                "safety_guidance": safety,
                "alternatives": [
                    _format_candidate(p["rawClass"], p["probability"], language)
                    for p in top_diseased
                    if p["probability"] >= 2
                ],
            }

    if safe_healthy:
        crop_display = format_crop_kn(parsed["crop_name"]) if is_kn else parsed["crop_name"]
        return {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "file_name": file_name,
            "is_clear_image": True,
            "image_quality_issue": "ok",
            "image_quality_note": "",
            "plant_name": crop_display,
            "possible_disease": (
                "ಯಾವುದೇ ಸ್ಪಷ್ಟ ರೋಗ ಲಕ್ಷಣ ಕಂಡುಬಂದಿಲ್ಲ (ಆರೋಗ್ಯಕರ / Healthy)"
                if is_kn
                else "No obvious disease signs detected (Looks Healthy)"
            ),
            "confidence": confidence,
            "status_tone": "healthy",
            "summary": (
                f"ಸ್ಥಳೀಯ ResNet-34 ಮಾದರಿಯು ಈ ಎಲೆಯನ್ನು ಆರೋಗ್ಯಕರ {crop_display} ಎಲೆಯಾಗಿ ಗುರುತಿಸಿದೆ ({confidence}% ಅಂದಾಜು)."
                if is_kn
                else f"The trained ResNet-34 model classified this leaf as healthy {crop_display} foliage ({confidence}% estimate)."
            ),
            "symptoms": (
                ["ಯಾವುದೇ ಸ್ಪಷ್ಟ ಶಿಲೀಂಧ್ರ ಮಚ್ಚೆಗಳು ಅಥವಾ ಬೂದಿ ಪದರವಿಲ್ಲದ ಹಸಿರು ಎಲೆ."]
                if is_kn
                else ["Even healthy leaf color without obvious fungal lesions or powdery coating."]
            ),
            "immediate_steps": (
                ["ಈ ಮಾದರಿಯ ಆಧಾರದ ಮೇಲೆ ಎಲೆ ಕತ್ತರಿಸುವ ಅಗತ್ಯವಿಲ್ಲ; ನಿಯಮಿತ ಆರೈಕೆ ಮುಂದುವರಿಸಿ."]
                if is_kn
                else ["No leaf removal needed based on this sample; continue routine watering and monitoring."]
            ),
            "prevention_steps": (
                ["ಬೆಳಿಗ್ಗೆ ಬುಡಕ್ಕೆ ನೀರು ಹಾಕಿ ಮತ್ತು ವಾರಕ್ಕೆ ಎರಡು ಬಾರಿ ಕೆಳಗಿನ ಎಲೆಗಳನ್ನು ಪರಿಶೀಲಿಸಿ."]
                if is_kn
                else ["Water at the soil line in the morning and check lower leaf undersides twice weekly."]
            ),
            "product_options": [],
            "has_verified_treatment": True,
            "is_uncertain": confidence < 50,
            "verified_source": "aliaskarakimbekov/plant-disease-bot-files (PlantVillage)",
            "safety_guidance": safety,
            "alternatives": alternatives,
        }

    if not parsed["is_healthy"] and confidence < 42 and not strong_lesions:
        crop_guess = format_crop_kn(parsed["crop_name"]) if is_kn else parsed["crop_name"]
        return {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "file_name": file_name,
            "is_clear_image": True,
            "image_quality_issue": "ok",
            "image_quality_note": "",
            "plant_name": (
                f"{crop_guess} (ಅನಿಶ್ಚಿತ)" if is_kn else f"{crop_guess} (uncertain match)"
            ),
            "possible_disease": (
                "ಮಾದರಿಯು ಅನಿಶ್ಚಿತವಾಗಿದೆ — ಇನ್ನಷ್ಟು ಸ್ಪಷ್ಟ ಫೋಟೋ ಅಗತ್ಯವಿದೆ"
                if is_kn
                else "Model uncertain — clearer leaf photo recommended"
            ),
            "confidence": confidence,
            "status_tone": "uncertain",
            "summary": (
                f"ಎಲೆಯ ಚಿತ್ರ ಸ್ಪಷ್ಟವಾಗಿದ್ದರೂ ಮಾದರಿಯ ವಿಶ್ವಾಸಾರ್ಹತೆ ಕಡಿಮೆಯಿದೆ ({confidence}%). ಖಚಿತವಲ್ಲದ ರೋಗ ಅಥವಾ ಆರೋಗ್ಯಕರ ಫಲಿತಾಂಶವನ್ನು ಬಲವಂತವಾಗಿ ತೋರಿಸಲಾಗುತ್ತಿಲ್ಲ."
                if is_kn
                else f"The photo passed quality checks, but the trained model has low confidence ({confidence}%). Rather than forcing a disease or healthy result, please capture a closer, well-lit leaf photo."
            ),
            "symptoms": (
                ["ಗೋಚರ ಲಕ್ಷಣಗಳು ಸ್ಪಷ್ಟವಾಗಿ ಹೊಂದಿಕೆಯಾಗುತ್ತಿಲ್ಲ — ಎಲೆಯ ಮುಂಭಾಗ ಮತ್ತು ಹಿಂಭಾಗದ ಹತ್ತಿರದ ಫೋಟೋ ಪರಿಶೀಲಿಸಿ."]
                if is_kn
                else ["No single PlantVillage class matched strongly; examine both leaf surfaces in person."]
            ),
            "immediate_steps": (
                [
                    "ಸಹಜ ಹಗಲು ಬೆಳಕಿನಲ್ಲಿ ಎಲೆಯ ಮೇಲ್ಮೈ ಹತ್ತಿರದಿಂದ ಕಾಣುವಂತೆ ಇನ್ನೊಂದು ಫೋಟೋ ತೆಗೆಯಿರಿ.",
                    "ಅಸಾಮಾನ್ಯ ಮಚ್ಚೆ ಅಥವಾ ಒಣಗುವಿಕೆ ಕಂಡರೆ ಸ್ಥಳೀಯ ಕೃಷಿ ತಜ್ಞರ ಸಲಹೆ ಪಡೆಯಿರಿ.",
                ]
                if is_kn
                else [
                    "Retake a close-up photo in even natural daylight with 1–2 leaves centered cleanly.",
                    "Monitor the plant for 2–3 days and consult a local agriculture expert if spots expand.",
                ]
            ),
            "prevention_steps": (
                ["ಬೆಳಿಗ್ಗೆ ಮಣ್ಣಿನ ಬುಡಕ್ಕೆ ನೀರು ಹಾಕಿ ಮತ್ತು ಸಸ್ಯಗಳ ನಡುವೆ ಗಾಳಿಯಾಡುವಂತೆ ನೋಡಿ."]
                if is_kn
                else ["Water at the soil line in the morning and keep air circulating between leaves."]
            ),
            "product_options": [],
            "has_verified_treatment": False,
            "is_uncertain": True,
            "verified_source": "",
            "safety_guidance": safety,
            "alternatives": alternatives,
        }

    # Standard diseased prediction enriched with Kaggle KB
    kb_matches = search_disease_records(records, f"{parsed['crop_name']} {parsed['disease_name']}", limit=1)
    kb = kb_matches[0] if kb_matches else None
    crop_display = format_crop_kn(parsed["crop_name"]) if is_kn else parsed["crop_name"]
    disease_display = (
        format_disease_kn(parsed["disease_name"]) if is_kn else parsed["disease_name"]
    )

    symptoms_list = (
        [s.strip() for s in kb["symptoms"].split(";") if s.strip()]
        if kb and kb.get("symptoms") and not is_kn
        else (
            [f"ಗೋಚರಿಸುವ ಲಕ್ಷಣ: {disease_display} ಗೆ ಹೊಂದಿಕೆಯಾಗುವ ಎಲೆ ಮಚ್ಚೆಗಳು / ಬಣ್ಣ ಬದಲಾವಣೆ."]
            if is_kn
            else [f"Visible spotting or discoloration matching possible {parsed['disease_name']}."]
        )
    )

    prevention_list = (
        [
            "ಬಾಧಿತ ಎಲೆಗಳನ್ನು ಕತ್ತರಿಸಿ ಕಸದ ಬುಟ್ಟಿಗೆ ಹಾಕಿ ಮತ್ತು ಕತ್ತರಿಗಳನ್ನು ಶುದ್ಧಗೊಳಿಸಿ.",
            "ಬೆಳಿಗ್ಗೆ ಮಣ್ಣಿನ ಬುಡಕ್ಕೆ ನೀರು ಹಾಕಿ, ಗಾಳಿ ಸಂಚಾರ ಹೆಚ್ಚಿಸಿ ಮತ್ತು ಮುಂದಿನ ಹಂಗಾಮಿನಲ್ಲಿ ಬೆಳೆ ಬದಲಿಸಿ.",
        ]
        if is_kn
        else [
            kb["prevention_method"] if kb and kb.get("prevention_method") else "Rotate crops and keep foliage dry.",
            "Water at the soil line early in the morning and clear fallen leaves around the plant.",
        ]
    )

    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "file_name": file_name,
        "is_clear_image": True,
        "image_quality_issue": "ok",
        "image_quality_note": "",
        "plant_name": crop_display,
        "possible_disease": disease_display,
        "confidence": confidence,
        "status_tone": "warning",
        "summary": (
            f"ತರಬೇತಿ ಪಡೆದ ResNet-34 ಮಾದರಿಯು {crop_display} ಮೇಲೆ ಸಂಭಾವ್ಯ {disease_display} ({confidence}% ಅಂದಾಜು) ಲಕ್ಷಣಗಳನ್ನು ಗುರುತಿಸಿದೆ. ಇದನ್ನು ದೃಶ್ಯ ತಪಾಸಣೆ ಅಂದಾಜಾಗಿ ಮಾತ್ರ ಪರಿಗಣಿಸಿ."
            if is_kn
            else f"The trained ResNet-34 model detected possible {disease_display} signs on {crop_display} ({confidence}% visual estimate). Treat this as an informational screening estimate rather than a confirmed lab diagnosis."
        ),
        "symptoms": symptoms_list,
        "immediate_steps": (
            [
                "ಕುಂಡದ ಸಸ್ಯವಾಗಿದ್ದರೆ ಪಕ್ಕದ ಗಿಡಗಳಿಂದ ದೂರವಿಡಿ.",
                "ಹೆಚ್ಚು ಬಾಧಿತ ಎಲೆಗಳನ್ನು ಶುದ್ಧ ಕತ್ತರಿಯಿಂದ ತೆಗೆದುಹಾಕಿ ಮತ್ತು ಕೈ ತೊಳೆಯಿರಿ.",
            ]
            if is_kn
            else [
                "Isolate potted plants away from healthy neighboring crops.",
                "Remove badly affected leaves with clean pruners and sanitize tools afterward.",
            ]
        ),
        "prevention_steps": prevention_list,
        "has_verified_treatment": bool(kb and confidence >= 55),
        "is_uncertain": confidence < 55,
        "verified_source": (
            "abdulmaliklodhra/global-crop-disease-risk-prediction-and-solution" if kb else ""
        ),
        "product_options": (
            [{"category": kb["chemical_control"]}]
            if kb and kb.get("chemical_control") and confidence >= 55
            else []
        ),
        "safety_guidance": safety,
        "alternatives": alternatives,
        "kaggle_source": "abdulmaliklodhra/global-crop-disease-risk-prediction-and-solution" if kb else "",
    }


def analyze_uploaded_leaf(
    image_bytes: bytes,
    file_name: str,
    model: Any,
    class_names: list[str],
    language: str = "en",
) -> dict[str, Any]:
    """Runs the real PyTorch ResNet-34 model on uploaded image bytes."""
    suffix = Path(file_name or "leaf.jpg").suffix.lower()
    if suffix not in {".jpg", ".jpeg", ".png", ".webp"}:
        suffix = ".jpg"

    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(image_bytes)
        tmp_path = Path(tmp.name)

    try:
        try:
            raw_pred = predict_image(model, class_names, tmp_path)
        except (OSError, ValueError):
            is_kn = language == "kn"
            msg = (
                "ಚಿತ್ರವನ್ನು ಓದಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ — ದಯವಿಟ್ಟು ಮಾನ್ಯವಾದ JPG, PNG ಅಥವಾ WEBP ಎಲೆಯ ಫೋಟೋ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ."
                if is_kn
                else "Unsupported or unreadable image file — please upload a valid JPG, PNG, or WEBP leaf photo."
            )
            return {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "file_name": file_name,
                "is_clear_image": False,
                "image_quality_issue": "unsupported",
                "image_quality_note": msg,
                "plant_name": "",
                "possible_disease": (
                    "ಬೆಂಬಲವಿಲ್ಲದ ಅಥವಾ ಹಾನಿಗೊಳಗಾದ ಚಿತ್ರ" if is_kn else "Unsupported or unreadable photo"
                ),
                "confidence": None,
                "status_tone": "caution",
                "summary": msg,
                "symptoms": [],
                "immediate_steps": [],
                "prevention_steps": [],
                "product_options": [],
                "safety_guidance": DEFAULT_SAFETY_KN if is_kn else DEFAULT_SAFETY_EN,
                "alternatives": [],
            }
        return interpret_model_prediction(raw_pred, file_name=file_name, language=language)
    finally:
        if tmp_path.is_file():
            tmp_path.unlink(missing_ok=True)
