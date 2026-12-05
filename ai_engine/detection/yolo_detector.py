"""Ultralytics YOLO adapter producing immutable-baseline detection records.

The shared ``contracts/`` package has not been committed in this checkout yet.
The returned mapping therefore uses the field names specified by plan.md and
can be adapted to the frozen DetectionResult dataclass once A3-00 lands.
"""

from __future__ import annotations

import hashlib
import time
from pathlib import Path
from typing import Any, Mapping, Sequence

from PIL import Image


class YOLODetector:
    """Load one fixed checkpoint and run prediction on a single image.

    ``class_map`` accepts either ``{"0": "bicycle"}`` or
    ``{"0": {"name": "bicycle"}}``. If omitted, checkpoint class names are
    used. The model is loaded lazily so package imports do not require torch.
    """

    def __init__(
        self,
        weights: str | Path = "best-mvp.pt",
        *,
        class_map: Mapping[str | int, Any] | None = None,
        device: str | int = "auto",
        conf: float = 0.25,
        iou: float = 0.7,
        imgsz: int = 640,
    ) -> None:
        self.weights = Path(weights)
        if not self.weights.is_file():
            raise FileNotFoundError(f"YOLO weights not found: {self.weights}")
        if not 0 <= conf <= 1 or not 0 <= iou <= 1:
            raise ValueError("conf and iou must be in [0, 1]")
        if imgsz <= 0:
            raise ValueError("imgsz must be positive")
        self.conf, self.iou, self.imgsz = conf, iou, imgsz
        self.device = self._select_device(device)
        self.class_map = self._normalize_class_map(class_map or {})
        self._model = None
        self._names: dict[int, str] = {}
        self._version = self._checkpoint_version()

    @staticmethod
    def _normalize_class_map(mapping: Mapping[str | int, Any]) -> dict[int, str]:
        normalized: dict[int, str] = {}
        for key, value in mapping.items():
            name = value.get("name") if isinstance(value, Mapping) else value
            if name is None:
                raise ValueError(f"class map entry {key!r} has no class name")
            normalized[int(key)] = str(name)
        return normalized

    @staticmethod
    def _select_device(device: str | int) -> str | int:
        if device != "auto":
            return device
        try:
            import torch

            return 0 if torch.cuda.is_available() else "cpu"
        except ImportError:
            return "cpu"

    def _checkpoint_version(self) -> str:
        digest = hashlib.sha256(self.weights.read_bytes()).hexdigest()[:12]
        return f"{self.weights.stem}:{digest}"

    def _load(self):
        if self._model is None:
            try:
                from ultralytics import YOLO
            except ImportError as exc:
                raise RuntimeError("Install ai_engine/requirements.txt to run YOLO") from exc
            self._model = YOLO(str(self.weights))
            raw_names = self._model.names
            self._names = {int(i): str(name) for i, name in raw_names.items()}
        return self._model

    def predict(self, image_path: str | Path) -> dict[str, Any]:
        path = Path(image_path)
        with Image.open(path) as image:
            image.load()
            width, height = image.size
            if width <= 0 or height <= 0:
                raise ValueError(f"Invalid image dimensions: {path}")

        started = time.perf_counter()
        model = self._load()
        results = model.predict(
            source=str(path),
            conf=self.conf,
            iou=self.iou,
            imgsz=self.imgsz,
            device=self.device,
            verbose=False,
        )
        latency_ms = (time.perf_counter() - started) * 1000
        boxes: list[dict[str, Any]] = []
        result = results[0]
        if result.boxes is not None:
            xyxy = result.boxes.xyxy.detach().cpu().tolist()
            classes = result.boxes.cls.detach().cpu().tolist()
            confidences = result.boxes.conf.detach().cpu().tolist()
            for coords, class_id, confidence in zip(xyxy, classes, confidences):
                x1, y1, x2, y2 = map(float, coords)
                # Clip tiny numeric overflows and reject degenerate boxes.
                x1, x2 = max(0.0, min(width, x1)), max(0.0, min(width, x2))
                y1, y2 = max(0.0, min(height, y1)), max(0.0, min(height, y2))
                if x2 <= x1 or y2 <= y1:
                    continue
                class_id = int(class_id)
                boxes.append({
                    "xyxy": [x1, y1, x2, y2],
                    "class_id": class_id,
                    "class_name": self.class_map.get(class_id, self._names.get(class_id, str(class_id))),
                    "confidence": float(confidence),
                    "provenance": "yolo_baseline",
                })
        return {
            "image_path": str(path),
            "image_width": width,
            "image_height": height,
            "boxes": boxes,
            "version": "v0",
            "status": "PROVISIONAL",
            "model_version": self._version,
            "latency_ms": latency_ms,
            "provenance": "yolo_baseline",
        }

    __call__ = predict
