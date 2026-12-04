"""
AgroInvisible AI — Early Plant Stress Detection module for AgroScan AI.

Compares two standard RGB plant/leaf photographs taken on different days using
transparent Pillow + NumPy color, texture, and spatial pattern analysis.

Honesty rules:
- Standard smartphone/RGB cameras measure VISIBLE changes over time only.
- They cannot detect truly invisible pre-symptomatic cellular or biochemical stress.
- Never fabricates sensor data or claims a confirmed disease diagnosis from RGB delta alone.
"""

from __future__ import annotations

import io
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError

SUPPORTED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
ANALYSIS_SIZE = (256, 256)
MIN_IMAGE_DIM = 96

OUTCOME_NO_MAJOR_CHANGE = "No major visual change detected."
OUTCOME_EARLY_STRESS = "Possible early visual stress."
OUTCOME_SIGNIFICANT_CHANGE = "Significant visual change detected."
OUTCOME_INSUFFICIENT_QUALITY = "Unable to assess – image quality is insufficient."


def load_and_validate_image(
    image_bytes: bytes | None,
    file_name: str = "plant.jpg",
) -> tuple[Image.Image | None, str | None]:
    """
    Validates file extension, byte presence, and Pillow decoding.
    Returns (RGB PIL.Image, None) on success or (None, error_reason_key).
    """
    if not image_bytes:
        return None, "missing_image"

    ext = Path(str(file_name or "")).suffix.lower()
    if ext and ext not in SUPPORTED_EXTENSIONS:
        return None, "invalid_format"

    try:
        with Image.open(io.BytesIO(image_bytes)) as img:
            fmt = (img.format or "").upper()
            if fmt not in {"JPEG", "JPG", "PNG", "WEBP"}:
                return None, "invalid_format"
            rgb_img = ImageOps.exif_transpose(img).convert("RGB")
            rgb_img.load()
            return rgb_img, None
    except (UnidentifiedImageError, OSError, ValueError):
        return None, "corrupt_image"


def _compute_foliage_and_color_stats(rgb_arr: np.ndarray) -> dict[str, float]:
    """Computes normalized vegetation, yellowing, browning, pale-patch, and exposure stats."""
    arr = rgb_arr.astype(np.float32) / 255.0
    r = arr[:, :, 0]
    g = arr[:, :, 1]
    b = arr[:, :, 2]

    max_c = np.maximum(np.maximum(r, g), b)
    min_c = np.minimum(np.minimum(r, g), b)
    delta = max_c - min_c
    saturation = np.where(max_c > 1e-5, delta / np.maximum(max_c, 1e-5), 0.0)
    luminance = 0.299 * r + 0.587 * g + 0.114 * b

    # Excess Green Index (Woebbecke et al.): highlights living green plant tissue
    exg = 2.0 * g - r - b

    green_mask = (g > r * 1.03) & (g > b * 1.06) & (luminance > 0.08)
    yellow_mask = (r > 0.36) & (g > 0.34) & (b < g * 0.78) & (r >= g * 0.85) & (saturation > 0.18)
    brown_mask = (r > g * 1.08) & (r > b * 1.18) & (luminance > 0.06) & (luminance < 0.58)
    pale_mask = (r > 0.68) & (g > 0.68) & (b > 0.64) & (saturation < 0.16)

    foliage_mask = green_mask | yellow_mask | brown_mask

    # Discrete Laplacian sharpness measure on grayscale intensity
    gray = luminance * 255.0
    lap = (
        -4.0 * gray[1:-1, 1:-1]
        + gray[:-2, 1:-1]
        + gray[2:, 1:-1]
        + gray[1:-1, :-2]
        + gray[1:-1, 2:]
    )
    sharpness = float(np.var(lap))

    # Edge-gradient magnitude for surface texture estimation
    gx = np.abs(gray[:, 1:] - gray[:, :-1])
    gy = np.abs(gray[1:, :] - gray[:-1, :])
    edge_mean = float(0.5 * (np.mean(gx) + np.mean(gy)))

    return {
        "green_ratio": float(np.mean(green_mask)),
        "yellow_ratio": float(np.mean(yellow_mask)),
        "brown_ratio": float(np.mean(brown_mask)),
        "pale_ratio": float(np.mean(pale_mask)),
        "foliage_ratio": float(np.mean(foliage_mask)),
        "mean_exg": float(np.mean(exg)),
        "mean_saturation": float(np.mean(saturation)),
        "mean_luminance": float(np.mean(luminance)),
        "sharpness": sharpness,
        "edge_mean": edge_mean,
    }


