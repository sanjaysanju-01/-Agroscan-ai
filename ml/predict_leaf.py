import json
import sys
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
from PIL import Image, ImageOps
from torchvision import models, transforms


def build_resnet34_plantdisease(num_classes: int = 39) -> nn.Module:
    model = models.resnet34(weights=None)
    in_features = model.fc.in_features
    model.fc = nn.Sequential(
        nn.Dropout(0.3),
        nn.Linear(in_features, num_classes),
    )
    return model


def compute_sharpness_score(rgb_img: Image.Image) -> float:
    gray = np.asarray(rgb_img.resize((224, 224)).convert("L"), dtype=np.float32)
    dx = np.diff(gray, axis=1)
    dy = np.diff(gray, axis=0)
    return float((np.mean(dx * dx) + np.mean(dy * dy)) / 2.0)


def _dilate_mask(mask: np.ndarray, radius: int = 8) -> np.ndarray:
    h, w = mask.shape
    out = mask.copy()
    # Fast separable box dilation using shifted slices
    horiz = mask.copy()
    for shift in range(1, radius + 1):
        horiz[:, shift:] |= mask[:, :-shift]
        horiz[:, :-shift] |= mask[:, shift:]
    out = horiz.copy()
    for shift in range(1, radius + 1):
        out[shift:, :] |= horiz[:-shift, :]
        out[:-shift, :] |= horiz[shift:, :]
    return out


def compute_lesion_metrics(rgb_img: Image.Image) -> tuple[dict, tuple[int, int, int, int] | None]:
    orig_w, orig_h = rgb_img.size
    small = np.asarray(rgb_img.resize((128, 128)), dtype=np.float32)
    r = small[:, :, 0]
    g = small[:, :, 1]
    b = small[:, :, 2]

    max_c = np.maximum(np.maximum(r, g), b)
    min_c = np.minimum(np.minimum(r, g), b)
    delta = max_c - min_c
    lum = 0.299 * r + 0.587 * g + 0.114 * b

    green_mask = (g >= r * 0.96) & (g >= b * 1.06) & (delta >= 12.0) & (lum >= 25.0) & (lum <= 232.0)
    green_count = int(np.sum(green_mask))

    if green_count < 40:
        return {
            "brownLesionRatio": 0.0,
            "yellowChlorosisRatio": 0.0,
            "whitePowderyRatio": 0.0,
            "overallLesionRatio": 0.0,
        }, None

    # Interior leaf enclosure: pixels surrounded by green leaf horizontally & vertically
    # (prevents surrounding soil/wood background from being misread as brown leaf lesions)
    from_left = np.maximum.accumulate(green_mask, axis=1)
    from_right = np.maximum.accumulate(green_mask[:, ::-1], axis=1)[:, ::-1]
    from_top = np.maximum.accumulate(green_mask, axis=0)
    from_bottom = np.maximum.accumulate(green_mask[::-1, :], axis=0)[::-1, :]
    leaf_interior = (from_left & from_right) & (from_top & from_bottom)
    leaf_interior_near = leaf_interior | _dilate_mask(green_mask, radius=2)

    # Brown / reddish-brown / dark necrotic spots strictly inside leaf blade or tight margin
    brown_mask = (
        leaf_interior_near
        & (~green_mask)
        & (r >= g * 1.03)
        & (r >= b * 1.12)
        & (lum >= 20.0)
        & (lum <= 178.0)
        & (delta >= 12.0)
    )
    # Tight dark necrotic flecks surrounded closely by green leaf tissue
    dark_spot_mask = (
        leaf_interior
        & _dilate_mask(green_mask, radius=3)
        & (~green_mask)
        & (lum >= 14.0)
        & (lum < 58.0)
    )
    lesion_brown = brown_mask | dark_spot_mask

    # Yellow / chlorotic halos inside leaf tissue
    yellow_mask = (
        leaf_interior_near
        & (~green_mask)
        & (~lesion_brown)
        & (r >= 105.0)
        & (g >= 98.0)
        & (b < np.minimum(r, g) * 0.72)
        & ((r - b) >= 34.0)
    )

    # Chalky / gray-white powdery mildew patches inside the leaf
    white_mask = (
        leaf_interior
        & (~green_mask)
        & (lum >= 120.0)
        & (delta <= 32.0)
    )

    leaf_union = green_mask | lesion_brown | yellow_mask | white_mask
    leaf_total = max(1, int(np.sum(leaf_union)))

    brown_ratio = float(np.sum(lesion_brown)) / leaf_total
    yellow_ratio = float(np.sum(yellow_mask)) / leaf_total
    white_ratio = float(np.sum(white_mask)) / leaf_total
    overall_ratio = min(1.0, brown_ratio + yellow_ratio * 0.7 + white_ratio)

    ys, xs = np.where(leaf_union)
    crop_box = None
    if len(xs) > 0 and len(ys) > 0:
        pad = 6
        x1 = max(0, int((int(xs.min()) - pad) * orig_w / 128.0))
        y1 = max(0, int((int(ys.min()) - pad) * orig_h / 128.0))
        x2 = min(orig_w, int((int(xs.max()) + pad + 1) * orig_w / 128.0))
        y2 = min(orig_h, int((int(ys.max()) + pad + 1) * orig_h / 128.0))
        if (x2 - x1) >= max(24, orig_w * 0.2) and (y2 - y1) >= max(24, orig_h * 0.2):
            crop_box = (x1, y1, x2, y2)

    return {
        "brownLesionRatio": round(brown_ratio, 3),
        "yellowChlorosisRatio": round(yellow_ratio, 3),
        "whitePowderyRatio": round(white_ratio, 3),
        "overallLesionRatio": round(overall_ratio, 3),
    }, crop_box


