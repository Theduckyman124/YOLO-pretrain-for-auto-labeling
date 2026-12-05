"""Evaluate a fixed YOLO checkpoint and write a reproducible benchmark record."""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import torch
import yaml
from ultralytics import YOLO


def evaluate(checkpoint: str | Path, data_yaml: str | Path, *, split: str = "val", imgsz: int = 640, device: str = "auto") -> dict:
    if split not in {"val", "test"}:
        raise ValueError("benchmark split must be val or test; train is not an evaluation split")
    checkpoint, data_yaml = Path(checkpoint), Path(data_yaml)
    if not checkpoint.is_file() or not data_yaml.is_file():
        raise FileNotFoundError("checkpoint and data.yaml must both exist")
    device = (0 if torch.cuda.is_available() else "cpu") if device == "auto" else device
    model = YOLO(str(checkpoint))
    metrics = model.val(data=str(data_yaml), split=split, imgsz=imgsz, device=device, plots=False, verbose=False)
    results = {
        "model_version": f"{checkpoint.stem}:{hashlib.sha256(checkpoint.read_bytes()).hexdigest()[:12]}",
        "checkpoint_path": str(checkpoint.resolve()),
        "checkpoint_sha256": hashlib.sha256(checkpoint.read_bytes()).hexdigest(),
        "data_yaml": str(data_yaml.resolve()),
        "split": split,
        "imgsz": imgsz,
        "device": str(device),
        "image_count": int(getattr(metrics, "seen", 0)),
        "precision": float(metrics.box.mp),
        "recall": float(metrics.box.mr),
        "map50": float(metrics.box.map50),
        "map50_95": float(metrics.box.map),
        "metrics_source": "ultralytics validation; ground-truth labels from data.yaml split",
        "evaluated_at_utc": datetime.now(timezone.utc).isoformat(),
    }
    return results


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--checkpoint", default="best-mvp.pt")
    parser.add_argument("--data", required=True)
    parser.add_argument("--split", choices=("val", "test"), default="val")
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--device", default="auto")
    parser.add_argument("--output", default="benchmark.json")
    args = parser.parse_args()
    result = evaluate(args.checkpoint, args.data, split=args.split, imgsz=args.imgsz, device=args.device)
    Path(args.output).write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
