"""Non-mutating detection merge and annotation diff helpers."""

from __future__ import annotations

from copy import deepcopy
from typing import Any, Mapping, Sequence


def merge_and_diff(
    baseline: Sequence[Mapping[str, Any]],
    additional: Sequence[Mapping[str, Any]],
    *,
    iou_threshold: float = 0.55,
) -> dict[str, Any]:
    """Keep baseline intact, suppress same-class duplicates, and report changes."""
    if not 0 <= iou_threshold <= 1:
        raise ValueError("iou_threshold must be in [0, 1]")
    before = [deepcopy(dict(box)) for box in baseline]
    candidate = [deepcopy(box) for box in before]
    added: list[dict[str, Any]] = []
    kept: list[dict[str, Any]] = []
    for source in additional:
        box = deepcopy(dict(source))
        box.setdefault("provenance", "repair")
        duplicate = any(
            int(old.get("class_id", -1)) == int(box.get("class_id", -1))
            and _iou(old["xyxy"], box["xyxy"]) >= iou_threshold
            for old in candidate
        )
        if duplicate:
            kept.append(box)
        else:
            candidate.append(box)
            added.append(box)
    return {
        "version": "v1",
        "boxes": candidate,
        "diff": {"added": added, "modified": [], "kept": kept, "removed": []},
        "baseline_unchanged": before == [dict(box) for box in baseline],
    }


def compare_boxes(reference: Sequence[Mapping[str, Any]], reviewed: Sequence[Mapping[str, Any]], *, iou_threshold: float = 0.5) -> dict[str, Any]:
    """Greedy same-class IoU comparison for human edit summaries."""
    unmatched = set(range(len(reviewed)))
    modified, removed = [], []
    for original in reference:
        candidates = []
        for index in unmatched:
            other = reviewed[index]
            if int(original.get("class_id", -1)) == int(other.get("class_id", -1)):
                candidates.append((_iou(original["xyxy"], other["xyxy"]), index))
        score, match = max(candidates, default=(0.0, -1))
        if score >= iou_threshold:
            unmatched.remove(match)
            if original.get("xyxy") != reviewed[match].get("xyxy"):
                modified.append({"before": dict(original), "after": dict(reviewed[match])})
        else:
            removed.append(dict(original))
    added = [dict(reviewed[i]) for i in sorted(unmatched)]
    edits = len(added) + len(modified) + len(removed)
    denominator = max(len(reference), 1)
    return {"added": added, "modified": modified, "removed": removed,
            "edit_count": edits, "edit_rate": edits / denominator}


def _iou(a, b) -> float:
    x1, y1 = max(float(a[0]), float(b[0])), max(float(a[1]), float(b[1]))
    x2, y2 = min(float(a[2]), float(b[2])), min(float(a[3]), float(b[3]))
    inter = max(0.0, x2 - x1) * max(0.0, y2 - y1)
    area_a = max(0.0, float(a[2]) - float(a[0])) * max(0.0, float(a[3]) - float(a[1]))
    area_b = max(0.0, float(b[2]) - float(b[0])) * max(0.0, float(b[3]) - float(b[1]))
    union = area_a + area_b - inter
    return inter / union if union else 0.0
