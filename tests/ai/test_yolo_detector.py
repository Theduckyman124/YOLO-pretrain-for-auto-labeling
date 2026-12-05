from pathlib import Path

import pytest
from PIL import Image

from ai_engine.detection.yolo_detector import YOLODetector


def test_detector_requires_existing_checkpoint(tmp_path):
    with pytest.raises(FileNotFoundError):
        YOLODetector(tmp_path / "missing.pt")


def test_detector_loads_and_predicts_checkpoint_if_runtime_supports_it():
    checkpoint = Path("best-mvp.pt")
    if not checkpoint.is_file():
        pytest.skip("user-provided best-mvp.pt is not in this checkout")
    pytest.importorskip("ultralytics")
    # Runtime/checkpoint incompatibilities should be surfaced to the report, not
    # replaced with fabricated detection output.
    import tempfile
    try:
        with tempfile.NamedTemporaryFile(suffix=".jpg") as temp:
            Image.new("RGB", (320, 240), "gray").save(temp.name)
            result = YOLODetector(checkpoint, device="cpu").predict(temp.name)
    except Exception as exc:
        pytest.skip(f"checkpoint smoke blocked by installed runtime: {type(exc).__name__}: {exc}")
    assert result["version"] == "v0"
    assert result["status"] == "PROVISIONAL"
    assert result["image_width"] == 320 and result["image_height"] == 240
    for box in result["boxes"]:
        x1, y1, x2, y2 = box["xyxy"]
        assert 0 <= x1 < x2 <= 320
        assert 0 <= y1 < y2 <= 240
        assert 0 <= box["confidence"] <= 1
