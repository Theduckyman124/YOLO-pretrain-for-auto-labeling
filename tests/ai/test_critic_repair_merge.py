import json
from pathlib import Path

from ai_engine.critic import critique
from ai_engine.merge.merge_diff import merge_and_diff, compare_boxes
from ai_engine.repair.dino_adapter import GroundingDINOAdapter
from ai_engine.repair.sahi_adapter import SAHIAdapter


def test_four_critic_buckets_on_synthetic_scenarios():
    data = json.loads(Path("tests/fixtures/critic_scenarios.json").read_text())
    for expected, boxes in data["scenarios"].items():
        assert critique(boxes, *data["image_size"])["risk_bucket"] == expected


def test_critic_flags_non_finite_box_as_ambiguous():
    report = critique([{"xyxy": [float("nan"), 2, 10, 20], "confidence": .9}], 100, 100)
    assert report["risk_bucket"] == "AMBIGUOUS"
    assert report["invalid_box_count"] == 1


def test_merge_does_not_mutate_baseline_and_reports_provenance():
    baseline = [{"xyxy": [0, 0, 10, 10], "class_id": 1, "confidence": .8, "provenance": "yolo_baseline"}]
    snapshot = json.dumps(baseline, sort_keys=True)
    result = merge_and_diff(baseline, [
        {"xyxy": [1, 1, 9, 9], "class_id": 1, "confidence": .9},
        {"xyxy": [20, 20, 30, 30], "class_id": 2, "confidence": .7},
    ])
    assert json.dumps(baseline, sort_keys=True) == snapshot
    assert result["version"] == "v1"
    assert result["baseline_unchanged"] is True
    assert len(result["diff"]["added"]) == 1
    assert result["diff"]["added"][0]["provenance"] == "repair"


def test_review_diff_counts_add_modify_remove():
    before = [{"xyxy": [0, 0, 10, 10], "class_id": 1}, {"xyxy": [30, 30, 40, 40], "class_id": 2}]
    after = [{"xyxy": [0, 0, 12, 12], "class_id": 1}, {"xyxy": [50, 50, 60, 60], "class_id": 3}]
    diff = compare_boxes(before, after, iou_threshold=.5)
    assert len(diff["modified"]) == 1
    assert len(diff["removed"]) == 1
    assert len(diff["added"]) == 1
    assert diff["edit_rate"] == 1.5


def test_dino_missing_local_model_is_explicitly_unavailable(tmp_path):
    result = GroundingDINOAdapter(tmp_path / "absent", ["car"]).predict("not-opened.jpg")
    assert result["status"] == "unavailable"
    assert result["boxes"] == []
    assert "missing" in result["error_reason"]


def test_sahi_failure_is_explicitly_unavailable():
    result = SAHIAdapter("missing-weights.pt").predict("missing-image.jpg")
    assert result["status"] == "unavailable"
    assert result["boxes"] == []
    assert result["error_reason"]