def compute_stress_fingerprint(
    rgb_img: Image.Image,
    quality_metrics: dict,
    sharpness: float,
) -> dict:
    """
    Computes the experimental AgroSignal AI Plant Stress Fingerprint (v1.0).
    Keeps image quality metrics separated from stress feature ratios and uses None
    whenever an indicator or photo cannot be measured reliably.
    """
    mean_lum = float(quality_metrics.get("meanLuminance", 120.0))
    foliage_ratio = float(quality_metrics.get("foliageRatio", 0.0))
    flat_ui = float(quality_metrics.get("flatUiRatio", 0.0))
    grid_lines = int(quality_metrics.get("gridLineCount", 0))

    lighting_status = (
        "too_dark" if mean_lum < 28.0 else "too_bright" if mean_lum > 238.0 else "acceptable"
    )
    blur_score = round(float(sharpness), 2)
    likely_ui = (grid_lines >= 2 and foliage_ratio < 0.72) or (flat_ui > 0.72 and foliage_ratio < 0.06)
    leaf_detected = bool(foliage_ratio >= 0.08 and not likely_ui)

    def _unavailable(reason: str) -> dict:
        return {
            "featureVersion": "1.0",
            "status": "unavailable",
            "reason": reason,
            "features": {
                "greenRatio": None,
                "yellowRatio": None,
                "brownRatio": None,
                "lesionAreaRatio": None,
                "leafAreaRatio": None,
                "textureVariation": None,
                "edgeIrregularity": None,
            },
            "quality": {
                "leafDetected": leaf_detected,
                "blurScore": blur_score,
                "lightingStatus": lighting_status,
            },
        }

    if not leaf_detected:
        return _unavailable("no_leaf_detected")
    if lighting_status != "acceptable":
        return _unavailable("poor_lighting")
    if blur_score < 14.0:
        return _unavailable("blurry_photo")

    small = np.asarray(rgb_img.resize((128, 128)), dtype=np.float32)
    r, g, b = small[:, :, 0], small[:, :, 1], small[:, :, 2]
    max_c = np.maximum(np.maximum(r, g), b)
    min_c = np.minimum(np.minimum(r, g), b)
    delta = max_c - min_c
    lum = 0.299 * r + 0.587 * g + 0.114 * b

    green_mask = (g >= r * 0.96) & (g >= b * 1.06) & (delta >= 12.0) & (lum >= 22.0) & (lum <= 236.0)
    if int(np.sum(green_mask)) < int(128 * 128 * 0.025):
        return _unavailable("no_leaf_detected")

    from_left = np.maximum.accumulate(green_mask, axis=1)
    from_right = np.maximum.accumulate(green_mask[:, ::-1], axis=1)[:, ::-1]
    from_top = np.maximum.accumulate(green_mask, axis=0)
    from_bottom = np.maximum.accumulate(green_mask[::-1, :], axis=0)[::-1, :]
    leaf_interior = (from_left & from_right) & (from_top & from_bottom)
    leaf_enclosed = leaf_interior | _dilate_mask(green_mask, radius=2)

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
    white_mask = leaf_interior & (~green_mask) & (~brown_mask) & (~yellow_mask) & (lum >= 120.0) & (delta <= 32.0)

    leaf_mask = green_mask | brown_mask | yellow_mask | white_mask
    leaf_total = int(np.sum(leaf_mask))
    if leaf_total < int(128 * 128 * 0.04):
        return _unavailable("no_leaf_detected")

    # Texture variation inside detected leaf pixels
    gx = np.abs(lum[1:-1, 2:] - lum[1:-1, :-2])
    gy = np.abs(lum[2:, 1:-1] - lum[:-2, 1:-1])
    grad_mag = 0.5 * (gx + gy)
    interior_grads = grad_mag[leaf_mask[1:-1, 1:-1]]
    tex_var = round(min(1.0, max(0.0, float(np.std(interior_grads)) / 28.0)), 3) if interior_grads.size > 0 else 0.0

    # Edge irregularity only when leaf covers >= 120 px and doesn't saturate frame borders
    border_leaf = (
        int(np.sum(leaf_mask[0, :]))
        + int(np.sum(leaf_mask[-1, :]))
        + int(np.sum(leaf_mask[1:-1, 0]))
        + int(np.sum(leaf_mask[1:-1, -1]))
    )
    border_coverage = border_leaf / float(2 * 128 + 2 * 126)
    inner_mask = leaf_mask[1:-1, 1:-1]
    perim_mask = inner_mask & (
        (~leaf_mask[1:-1, :-2]) | (~leaf_mask[1:-1, 2:]) | (~leaf_mask[:-2, 1:-1]) | (~leaf_mask[2:, 1:-1])
    )
    perimeter = int(np.sum(perim_mask))
    edge_irregularity = None
    if leaf_total >= 120 and border_coverage < 0.50 and perimeter > 0:
        circle_perim = 2.0 * float(np.sqrt(np.pi * leaf_total))
        iso_ratio = perimeter / max(1.0, circle_perim)
        edge_irregularity = round(min(1.0, max(0.0, (iso_ratio - 1.0) / 3.5)), 3)

    green_r = round(float(np.sum(green_mask)) / leaf_total, 3)
    yellow_r = round(float(np.sum(yellow_mask)) / leaf_total, 3)
    brown_r = round(float(np.sum(brown_mask)) / leaf_total, 3)
    white_r = float(np.sum(white_mask)) / leaf_total
    lesion_r = round(min(1.0, brown_r + yellow_r * 0.7 + white_r), 3)
    leaf_area_r = round(min(1.0, leaf_total / float(128 * 128)), 3)

    return {
        "featureVersion": "1.0",
        "status": "available",
        "reason": "",
        "features": {
            "greenRatio": green_r,
            "yellowRatio": yellow_r,
            "brownRatio": brown_r,
            "lesionAreaRatio": lesion_r,
            "leafAreaRatio": leaf_area_r,
            "textureVariation": tex_var,
            "edgeIrregularity": edge_irregularity,
        },
        "quality": {
            "leafDetected": True,
            "blurScore": blur_score,
            "lightingStatus": lighting_status,
        },
    }


