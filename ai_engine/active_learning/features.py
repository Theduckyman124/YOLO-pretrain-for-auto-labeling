"""Extract v0 features without inference, mutation or replacement with candidate boxes."""

import math
from collections.abc import Mapping, Sequence
from dataclasses import replace

from ai_engine.evaluation.matching import iou

from .config import FEATURE_VERSION, ALConfig


def finite_number(value):
    if isinstance(value, bool) or value is None:
        return None
    try:
        value = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return value if math.isfinite(value) else None


def class_id(value):
    number = finite_number(value)
    return int(number) if number is not None and number >= 0 and number.is_integer() else None


def box_xyxy(box):
    if not isinstance(box, Mapping):
        return None
    raw = box.get("xyxy")
    if raw is None and all(k in box for k in ("x1", "y1", "x2", "y2")):
        raw = [box[k] for k in ("x1", "y1", "x2", "y2")]
    if not isinstance(raw, Sequence) or isinstance(raw, (str, bytes)) or len(raw) != 4:
        return None
    coords = tuple(finite_number(v) for v in raw)
    if any(v is None for v in coords):
        return None
    x1, y1, x2, y2 = coords
    if not (0 <= x1 < x2 and 0 <= y1 < y2):
        return None
    return coords


def _dimension(explicit, annotation, *keys):
    value = explicit
    if value is None:
        value = next((annotation[k] for k in keys if annotation.get(k) is not None), None)
    value = finite_number(value)
    return int(value) if value is not None and value > 0 and value.is_integer() else None


def extract_v0_features(
    annotation,
    *,
    image_width=None,
    image_height=None,
    class_map=None,
    config=None,
    small_area_ratio=None,
    duplicate_iou_threshold=None,
):
    """Return numeric features, E/L/M/D/Q flags and explicit missing-signal metadata.

    Counts include malformed records. Confidence and small-object signals are
    evaluated independently of class validity. Small-box ratio uses all input
    boxes as denominator. Missing boxes are distinct from a confirmed empty v0.
    Threshold overrides are retained for the original draft API and are hashed.
    """
    config = config or ALConfig()
    if small_area_ratio is not None:
        config = replace(config, small_area_ratio=small_area_ratio)
    if duplicate_iou_threshold is not None:
        config = replace(config, dup_iou_threshold=duplicate_iou_threshold)
    missing = set()
    if annotation is None:
        annotation = {}
        missing.add("v0")
    if not isinstance(annotation, Mapping):
        raise ValueError("annotation must be a v0 mapping or None")
    for key, expected in (
        ("version_tag", "v0"),
        ("version", "v0"),
        ("version_number", 0),
        ("is_baseline", True),
    ):
        if key in annotation and annotation[key] != expected:
            raise ValueError("features must be extracted from baseline v0")
    width = _dimension(image_width, annotation, "image_width", "width")
    height = _dimension(image_height, annotation, "image_height", "height")
    if width is None or height is None:
        missing.add("image_dimensions")
    raw = annotation.get("boxes")
    present = isinstance(raw, Sequence) and not isinstance(raw, (str, bytes))
    boxes = list(raw) if present else []
    if not present:
        missing.add("boxes")
    allowed = None
    if class_map is not None:
        if not isinstance(class_map, Mapping) or not class_map:
            raise ValueError("class_map must be a nonempty mapping")
        allowed = {class_id(k) for k in class_map}
        if None in allowed or len(allowed) != len(class_map):
            raise ValueError("invalid or duplicate class_map IDs")
    elif boxes:
        missing.add("class_map")

    valid, confidences = [], []
    invalid_count = small_count = 0
    for box in boxes:
        if not isinstance(box, Mapping):
            invalid_count += 1
            missing.add("box_confidence")
            continue
        conf = finite_number(box.get("confidence"))
        if conf is None or not 0 <= conf <= 1:
            missing.add("box_confidence")
        else:
            confidences.append(conf)
        coords, cid = box_xyxy(box), class_id(box.get("class_id"))
        geometry_valid = coords is not None
        if coords is not None:
            if width is not None and coords[2] > width:
                geometry_valid = False
            if height is not None and coords[3] > height:
                geometry_valid = False
            if geometry_valid and width is not None and height is not None:
                area = (coords[2] - coords[0]) * (coords[3] - coords[1])
                small_count += area / (width * height) < config.small_area_ratio
        valid_class = cid is not None and (allowed is None or cid in allowed)
        if not geometry_valid or not valid_class:
            invalid_count += 1
        else:
            valid.append((coords, cid))
    duplicates = sum(
        ca == cb and iou(a, b) >= config.dup_iou_threshold
        for index, (a, ca) in enumerate(valid)
        for b, cb in valid[index + 1 :]
    )
    flags = {
        "E": int(present and len(boxes) == 0),
        "L": int(bool(confidences) and min(confidences) < config.conf_low_threshold),
        "M": int(small_count > 0),
        "D": int(len(boxes) >= config.dense_count_threshold),
        "Q": int(invalid_count > 0 or duplicates > 0),
    }
    return {
        "feature_version": FEATURE_VERSION,
        "config_hash": config.config_hash,
        "config": config.to_dict(),
        "flags": flags,
        "num_boxes": len(boxes),
        "valid_box_count": len(valid),
        "conf_min": min(confidences) if confidences else None,
        "conf_mean": math.fsum(confidences) / len(confidences) if confidences else None,
        "small_box_count": small_count,
        "small_box_ratio": small_count / max(len(boxes), 1)
        if width and height and present
        else None,
        "invalid_box_count": invalid_count,
        "duplicate_pair_count": duplicates,
        "missing_signals": bool(missing),
        "missing_signal_reasons": sorted(missing),
    }
