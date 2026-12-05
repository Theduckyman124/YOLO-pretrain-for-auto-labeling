import pytest

from ai_engine.evaluation.metrics import evaluate_boxes
from ai_engine.evaluation.calibration import update_memory


def box(x1, y1, x2, y2, class_id=1):
    return {"xyxy": [x1, y1, x2, y2], "class_id": class_id}


def test_metrics_exact_match_and_one_new_false_positive():
    gt = [box(0, 0, 10, 10)]
    baseline = [box(0, 0, 10, 10)]
    predictions = [box(0, 0, 10, 10), box(30, 30, 40, 40, class_id=2)]
    result = evaluate_boxes(predictions, gt, baseline=baseline)
    assert (result["tp"], result["fp"], result["fn"]) == (1, 1, 0)
    assert result["precision"] == .5
    assert result["recall"] == 1
    assert result["f1"] == pytest.approx(2 / 3)
    assert result["delta_f1"] == pytest.approx(-1 / 3)
    assert result["new_fp_count"] == 1
    assert result["new_fp_rate"] == .5


def test_memory_update_uses_verified_non_test_only():
    result = update_memory(None, {"delta_f1": .2, "fp_rate": .1, "cost_ms": 40, "k": 1}, split="val")
    assert result["n"] == 1
    assert result["source"] == "val_calibration"
    with pytest.raises(ValueError, match="forbidden"):
        update_memory(result, {"delta_f1": .1, "fp_rate": .1, "cost_ms": 30}, split="test")