def compute_quality_metrics(rgb_img: Image.Image) -> dict:
    orig_w, orig_h = rgb_img.size
    small = np.asarray(rgb_img.resize((128, 128)), dtype=np.float32)
    r = small[:, :, 0]
    g = small[:, :, 1]
    b = small[:, :, 2]

    max_c = np.maximum(np.maximum(r, g), b)
    min_c = np.minimum(np.minimum(r, g), b)
    delta = max_c - min_c
    lum = 0.299 * r + 0.587 * g + 0.114 * b

    non_extreme = (lum >= 18.0) & (lum <= 246.0) & (delta >= 12.0)
    green_mask = non_extreme & (g >= r * 0.94) & (g >= b * 1.06) & (delta >= 14.0)
    yellow_green_mask = non_extreme & (g >= 55.0) & (r >= 55.0) & (b < np.minimum(r, g) * 0.85) & (delta >= 22.0)
    earthy_leaf_mask = non_extreme & (r > g) & (g >= b) & (lum >= 30.0) & (lum <= 185.0) & (delta >= 18.0) & ((r - b) >= 18.0)
    foliage_mask = green_mask | yellow_green_mask | earthy_leaf_mask

    foliage_ratio = float(np.mean(foliage_mask))
    green_ratio = float(np.mean(green_mask))
    center_foliage_ratio = float(np.mean(foliage_mask[25:103, 25:103]))
    mean_luminance = float(np.mean(lum))

    # Flat UI regions & axis-aligned grid/collage dividers
    horiz_diff = np.sum(np.abs(np.diff(small, axis=1)), axis=2)
    vert_diff = np.sum(np.abs(np.diff(small, axis=0)), axis=2)
    flat_ui_ratio = float(np.mean(horiz_diff <= 3.0))

    row_flat = np.mean(horiz_diff <= 3.0, axis=1)
    row_lum = np.mean(lum, axis=1)
    grid_lines = 0
    in_band = False
    for y in range(3, 125):
        is_flat_row = row_flat[y] > 0.94 and (abs(row_lum[y] - row_lum[y - 2]) > 14 or abs(row_lum[y] - row_lum[y + 2]) > 14)
        if is_flat_row and not in_band:
            grid_lines += 1
            in_band = True
        elif not is_flat_row:
            in_band = False

    col_flat = np.mean(vert_diff <= 3.0, axis=0)
    col_lum = np.mean(lum, axis=0)
    in_band = False
    for x in range(3, 125):
        is_flat_col = col_flat[x] > 0.94 and (abs(col_lum[x] - col_lum[x - 2]) > 14 or abs(col_lum[x] - col_lum[x + 2]) > 14)
        if is_flat_col and not in_band:
            grid_lines += 1
            in_band = True
        elif not is_flat_col:
            in_band = False

    return {
        "width": int(orig_w),
        "height": int(orig_h),
        "foliageRatio": round(foliage_ratio, 3),
        "greenRatio": round(green_ratio, 3),
        "centerFoliageRatio": round(center_foliage_ratio, 3),
        "flatUiRatio": round(flat_ui_ratio, 3),
        "gridLineCount": int(grid_lines),
        "meanLuminance": round(mean_luminance, 1),
    }


