"""Optional SAHI sliced-inference adapter; unavailable is explicit and truthful."""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any


class SAHIAdapter:
    def __init__(self, weights: str | Path, *, confidence: float = 0.25, device: str = "cpu") -> None:
        self.weights = str(weights)
        self.confidence = confidence
        self.device = device

    def predict(self, image_path: str | Path) -> dict[str, Any]:
        started = time.perf_counter()
        try:
            from sahi import AutoDetectionModel
            from sahi.predict import get_sliced_prediction
            model = AutoDetectionModel.from_pretrained(
                model_type="ultralytics", model_path=self.weights,
                confidence_threshold=self.confidence, device=self.device,
            )
            result = get_sliced_prediction(
                str(image_path), model,
                slice_height=512, slice_width=512,
                overlap_height_ratio=0.2, overlap_width_ratio=0.2,
            )
            boxes = []
            for item in result.object_prediction_list:
                x1, y1, x2, y2 = item.bbox.to_xyxy()
                boxes.append({
                    "xyxy": [float(x1), float(y1), float(x2), float(y2)],
                    "class_id": int(item.category.id),
                    "class_name": str(item.category.name),
                    "confidence": float(item.score.value),
                    "provenance": "sahi",
                })
            return {"status": "ok", "boxes": boxes, "latency_ms": (time.perf_counter() - started) * 1000}
        except Exception as exc:
            return {
                "status": "unavailable",
                "boxes": [],
                "error_reason": f"{type(exc).__name__}: {exc}",
                "latency_ms": (time.perf_counter() - started) * 1000,
            }
