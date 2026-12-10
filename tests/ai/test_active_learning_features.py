from copy import deepcopy

import pytest

from ai_engine.active_learning import FEATURE_VERSION, extract_v0_features

CLASS_MAP = {"0": "car", "1": "person"}


def test_extracts_features_from_xyxy_boxes_without_mutating_v0():
    v0 = {
        "image_width": 100,
        "image_height": 100,
        "boxes": [
            {"xyxy": [0, 0, 5, 5], "class_id": 0, "confidence": 0.4},
            {"xyxy": [50, 50, 90, 90], "class_id": 1, "confidence": 0.8},
        ],
    }
    before = deepcopy(v0)

    features = extract_v0_features(v0, class_map=CLASS_MAP)

    assert v0 == before
    assert features["feature_version"] == FEATURE_VERSION
    assert features["num_boxes"] == 2
    assert features["valid_box_count"] == 2
    assert features["conf_min"] == 0.4
    assert features["conf_mean"] == pytest.approx(0.6)
    assert features["small_box_count"] == 1
    assert features["small_box_ratio"] == 0.5
    assert features["missing_signals"] is False


def test_empty_detection_is_valid_signal_not_missing_boxes():
    features = extract_v0_features({"width": 640, "height": 480, "boxes": []}, class_map=CLASS_MAP)

    assert features["num_boxes"] == 0
    assert features["small_box_ratio"] == 0.0
    assert features["missing_signals"] is False
    assert features["missing_signal_reasons"] == []


def test_marks_invalid_boxes_and_same_class_duplicates():
    features = extract_v0_features(
        {
            "width": 100,
            "height": 100,
            "boxes": [
                {"xyxy": [1, 1, 40, 40], "class_id": 0, "confidence": 0.9},
                {"xyxy": [2, 2, 39, 39], "class_id": 0, "confidence": 0.8},
                {"xyxy": [90, 90, 110, 110], "class_id": 1, "confidence": 0.7},
                {"xyxy": [0, 0, 5, 5], "class_id": 9, "confidence": 0.6},
                {"xyxy": [float("nan"), 1, 5, 5], "class_id": 0, "confidence": 0.5},
            ],
        },
        class_map=CLASS_MAP,
    )

    assert features["num_boxes"] == 5
    assert features["valid_box_count"] == 2
    assert features["invalid_box_count"] == 3
    assert features["duplicate_pair_count"] == 1


def test_missing_metadata_is_explicit_and_not_treated_as_clean():
    features = extract_v0_features({"boxes": [{"xyxy": [0, 0, 10, 10], "class_id": 0}]})

    assert features["missing_signals"] is True
    assert set(features["missing_signal_reasons"]) == {
        "image_dimensions",
        "class_map",
        "box_confidence",
    }
    assert features["small_box_ratio"] is None
    assert features["conf_min"] is None
    assert features["conf_mean"] is None