def assess_image_quality(img: Image.Image) -> dict[str, Any]:
    """
    Checks resolution, exposure, blur, and visible leaf/foliage presence.
    Flags screenshots, blank frames, corrupt inputs, or blurry non-plant scenes cleanly.
    """
    width, height = img.size
    if width < MIN_IMAGE_DIM or height < MIN_IMAGE_DIM:
        return {
            "is_usable": False,
            "reason_en": f"Image resolution is too small ({width}×{height} px). Capture at least 96×96 px close to the leaf.",
            "reason_kn": f"ಚಿತ್ರದ ಸ್ಪಷ್ಟತೆ ತುಂಬಾ ಕಡಿಮೆಯಿದೆ ({width}×{height} px). ಎಲೆಯ ಹತ್ತಿರದಿಂದ ದೊಡ್ಡ ಫೋಟೋ ತೆಗೆಯಿರಿ.",
            "stats": {},
        }

    resized = img.resize(ANALYSIS_SIZE, Image.Resampling.LANCZOS)
    arr = np.asarray(resized, dtype=np.uint8)
    stats = _compute_foliage_and_color_stats(arr)

    if stats["mean_luminance"] < 0.08 or stats["mean_luminance"] > 0.95:
        return {
            "is_usable": False,
            "reason_en": "Image is far too dark or overexposed to inspect plant color or leaf texture reliably.",
            "reason_kn": "ಚಿತ್ರವು ತುಂಬಾ ಕತ್ತಲೆಯಾಗಿದೆ ಅಥವಾ ಅತಿಯಾದ ಬೆಳಕಿನಿಂದ ಕೂಡಿದೆ — ಎಲೆಯ ಬಣ್ಣವನ್ನು ಪರಿಶೀಲಿಸಲು ಸಾಧ್ಯವಿಲ್ಲ.",
            "stats": stats,
        }

    if stats["sharpness"] < 14.0:
        return {
            "is_usable": False,
            "reason_en": "Image appears overly blurry or smooth (low surface detail). Focus clearly on the leaf surface in daylight.",
            "reason_kn": "ಚಿತ್ರವು ಮಸುಕಾಗಿದೆ (ಸ್ಪಷ್ಟತೆ ಕಡಿಮೆ). ಹಗಲು ಬೆಳಕಿನಲ್ಲಿ ಎಲೆಯ ಮೇಲ್ಮೈಗೆ ಸ್ಪಷ್ಟವಾಗಿ ಫೋಕಸ್ ಮಾಡಿ.",
            "stats": stats,
        }

    if stats["foliage_ratio"] < 0.08:
        return {
            "is_usable": False,
            "reason_en": "Too little visible leaf or plant foliage was found in the frame (avoid screenshots, sky, or bare backgrounds).",
            "reason_kn": "ಚಿತ್ರದಲ್ಲಿ ಸಾಕಷ್ಟು ಎಲೆ ಅಥವಾ ಸಸ್ಯ ಭಾಗ ಕಾಣಿಸುತ್ತಿಲ್ಲ (ಸ್ಕ್ರೀನ್‌ಶಾಟ್ ಅಥವಾ ಖಾಲಿ ಹಿನ್ನೆಲೆ ತಪ್ಪಿಸಿ).",
            "stats": stats,
        }

    return {"is_usable": True, "reason_en": "", "reason_kn": "", "stats": stats}


