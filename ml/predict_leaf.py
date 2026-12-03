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
        zoom = center_crop_fraction(rgb, 0.78)
        zoom_flip = ImageOps.mirror(zoom)
        batch = torch.stack([_TRANSFORM(rgb), _TRANSFORM(zoom), _TRANSFORM(zoom_flip)], dim=0)

    view_weights = torch.tensor([0.30, 0.40, 0.30], dtype=torch.float32).unsqueeze(1)
    with torch.no_grad():
        logits = model(batch)
        probs = (torch.softmax(logits, dim=1) * view_weights).sum(dim=0)

    bg_idx = class_names.index("Background_without_leaves") if "Background_without_leaves" in class_names else -1
    bg_prob = round(float(probs[bg_idx]) * 100.0, 1) if bg_idx >= 0 else 0.0

    # Rank leaf classes separately so natural garden backgrounds don't suppress real leaf matches
    leaf_probs = probs.clone()
    if bg_idx >= 0:
        leaf_probs[bg_idx] = -1.0

    top_probs, top_indices = torch.topk(leaf_probs, k=min(4, len(class_names)))
    predictions = [
        {
            "rawClass": class_names[int(idx)],
            "probability": round(float(prob) * 100.0, 1),
        }
        for prob, idx in zip(top_probs, top_indices)
        if float(prob) >= 0.0
    ]

    return {
        "predictions": predictions,
        "backgroundProbability": bg_prob,
        "sharpness": round(sharpness, 2),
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
