"""Regression coverage for the backend bridge to the real AI error labeler."""

import pytest

from backend.app.services.al_engine_adapters import compute_v0_error_label
from contracts.active_learning_interface import BoxInput, ErrorLabelResult


def box(box_id="box", class_id=2):
    return BoxInput(class_id, 0, 0, 100, 100, box_id=box_id)


@pytest.mark.parametrize(
    "baseline,verified,expected",
    [
        ([], [], (0, 0, 0, 0)),
        ([box("original")], [box("reviewed")], (0, 1, 0, 0)),
        ([], [box()], (1, 0, 0, 1)),
        ([box()], [], (1, 0, 1, 0)),
        ([box()], [box(class_id=4)], (1, 0, 1, 1)),
        ([box("a"), box("b")], [box("c")], (1, 1, 1, 0)),
    ],
)
def test_real_error_labeler_accepts_backend_boxes(baseline, verified, expected):
    result = compute_v0_error_label("v0", "verified", baseline, verified)
    assert isinstance(result, ErrorLabelResult)
    assert (
        result.y,
        result.matched_count,
        result.unmatched_v0_count,
        result.unmatched_verified_count,
    ) == expected
    assert result.v0_id == "v0"
    assert result.verified_version_id == "verified"
    # Diagnostics prove the AI result was adapted, rather than silently discarded.
    assert "matched_pairs" in result.details


def test_adapter_preserves_box_ids_and_class_mismatch_diagnostics():
    result = compute_v0_error_label(
        "v0", "verified", [box("original")], [box("reviewed", class_id=4)]
    )
    assert result.details["unmatched_v0_ids"] == ["original"]
    assert result.details["unmatched_verified_ids"] == ["reviewed"]
    assert result.details["class_mismatch_candidates"] == [
        {"v0_box_id": "original", "verified_box_id": "reviewed", "iou": 1.0}
    ]
    assert result.error_types == [
        "unmatched_v0_fp_or_shift", "unmatched_verified_fn_or_wrong_class"
    ]


def test_adapter_accepts_boxes_without_ids_and_passes_iou_threshold():
    original = box(box_id=None)
    reviewed = BoxInput(2, 0, 0, 100, 50)
    assert compute_v0_error_label("v0", "verified", [original], [reviewed]).y == 0
    result = compute_v0_error_label(
        "v0", "verified", [original], [reviewed], iou_threshold=0.6
    )
    assert result.y == 1
    assert result.details["iou_threshold"] == 0.6
