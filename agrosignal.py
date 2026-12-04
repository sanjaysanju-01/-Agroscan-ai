"""
AgroSignal AI – Plant Stress Fingerprint
========================================
An independent Python module integrated into AgroScan AI that converts a plant leaf
photograph into a consistent, normalised 6-feature numerical fingerprint vector
(values strictly between 0.0 and 1.0), compares observations of the same plant across
dates, and stores records locally in SQLite.

Honesty & Method Limits:
- Measures VISIBLE RGB/HSV colour, spot, texture, and boundary patterns only.
- Values are sensitive to sunlight, shadows, camera white balance, viewing angle,
  and background clutter.
- Do NOT interpret these metrics as confirmed physiological lab measurements or a
  confirmed disease diagnosis.
"""

from __future__ import annotations

import io
import json
import math
import sqlite3
from contextlib import closing
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError

try:
    import cv2  # type: ignore
except ImportError:
    cv2 = None


ROOT_DIR = Path(__file__).resolve().parent
DEFAULT_DB_PATH = ROOT_DIR / "data" / "agrosignal_history.db"
ANALYSIS_SIZE = (224, 224)
MIN_IMAGE_DIM = 80

FEATURE_VERSION = "1.0"
FEATURE_NAMES = [
    "yellow_ratio",
    "brown_ratio",
    "spot_coverage",
    "texture_variation",
    "edge_irregularity",
    "colour_variation",
]

FEATURE_META: dict[str, dict[str, str]] = {
    "yellow_ratio": {
        "label_en": "Yellow colour proportion",
        "label_kn": "ಹಳದಿ ಬಣ್ಣದ ಪ್ರಮಾಣ",
        "desc_en": "Share of detected leaf area showing yellow tones (can reflect yellowing leaves or warm sunlight).",
        "desc_kn": "ಎಲೆಯ ಪ್ರದೇಶದಲ್ಲಿ ಕಾಣುವ ಹಳದಿ ಬಣ್ಣದ ಪಾಲು (ಎಲೆ ಹಳದಿಯಾಗುವಿಕೆ ಅಥವಾ ಬಿಸಿಲಿನಿಂದ ಬದಲಾಗಬಹುದು).",
    },
    "brown_ratio": {
        "label_en": "Brown colour proportion",
        "label_kn": "ಕಂದು ಬಣ್ಣದ ಪ್ರಮಾಣ",
        "desc_en": "Share of detected leaf area showing brown or darkened dry tissue tones.",
        "desc_kn": "ಎಲೆಯಲ್ಲಿ ಕಂಡುಬರುವ ಕಂದು ಅಥವಾ ಒಣಗಿದ ಭಾಗಗಳ ಪಾಲು.",
    },
    "spot_coverage": {
        "label_en": "Visible spot coverage",
        "label_kn": "ಗೋಚರ ಚುಕ್ಕೆಗಳ ವ್ಯಾಪ್ತಿ",
        "desc_en": "Combined proportion of spots, halos, or pale patches inside the leaf area.",
        "desc_kn": "ಎಲೆಯೊಳಗೆ ಕಾಣುವ ಚುಕ್ಕೆಗಳು, ಹಳದಿ ಅಂಚುಗಳು ಅಥವಾ ಬಿಳಿ ಮಚ್ಚೆಗಳ ಒಟ್ಟು ಪಾಲು.",
    },
    "texture_variation": {
        "label_en": "Texture variation",
        "label_kn": "ಮೇಲ್ಮೈ ವಿನ್ಯಾಸ ವ್ಯತ್ಯಾಸ",
        "desc_en": "How uneven or bumpy the leaf surface looks based on pixel gradient contrast.",
        "desc_kn": "ಎಲೆಯ ಮೇಲ್ಮೈ ಎಷ್ಟು ಅಸಮವಾಗಿದೆ ಅಥವಾ ಮಚ್ಚೆಗಳಿಂದ ಕೂಡಿದೆ ಎಂಬುದರ ಸೂಚ್ಯಂಕ.",
    },
    "edge_irregularity": {
        "label_en": "Leaf-edge irregularity",
        "label_kn": "ಎಲೆ ಅಂಚಿನ ಅಸಮತೋಲನ",
        "desc_en": "Complexity of the leaf outline shape relative to a smooth oval boundary.",
        "desc_kn": "ನಯವಾದ ಎಲೆ ಆಕಾರಕ್ಕೆ ಹೋಲಿಸಿದರೆ ಎಲೆಯ ಅಂಚಿನ ಆಕಾರದಲ್ಲಿನ ವ್ಯತ್ಯಾಸ.",
    },
    "colour_variation": {
        "label_en": "Colour variation",
        "label_kn": "ಬಣ್ಣದ ವೈವಿಧ್ಯತೆ",
        "desc_en": "Spread of colour hues and brightness across the detected leaf surface.",
        "desc_kn": "ಎಲೆಯ ಮೇಲ್ಮೈಯಲ್ಲಿ ಕಾಣುವ ಬಣ್ಣದ ಏರಿಳಿತ ಮತ್ತು ವ್ಯತ್ಯಾಸ.",
    },
}

