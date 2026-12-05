"""Detection and annotation-change metrics."""

from __future__ import annotations

from typing import Any, Mapping, Sequence

from .matching import iou as _iou, match_boxes
from ..merge.merge_diff import compare_boxes


def evaluate_boxes(predictions: Sequence[Mapping[str, Any]], ground_truth: Sequence[Mapping[str, Any]], *, iou_threshold: float = 0.5, baseline: Sequence[Mapping[str, Any]] | None = None) -> dict[str, Any]:
    match = match_boxes(predictions, ground_truth, iou_threshold=iou_threshold)
    tp, fp, fn = match["tp"], match["fp"], match["fn"]
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    result: dict[str, Any] = {"tp": tp, "fp": fp, "fn": fn,
                              "precision": precision, "recall": recall, "f1": f1,
                              "matched_pairs": match["pairs"]}
    if baseline is not None:
        base = match_boxes(baseline, ground_truth, iou_threshold=iou_threshold)
        base_p = base["tp"] / (base["tp"] + base["fp"]) if base["tp"] + base["fp"] else 0.0
        base_r = base["tp"] / (base["tp"] + base["fn"]) if base["tp"] + base["fn"] else 0.0
        base_f1 = 2 * base_p * base_r / (base_p + base_r) if base_p + base_r else 0.0
        result["delta_f1"] = f1 - base_f1
        base_false_positives = [baseline[i] for i in base["unmatched_prediction_indices"]]
        candidate_false_positives = [predictions[i] for i in match["unmatched_prediction_indices"]]
        new_fp_count = 0
        for candidate in candidate_false_positives:
            was_already_false_positive = any(
                int(candidate.get("class_id", -1)) == int(old.get("class_id", -1))
                and _iou(candidate["xyxy"], old["xyxy"]) >= iou_threshold
                for old in base_false_positives
            )
            new_fp_count += not was_already_false_positive
        result["new_fp_count"] = new_fp_count
        result["new_fp_rate"] = result["new_fp_count"] / max(len(predictions), 1)
        result["baseline_f1"] = base_f1
        changes = compare_boxes(baseline, predictions, iou_threshold=iou_threshold)
        result["edit_rate"] = changes["edit_rate"]
        result["edit_count"] = changes["edit_count"]
    return result
