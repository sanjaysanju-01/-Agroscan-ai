"""
AgroTraffic – Visual Three-Colour Plant Health Indicator for AgroScan AI.

Connects directly to the real output of the trained ResNet-34 plant disease
detection model (agroscan_ml.py) and optional AgroSignal pixel fingerprint
(agrosignal.py) to present an at-a-glance Green / Yellow / Red health indicator.

Documented & tested confidence thresholds (aligned with agroscan_ml.py):
- MIN_CONFIDENT_CONFIDENCE = 55
    Below 55% (or when `is_uncertain` is True / `is_clear_image` is False),
    the prediction is treated as uncertain -> YELLOW ("Unable to determine – please scan again.").
- HIGH_CONCERN_CONFIDENCE = 70
    At >= 70% confidence on a clear, non-healthy, non-uncertain disease match,
    the indicator triggers RED ("Important: This plant needs further attention.").
- 55%..69% on a clear disease match -> YELLOW ("Attention needed. Monitor this plant.").
- Clear healthy prediction (`status_tone == "healthy"` or `is_healthy == True`) with
  `not is_uncertain` and `confidence >= 55` -> GREEN ("No major visible symptoms detected."),
  unless AgroSignal surface stress cues >= AGROSIGNAL_MILD_STRESS_CUTOFF (0.45) shift it
  cautiously to YELLOW ("Attention needed. Monitor this plant.").

Never invents predictions and clearly separates Model Prediction from General Guidance.
"""

from __future__ import annotations

import io
from typing import Any

import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError

MIN_CONFIDENT_CONFIDENCE = 55
HIGH_CONCERN_CONFIDENCE = 70
AGROSIGNAL_MILD_STRESS_CUTOFF = 0.45

HEALTHY_PLANT_SVG = """
<svg width="78" height="78" viewBox="0 0 80 80" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Healthy green plant illustration">
  <circle cx="40" cy="40" r="37" fill="#E5F5E9" stroke="#2D7A47" stroke-width="2.5"/>
  <path d="M40 62V31" stroke="#23643A" stroke-width="4" stroke-linecap="round"/>
  <path d="M40 44C27 44 21 34 22 23C33 23 40 31 40 44Z" fill="#329356" stroke="#1E5631" stroke-width="2"/>
  <path d="M40 39C53 39 59 29 58 18C47 18 40 26 40 39Z" fill="#44B26B" stroke="#1E5631" stroke-width="2"/>
  <path d="M31 62H49" stroke="#6B533B" stroke-width="4" stroke-linecap="round"/>
</svg>
""".strip()


def _dilate_mask(mask: np.ndarray, radius: int = 4) -> np.ndarray:
    horiz = mask.copy()
    for shift in range(1, radius + 1):
        horiz[:, shift:] |= mask[:, :-shift]
        horiz[:, :-shift] |= mask[:, shift:]
    out = horiz.copy()
    for shift in range(1, radius + 1):
        out[shift:, :] |= horiz[:-shift, :]
        out[:-shift, :] |= horiz[shift:, :]
    return out


