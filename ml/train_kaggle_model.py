import json
import random
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
from PIL import Image
from torch.utils.data import DataLoader, Dataset
from torchvision import models, transforms


IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}


class LeafFileDataset(Dataset):
    def __init__(self, samples: list[tuple[Path, int]], transform):
        self.samples = samples
        self.transform = transform

    def __len__(self) -> int:
        return len(self.samples)

    def __getitem__(self, idx: int):
        img_path, label = self.samples[idx]
        with Image.open(img_path) as img:
            rgb = img.convert("RGB")
            tensor = self.transform(rgb)
        return tensor, label


def collect_split_samples(
    split_dir: Path,
    class_to_idx: dict[str, int],
    max_per_class: int,
    seed: int = 42,
) -> list[tuple[Path, int]]:
    rng = random.Random(seed)
    samples: list[tuple[Path, int]] = []
    for class_name, class_idx in class_to_idx.items():
        class_dir = split_dir / class_name
        if not class_dir.is_dir():
            continue
        files = sorted(
            p for p in class_dir.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_EXTENSIONS
        )
        if max_per_class > 0 and len(files) > max_per_class:
            rng.shuffle(files)
            files = files[:max_per_class]
        for file_path in files:
            samples.append((file_path, class_idx))
    return samples


class LeafClassifierHead(nn.Module):
    def __init__(self, in_features: int = 512, num_classes: int = 38):
        super().__init__()
        self.net = nn.Sequential(
            nn.LayerNorm(in_features),
            nn.Dropout(0.2),
            nn.Linear(in_features, 256),
            nn.GELU(),
            nn.Dropout(0.15),
            nn.Linear(256, num_classes),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.net(x)


@torch.no_grad()
def extract_embeddings(
    backbone: nn.Module,
    samples: list[tuple[Path, int]],
    transform,
    batch_size: int = 64,
    label: str = "split",
) -> tuple[torch.Tensor, torch.Tensor]:
    dataset = LeafFileDataset(samples, transform)
    loader = DataLoader(dataset, batch_size=batch_size, shuffle=False, num_workers=0)

    all_feats = []
    all_labels = []
    processed = 0
    total = len(samples)

    for images, labels in loader:
        feats = backbone(images)
        feats = torch.flatten(feats, 1)
        all_feats.append(feats)
        all_labels.append(labels)
        processed += len(labels)
        if processed % 640 == 0 or processed == total:
            print(f"  [{label}] extracted features for {processed}/{total} images")

    return torch.cat(all_feats, dim=0), torch.cat(all_labels, dim=0)


def main() -> int:
    start_time = time.time()
    root_dir = Path(__file__).resolve().parent.parent
    pv_root = root_dir / "data" / "kaggle" / "plantvillage" / "PlantVillage"
    train_dir = pv_root / "train"
    val_dir = pv_root / "val"

    if not train_dir.is_dir() or not val_dir.is_dir():
        raise FileNotFoundError(
            f"PlantVillage train/val directories not found at {pv_root}. Run scripts/download_plantvillage.py first."
        )

    class_names = sorted(d.name for d in train_dir.iterdir() if d.is_dir())
    class_to_idx = {name: idx for idx, name in enumerate(class_names)}
    print(f"Found {len(class_names)} PlantVillage classes in Kaggle dataset.")

    # Stratified cap per class so CPU training completes rapidly while covering every class evenly
    train_samples = collect_split_samples(train_dir, class_to_idx, max_per_class=120, seed=42)
    val_samples = collect_split_samples(val_dir, class_to_idx, max_per_class=40, seed=43)
    print(f"Prepared {len(train_samples)} training images and {len(val_samples)} validation images.")

    weights = models.ResNet18_Weights.DEFAULT
    full_backbone = models.resnet18(weights=weights)
    backbone = nn.Sequential(*list(full_backbone.children())[:-1])
    backbone.eval()
    for param in backbone.parameters():
        param.requires_grad = False

    eval_transform = transforms.Compose(
        [
            transforms.Resize(256),
            transforms.CenterCrop(224),
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
        ]
    )

    print("Extracting deep visual features with ResNet18 backbone...")
    train_x, train_y = extract_embeddings(backbone, train_samples, eval_transform, label="train")
    val_x, val_y = extract_embeddings(backbone, val_samples, eval_transform, label="val")

    # Compute L2-normalized class centroids for out-of-distribution / similarity checks
    norm_train_x = nn.functional.normalize(train_x, dim=1)
    centroids = []
    for idx in range(len(class_names)):
        mask = train_y == idx
        centroid = norm_train_x[mask].mean(dim=0)
        centroids.append(nn.functional.normalize(centroid, dim=0))
    centroid_matrix = torch.stack(centroids, dim=0)

    torch.manual_seed(42)
    head = LeafClassifierHead(in_features=train_x.shape[1], num_classes=len(class_names))
    optimizer = torch.optim.AdamW(head.parameters(), lr=2e-3, weight_decay=1e-4)
    epochs = 45
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=epochs)
    criterion = nn.CrossEntropyLoss(label_smoothing=0.05)

    best_val_acc = 0.0
    best_state = None

    print("Training classification head on Kaggle PlantVillage features...")
    for epoch in range(1, epochs + 1):
        head.train()
        perm = torch.randperm(train_x.size(0))
        for i in range(0, train_x.size(0), 256):
            batch_idx = perm[i : i + 256]
            logits = head(train_x[batch_idx])
            loss = criterion(logits, train_y[batch_idx])
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
        scheduler.step()

        head.eval()
        with torch.no_grad():
            val_logits = head(val_x)
            val_preds = val_logits.argmax(dim=1)
            val_acc = (val_preds == val_y).float().mean().item()
            if val_acc >= best_val_acc:
                best_val_acc = val_acc
                best_state = {k: v.cpu().clone() for k, v in head.state_dict().items()}

        if epoch in (1, 15, 30, epochs):
            print(f"  Epoch {epoch:02d}/{epochs} -> val top-1 accuracy: {val_acc * 100:.2f}%")

    if best_state is not None:
        head.load_state_dict(best_state)
    head.eval()

    with torch.no_grad():
        val_logits = head(val_x)
        top1_acc = (val_logits.argmax(dim=1) == val_y).float().mean().item()
        top3_preds = val_logits.topk(3, dim=1).indices
        top3_acc = (top3_preds == val_y.unsqueeze(1)).any(dim=1).float().mean().item()

    models_dir = root_dir / "models"
    models_dir.mkdir(parents=True, exist_ok=True)
    model_path = models_dir / "plantcare_kaggle_resnet18_head.pt"
    meta_path = models_dir / "model_metadata.json"

    torch.save(
        {
            "state_dict": head.state_dict(),
            "class_names": class_names,
            "centroids": centroid_matrix,
            "in_features": int(train_x.shape[1]),
        },
        model_path,
    )

    elapsed = round(time.time() - start_time, 1)
    metadata = {
        "modelName": "PlantCare ResNet18 + Kaggle PlantVillage Classifier",
        "backbone": "torchvision.models.resnet18",
        "datasetRef": "mohitsingh1804/plantvillage",
        "numClasses": len(class_names),
        "classNames": class_names,
        "trainImagesUsed": len(train_samples),
        "valImagesEvaluated": len(val_samples),
        "valTop1Accuracy": round(top1_acc * 100, 2),
        "valTop3Accuracy": round(top3_acc * 100, 2),
        "trainingSeconds": elapsed,
        "trainedAt": datetime.now(timezone.utc).isoformat(),
    }
    meta_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")

    print(
        f"Saved trained model to {model_path} "
        f"(Val Top-1: {metadata['valTop1Accuracy']}%, Top-3: {metadata['valTop3Accuracy']}%, Time: {elapsed}s)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
