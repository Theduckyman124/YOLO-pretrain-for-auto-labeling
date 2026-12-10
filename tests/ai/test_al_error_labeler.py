import pytest

from ai_engine.active_learning import compute_error_label


def box(bid="b", cid=0, xyxy=None):
    return {"id": bid, "class_id": cid, "xyxy": xyxy or [0, 0, 100, 100]}


def label(left, right, **kwargs):
    return compute_error_label(left, right, verified_status="VERIFIED", complete=True, **kwargs)


@pytest.mark.parametrize(
    "left,right,y",
    [
        ([], [], 0),
        ([box()], [], 1),
        ([], [box()], 1),
        ([box()], [box(cid=1)], 1),
        ([box()], [box()], 0),
    ],
)
def test_error_semantics(left, right, y):
    assert label(left, right)["y"] == y


@pytest.mark.parametrize("overlap,y", [(0.49, 1), (0.5, 0), (0.51, 0)])
def test_iou_boundary_and_small_edits(overlap, y):
    result = label([box()], [box(xyxy=[0, 0, 100, 100 * overlap])])
    assert result["y"] == y


def test_tie_break_one_to_one_independent_of_input_order():
    left = [box("z"), box("a")]
    right = [box("y"), box("b")]
    result = label(left, right)
    assert result == label(list(reversed(left)), list(reversed(right)))
    assert [(p["v0_box_id"], p["verified_box_id"]) for p in result["matched_pairs"]] == [
        ("a", "b"),
        ("z", "y"),
    ]
    assert label(left, [right[0]])["error_details"]["extra_fp_count"] == 1


@pytest.mark.parametrize(
    "status,complete", [("PROVISIONAL", True), ("VERIFIED", False), ("VERIFIED", 1)]
)
def test_requires_verified_complete(status, complete):
    with pytest.raises(ValueError, match="complete VERIFIED"):
        compute_error_label([], [], verified_status=status, complete=complete)


def test_invalid_baseline_unmatched_but_invalid_truth_rejected():
    bad = box(xyxy=[0, 0, float("nan"), 5])
    assert label([bad], [])["y"] == 1
    with pytest.raises(ValueError, match="invalid VERIFIED"):
        label([], [bad])
    with pytest.raises(ValueError, match="duplicate box ID"):
        label([box(), box()], [])


def test_diagnostics_are_pair_candidates():
    assert len(label([box()], [box(cid=1)])["error_details"]["class_mismatch_candidates"]) == 1
    assert (
        len(label([box()], [box(xyxy=[0, 0, 100, 49])])["error_details"]["loc_mismatch_candidates"])
        == 1
    )
