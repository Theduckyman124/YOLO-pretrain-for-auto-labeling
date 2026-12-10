import itertools
from copy import deepcopy

import pytest

from ai_engine.active_learning import ALConfig, extract_v0_features, score_heuristic


def feature(boxes, **kwargs):
    return extract_v0_features(
        {"width": 100, "height": 100, "boxes": boxes},
        class_map={"0": "car", "1": "person"},
        **kwargs,
    )


def box(**kwargs):
    return {"xyxy": [10, 10, 50, 50], "class_id": 0, "confidence": 0.9, **kwargs}


@pytest.mark.parametrize(
    "boxes,expected",
    [
        ([], {"E": 1, "L": 0, "M": 0, "D": 0, "Q": 0}),
        ([box(confidence=0.44)], {"E": 0, "L": 1, "M": 0, "D": 0, "Q": 0}),
        ([box(xyxy=[0, 0, 9, 9])], {"E": 0, "L": 0, "M": 1, "D": 0, "Q": 0}),
        ([box(), box()], {"E": 0, "L": 0, "M": 0, "D": 0, "Q": 1}),
    ],
)
def test_flag_conditions(boxes, expected):
    assert feature(boxes)["flags"] == expected


def test_threshold_boundaries_and_backend_format():
    f = feature([{"x1": 0, "y1": 0, "x2": 10, "y2": 10, "class_id": 0, "confidence": 0.45}])
    assert f["flags"]["M"] == f["flags"]["L"] == 0
    assert feature([box()] * 15)["flags"]["D"] == 1
    assert feature([box()] * 14)["flags"]["D"] == 0


@pytest.mark.parametrize(
    "bad",
    [
        box(xyxy=[-1, 1, 5, 5]),
        box(xyxy=[0, 0, 101, 5]),
        box(xyxy=[0, 0, 0, 5]),
        box(xyxy=[float("nan"), 0, 10, 10]),
        box(xyxy=[0, 0, float("inf"), 10]),
        box(class_id=8),
        box(class_id=0.5),
        {"xyxy": [1]},
        None,
    ],
)
def test_bad_box_never_disappears(bad):
    f = feature([bad])
    assert f["num_boxes"] == f["invalid_box_count"] == 1
    assert f["flags"]["Q"] == 1


def test_missing_v0_is_not_a_confirmed_empty_detection():
    f = extract_v0_features(None)
    assert f["flags"]["E"] == 0
    assert f["missing_signals"]
    assert "v0" in f["missing_signal_reasons"]
    assert "thiếu tín hiệu đầu vào" in score_heuristic(f)["reasons"]


def test_invalid_class_keeps_confidence_and_size_signals():
    f = feature([box(class_id=9, confidence=0.1, xyxy=[0, 0, 5, 5])])
    assert f["flags"]["L"] == f["flags"]["M"] == f["flags"]["Q"] == 1


def test_different_class_overlap_not_duplicate():
    assert feature([box(), box(class_id=1)])["duplicate_pair_count"] == 0


def test_partial_dimensions_and_confidence_are_explicit():
    f = extract_v0_features(
        {"width": 100, "boxes": [box(confidence=float("nan"))]}, class_map={"0": "car"}
    )
    assert f["small_box_ratio"] is None
    assert f["conf_min"] is None
    assert set(f["missing_signal_reasons"]) == {"image_dimensions", "box_confidence"}


def test_candidate_rejected_and_input_not_mutated():
    v0 = {"width": 100, "height": 100, "version_tag": "v0", "boxes": [box()]}
    original = deepcopy(v0)
    extract_v0_features(v0, class_map={"0": "car"})
    assert v0 == original
    with pytest.raises(ValueError, match="baseline v0"):
        extract_v0_features({**v0, "version_tag": "v1"})


@pytest.mark.parametrize("flags", itertools.product((0, 1), repeat=5))
def test_all_32_heuristic_combinations(flags):
    f = feature([])
    f["flags"] = dict(zip("ELMDQ", flags, strict=True))
    result = score_heuristic(f)
    assert result["score"] == sum(a * b for a, b in zip(flags, (30, 25, 20, 15, 10), strict=True))
    assert result["score_type"] == "ranking_score"
    assert result["risk_flags"] == [
        name for name, value in zip("ELMDQ", flags, strict=True) if value
    ]
    assert len(result["reasons"]) == sum(flags)


def test_example_and_hash_configuration_guard():
    f = feature([box(confidence=0.1, xyxy=[0, 0, 5, 5])])
    assert score_heuristic(f)["score"] == 45
    assert score_heuristic(f)["reasons"] == ["confidence thấp", "box nhỏ"]
    assert ALConfig().config_hash == ALConfig(**ALConfig().to_dict()).config_hash
    with pytest.raises(ValueError, match="config_hash"):
        score_heuristic(f, config=ALConfig(conf_low_threshold=0.3))
    for value in (float("nan"), 0, -1, True):
        with pytest.raises(ValueError):
            ALConfig(dup_iou_threshold=value)
