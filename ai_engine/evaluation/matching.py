"""Deterministic class-aware greedy IoU matching."""

from __future__ import annotations

from typing import Any, Mapping, Sequence


def match_boxes(predictions: Sequence[Mapping[str, Any]], ground_truth: Sequence[Mapping[str, Any]], *, iou_threshold: float = 0.5) -> dict[str, Any]:
    if not 0 <= iou_threshold <= 1:
        raise ValueError("iou_threshold must be in [0, 1]")
    candidates = []
    for pi, pred in enumerate(predictions):
        for gi, truth in enumerate(ground_truth):
            if int(pred.get("class_id", -1)) == int(truth.get("class_id", -1)):
                score = iou(pred["xyxy"], truth["xyxy"])
                if score >= iou_threshold:
                    candidates.append((score, pi, gi))
    candidates.sort(reverse=True)
    used_pred, used_gt, pairs = set(), set(), []
    for score, pi, gi in candidates:
        if pi not in used_pred and gi not in used_gt:
            used_pred.add(pi); used_gt.add(gi); pairs.append((pi, gi, score))
    return {"pairs": pairs, "tp": len(pairs), "fp": len(predictions) - len(pairs),
            "fn": len(ground_truth) - len(pairs),
            "unmatched_prediction_indices": sorted(set(range(len(predictions))) - used_pred),
            "unmatched_ground_truth_indices": sorted(set(range(len(ground_truth))) - used_gt)}


def iou(a: Sequence[float], b: Sequence[float]) -> float:
    x1, y1 = max(float(a[0]), float(b[0])), max(float(a[1]), float(b[1]))
    x2, y2 = min(float(a[2]), float(b[2])), min(float(a[3]), float(b[3]))
    inter = max(0.0, x2 - x1) * max(0.0, y2 - y1)
    area_a = max(0.0, float(a[2]) - float(a[0])) * max(0.0, float(a[3]) - float(a[1]))
    area_b = max(0.0, float(b[2]) - float(b[0])) * max(0.0, float(b[3]) - float(b[1]))
    union = area_a + area_b - inter
    return inter / union if union else 0.0