def load_model_and_classes(root_dir: Path):
    model_path = root_dir / "models" / "best_resnet34_plantdisease.pth"
    class_map_path = (
        root_dir
        / "data"
        / "kaggle"
        / "raw"
        / "aliaskarakimbekov__plant-disease-bot-files"
        / "class_mapping.json"
    )

    if not model_path.is_file():
        raise FileNotFoundError("Kaggle ResNet-34 model file not found.")
    if not class_map_path.is_file():
        raise FileNotFoundError("PlantVillage class_mapping.json not found.")

    class_names = json.loads(class_map_path.read_text(encoding="utf-8"))
    model = build_resnet34_plantdisease(num_classes=len(class_names))
    state_dict = torch.load(model_path, map_location="cpu", weights_only=True)
    model.load_state_dict(state_dict)
    model.eval()
    return model, class_names


_TRANSFORM = transforms.Compose(
    [
        transforms.Resize((224, 224)),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    ]
)


def center_crop_fraction(rgb: Image.Image, fraction: float = 0.78) -> Image.Image:
    w, h = rgb.size
    cw = max(1, int(w * fraction))
    ch = max(1, int(h * fraction))
    left = (w - cw) // 2
    top = (h - ch) // 2
    return rgb.crop((left, top, left + cw, top + ch))