def highlight_affected_leaf_areas(image_bytes: bytes | None) -> dict[str, Any]:
    """
    Reuses the leaf & lesion pixel rules from ml/predict_leaf.py to generate a transparent
    visual highlight image showing spotted/yellowed/powdery regions inside detected leaves.
    Returns ok=False safely if image bytes are missing or unreadable.
    """
    if not image_bytes:
        return {"ok": False, "has_affected_areas": False, "overlay_png_bytes": None, "affected_pct": 0.0}

    try:
        img = ImageOps.exif_transpose(Image.open(io.BytesIO(image_bytes))).convert("RGB")
    except (OSError, ValueError, UnidentifiedImageError):
        return {"ok": False, "has_affected_areas": False, "overlay_png_bytes": None, "affected_pct": 0.0}

    work = img.copy()
    work.thumbnail((448, 448))
    arr = np.asarray(work, dtype=np.float32)
    r, g, b = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]

    max_c = np.maximum(np.maximum(r, g), b)
    min_c = np.minimum(np.minimum(r, g), b)
    delta = max_c - min_c
    lum = 0.299 * r + 0.587 * g + 0.114 * b

    green_mask = (g >= r * 0.96) & (g >= b * 1.06) & (delta >= 12.0) & (lum >= 25.0) & (lum <= 232.0)
    if int(np.sum(green_mask)) < 80:
        return {"ok": True, "has_affected_areas": False, "overlay_png_bytes": None, "affected_pct": 0.0}

    from_left = np.maximum.accumulate(green_mask, axis=1)
    from_right = np.maximum.accumulate(green_mask[:, ::-1], axis=1)[:, ::-1]
    from_top = np.maximum.accumulate(green_mask, axis=0)
    from_bottom = np.maximum.accumulate(green_mask[::-1, :], axis=0)[::-1, :]
    leaf_interior = (from_left & from_right) & (from_top & from_bottom)
    leaf_near = leaf_interior | _dilate_mask(green_mask, radius=3)

    brown_mask = (
        leaf_near
        & (~green_mask)
        & (r >= g * 1.03)
        & (r >= b * 1.12)
        & (lum >= 20.0)
        & (lum <= 178.0)
        & (delta >= 12.0)
    )
    dark_spot_mask = (
        leaf_interior
        & _dilate_mask(green_mask, radius=4)
        & (~green_mask)
        & (lum >= 14.0)
        & (lum < 58.0)
    )
    yellow_mask = (
        leaf_near
        & (~green_mask)
        & (~(brown_mask | dark_spot_mask))
        & (r >= 105.0)
        & (g >= 98.0)
        & (b < np.minimum(r, g) * 0.72)
        & ((r - b) >= 34.0)
    )
    white_mask = leaf_interior & (~green_mask) & (lum >= 125.0) & (delta <= 32.0)

    affected_mask = brown_mask | dark_spot_mask | yellow_mask | white_mask
    leaf_union = green_mask | affected_mask
    leaf_total = max(1, int(np.sum(leaf_union)))
    affected_ratio = float(np.sum(affected_mask)) / leaf_total
    affected_pct = round(affected_ratio * 100.0, 1)

    if affected_ratio < 0.01:
        return {"ok": True, "has_affected_areas": False, "overlay_png_bytes": None, "affected_pct": affected_pct}

    # Subtle darkening on unaffected areas + crisp warm-amber/red glow on affected regions
    overlay = arr.copy() * 0.72
    overlay[green_mask] = arr[green_mask] * 0.85
    # Amber highlight on yellow/powdery zones; crimson-amber on necrotic/brown spots
    mild_zone = yellow_mask | white_mask
    severe_zone = brown_mask | dark_spot_mask
    overlay[mild_zone] = 0.45 * arr[mild_zone] + 0.55 * np.array([245.0, 185.0, 24.0], dtype=np.float32)
    overlay[severe_zone] = 0.40 * arr[severe_zone] + 0.60 * np.array([235.0, 64.0, 52.0], dtype=np.float32)

    ring = _dilate_mask(affected_mask, radius=2) & (~affected_mask)
    overlay[ring] = np.array([255.0, 224.0, 102.0], dtype=np.float32)

    out_img = Image.fromarray(np.clip(overlay, 0, 255).astype(np.uint8), mode="RGB")
    buf = io.BytesIO()
    out_img.save(buf, format="PNG")
    return {
        "ok": True,
        "has_affected_areas": True,
        "overlay_png_bytes": buf.getvalue(),
        "affected_pct": affected_pct,
    }