def _build_change_heatmap_png(arr1: np.ndarray, arr2: np.ndarray) -> bytes:
    """
    Creates a side-by-side readable RGB visual difference map highlighting pixels
    where color or brightness shifted noticeably between Capture 1 and Capture 2.
    """
    f1 = arr1.astype(np.float32)
    f2 = arr2.astype(np.float32)
    pixel_diff = np.sqrt(np.mean((f1 - f2) ** 2, axis=2)) / 255.0

    # Emphasize meaningful shifts (> 7% pixel delta) in amber-red over a dimmed base leaf
    norm_diff = np.clip((pixel_diff - 0.06) / 0.34, 0.0, 1.0)
    base_dim = f2 * 0.45

    overlay = np.zeros_like(f2)
    overlay[:, :, 0] = np.clip(base_dim[:, :, 0] + norm_diff * 245.0, 0, 255)
    overlay[:, :, 1] = np.clip(base_dim[:, :, 1] + norm_diff * 120.0 * (1.0 - norm_diff * 0.6), 0, 255)
    overlay[:, :, 2] = np.clip(base_dim[:, :, 2] * (1.0 - norm_diff * 0.7), 0, 255)

    out_img = Image.fromarray(overlay.astype(np.uint8), mode="RGB")
    buf = io.BytesIO()
    out_img.save(buf, format="PNG")
    return buf.getvalue()