CATEGORY_SIMILAR = "Similar visible pattern"
CATEGORY_CHANGED = "Visible pattern changed"
CATEGORY_NEEDS_CHECK = "Image needs another inspection"
CATEGORY_IMPROVED = CATEGORY_CHANGED

CATEGORY_TRANSLATIONS_KN = {
    CATEGORY_SIMILAR: "ಒಂದೇ ರೀತಿಯ ದೃಶ್ಯ ಮಾದರಿ (Similar visible pattern)",
    CATEGORY_CHANGED: "ದೃಶ್ಯ ಮಾದರಿ ಬದಲಾಗಿದೆ (Visible pattern changed)",
    CATEGORY_NEEDS_CHECK: "ಚಿತ್ರಕ್ಕೆ ಮತ್ತೊಂದು ಪರಿಶೀಲನೆ ಅಗತ್ಯವಿದೆ (Image needs another inspection)",
}


def _clamp01(value: float) -> float:
    return float(max(0.0, min(1.0, value)))


def _round_val(value: float) -> float:
    return round(_clamp01(value), 3)


def check_runtime_dependencies() -> dict[str, Any]:
    """Reports optional & core package availability safely without raising."""
    missing_optional = []
    if cv2 is None:
        missing_optional.append("opencv-python")
    return {
        "opencv_available": cv2 is not None,
        "numpy_available": True,
        "pillow_available": True,
        "missing_optional": missing_optional,
        "backend": "opencv+numpy" if cv2 is not None else "numpy+pillow",
    }


def _decode_image_input(image: bytes | str | Path | Image.Image | None) -> tuple[Image.Image | None, str | None]:
    """Loads bytes, file path, or PIL Image safely and converts to RGB."""
    if image is None:
        return None, "missing_image"

    try:
        if isinstance(image, Image.Image):
            rgb = ImageOps.exif_transpose(image).convert("RGB")
            rgb.load()
            return rgb, None

        if isinstance(image, (str, Path)):
            path = Path(image)
            if not path.is_file():
                return None, "invalid_image"
            raw_bytes = path.read_bytes()
        elif isinstance(image, (bytes, bytearray)):
            raw_bytes = bytes(image)
        else:
            return None, "invalid_image"

        if not raw_bytes:
            return None, "invalid_image"

        with Image.open(io.BytesIO(raw_bytes)) as img:
            fmt = (img.format or "").upper()
            if fmt and fmt not in {"JPEG", "JPG", "PNG", "WEBP", "BMP"}:
                return None, "invalid_format"
            rgb = ImageOps.exif_transpose(img).convert("RGB")
            rgb.load()
            return rgb, None
    except (UnidentifiedImageError, OSError, ValueError):
        return None, "invalid_image"


def _dilate_mask(mask: np.ndarray, radius: int = 2) -> np.ndarray:
    """Fast binary dilation using shifted NumPy slices (no external deps needed)."""
    horiz = mask.copy()
    for s in range(1, radius + 1):
        horiz[:, s:] |= mask[:, :-s]
        horiz[:, :-s] |= mask[:, s:]
    out = horiz.copy()
    for s in range(1, radius + 1):
        out[s:, :] |= horiz[:-s, :]
        out[:-s, :] |= horiz[s:, :]
    return out


def _empty_result(
    status: str,
    message_en: str,
    message_kn: str,
    quality: dict[str, Any] | None = None,
    deps: dict[str, Any] | None = None,
) -> dict[str, Any]:
    dep_info = deps or check_runtime_dependencies()
    return {
        "status": status,
        "message_en": message_en,
        "message_kn": message_kn,
        "feature_version": FEATURE_VERSION,
        "feature_names": list(FEATURE_NAMES),
        "features": {name: None for name in FEATURE_NAMES},
        "vector": [],
        "quality": quality
        or {
            "width": 0,
            "height": 0,
            "blur_score": 0.0,
            "mean_luminance": 0.0,
            "leaf_coverage": 0.0,
            "green_ratio": None,
            "leaf_detected": False,
            "lighting_status": "unknown",
            "usable": False,
        },
        "backend": dep_info["backend"],
        "dependency_notice": (
            "OpenCV (cv2) not installed; using built-in NumPy + Pillow image processing fallback."
            if not dep_info["opencv_available"]
            else ""
        ),
    }


