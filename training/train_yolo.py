"""Reproducible Ultralytics fine-tuning entry point."""

from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

import torch
import yaml
from ultralytics import YOLO


def train(config_path: str | Path, *, smoke: bool = False) -> dict:
    config_path = Path(config_path)
    config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    seed = int(config.get("seed", 24))
    random.seed(seed)
    try:
        import numpy as np
        np.random.seed(seed)
    except ImportError:
        pass
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)
    model_path = Path(config["model"])
    if not model_path.is_file():
        raise FileNotFoundError(f"model checkpoint not found: {model_path}")
    data_path = Path(config["data"])
    if not data_path.is_file():
        raise FileNotFoundError(f"data.yaml not found: {data_path}")
    requested_device = config.get("device", "auto")
    device = (0 if torch.cuda.is_available() else "cpu") if requested_device == "auto" else requested_device
    model = YOLO(str(model_path))
    result = model.train(data=str(data_path), imgsz=int(config.get("imgsz", 640)),
                         epochs=1 if smoke else int(config.get("epochs", 30)),
                         batch=2 if smoke else config.get("batch", 8), device=device,
                         workers=0 if smoke else int(config.get("workers", 2)), seed=seed,
                         project=config.get("project", "runs/train"), name=config.get("name", "m24_bdd100k"),
                         exist_ok=True, deterministic=True, plots=True, verbose=True)
    save_dir = Path(result.save_dir)
    metadata = {"config": config, "seed": seed, "device": str(device),
                "weights_initial": str(model_path.resolve()),
                "best_weights": str((save_dir / "weights" / "best.pt").resolve()),
                "last_weights": str((save_dir / "weights" / "last.pt").resolve()),
                "save_dir": str(save_dir.resolve())}
    (save_dir / "m24_training_metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    return metadata


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="training/configs/train_yolo.yaml")
    parser.add_argument("--smoke", action="store_true", help="Run one epoch; still requires a valid dataset")
    args = parser.parse_args()
    print(json.dumps(train(args.config, smoke=args.smoke), indent=2))


if __name__ == "__main__":
    main()
