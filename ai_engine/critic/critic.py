"""Deterministic baseline critic that emits one of the four M24 risk buckets."""

from __future__ import annotations

from enum import StrEnum
import math
from typing import Any, Mapping, Sequence


class RiskBucket(StrEnum):
    SMALL_DENSE = "SMALL_DENSE"
    MISSING_SUSPECTED = "MISSING_SUSPECTED"
    AMBIGUOUS = "AMBIGUOUS"
    LOW_RISK = "LOW_RISK"


def critique(
    boxes: Sequence[Mapping[str, Any]],
    image_width: int,
    image_height: int,
    *,
    image_rgb: Any | None = None,
    small_area_ratio: float = 0.0025,
    dense_count: int = 12,
    low_confidence: float = 0.25,
    duplicate_iou: float = 0.85,
    empty_suspected: bool = True,
) -> dict[str, Any]:
    """Validate boxes and assign a single bucket using fixed, explainable rules."""
    if image_width <= 0 or image_height <= 0:
        raise ValueError("image dimensions must be positive")
    reasons: list[str] = []
    invalid = 0
    small = 0
    low_conf = 0
    normalized = []
    image_area = image_width * image_height
    for box in boxes:
        xyxy = box.get("xyxy")
        if not isinstance(xyxy, (list, tuple)) or len(xyxy) != 4:
            invalid += 1
            continue
        x1, y1, x2, y2 = map(float, xyxy)
        if (not all(math.isfinite(v) for v in (x1, y1, x2, y2))
                or x1 < 0 or y1 < 0 or x2 > image_width or y2 > image_height
                or x2 <= x1 or y2 <= y1):
            invalid += 1
            continue
        area_ratio = ((x2 - x1) * (y2 - y1)) / image_area
        small += area_ratio <= small_area_ratio
        low_conf += float(box.get("confidence", 1.0)) < low_confidence
        normalized.append((box, (x1, y1, x2, y2)))

    if invalid:
        reasons.append(f"{invalid} box(es) have invalid coordinates")
    duplicate = False
    for i, (_, a) in enumerate(normalized):
        for _, b in normalized[i + 1:]:
            if _iou(a, b) >= duplicate_iou:
                duplicate = True
                break
        if duplicate:
            break
    if duplicate:
        reasons.append("near-duplicate boxes detected")
    if low_conf:
        reasons.append(f"{low_conf} box(es) below confidence threshold")

    # Image-level cues supplement box heuristics; they do not claim object
    # absence from model output alone.
    brightness = None
    if image_rgb is not None:
        try:
            import numpy as np
            brightness = float(np.asarray(image_rgb.convert("L"), dtype=np.float32).mean())
            if brightness < 35:
                reasons.append(f"low image brightness ({brightness:.1f}/255)")
        except (AttributeError, ImportError, TypeError):
            reasons.append("image brightness unavailable")

    if invalid or duplicate or low_conf >= max(1, len(boxes) // 2):
        bucket = RiskBucket.AMBIGUOUS
    elif len(boxes) == 0 and empty_suspected:
        bucket = RiskBucket.MISSING_SUSPECTED
        reasons.append("empty detection set requires human/tool review")
    elif len(boxes) >= dense_count or (len(boxes) and small / len(boxes) >= 0.5):
        bucket = RiskBucket.SMALL_DENSE
        reasons.append(f"small/dense detections ({small}/{len(boxes)} small)")
    elif brightness is not None and brightness < 35:
        bucket = RiskBucket.MISSING_SUSPECTED
    else:
        bucket = RiskBucket.LOW_RISK
        reasons.append("no configured high-risk heuristic triggered")
    return {
        "risk_bucket": bucket.value,
        "reasons": reasons,
        "box_count": len(boxes),
        "invalid_box_count": invalid,
        "small_box_count": small,
        "brightness_mean": brightness,
    }


def _iou(a: tuple[float, float, float, float], b: tuple[float, float, float, float]) -> float:
    x1, y1 = max(a[0], b[0]), max(a[1], b[1])
    x2, y2 = min(a[2], b[2]), min(a[3], b[3])
    intersection = max(0.0, x2 - x1) * max(0.0, y2 - y1)
    area_a = max(0.0, a[2] - a[0]) * max(0.0, a[3] - a[1])
    area_b = max(0.0, b[2] - b[0]) * max(0.0, b[3] - b[1])
    union = area_a + area_b - intersection
    return intersection / union if union else 0.0