def generate_stress_fingerprint(image: bytes | str | Path | Image.Image | None) -> dict[str, Any]:
    """
    Extracts 6 normalised visual leaf features (each in [0.0, 1.0]):
      1. yellow_ratio       - Yellow colour proportion within detected leaf
      2. brown_ratio        - Brown / dark tissue proportion within detected leaf
      3. spot_coverage      - Combined visible spot/chlorosis/powdery coverage
      4. texture_variation  - Surface gradient / texture spread inside leaf
      5. edge_irregularity  - Leaf boundary shape complexity vs. smooth oval
      6. colour_variation   - HSV/RGB spread across leaf pixels

    Uses OpenCV + NumPy when opencv-python is installed, or NumPy + Pillow
    processing automatically if cv2 is missing, never crashing AgroScan AI.
    """
    deps = check_runtime_dependencies()
    rgb_img, decode_err = _decode_image_input(image)
    if decode_err or rgb_img is None:
        return _empty_result(
            status="invalid_image",
            message_en="Could not read a valid leaf image file. Please upload a clear JPG, PNG, or WEBP leaf photo.",
            message_kn="ಮಾನ್ಯವಾದ ಎಲೆಯ ಚಿತ್ರವನ್ನು ಓದಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ. ದಯವಿಟ್ಟು ಸ್ಪಷ್ಟವಾದ JPG, PNG ಅಥವಾ WEBP ಫೋಟೋ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ.",
            deps=deps,
        )

    orig_w, orig_h = rgb_img.size
    if orig_w < MIN_IMAGE_DIM or orig_h < MIN_IMAGE_DIM:
        return _empty_result(
            status="blurry_or_dark",
            message_en=f"Image resolution is too small ({orig_w}×{orig_h} px). Capture a clearer close-up leaf photo.",
            message_kn=f"ಚಿತ್ರದ ಗಾತ್ರ ತುಂಬಾ ಚಿಕ್ಕದಿದೆ ({orig_w}×{orig_h} px). ದಯವಿಟ್ಟು ಹತ್ತಿರದ ಸ್ಪಷ್ಟ ಎಲೆಯ ಫೋಟೋ ತೆಗೆಯಿರಿ.",
            quality={"width": orig_w, "height": orig_h, "blur_score": 0.0, "mean_luminance": 0.0, "leaf_coverage": 0.0, "green_ratio": None, "leaf_detected": False, "lighting_status": "unknown", "usable": False},
            deps=deps,
        )

    resized = rgb_img.resize(ANALYSIS_SIZE, Image.Resampling.LANCZOS)
    rgb_arr = np.asarray(resized, dtype=np.uint8)
    r = rgb_arr[:, :, 0].astype(np.float32)
    g = rgb_arr[:, :, 1].astype(np.float32)
    b = rgb_arr[:, :, 2].astype(np.float32)

    lum = 0.299 * r + 0.587 * g + 0.114 * b
    mean_lum = float(np.mean(lum))

    # Sharpness / blur check (OpenCV Laplacian if available, otherwise NumPy discrete Laplacian)
    if cv2 is not None:
        gray_cv = cv2.cvtColor(rgb_arr, cv2.COLOR_RGB2GRAY)
        blur_score = float(cv2.Laplacian(gray_cv, cv2.CV_64F).var())
    else:
        lap = (
            -4.0 * lum[1:-1, 1:-1]
            + lum[:-2, 1:-1]
            + lum[2:, 1:-1]
            + lum[1:-1, :-2]
            + lum[1:-1, 2:]
        )
        blur_score = float(np.var(lap))

    # Detect green seed pixels & botanical foliage foreground vs background
    max_c = np.maximum(np.maximum(r, g), b)
    min_c = np.minimum(np.minimum(r, g), b)
    delta = max_c - min_c

    green_mask = (g >= r * 0.96) & (g >= b * 1.06) & (delta >= 12.0) & (lum >= 22.0) & (lum <= 238.0)

    # Flat UI/screenshot guard
    h_diff = np.sum(np.abs(np.diff(rgb_arr.astype(np.float32), axis=1)), axis=2)
    flat_ratio = float(np.mean(h_diff <= 3.0))

    green_cov = float(np.mean(green_mask))
    lighting_ok = 26.0 <= mean_lum <= 242.0
    quality_base = {
        "width": orig_w,
        "height": orig_h,
        "blur_score": round(blur_score, 2),
        "mean_luminance": round(mean_lum, 1),
        "leaf_coverage": round(green_cov, 3),
        "green_ratio": None,
        "leaf_detected": False,
        "lighting_status": "acceptable" if lighting_ok else ("too_dark" if mean_lum < 26.0 else "overexposed"),
        "usable": False,
    }

    if mean_lum < 26.0 or mean_lum > 242.0:
        return _empty_result(
            status="blurry_or_dark",
            message_en="Photo is too dark or overexposed to measure leaf colour features reliably. Retake in natural daylight.",
            message_kn="ಫೋಟೋ ತುಂಬಾ ಕತ್ತಲೆಯಾಗಿದೆ ಅಥವಾ ಅತಿಯಾದ ಬೆಳಕಿನಿಂದ ಕೂಡಿದೆ. ಸಹಜ ಹಗಲು ಬೆಳಕಿನಲ್ಲಿ ಮತ್ತೆ ಫೋಟೋ ತೆಗೆಯಿರಿ.",
            quality=quality_base,
            deps=deps,
        )

    if green_cov < 0.035 or (flat_ratio > 0.72 and green_cov < 0.12):
        return _empty_result(
            status="unsuitable_background",
            message_en="Could not detect enough plant leaf tissue clearly (unsuitable background or non-leaf image). Frame 1–2 leaves closely against a simple background.",
            message_kn="ಚಿತ್ರದಲ್ಲಿ ಎಲೆ ಸ್ಪಷ್ಟವಾಗಿ ಪತ್ತೆಯಾಗಲಿಲ್ಲ (ಸೂಕ್ತವಲ್ಲದ ಹಿನ್ನೆಲೆ ಅಥವಾ ಎಲೆಯಲ್ಲದ ಚಿತ್ರ). 1–2 ಎಲೆಗಳನ್ನು ಹತ್ತಿರದಿಂದ ತೋರಿಸಿ.",
            quality=quality_base,
            deps=deps,
        )

    if blur_score < 14.0:
        return _empty_result(
            status="blurry_or_dark",
            message_en="Photo appears too blurry to measure leaf spots and surface texture. Hold steady and focus on the leaf.",
            message_kn="ಚಿತ್ರವು ಮಸುಕಾಗಿದೆ — ಎಲೆಯ ಮೇಲ್ಮೈ ವಿನ್ಯಾಸ ಮತ್ತು ಚುಕ್ಕೆಗಳನ್ನು ಅಳೆಯಲು ಸ್ಪಷ್ಟ ಫೋಟೋ ತೆಗೆಯಿರಿ.",
            quality=quality_base,
            deps=deps,
        )

    # Interior leaf enclosure to isolate leaf spots from background soil/table
    from_left = np.maximum.accumulate(green_mask, axis=1)
    from_right = np.maximum.accumulate(green_mask[:, ::-1], axis=1)[:, ::-1]
    from_top = np.maximum.accumulate(green_mask, axis=0)
    from_bottom = np.maximum.accumulate(green_mask[::-1, :], axis=0)[::-1, :]
    leaf_interior = (from_left & from_right) & (from_top & from_bottom)
    leaf_enclosed = leaf_interior | _dilate_mask(green_mask, radius=3)

    # Yellow classified cleanly before brown so bright chlorosis isn't counted as brown
    yellow_mask = (
        leaf_enclosed
        & (~green_mask)
        & (r >= 105.0)
        & (g >= 98.0)
        & (g >= r * 0.78)
        & (lum >= 105.0)
        & (b < np.minimum(r, g) * 0.72)
        & ((r - b) >= 34.0)
    )
    brown_mask = leaf_enclosed & (~green_mask) & (~yellow_mask) & (
        ((r >= g * 1.03) & (r >= b * 1.12) & (lum >= 20.0) & (lum <= 178.0) & (delta >= 12.0))
        | (leaf_interior & (lum >= 14.0) & (lum < 58.0))
    )
    white_mask = leaf_interior & (~green_mask) & (~yellow_mask) & (~brown_mask) & (lum >= 120.0) & (delta <= 32.0)

    leaf_mask = green_mask | yellow_mask | brown_mask | white_mask
    leaf_total = int(np.sum(leaf_mask))
    leaf_cov = float(leaf_total / float(ANALYSIS_SIZE[0] * ANALYSIS_SIZE[1]))

    if leaf_total < 150 or leaf_cov < 0.05:
        return _empty_result(
            status="unsuitable_background",
            message_en="Detected leaf region is too small relative to the background. Move closer so 1–2 leaves fill most of the photo.",
            message_kn="ಹಿನ್ನೆಲೆಗೆ ಹೋಲಿಸಿದರೆ ಎಲೆಯ ಭಾಗ ತುಂಬಾ ಚಿಕ್ಕದಾಗಿದೆ. ಎಲೆ ಫ್ರೇಮ್ ತುಂಬುವಂತೆ ಹತ್ತಿರದಿಂದ ಫೋಟೋ ತೆಗೆಯಿರಿ.",
            quality={**quality_base, "leaf_coverage": round(leaf_cov, 3)},
            deps=deps,
        )

    # 1. Yellow colour proportion & reference green ratio within detected leaf
    green_ratio = _round_val(float(np.sum(green_mask)) / leaf_total)
    yellow_ratio = _round_val(float(np.sum(yellow_mask)) / leaf_total)
    yellow_ratio = _round_val(float(np.sum(yellow_mask)) / leaf_total)

    # 2. Brown colour proportion
    brown_ratio = _round_val(float(np.sum(brown_mask)) / leaf_total)

    # 3. Visible spot coverage (brown lesions + yellow halos + pale patches inside leaf)
    white_frac = float(np.sum(white_mask)) / leaf_total
    spot_coverage = _round_val(brown_ratio + 0.7 * yellow_ratio + white_frac)

    # 4. Texture variation inside the leaf (gradient magnitude std-dev normalised to [0, 1])
    if cv2 is not None:
        gx = cv2.Sobel(lum, cv2.CV_32F, 1, 0, ksize=3)
        gy = cv2.Sobel(lum, cv2.CV_32F, 0, 1, ksize=3)
        grad_mag = np.sqrt(gx * gx + gy * gy) / 4.0
        leaf_grads = grad_mag[leaf_mask]
    else:
        gx = np.abs(lum[1:-1, 2:] - lum[1:-1, :-2])
        gy = np.abs(lum[2:, 1:-1] - lum[:-2, 1:-1])
        grad_mag = 0.5 * (gx + gy)
        leaf_grads = grad_mag[leaf_mask[1:-1, 1:-1]]
    texture_variation = _round_val(float(np.std(leaf_grads)) / 28.0) if leaf_grads.size > 0 else 0.0

    # 5. Leaf-edge irregularity (contour perimeter vs. smooth equivalent-circle perimeter)
    edge_irregularity = 0.0
    if cv2 is not None:
        contours, _ = cv2.findContours(leaf_mask.astype(np.uint8) * 255, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if contours:
            largest = max(contours, key=cv2.contourArea)
            area = float(cv2.contourArea(largest))
            perim = float(cv2.arcLength(largest, True))
            if area > 40.0 and perim > 0.0:
                iso_ratio = perim / (2.0 * math.sqrt(math.pi * area))
                edge_irregularity = _round_val((iso_ratio - 1.0) / 3.2)
    else:
        inner = leaf_mask[1:-1, 1:-1]
        perim_mask = inner & (
            (~leaf_mask[1:-1, :-2]) | (~leaf_mask[1:-1, 2:]) | (~leaf_mask[:-2, 1:-1]) | (~leaf_mask[2:, 1:-1])
        )
        perim_px = float(np.sum(perim_mask))
        if perim_px > 0.0:
            iso_ratio = perim_px / (2.0 * math.sqrt(math.pi * leaf_total))
            edge_irregularity = _round_val((iso_ratio - 1.0) / 3.2)

    # 6. Colour variation across leaf pixels (normalised multi-channel RGB+saturation spread)
    leaf_r = r[leaf_mask]
    leaf_g = g[leaf_mask]
    leaf_b = b[leaf_mask]
    channel_spread = (float(np.std(leaf_r)) + float(np.std(leaf_g)) + float(np.std(leaf_b))) / 3.0
    colour_variation = _round_val(channel_spread / 52.0)

    features = {
        "yellow_ratio": yellow_ratio,
        "brown_ratio": brown_ratio,
        "spot_coverage": spot_coverage,
        "texture_variation": texture_variation,
        "edge_irregularity": edge_irregularity,
        "colour_variation": colour_variation,
    }
    vector = [features[name] for name in FEATURE_NAMES]

    return {
        "status": "ok",
        "message_en": "Visual leaf stress fingerprint generated successfully (experimental indicators only).",
        "message_kn": "ಎಲೆಯ ದೃಶ್ಯ ಒತ್ತಡ ಫಿಂಗರ್‌ಪ್ರಿಂಟ್ ಯಶಸ್ವಿಯಾಗಿ ಸಿದ್ಧವಾಗಿದೆ (ಪ್ರಾಯೋಗಿಕ ಸೂಚಕಗಳು ಮಾತ್ರ).",
        "feature_version": FEATURE_VERSION,
        "feature_names": list(FEATURE_NAMES),
        "features": features,
        "vector": vector,
        "quality": {
            **quality_base,
            "leaf_coverage": round(leaf_cov, 3),
            "green_ratio": green_ratio,
            "leaf_detected": True,
            "lighting_status": "acceptable",
            "usable": True,
        },
        "backend": deps["backend"],
        "dependency_notice": (
            "OpenCV (cv2) not installed; calculated deterministically with NumPy + Pillow."
            if not deps["opencv_available"]
            else ""
        ),
    }


def compare_fingerprints(
    previous_fp: dict[str, Any],
    current_fp: dict[str, Any],
) -> dict[str, Any]:
    """
    Compares two valid fingerprints of the SAME plant taken on different dates.
    Categorises overall visual difference without overclaiming biological improvement/decline.
    """
    prev_feats = (previous_fp or {}).get("features") or {}
    curr_feats = (current_fp or {}).get("features") or {}

    if (previous_fp or {}).get("status") != "ok" or (current_fp or {}).get("status") != "ok":
        return {
            "comparable": False,
            "category": CATEGORY_NEEDS_CHECK,
            "category_kn": CATEGORY_TRANSLATIONS_KN[CATEGORY_NEEDS_CHECK],
            "deltas": {},
            "changed_features": [],
            "summary_en": "One or both images need a clearer close-up photo in natural daylight before comparing.",
            "summary_kn": "ಹೋಲಿಕೆ ಮಾಡುವ ಮೊದಲು ಒಂದು ಅಥವಾ ಎರಡೂ ಚಿತ್ರಗಳನ್ನು ಹಗಲು ಬೆಳಕಿನಲ್ಲಿ ಸ್ಪಷ್ಟವಾಗಿ ಮತ್ತೆ ತೆಗೆಯಬೇಕಾಗುತ್ತದೆ.",
            "caveat_en": "Do not judge plant health from unclear, dark, or non-leaf photos.",
            "caveat_kn": "ಅಸ್ಪಷ್ಟ ಅಥವಾ ಕತ್ತಲೆಯ ಫೋಟೋಗಳಿಂದ ಸಸ್ಯದ ಸ್ಥಿತಿಯನ್ನು ಅಳೆಯಬೇಡಿ.",
        }

    deltas: dict[str, float] = {}
    abs_diffs = []
    changed_features: list[dict[str, Any]] = []
    for name in FEATURE_NAMES:
        p_val = float(prev_feats.get(name) or 0.0)
        c_val = float(curr_feats.get(name) or 0.0)
        diff = round(c_val - p_val, 3)
        deltas[name] = diff
        abs_diffs.append(abs(diff))
        if abs(diff) >= 0.05:
            changed_features.append(
                {
                    "name": name,
                    "label_en": FEATURE_META[name]["label_en"],
                    "label_kn": FEATURE_META[name]["label_kn"],
                    "previous": round(p_val, 3),
                    "current": round(c_val, 3),
                    "delta": diff,
                    "direction_en": "increased" if diff > 0 else "decreased",
                    "direction_kn": "ಹೆಚ್ಚಾಗಿದೆ" if diff > 0 else "ಕಡಿಮೆಯಾಗಿದೆ",
                }
            )
    changed_features.sort(key=lambda item: abs(item["delta"]), reverse=True)

    mean_abs_diff = float(sum(abs_diffs) / max(1, len(abs_diffs)))
    max_abs_diff = float(max(abs_diffs) if abs_diffs else 0.0)
    spot_diff = deltas["spot_coverage"]
    brown_diff = deltas["brown_ratio"]
    yellow_diff = deltas["yellow_ratio"]

    if mean_abs_diff < 0.045 and max_abs_diff < 0.09:
        category = CATEGORY_SIMILAR
        summary_en = (
            "The visible leaf colours, spot coverage, and surface texture appear fairly consistent between the two dates."
        )
        summary_kn = (
            "ಎರಡು ದಿನಗಳ ಫೋಟೋಗಳಲ್ಲಿ ಎಲೆಯ ಬಣ್ಣ, ಚುಕ್ಕೆ ಪ್ರಮಾಣ ಮತ್ತು ಮೇಲ್ಮೈ ವಿನ್ಯಾಸ ಬಹುತೇಕ ಒಂದೇ ರೀತಿ ಕಾಣುತ್ತಿದೆ."
        )
    elif (
        max_abs_diff >= 0.14
        or abs(spot_diff) >= 0.08
        or abs(deltas["texture_variation"]) >= 0.12
        or (spot_diff <= -0.06 and (brown_diff <= -0.03 or yellow_diff <= -0.04))
    ):
        category = CATEGORY_CHANGED
        if spot_diff <= -0.06 and (brown_diff <= -0.03 or yellow_diff <= -0.04):
            summary_en = (
                "Visible spotting or yellowing is lower in the newer photo. Changed lighting, camera angle, or different leaves can also shift numbers—this does not prove recovery."
            )
            summary_kn = (
                "ಹೊಸ ಫೋಟೋದಲ್ಲಿ ಚುಕ್ಕೆ ಅಥವಾ ಹಳದಿ ಬಣ್ಣ ಕಡಿಮೆ ಕಾಣುತ್ತಿದೆ. ಬೆಳಕು ಅಥವಾ ಕ್ಯಾಮೆರಾ ಕೋನ ಬದಲಾದರೂ ಸಂಖ್ಯೆಗಳು ಬದಲಾಗಬಹುದು — ಇದು ಸಂಪೂರ್ಣ ಗುಣಮುಖದ ಖಚಿತ ಪುರಾವೆಯಲ್ಲ."
            )
        else:
            summary_en = (
                "Noticeable visible changes appeared between the earlier and newer leaf photos across colour, spot coverage, or texture—this does not prove disease progression on its own."
            )
            summary_kn = (
                "ಹಿಂದಿನ ಮತ್ತು ಇತ್ತೀಚಿನ ಎಲೆ ಫೋಟೋಗಳ ನಡುವೆ ಬಣ್ಣ, ಚುಕ್ಕೆ ವ್ಯಾಪ್ತಿ ಅಥವಾ ವಿನ್ಯಾಸದಲ್ಲಿ ದೃಶ್ಯ ಬದಲಾವಣೆ ಕಾಣಿಸಿದೆ — ಇದು ಸ್ವತಃ ರೋಗ ಉಲ್ಬಣದ ಖಚಿತ ಪುರಾವೆಯಲ್ಲ."
            )
    else:
        category = CATEGORY_NEEDS_CHECK
        summary_en = (
            "Small-to-moderate visual differences appeared that could come from sunlight, camera angle, or early leaf shifts—take another clear daylight photo for confirmation."
        )
        summary_kn = (
            "ಬಿಸಿಲು, ಕ್ಯಾಮೆರಾ ಕೋನ ಅಥವಾ ಆರಂಭಿಕ ಎಲೆ ಬದಲಾವಣೆಯಿಂದ ಸಣ್ಣ ವ್ಯತ್ಯಾಸ ಕಾಣಿಸಿದೆ — ಖಚಿತತೆಗಾಗಿ ಹಗಲು ಬೆಳಕಿನಲ್ಲಿ ಮತ್ತೊಂದು ಸ್ಪಷ್ಟ ಫೋಟೋ ತೆಗೆಯಿರಿ."
        )

    caveat_en = (
        "Reminder: Lighting conditions, shadows, camera white balance, leaf angle, and background can change fingerprint numbers even on the same leaf. Confirm serious crop concerns with an agriculture officer."
    )
    caveat_kn = (
        "ನೆನಪಿಡಿ: ಬೆಳಕು, ನೆರಳು, ಕ್ಯಾಮೆರಾ ಕೋನ ಮತ್ತು ಹಿನ್ನೆಲೆ ಬದಲಾದರೆ ಒಂದೇ ಎಲೆಯ ಅಂಕಗಳೂ ಬದಲಾಗಬಹುದು. ಗಂಭೀರ ಸಮಸ್ಯೆಗೆ ಕೃಷಿ ತಜ್ಞರ ಸಲಹೆ ಪಡೆಯಿರಿ."
    )

    return {
        "comparable": True,
        "category": category,
        "category_kn": CATEGORY_TRANSLATIONS_KN[category],
        "deltas": deltas,
        "changed_features": changed_features,
        "mean_abs_diff": round(mean_abs_diff, 3),
        "max_abs_diff": round(max_abs_diff, 3),
        "summary_en": summary_en,
        "summary_kn": summary_kn,
        "caveat_en": caveat_en,
        "caveat_kn": caveat_kn,
    }


def init_db(db_path: Path | str | None = None) -> tuple[bool, str]:
    """Creates SQLite database & stress_observations table safely."""
    target = Path(db_path) if db_path else DEFAULT_DB_PATH
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(target)) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS stress_observations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    plant_id TEXT NOT NULL,
                    crop_name TEXT DEFAULT '',
                    image_date TEXT NOT NULL,
                    file_name TEXT DEFAULT '',
                    fingerprint_json TEXT NOT NULL,
                    disease_prediction TEXT DEFAULT '',
                    feature_version TEXT NOT NULL DEFAULT '1.0',
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.commit()
        return True, ""
    except sqlite3.Error as exc:
        return False, f"SQLite initialization error: {exc}"