def _bilingual_guidance_for_outcome(
    outcome: str,
    metrics: dict[str, float],
    quality_notes_en: list[str] | None = None,
    quality_notes_kn: list[str] | None = None,
) -> dict[str, Any]:
    """Builds simple English and Kannada farmer explanations without diagnosing disease."""
    if outcome == OUTCOME_INSUFFICIENT_QUALITY:
        detail_en = " ".join(quality_notes_en or ["One or both images were missing, invalid, blurry, or did not show clear plant foliage."])
        detail_kn = " ".join(quality_notes_kn or ["ಒಂದು ಅಥವಾ ಎರಡೂ ಚಿತ್ರಗಳು ಅಸ್ಪಷ್ಟವಾಗಿವೆ, ತಪ್ಪಾದ ಫಾರ್ಮ್ಯಾಟ್‌ನಲ್ಲಿವೆ ಅಥವಾ ಸಸ್ಯದ ಎಲೆ ಸ್ಪಷ್ಟವಾಗಿ ಕಾಣಿಸುತ್ತಿಲ್ಲ."])
        return {
            "explanation_en": (
                f"{detail_en} We cannot compare leaf health fairly from unclear photos, so no stress judgement was made."
            ),
            "explanation_kn": (
                f"{detail_kn} ಅಸ್ಪಷ್ಟ ಚಿತ್ರಗಳಿಂದ ಸಸ್ಯದ ಆರೋಗ್ಯವನ್ನು ಹೋಲಿಸಲು ಸಾಧ್ಯವಿಲ್ಲ — ಆದ್ದರಿಂದ ಯಾವುದೇ ಊಹೆಯ ಫಲಿತಾಂಶ ನೀಡಿಲ್ಲ."
            ),
            "recommendations_en": [
                "Retake both photos in natural daylight (avoid harsh shadows, glare, or screenshots).",
                "Hold the camera at a steady distance so the same leaves fill most of the frame.",
                "If leaves already look damaged, inspect the plant in person or ask a local agriculture expert.",
            ],
            "recommendations_kn": [
                "ಎರಡೂ ಫೋಟೋಗಳನ್ನು ಸಹಜ ಹಗಲು ಬೆಳಕಿನಲ್ಲಿ ಮತ್ತೆ ಸ್ಪಷ್ಟವಾಗಿ ತೆಗೆಯಿರಿ (ನೆರಳು ಅಥವಾ ಸ್ಕ್ರೀನ್‌ಶಾಟ್ ತಪ್ಪಿಸಿ).",
                "ಒಂದೇ ಅಂತರದಿಂದ ಎಲೆಗಳು ಚೌಕಟ್ಟಿನಲ್ಲಿ ದೊಡ್ಡದಾಗಿ ಕಾಣುವಂತೆ ಫೋಟೋ ತೆಗೆಯಿರಿ.",
                "ಎಲೆಗಳಲ್ಲಿ ಹಾನಿ ಕಂಡರೆ, ಸ್ಥಳೀಯ ಕೃಷಿ ತಜ್ಞರು ಅಥವಾ ಕೃಷಿ ವಿಜ್ಞಾನ ಕೇಂದ್ರದ (KVK) ಸಲಹೆ ಪಡೆಯಿರಿ.",
            ],
            "tone": "muted",
        }

    if outcome == OUTCOME_NO_MAJOR_CHANGE:
        return {
            "explanation_en": (
                "The two leaf images show consistent greenness, surface color, and texture. "
                "No strong visual signs of new yellowing, spotting, or wilting appeared between captures. "
                "Note: A standard RGB camera only checks visible surfaces and cannot rule out hidden stress inside plant tissue."
            ),
            "explanation_kn": (
                "ಎರಡೂ ಎಲೆ ಫೋಟೋಗಳಲ್ಲಿ ಹಸಿರು ಬಣ್ಣ ಮತ್ತು ಮೇಲ್ಮೈ ವಿನ್ಯಾಸ ಒಂದೇ ರೀತಿಯಲ್ಲಿದೆ. "
                "ಹಳದಿಯಾಗುವಿಕೆ, ಹೊಸ ಚುಕ್ಕೆಗಳು ಅಥವಾ ಮೇಲ್ಮೈ ಬದಲಾವಣೆಯ ದೊಡ್ಡ ಲಕ್ಷಣಗಳು ಕಾಣಿಸಿಲ್ಲ. "
                "ಗಮನಿಸಿ: ಸಾಮಾನ್ಯ ಕ್ಯಾಮೆರಾ ಕಣ್ಣಿಗೆ ಕಾಣುವ ಬದಲಾವಣೆಯನ್ನು ಮಾತ್ರ ತೋರಿಸುತ್ತದೆ — ಕಾಣದ ಆಂತರಿಕ ಒತ್ತಡವನ್ನು ಅಳೆಯಲು ಸಾಧ್ಯವಿಲ್ಲ."
            ),
            "recommendations_en": [
                "Continue routine watering at the soil line and check the same leaves again after 3–5 days.",
                "Take follow-up photos from the same angle and lighting to keep comparisons consistent.",
                "Inspect undersides of leaves during field walks for sap-sucking insects or hidden moisture.",
            ],
            "recommendations_kn": [
                "ಮಣ್ಣಿನ ಬುಡಕ್ಕೆ ನಿಯಮಿತ ನೀರು ಹಾಕುವುದನ್ನು ಮುಂದುವರಿಸಿ ಮತ್ತು 3–5 ದಿನಗಳ ನಂತರ ಮತ್ತೆ ಫೋಟೋ ಹೋಲಿಸಿ.",
                "ಪ್ರತಿ ಬಾರಿಯೂ ಒಂದೇ ದಿಕ್ಕು ಮತ್ತು ಬೆಳಕಿನಲ್ಲಿ ಫೋಟೋ ತೆಗೆಯಿರಿ.",
                "ಹೊಲದ ಪರಿಶೀಲನೆಯ ವೇಳೆ ಎಲೆಗಳ ಕೆಳಭಾಗದಲ್ಲಿ ಕೀಟಗಳು ಅಥವಾ ತೇವಾಂಶವಿದೆಯೇ ಎಂದು ನೋಡಿ.",
            ],
            "tone": "healthy",
        }

    if outcome == OUTCOME_EARLY_STRESS:
        return {
            "explanation_en": (
                f"Noticeable subtle differences appeared between Image 1 and Image 2 "
                f"(color/patch shift {metrics.get('mean_rgb_diff_pct', 0):.1f}%, texture shift {metrics.get('texture_diff_pct', 0):.1f}%). "
                "This may reflect mild early visual stress (such as slight yellowing, water stress, sun fade, or changing light angle), "
                "not necessarily an active plant disease."
            ),
            "explanation_kn": (
                f"ಮೊದಲ ಮತ್ತು ಎರಡನೇ ಚಿತ್ರದ ನಡುವೆ ಸ್ವಲ್ಪ ಮಟ್ಟದ ದೃಶ್ಯ ಬದಲಾವಣೆ ಕಂಡುಬಂದಿದೆ "
                f"(ಬಣ್ಣ ಬದಲಾವಣೆ {metrics.get('mean_rgb_diff_pct', 0):.1f}%, ವಿನ್ಯಾಸ ವ್ಯತ್ಯಾಸ {metrics.get('texture_diff_pct', 0):.1f}%). "
                "ಇದು ನೀರಿನ ಕೊರತೆ, ಬಿಸಿಲಿನ ತಾಪ ಅಥವಾ ಆರಂಭಿಕ ಎಲೆ ಹಳದಿಯಾಗುವಿಕೆಯ ಸಂಕೇತವಾಗಿರಬಹುದು — ಇದು ಖಚಿತ ರೋಗವೆಂದು ಅರ್ಥವಲ್ಲ."
            ),
            "recommendations_en": [
                "Capture another close-up photo in 2–3 days under the same daylight to confirm if the change is spreading.",
                "Check topsoil moisture by hand before watering and look at leaf undersides for early pests.",
                "Consult your local agricultural extension officer if yellowing or spots spread further.",
            ],
            "recommendations_kn": [
                "ಈ ಬದಲಾವಣೆ ಹೆಚ್ಚಾಗುತ್ತಿದೆಯೇ ಎಂದು ಖಚಿತಪಡಿಸಲು 2–3 ದಿನಗಳಲ್ಲಿ ಮತ್ತೆ ಹಗಲು ಬೆಳಕಿನಲ್ಲಿ ಫೋಟೋ ತೆಗೆಯಿರಿ.",
                "ನೀರು ಹಾಕುವ ಮೊದಲು ಮಣ್ಣಿನ ತೇವಾಂಶವನ್ನು ಕೈಯಿಂದ ಪರೀಕ್ಷಿಸಿ ಮತ್ತು ಎಲೆಗಳ ಕೆಳಭಾಗ ನೋಡಿ.",
                "ಹಳದಿ ಬಣ್ಣ ಅಥವಾ ಚುಕ್ಕೆಗಳು ಹೆಚ್ಚಾದರೆ ಸ್ಥಳೀಯ ಕೃಷಿ ತಜ್ಞರ ಸಲಹೆ ಪಡೆಯಿರಿ.",
            ],
            "tone": "early_warn",
        }

    # OUTCOME_SIGNIFICANT_CHANGE
    return {
        "explanation_en": (
            f"Clear visible changes in leaf color, spots, or surface pattern were measured between the two photos "
            f"(localized patch diff {metrics.get('max_patch_diff_pct', 0):.1f}%, yellowing/browning shift {metrics.get('lesion_growth_pct', 0):+.1f}%). "
            "While visual change alone does not confirm a specific pathogen without lab/expert verification, the plant needs closer attention."
        ),
        "explanation_kn": (
            f"ಎರಡು ಫೋಟೋಗಳ ನಡುವೆ ಎಲೆಯ ಬಣ್ಣ, ಚುಕ್ಕೆಗಳು ಅಥವಾ ಮೇಲ್ಮೈ ವಿನ್ಯಾಸದಲ್ಲಿ ಸ್ಪಷ್ಟ ಬದಲಾವಣೆ ಕಂಡುಬಂದಿದೆ "
            f"(ಪ್ರಾದೇಶಿಕ ಬದಲಾವಣೆ {metrics.get('max_patch_diff_pct', 0):.1f}%, ಹಳದಿ/ಕಂದು ಮಚ್ಚೆ ವ್ಯತ್ಯಾಸ {metrics.get('lesion_growth_pct', 0):+.1f}%). "
            "ಕೇವಲ ಫೋಟೋದಿಂದ ರೋಗವನ್ನು ಖಚಿತಪಡಿಸಲಾಗದಿದ್ದರೂ, ಈ ಸಸ್ಯವನ್ನು ತಕ್ಷಣ ಹತ್ತಿರದಿಂದ ಪರಿಶೀಲಿಸುವುದು ಅಗತ್ಯವಾಗಿದೆ."
        ),
        "recommendations_en": [
            "Open AgroScan AI’s Plant Scanner with your latest photo to screen for possible visible leaf diseases.",
            "Take a clear close-up photo of both upper and lower leaf surfaces and share with a local agronomist or Krishi Vigyan Kendra (KVK).",
            "Do not apply unverified chemical sprays solely from an RGB comparison—seek expert confirmation first.",
        ],
        "recommendations_kn": [
            "ಇತ್ತೀಚಿನ ಎಲೆ ಫೋಟೋವನ್ನು AgroScan AI ನ ಸಸ್ಯ ಸ್ಕ್ಯಾನರ್‌ನಲ್ಲಿ ಪರಿಶೀಲಿಸಿ ಸಂಭಾವ್ಯ ರೋಗ ಲಕ್ಷಣಗಳನ್ನು ನೋಡಿ.",
            "ಎಲೆಯ ಮೇಲ್ಭಾಗ ಮತ್ತು ಕೆಳಭಾಗದ ಸ್ಪಷ್ಟ ಫೋಟೋ ತೆಗೆದು ಸ್ಥಳೀಯ ಕೃಷಿ ತಜ್ಞರು ಅಥವಾ KVK ಕೇಂದ್ರದ ದೃಢೀಕರಣ ಪಡೆಯಿರಿ.",
            "ತಜ್ಞರ ದೃಢೀಕರಣವಿಲ್ಲದೆ ಅನಗತ್ಯ ರಾಸಾಯನಿಕ ಔಷಧಿಗಳನ್ನು ಸಿಂಪಡಿಸಬೇಡಿ.",
        ],
        "tone": "significant",
    }


