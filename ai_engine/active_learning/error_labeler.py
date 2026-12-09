"""One error label for a whole-image VERIFIED review against its original v0."""

from collections.abc import Mapping, Sequence

from ai_engine.evaluation.matching import iou

from .config import LABEL_RULE_VERSION
from .features import box_xyxy, class_id, finite_number
from .sampler import identifier


def _normalize(boxes, *, verified):
    if not isinstance(boxes, Sequence) or isinstance(boxes, (str, bytes)):
        raise ValueError("boxes must be an explicit sequence (empty is allowed)")
    result, ids = [], set()
    for index, box in enumerate(boxes):
        if not isinstance(box, Mapping):
            if verified:
                raise ValueError("invalid VERIFIED box")
            box = {}
        bid = identifier(box["id"]) if box.get("id") is not None else f"index:{index:012d}"
        if bid in ids:
            raise ValueError("duplicate box ID")
        ids.add(bid)
        coords, cid = box_xyxy(box), class_id(box.get("class_id"))
        if verified and (coords is None or cid is None):
            raise ValueError("invalid VERIFIED box coordinates or class")
        result.append({"id": bid, "xyxy": coords, "class_id": cid})
    return result


def compute_error_label(
    v0_boxes,
    verified_boxes,
    *,
    verified_status,
    complete,
    iou_threshold=0.5,
    v0_id=None,
    verified_version_id=None,
):
    """Require whole-image confirmation and match same-class boxes by decreasing IoU.

    Invalid v0 boxes remain unmatched; invalid VERIFIED boxes are rejected.
    Optional IDs provide provenance; backend validates image/lineage and bounds.
    Diagnostic mismatch candidates are pairs, not additive counts of errors.
    """
    if verified_status != "VERIFIED" or complete is not True:
        raise ValueError("only complete VERIFIED reviews can produce error labels")
    threshold = finite_number(iou_threshold)
    if threshold is None or not 0 < threshold <= 1:
        raise ValueError("iou_threshold must be in (0, 1]")
    baseline, truth = (
        _normalize(v0_boxes, verified=False),
        _normalize(verified_boxes, verified=True),
    )
    pairs = []
    for left in baseline:
        if left["xyxy"] is None or left["class_id"] is None:
            continue
        for right in truth:
            overlap = iou(left["xyxy"], right["xyxy"])
            if left["class_id"] == right["class_id"] and overlap >= threshold:
                pairs.append((overlap, left["id"], right["id"]))
    pairs.sort(key=lambda pair: (-pair[0], pair[1], pair[2]))
    used_left, used_right, matches = set(), set(), []
    for overlap, left_id, right_id in pairs:
        if left_id not in used_left and right_id not in used_right:
            used_left.add(left_id)
            used_right.add(right_id)
            matches.append({"v0_box_id": left_id, "verified_box_id": right_id, "iou": overlap})
    extra = sorted((b for b in baseline if b["id"] not in used_left), key=lambda b: b["id"])
    missed = sorted((b for b in truth if b["id"] not in used_right), key=lambda b: b["id"])
    class_mismatch, location_mismatch = [], []
    for left in extra:
        if left["xyxy"] is None or left["class_id"] is None:
            continue
        for right in missed:
            overlap = iou(left["xyxy"], right["xyxy"])
            pair = {"v0_box_id": left["id"], "verified_box_id": right["id"], "iou": overlap}
            if left["class_id"] != right["class_id"] and overlap >= threshold:
                class_mismatch.append(pair)
            elif left["class_id"] == right["class_id"] and 0 < overlap < threshold:
                location_mismatch.append(pair)
    return {
        "y": int(bool(extra or missed)),
        "label_rule_version": LABEL_RULE_VERSION,
        "match_iou_threshold": threshold,
        "v0_id": v0_id,
        "verified_version_id": verified_version_id,
        "matched_pairs": matches,
        "error_details": {
            "missed_count": len(missed),
            "extra_fp_count": len(extra),
            "matched_count": len(matches),
            "unmatched_v0_ids": [b["id"] for b in extra],
            "unmatched_verified_ids": [b["id"] for b in missed],
            "class_mismatch_candidates": class_mismatch,
            "loc_mismatch_candidates": location_mismatch,
            "label_rule_version": LABEL_RULE_VERSION,
        },
    }