def save_observation(
    plant_id: str,
    crop_name: str,
    image_date: str | date,
    fingerprint_result: dict[str, Any],
    disease_prediction: str = "",
    file_name: str = "",
    db_path: Path | str | None = None,
) -> dict[str, Any]:
    """Persists a valid visual fingerprint observation into SQLite."""
    clean_plant_id = str(plant_id or "").strip()
    if not clean_plant_id:
        return {"ok": False, "error": "Plant identifier is required before saving."}

    if (fingerprint_result or {}).get("status") != "ok":
        return {"ok": False, "error": "Cannot save an observation without a valid visual fingerprint."}

    target = Path(db_path) if db_path else DEFAULT_DB_PATH
    ok, err = init_db(target)
    if not ok:
        return {"ok": False, "error": err}

    try:
        date_str = image_date.isoformat() if isinstance(image_date, date) else str(image_date or date.today().isoformat())
        payload_json = json.dumps(fingerprint_result["features"])
        now_iso = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with closing(sqlite3.connect(target)) as conn:
            cur = conn.execute(
                """
                INSERT INTO stress_observations
                (plant_id, crop_name, image_date, file_name, fingerprint_json, disease_prediction, feature_version, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    clean_plant_id,
                    str(crop_name or "").strip(),
                    date_str,
                    str(file_name or "").strip(),
                    payload_json,
                    str(disease_prediction or "").strip(),
                    str(fingerprint_result.get("feature_version") or FEATURE_VERSION),
                    now_iso,
                ),
            )
            conn.commit()
            return {"ok": True, "id": cur.lastrowid, "error": ""}
    except sqlite3.Error as exc:
        return {"ok": False, "error": f"Database save failed: {exc}"}


def list_observations(
    plant_id: str | None = None,
    limit: int = 50,
    db_path: Path | str | None = None,
) -> dict[str, Any]:
    """Fetches saved SQLite fingerprint records newest-first."""
    target = Path(db_path) if db_path else DEFAULT_DB_PATH
    ok, err = init_db(target)
    if not ok:
        return {"ok": False, "records": [], "error": err}

    try:
        with closing(sqlite3.connect(target)) as conn:
            conn.row_factory = sqlite3.Row
            if plant_id and plant_id.strip():
                rows = conn.execute(
                    """
                    SELECT * FROM stress_observations
                    WHERE LOWER(plant_id) = LOWER(?)
                    ORDER BY image_date DESC, id DESC
                    LIMIT ?
                    """,
                    (plant_id.strip(), int(limit)),
                ).fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT * FROM stress_observations
                    ORDER BY image_date DESC, id DESC
                    LIMIT ?
                    """,
                    (int(limit),),
                ).fetchall()

        records = []
        for row in rows:
            try:
                feats = json.loads(row["fingerprint_json"])
            except Exception:
                feats = {}
            records.append(
                {
                    "id": row["id"],
                    "plant_id": row["plant_id"],
                    "crop_name": row["crop_name"],
                    "image_date": row["image_date"],
                    "file_name": row["file_name"],
                    "features": feats,
                    "disease_prediction": row["disease_prediction"],
                    "feature_version": row["feature_version"],
                    "created_at": row["created_at"],
                }
            )
        return {"ok": True, "records": records, "error": ""}
    except sqlite3.Error as exc:
        return {"ok": False, "records": [], "error": f"Database read failed: {exc}"}


def delete_observation(obs_id: int, db_path: Path | str | None = None) -> dict[str, Any]:
    """Deletes a saved fingerprint observation safely by row ID."""
    target = Path(db_path) if db_path else DEFAULT_DB_PATH
    ok, err = init_db(target)
    if not ok:
        return {"ok": False, "error": err}
    try:
        with closing(sqlite3.connect(target)) as conn:
            conn.execute("DELETE FROM stress_observations WHERE id = ?", (int(obs_id),))
            conn.commit()
        return {"ok": True, "error": ""}
    except sqlite3.Error as exc:
        return {"ok": False, "error": f"Database delete failed: {exc}"}