def compare_plant_images(
    image1_bytes: bytes | None,
    image2_bytes: bytes | None,
    file1_name: str = "day1.jpg",
    file2_name: str = "day2.jpg",
    plant_label: str = "",
    date1_label: str = "",
    date2_label: str = "",
) -> dict[str, Any]:
    """
    Compares a baseline leaf/plant photo (Image 1) with a later photo (Image 2)
    using Pillow + NumPy color, texture, and localized patch analysis.
    """
    if not image1_bytes or not image2_bytes:
        guidance = _bilingual_guidance_for_outcome(
            OUTCOME_INSUFFICIENT_QUALITY,
            {},
            ["Please upload both the first (baseline) image and the second (follow-up) image."],
            ["ದಯವಿಟ್ಟು ಮೊದಲ (ಹಿಂದಿನ ದಿನದ) ಮತ್ತು ಎರಡನೇ (ಇತ್ತೀಚಿನ) ಎರಡೂ ಫೋಟೋಗಳನ್ನು ಅಪ್‌ಲೋಡ್ ಮಾಡಿ."],
        )
        return {
            "outcome": OUTCOME_INSUFFICIENT_QUALITY,
            "is_assessable": False,
            "plant_label": plant_label.strip(),
            "date1_label": date1_label,
            "date2_label": date2_label,
            "file1_name": file1_name,
            "file2_name": file2_name,
            "metrics": {},
            "visual_changes_en": [],
            "visual_changes_kn": [],
            "heatmap_png_bytes": None,
            "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            **guidance,
        }

    img1, err1 = load_and_validate_image(image1_bytes, file1_name)
    img2, err2 = load_and_validate_image(image2_bytes, file2_name)
    if err1 or err2 or img1 is None or img2 is None:
        reasons_en = []
        reasons_kn = []
        for idx, err in ((1, err1), (2, err2)):
            if err == "invalid_format":
                reasons_en.append(f"Image {idx} must be a valid JPG, JPEG, PNG, or WEBP file.")
                reasons_kn.append(f"ಚಿತ್ರ {idx} JPG, JPEG, PNG ಅಥವಾ WEBP ಫಾರ್ಮ್ಯಾಟ್‌ನಲ್ಲಿರಬೇಕು.")
            elif err:
                reasons_en.append(f"Image {idx} could not be decoded as a valid photo.")
                reasons_kn.append(f"ಚಿತ್ರ {idx} ಅನ್ನು ಓದಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ — ದಯವಿಟ್ಟು ಸರಿಯಾದ ಫೋಟೋ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ.")
        guidance = _bilingual_guidance_for_outcome(OUTCOME_INSUFFICIENT_QUALITY, {}, reasons_en, reasons_kn)
        return {
            "outcome": OUTCOME_INSUFFICIENT_QUALITY,
            "is_assessable": False,
            "plant_label": plant_label.strip(),
            "date1_label": date1_label,
            "date2_label": date2_label,
            "file1_name": file1_name,
            "file2_name": file2_name,
            "metrics": {},
            "visual_changes_en": [],
            "visual_changes_kn": [],
            "heatmap_png_bytes": None,
            "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            **guidance,
        }

    q1 = assess_image_quality(img1)
    q2 = assess_image_quality(img2)
    if not q1["is_usable"] or not q2["is_usable"]:
        notes_en = []
        notes_kn = []
        if not q1["is_usable"]:
            notes_en.append(f"Image 1: {q1['reason_en']}")
            notes_kn.append(f"ಚಿತ್ರ 1: {q1['reason_kn']}")
        if not q2["is_usable"]:
            notes_en.append(f"Image 2: {q2['reason_en']}")
            notes_kn.append(f"ಚಿತ್ರ 2: {q2['reason_kn']}")
        guidance = _bilingual_guidance_for_outcome(OUTCOME_INSUFFICIENT_QUALITY, {}, notes_en, notes_kn)
        return {
            "outcome": OUTCOME_INSUFFICIENT_QUALITY,
            "is_assessable": False,
            "plant_label": plant_label.strip(),
            "date1_label": date1_label,
            "date2_label": date2_label,
            "file1_name": file1_name,
            "file2_name": file2_name,
            "metrics": {},
            "visual_changes_en": [],
            "visual_changes_kn": [],
            "heatmap_png_bytes": None,
            "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            **guidance,
        }

    # Resize both to comparable analysis grid and measure RGB color, texture, & patch diffs
    r1 = img1.resize(ANALYSIS_SIZE, Image.Resampling.LANCZOS)
    r2 = img2.resize(ANALYSIS_SIZE, Image.Resampling.LANCZOS)
    arr1 = np.asarray(r1, dtype=np.uint8)
    arr2 = np.asarray(r2, dtype=np.uint8)

    s1 = q1["stats"]
    s2 = q2["stats"]

    # Pixel-wise RGB root mean square change (%)
    pixel_diff = np.sqrt(np.mean((arr1.astype(np.float32) - arr2.astype(np.float32)) ** 2, axis=2)) / 255.0
    mean_rgb_diff_pct = float(np.mean(pixel_diff) * 100.0)

    # Spatial 8x8 patch grid difference (catches localized spots/lesions forming)
    patch_grid = pixel_diff.reshape(8, 32, 8, 32).mean(axis=(1, 3))
    max_patch_diff_pct = float(np.max(patch_grid) * 100.0)

    green_delta_pct = float((s2["green_ratio"] - s1["green_ratio"]) * 100.0)
    yellow_delta_pct = float((s2["yellow_ratio"] - s1["yellow_ratio"]) * 100.0)
    brown_delta_pct = float((s2["brown_ratio"] - s1["brown_ratio"]) * 100.0)
    pale_delta_pct = float((s2["pale_ratio"] - s1["pale_ratio"]) * 100.0)
    lesion_growth_pct = float(max(0.0, yellow_delta_pct) + max(0.0, brown_delta_pct) + max(0.0, pale_delta_pct))
    exg_shift = float((s2["mean_exg"] - s1["mean_exg"]) * 100.0)

    base_edge = max(s1["edge_mean"], 2.0)
    texture_diff_pct = float(abs(s2["edge_mean"] - s1["edge_mean"]) / base_edge * 100.0)

    metrics = {
        "mean_rgb_diff_pct": round(mean_rgb_diff_pct, 2),
        "max_patch_diff_pct": round(max_patch_diff_pct, 2),
        "green_delta_pct": round(green_delta_pct, 2),
        "yellow_delta_pct": round(yellow_delta_pct, 2),
        "brown_delta_pct": round(brown_delta_pct, 2),
        "pale_delta_pct": round(pale_delta_pct, 2),
        "lesion_growth_pct": round(lesion_growth_pct, 2),
        "exg_shift": round(exg_shift, 2),
        "texture_diff_pct": round(texture_diff_pct, 2),
    }

    # Composite visible stress change score anchored to measurable color + spot + texture shifts
    stress_score = (
        mean_rgb_diff_pct * 0.45
        + max_patch_diff_pct * 0.35
        + lesion_growth_pct * 1.35
        + max(0.0, -green_delta_pct) * 0.55
        + min(texture_diff_pct, 60.0) * 0.25
    )

    if (
        lesion_growth_pct >= 9.0
        or (mean_rgb_diff_pct >= 18.0 and max_patch_diff_pct >= 28.0)
        or stress_score >= 28.0
    ):
        outcome = OUTCOME_SIGNIFICANT_CHANGE
    elif (
        lesion_growth_pct >= 3.0
        or mean_rgb_diff_pct >= 7.5
        or max_patch_diff_pct >= 14.0
        or green_delta_pct <= -4.5
        or texture_diff_pct >= 16.0
        or stress_score >= 11.5
    ):
        outcome = OUTCOME_EARLY_STRESS
    else:
        outcome = OUTCOME_NO_MAJOR_CHANGE

    changes_en = [
        f"Green foliage area shift: {green_delta_pct:+.1f}% (Excess Green index shift: {exg_shift:+.1f})",
        f"Yellow chlorosis patch shift: {yellow_delta_pct:+.1f}% | Brown/dark spot shift: {brown_delta_pct:+.1f}% | Pale/white shift: {pale_delta_pct:+.1f}%",
        f"Leaf surface texture/edge change: {texture_diff_pct:.1f}% (overall RGB diff: {mean_rgb_diff_pct:.1f}%, peak patch diff: {max_patch_diff_pct:.1f}%)",
    ]
    changes_kn = [
        f"ಹಸಿರು ಎಲೆ ಪ್ರದೇಶದ ಬದಲಾವಣೆ: {green_delta_pct:+.1f}% (ಹಸಿರು ಸೂಚ್ಯಂಕ ವ್ಯತ್ಯಾಸ: {exg_shift:+.1f})",
        f"ಹಳದಿ ಬಣ್ಣದ ಬದಲಾವಣೆ: {yellow_delta_pct:+.1f}% | ಕಂದು ಚುಕ್ಕೆ ಬದಲಾವಣೆ: {brown_delta_pct:+.1f}% | ಬಿಳಿ/ಮಸುಕು ಬದಲಾವಣೆ: {pale_delta_pct:+.1f}%",
        f"ಎಲೆ ಮೇಲ್ಮೈ ವಿನ್ಯಾಸ ವ್ಯತ್ಯಾಸ: {texture_diff_pct:.1f}% (ಒಟ್ಟು RGB ವ್ಯತ್ಯಾಸ: {mean_rgb_diff_pct:.1f}%, ಗರಿಷ್ಠ ಭಾಗದ ವ್ಯತ್ಯಾಸ: {max_patch_diff_pct:.1f}%)",
    ]

    heatmap_png = _build_change_heatmap_png(arr1, arr2)
    guidance = _bilingual_guidance_for_outcome(outcome, metrics)

    return {
        "outcome": outcome,
        "is_assessable": True,
        "stress_score": round(stress_score, 1),
        "plant_label": plant_label.strip(),
        "date1_label": date1_label,
        "date2_label": date2_label,
        "file1_name": file1_name,
        "file2_name": file2_name,
        "metrics": metrics,
        "visual_changes_en": changes_en,
        "visual_changes_kn": changes_kn,
        "heatmap_png_bytes": heatmap_png,
        "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        **guidance,
    }