def compute_agro_traffic_light(
    scan_result: dict[str, Any] | None = None,
    fingerprint_result: dict[str, Any] | None = None,
    language: str = "en",
) -> dict[str, Any]:
    """
    Compute the Three-Colour AgroTraffic indicator directly from real Plant Scanner
    outputs (and optional AgroSignal fingerprint metrics):
      - GREEN  ("Healthy"): "No major visible symptoms detected."
      - YELLOW ("Needs Attention"): "Attention needed. Monitor this plant."
               or when uncertain/unclear: "Unable to determine – please scan again."
      - RED    ("High Concern"): "Important: This plant needs further attention."
    """
    is_kn = language == "kn"
    reasons_en: list[str] = []
    reasons_kn: list[str] = []

    color = "yellow"
    is_uncertain_state = False
    sub_mode = "no_scan"  # healthy | monitor | uncertain | high_concern | no_scan
    has_signal = False
    detected_disease = ""
    confidence_val: int | None = None
    plant_name = ""

    # 1. Real ResNet-34 Plant Scanner result takes primary precedence
    if scan_result:
        has_signal = True
        is_clear = bool(scan_result.get("is_clear_image"))
        status_tone = str(scan_result.get("status_tone") or "").strip().lower()
        is_healthy_pred = bool(scan_result.get("is_healthy")) or status_tone == "healthy"
        raw_conf = scan_result.get("confidence")
        confidence_val = int(raw_conf) if raw_conf is not None else None
        detected_disease = str(scan_result.get("possible_disease") or "").strip()
        plant_name = str(scan_result.get("plant_name") or "").strip()
        explicit_uncertain = bool(scan_result.get("is_uncertain")) or status_tone == "uncertain"

        if not is_clear:
            color = "yellow"
            is_uncertain_state = True
            sub_mode = "uncertain"
            reasons_en.append("Image quality check flagged the leaf photo as unclear or unusable.")
            reasons_kn.append("ಚಿತ್ರದ ಗುಣಮಟ್ಟ ಪರೀಕ್ಷೆಯು ಎಲೆಯ ಫೋಟೋ ಅಸ್ಪಷ್ಟವಾಗಿದೆ ಎಂದು ತಿಳಿಸಿದೆ.")
        elif explicit_uncertain or confidence_val is None or confidence_val < MIN_CONFIDENT_CONFIDENCE:
            color = "yellow"
            is_uncertain_state = True
            sub_mode = "uncertain"
            conf_str = f"{confidence_val}%" if confidence_val is not None else "--"
            reasons_en.append(
                f"Model prediction confidence ({conf_str}) is below the {MIN_CONFIDENT_CONFIDENCE}% threshold."
            )
            reasons_kn.append(
                f"ಮಾದರಿಯ ವಿಶ್ವಾಸಾರ್ಹತೆ ({conf_str}) ಕನಿಷ್ಠ {MIN_CONFIDENT_CONFIDENCE}% ಮಿತಿಗಿಂತ ಕಡಿಮೆಯಿದೆ."
            )
        elif is_healthy_pred:
            color = "green"
            sub_mode = "healthy"
            reasons_en.append(f"Trained leaf model detected a healthy leaf ({confidence_val}% visual estimate).")
            reasons_kn.append(f"ತರಬೇತಿ ಪಡೆದ ಮಾದರಿಯು ಆರೋಗ್ಯಕರ ಎಲೆಯನ್ನು ಗುರುತಿಸಿದೆ ({confidence_val}% ಅಂದಾಜು).")
        else:
            if confidence_val >= HIGH_CONCERN_CONFIDENCE:
                color = "red"
                sub_mode = "high_concern"
            else:
                color = "yellow"
                sub_mode = "monitor"
            reasons_en.append(
                f"Trained leaf model detected possible '{detected_disease or 'plant stress'}' ({confidence_val}% estimate)."
            )
            reasons_kn.append(
                f"ತರಬೇತಿ ಪಡೆದ ಮಾದರಿಯು ಸಂಭಾವ್ಯ '{detected_disease or 'ಎಲೆ ಒತ್ತಡ'}' ({confidence_val}% ಅಂದಾಜು) ಗುರುತಿಸಿದೆ."
            )

    # 2. Optional AgroSignal visual surface cues (using actual agrosignal.py keys)
    if fingerprint_result and (fingerprint_result.get("ok") or fingerprint_result.get("status") == "ok"):
        has_signal = True
        feats = fingerprint_result.get("features") or {}
        yellow_p = float(feats.get("yellow_ratio", feats.get("yellow_percentage", 0.0)) or 0.0)
        brown_p = float(feats.get("brown_ratio", feats.get("brown_percentage", 0.0)) or 0.0)
        spots = float(feats.get("spot_coverage", feats.get("visible_spot_coverage", 0.0)) or 0.0)
        combined_stress = brown_p + spots + yellow_p * 0.6

        if combined_stress >= AGROSIGNAL_MILD_STRESS_CUTOFF:
            if color == "green":
                color = "yellow"
                sub_mode = "monitor"
            pct_cue = int(round(min(1.0, yellow_p + brown_p + spots) * 100))
            reasons_en.append(f"AgroSignal visual cue noted visible spots/yellowing ({pct_cue}% surface signal).")
            reasons_kn.append(f"ಆಗ್ರೋಸಿಗ್ನಲ್ ಎಲೆಯ ಮೇಲ್ಮೈಯಲ್ಲಿ ಚುಕ್ಕೆ/ಹಳದಿ ಬಣ್ಣ ({pct_cue}%) ಗಮನಿಸಿದೆ.")
        elif not scan_result:
            color = "green" if combined_stress < 0.22 else "yellow"
            sub_mode = "healthy" if color == "green" else "monitor"
            reasons_en.append("AgroSignal fingerprint shows low visible leaf-surface stress.")
            reasons_kn.append("ಆಗ್ರೋಸಿಗ್ನಲ್ ಎಲೆಯ ಮೇಲ್ಮೈಯಲ್ಲಿ ಕಡಿಮೆ ಒತ್ತಡ ತೋರಿಸಿದೆ.")

    if not has_signal:
        color = "yellow"
        sub_mode = "no_scan"
        reasons_en.append("Scan a plant leaf in Plant Scanner to activate AgroTraffic.")
        reasons_kn.append("AgroTraffic ನೋಡಲು ಸಸ್ಯ ಸ್ಕ್ಯಾನರ್‌ನಲ್ಲಿ ಎಲೆಯನ್ನು ಸ್ಕ್ಯಾನ್ ಮಾಡಿ.")

    # Farmer-friendly primary messages & recommended next steps
    if color == "green":
        badge_en = "GREEN – Healthy"
        badge_kn = "ಹಸಿರು (GREEN) – ಆರೋಗ್ಯಕರ"
        headline_en = "No major visible symptoms detected."
        headline_kn = "ಯಾವುದೇ ಪ್ರಮುಖ ಗೋಚರ ಲಕ್ಷಣಗಳು ಕಂಡುಬಂದಿಲ್ಲ."
        next_steps_en = list((scan_result or {}).get("immediate_steps") or []) + list((scan_result or {}).get("prevention_steps") or [])
        if not next_steps_en:
            next_steps_en = [
                "Continue morning watering at the soil line.",
                "Inspect lower leaf undersides twice weekly.",
            ]
        next_steps_kn = list((scan_result or {}).get("immediate_steps") or []) if is_kn else []
        if not next_steps_kn:
            next_steps_kn = [
                "ಬೆಳಿಗ್ಗೆ ಮಣ್ಣಿನ ಬುಡಕ್ಕೆ ನೀರು ಹಾಕುವುದನ್ನು ಮುಂದುವರಿಸಿ.",
                "ವಾರಕ್ಕೆ ಎರಡು ಬಾರಿ ಕೆಳಗಿನ ಎಲೆಗಳನ್ನು ಪರಿಶೀಲಿಸಿ.",
            ]
        action_en = "Keep normal watering at the root line and check leaves weekly."
        action_kn = "ಸಾಮಾನ್ಯ ನೀರಾವರಿ ಮುಂದುವರಿಸಿ ಮತ್ತು ವಾರಕ್ಕೊಮ್ಮೆ ಎಲೆಗಳನ್ನು ಗಮನಿಸಿ."
    elif color == "red":
        badge_en = "RED – High Concern"
        badge_kn = "ಕೆಂಪು (RED) – ಹೆಚ್ಚಿನ ಕಾಳಜಿ"
        headline_en = "Important: This plant needs further attention."
        headline_kn = "ಮುಖ್ಯ: ಈ ಸಸ್ಯಕ್ಕೆ ಹೆಚ್ಚಿನ ಗಮನ ಅಗತ್ಯವಿದೆ."
        next_steps_en = list((scan_result or {}).get("immediate_steps") or []) + list((scan_result or {}).get("prevention_steps") or [])
        if not next_steps_en:
            next_steps_en = [
                "Isolate affected plants if potted to limit spread.",
                "Remove badly spotted leaves with sanitized pruners.",
                "Consult a local agricultural extension officer before applying sprays.",
            ]
        next_steps_kn = list((scan_result or {}).get("immediate_steps") or []) + list((scan_result or {}).get("prevention_steps") or []) if is_kn else []
        if not next_steps_kn:
            next_steps_kn = [
                "ಬಾಧಿತ ಗಿಡವನ್ನು ಪಕ್ಕದ ಆರೋಗ್ಯಕರ ಗಿಡಗಳಿಂದ ದೂರವಿಡಿ.",
                "ಹೆಚ್ಚು ಬಾಧಿತ ಎಲೆಗಳನ್ನು ಶುದ್ಧ ಕತ್ತರಿಯಿಂದ ಕತ್ತರಿಸಿ ತೆಗೆಯಿರಿ.",
                "ಔಷಧಿ ಬಳಸುವ ಮೊದಲು ಸ್ಥಳೀಯ ಕೃಷಿ ಅಧಿಕಾರಿಯನ್ನು ಸಂಪರ್ಕಿಸಿ.",
            ]
        action_en = "Review the detected disease steps carefully and confirm with a local agriculture specialist."
        action_kn = "ಗುರುತಿಸಿದ ರೋಗದ ಮುಂದಿನ ಕ್ರಮಗಳನ್ನು ಪಾಲಿಸಿ ಮತ್ತು ಕೃಷಿ ತಜ್ಞರ ಸಲಹೆ ಪಡೆಯಿರಿ."
    else:
        badge_en = "YELLOW – Needs Attention"
        badge_kn = "ಹಳದಿ (YELLOW) – ಗಮನ ಅಗತ್ಯ"
        if sub_mode == "uncertain":
            headline_en = "Unable to determine – please scan again."
            headline_kn = "ನಿಖರವಾಗಿ ನಿರ್ಧರಿಸಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ — ದಯವಿಟ್ಟು ಮತ್ತೆ ಸ್ಕ್ಯಾನ್ ಮಾಡಿ."
            action_en = "Take a sharp close-up leaf photo in natural daylight and scan again."
            action_kn = "ಹಗಲು ಬೆಳಕಿನಲ್ಲಿ 1–2 ಎಲೆಗಳ ಸ್ಪಷ್ಟ ಹತ್ತಿರದ ಫೋಟೋ ತೆಗೆದು ಮತ್ತೆ ಸ್ಕ್ಯಾನ್ ಮಾಡಿ."
            next_steps_en = [
                "Hold the camera steady so 1–2 leaves fill most of the photo.",
                "Avoid harsh shadows, bright glare, or blurry shots.",
            ]
            next_steps_kn = [
                "1–2 ಎಲೆಗಳು ಫೋಟೋದಲ್ಲಿ ಸ್ಪಷ್ಟವಾಗಿ ಕಾಣುವಂತೆ ಕ್ಯಾಮೆರಾ ಹಿಡಿಯಿರಿ.",
                "ನೆರಳು, ಹೆಚ್ಚು ಬೆಳಕು ಅಥವಾ ಮಸುಕು ಇಲ್ಲದಂತೆ ತೆಗೆಯಿರಿ.",
            ]
        elif sub_mode == "no_scan":
            headline_en = "Attention needed. Monitor this plant."
            headline_kn = "ಗಮನ ಅಗತ್ಯವಿದೆ. ಈ ಸಸ್ಯವನ್ನು ನಿಯಮಿತವಾಗಿ ಗಮನಿಸಿ."
            action_en = "Scan a plant leaf in Plant Scanner to run the live AI disease check."
            action_kn = "ನೈಜ AI ಪರೀಕ್ಷೆಗಾಗಿ ಸಸ್ಯ ಸ್ಕ್ಯಾನರ್‌ನಲ್ಲಿ ಎಲೆಯ ಫೋಟೋ ಸ್ಕ್ಯಾನ್ ಮಾಡಿ."
            next_steps_en = ["Open Plant Scanner to upload or capture a clear leaf photo."]
            next_steps_kn = ["ಸಸ್ಯ ಸ್ಕ್ಯಾನರ್ ತೆರೆದು ಎಲೆಯ ಫೋಟೋ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ."]
        else:
            headline_en = "Attention needed. Monitor this plant."
            headline_kn = "ಗಮನ ಅಗತ್ಯವಿದೆ. ಈ ಸಸ್ಯವನ್ನು ನಿಯಮಿತವಾಗಿ ಗಮನಿಸಿ."
            action_en = "Inspect spotted or yellowed areas closely over the next 2–3 days."
            action_kn = "ಮುಂದಿನ 2–3 ದಿನಗಳವರೆಗೆ ಕಲೆಗಳು ಅಥವಾ ಹಳದಿ ಬಣ್ಣದ ಭಾಗಗಳನ್ನು ಗಮನಿಸಿ."
            next_steps_en = list((scan_result or {}).get("immediate_steps") or []) or [
                "Check upper and lower surfaces of affected leaves.",
                "Retake a daylight close-up photo in 2–3 days to track changes.",
            ]
            next_steps_kn = (
                list((scan_result or {}).get("immediate_steps") or [])
                if is_kn
                else [
                    "ಎಲೆಯ ಮೇಲ್ಭಾಗ ಮತ್ತು ಕೆಳಭಾಗವನ್ನು ಹತ್ತಿರದಿಂದ ಪರಿಶೀಲಿಸಿ.",
                    "ಬದಲಾವಣೆಗಳನ್ನು ಗಮನಿಸಲು 2–3 ದಿನಗಳ ನಂತರ ಮತ್ತೆ ಫೋಟೋ ತೆಗೆಯಿರಿ.",
                ]
            )

    model_pred_en = (
        f"{detected_disease} ({confidence_val}% confidence estimate)"
        if (scan_result and confidence_val is not None and not is_uncertain_state and detected_disease)
        else ("Model prediction uncertain or unavailable" if scan_result else "No leaf scan submitted yet")
    )
    model_pred_kn = (
        f"{detected_disease} ({confidence_val}% ಅಂದಾಜು)"
        if (scan_result and confidence_val is not None and not is_uncertain_state and detected_disease)
        else ("ಮಾದರಿ ಅಂದಾಜು ಅನಿಶ್ಚಿತ ಅಥವಾ ಲಭ್ಯವಿಲ್ಲ" if scan_result else "ಇನ್ನೂ ಎಲೆ ಸ್ಕ್ಯಾನ್ ಮಾಡಿಲ್ಲ")
    )

    icon_map = {"green": "🟢", "yellow": "🟡", "red": "🔴"}

    return {
        "color": color,
        "icon": icon_map[color],
        "sub_mode": sub_mode,
        "is_uncertain_state": is_uncertain_state,
        "badge": badge_kn if is_kn else badge_en,
        "badge_en": badge_en,
        "badge_kn": badge_kn,
        "title": headline_kn if is_kn else headline_en,
        "headline": headline_kn if is_kn else headline_en,
        "headline_en": headline_en,
        "headline_kn": headline_kn,
        "action": action_kn if is_kn else action_en,
        "action_en": action_en,
        "action_kn": action_kn,
        "detected_disease": detected_disease,
        "plant_name": plant_name,
        "confidence": confidence_val,
        "model_prediction": model_pred_kn if is_kn else model_pred_en,
        "model_prediction_en": model_pred_en,
        "model_prediction_kn": model_pred_kn,
        "next_steps": (next_steps_kn if is_kn else next_steps_en)[:4],
        "reasons": reasons_kn if is_kn else reasons_en,
        "reasons_en": reasons_en,
        "reasons_kn": reasons_kn,
        "has_signal": has_signal,
        "thresholds": {
            "min_confident_confidence": MIN_CONFIDENT_CONFIDENCE,
            "high_concern_confidence": HIGH_CONCERN_CONFIDENCE,
            "agrosignal_mild_stress_cutoff": AGROSIGNAL_MILD_STRESS_CUTOFF,
        },
    }
