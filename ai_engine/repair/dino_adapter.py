"""Optional Grounding DINO adapter. Never fabricates detections on failure."""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any, Sequence


class GroundingDINOAdapter:
    """Thin optional Transformers adapter configured with explicit model assets.

    Network model downloads are intentionally disabled. Supply a local model
    directory and class prompts; missing dependencies/assets return unavailable.
    """

    def __init__(self, model_path: str | Path, class_prompts: Sequence[str], *, device: str = "cpu") -> None:
        self.model_path = Path(model_path)
        self.class_prompts = tuple(class_prompts)
        self.device = device

    def predict(self, image_path: str | Path) -> dict[str, Any]:
        started = time.perf_counter()
        if not self.model_path.exists():
            return self._unavailable("local Grounding DINO model path is missing", started)
        if not self.class_prompts:
            return self._unavailable("class prompts are empty", started)
        try:
            import torch
            from transformers import AutoModelForZeroShotObjectDetection, AutoProcessor
            from PIL import Image
            processor = AutoProcessor.from_pretrained(str(self.model_path), local_files_only=True)
            model = AutoModelForZeroShotObjectDetection.from_pretrained(
                str(self.model_path), local_files_only=True
            ).to(self.device)
            image = Image.open(image_path).convert("RGB")
            inputs = processor(images=image, text=[list(self.class_prompts)], return_tensors="pt").to(self.device)
            with torch.inference_mode():
                outputs = model(**inputs)
            target_sizes = torch.tensor([image.size[::-1]], device=self.device)
            # Transformers releases use ``threshold`` (not ``box_threshold``)
            # for the score cutoff. Keep the call compatible with the installed
            # processor API while retaining the adapter's 0.25 box threshold.
            parsed = processor.post_process_grounded_object_detection(
                outputs, inputs.input_ids, threshold=0.25, text_threshold=0.25,
                target_sizes=target_sizes,
            )[0]
            boxes = []
            for box, score, label in zip(parsed["boxes"], parsed["scores"], parsed["labels"]):
                x1, y1, x2, y2 = box.detach().cpu().tolist()
                boxes.append({
                    "xyxy": [float(x1), float(y1), float(x2), float(y2)],
                    "class_id": self._prompt_id(str(label)),
                    "class_name": str(label),
                    "confidence": float(score.detach().cpu()),
                    "provenance": "grounding_dino",
                })
            return {"status": "ok", "boxes": boxes, "latency_ms": (time.perf_counter() - started) * 1000}
        except Exception as exc:
            return self._unavailable(f"{type(exc).__name__}: {exc}", started)

    def _prompt_id(self, label: str) -> int:
        try:
            return self.class_prompts.index(label)
        except ValueError:
            return -1

    @staticmethod
    def _unavailable(reason: str, started: float) -> dict[str, Any]:
        return {"status": "unavailable", "boxes": [], "error_reason": reason,
                "latency_ms": (time.perf_counter() - started) * 1000}
