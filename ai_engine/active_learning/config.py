"""Versioned configuration shared by the independent Active Learning algorithms."""

import hashlib
import json
import math
from dataclasses import asdict, dataclass

FEATURE_VERSION = "m24-v0-features-v1"
LABEL_RULE_VERSION = "m24-v0-error-v1"


def canonical_json(value):
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    )


def content_hash(value):
    return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class ALConfig:
    conf_low_threshold: float = 0.45
    small_area_ratio: float = 0.01
    dense_count_threshold: int = 15
    dup_iou_threshold: float = 0.7
    match_iou_threshold: float = 0.5

    def __post_init__(self):
        for name in (
            "conf_low_threshold",
            "small_area_ratio",
            "dup_iou_threshold",
            "match_iou_threshold",
        ):
            value = getattr(self, name)
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not math.isfinite(value)
            ):
                raise ValueError(f"{name} must be a finite number")
            if not 0 < value <= 1:
                raise ValueError(f"{name} must be in (0, 1]")
        if type(self.dense_count_threshold) is not int or self.dense_count_threshold < 1:
            raise ValueError("dense_count_threshold must be a positive integer")

    def to_dict(self):
        return asdict(self)

    @property
    def config_hash(self):
        return content_hash(self.to_dict())