def predict_image(model: nn.Module, class_names: list[str], image_path: Path) -> dict:
    with Image.open(image_path) as img:
        rgb = img.convert("RGB")
        sharpness = compute_sharpness_score(rgb)
        quality_metrics = compute_quality_metrics(rgb)
        lesion_metrics, leaf_crop_box = compute_lesion_metrics(rgb)
        stress_fingerprint = compute_stress_fingerprint(rgb, quality_metrics, sharpness)
        zoom = center_crop_fraction(rgb, 0.78)
        zoom_flip = ImageOps.mirror(zoom)
        focused = rgb.crop(leaf_crop_box) if leaf_crop_box else center_crop_fraction(rgb, 0.62)
        batch = torch.stack(
            [_TRANSFORM(rgb), _TRANSFORM(zoom), _TRANSFORM(zoom_flip), _TRANSFORM(focused)],
            dim=0,
        )

    view_weights = torch.tensor([0.22, 0.30, 0.22, 0.26], dtype=torch.float32).unsqueeze(1)
    with torch.no_grad():
        logits = model(batch)
        probs = (torch.softmax(logits, dim=1) * view_weights).sum(dim=0)

    bg_idx = class_names.index("Background_without_leaves") if "Background_without_leaves" in class_names else -1
    bg_prob = round(float(probs[bg_idx]) * 100.0, 1) if bg_idx >= 0 else 0.0

    # Rank leaf classes separately so natural garden backgrounds don't suppress real leaf matches
    leaf_probs = probs.clone()
    if bg_idx >= 0:
        leaf_probs[bg_idx] = -1.0

    top_probs, top_indices = torch.topk(leaf_probs, k=min(5, len(class_names)))
    predictions = [
        {
            "rawClass": class_names[int(idx)],
            "probability": round(float(prob) * 100.0, 1),
        }
        for prob, idx in zip(top_probs, top_indices)
        if float(prob) >= 0.0
    ]

    diseased_mask = torch.tensor(
        [
            0.0 if (i == bg_idx or class_names[i].lower().endswith("___healthy")) else 1.0
            for i in range(len(class_names))
        ],
        dtype=torch.float32,
    )
    healthy_mask = torch.tensor(
        [
            1.0 if class_names[i].lower().endswith("___healthy") else 0.0
            for i in range(len(class_names))
        ],
        dtype=torch.float32,
    )
    diseased_prob_sum = round(float((probs * diseased_mask).sum()) * 100.0, 1)
    healthy_prob_sum = round(float((probs * healthy_mask).sum()) * 100.0, 1)

    diseased_only = probs.clone()
    for i, name in enumerate(class_names):
        if i == bg_idx or name.lower().endswith("___healthy"):
            diseased_only[i] = -1.0
    d_probs, d_indices = torch.topk(diseased_only, k=min(4, len(class_names)))
    top_diseased_predictions = [
        {
            "rawClass": class_names[int(idx)],
            "probability": round(float(prob) * 100.0, 1),
        }
        for prob, idx in zip(d_probs, d_indices)
        if float(prob) >= 0.0
    ]

    return {
        "predictions": predictions,
        "topDiseasedPredictions": top_diseased_predictions,
        "diseasedProbabilitySum": diseased_prob_sum,
        "healthyProbabilitySum": healthy_prob_sum,
        "backgroundProbability": bg_prob,
        "sharpness": round(sharpness, 2),
        "qualityMetrics": quality_metrics,
        "lesionMetrics": lesion_metrics,
        "stressFingerprint": stress_fingerprint,
    }


def main() -> int:
    if len(sys.argv) < 2:
        print(json.dumps({"error": "Usage: predict_leaf.py <image_path>"}))
        return 1

    image_path = Path(sys.argv[1])
    if not image_path.is_file():
        print(json.dumps({"error": f"Image file not found: {image_path}"}))
        return 1

    root_dir = Path(__file__).resolve().parent.parent
    try:
        model, class_names = load_model_and_classes(root_dir)
    except FileNotFoundError as exc:
        print(json.dumps({"error": str(exc)}))
        return 2

    result = predict_image(model, class_names, image_path)
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
