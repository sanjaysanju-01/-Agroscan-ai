import json
import time
from datetime import datetime, timezone
from pathlib import Path

import torch
from PIL import Image
from torchvision import transforms

from predict_leaf import build_resnet34_plantdisease


def normalize_label(label: str) -> str:
    return "".join(ch for ch in label.lower() if ch.isalnum())


def main() -> int:
    start = time.time()
    root_dir = Path(__file__).resolve().parent.parent
    model_path = root_dir / "models" / "best_resnet34_plantdisease.pth"
    meta_path = root_dir / "models" / "model_metadata.json"
    eval_dir = root_dir / "data" / "kaggle" / "eval_plantvillage"
    class_map_path = (
        root_dir
        / "data"
        / "kaggle"
        / "raw"
        / "aliaskarakimbekov__plant-disease-bot-files"
        / "class_mapping.json"
    )

    class_names = json.loads(class_map_path.read_text(encoding="utf-8"))
    norm_to_idx = {normalize_label(c): idx for idx, c in enumerate(class_names)}

    model = build_resnet34_plantdisease(num_classes=len(class_names))
    state_dict = torch.load(model_path, map_location="cpu", weights_only=True)
    model.load_state_dict(state_dict)
    model.eval()

    transform = transforms.Compose(
        [
            transforms.Resize((224, 224)),
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
        ]
    )

    total = 0
    top1_correct = 0
    top3_correct = 0
    evaluated_classes = set()

    if eval_dir.is_dir():
        for cls_dir in sorted(d for d in eval_dir.iterdir() if d.is_dir()):
            target_idx = norm_to_idx.get(normalize_label(cls_dir.name))
            if target_idx is None:
                continue
            evaluated_classes.add(cls_dir.name)
            for img_path in sorted(cls_dir.iterdir()):
                if not img_path.is_file():
                    continue
                with Image.open(img_path) as img:
                    tensor = transform(img.convert("RGB")).unsqueeze(0)
                with torch.no_grad():
                    logits = model(tensor)
                    top3 = logits.topk(3, dim=1).indices.squeeze(0).tolist()
                total += 1
                if top3[0] == target_idx:
                    top1_correct += 1
                if target_idx in top3:
                    top3_correct += 1

    top1_pct = round((top1_correct / total) * 100, 2) if total > 0 else None
    top3_pct = round((top3_correct / total) * 100, 2) if total > 0 else None

    metadata = {
        "modelName": "PlantCare ResNet-34 (Kaggle PlantVillage)",
        "backbone": "torchvision.models.resnet34",
        "datasetSource": "aliaskarakimbekov/plant-disease-bot-files + PlantVillage validation images",
        "numClasses": len(class_names),
        "classNames": class_names,
        "valImagesEvaluated": total,
        "valClassesEvaluated": len(evaluated_classes),
        "valTop1Accuracy": top1_pct,
        "valTop3Accuracy": top3_pct,
        "evaluatedSeconds": round(time.time() - start, 2),
        "verifiedAt": datetime.now(timezone.utc).isoformat(),
    }
    meta_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    print(json.dumps(metadata, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
