import json
from pathlib import Path

import pytest
from PIL import Image

from training.prepare_dataset import prepare_dataset
from training.validate_dataset import validate_dataset


def _dataset(tmp_path: Path):
    images = tmp_path / "images"
    images.mkdir()
    entries, annotations = [], []
    # Groups are explicitly video/source-aware so test asserts no leakage.
    for i in range(10):
        name = f"frame_{i}.jpg"
        Image.new("RGB", (100, 80), (i * 10, 20, 30)).save(images / name)
        entries.append({"id": i + 1, "file_name": name, "width": 100, "height": 80,
                        "source_group": f"video_{i // 2}"})
        annotations.append({"id": i + 1, "image_id": i + 1, "category_id": 1,
                            "bbox": [10, 10, 20, 20]})
    # COCO IDs are 1-based here while the YOLO class map uses class ID 0.
    coco = {"images": entries, "annotations": annotations, "categories": [{"id": 1, "name": "car"}]}
    ann_path = tmp_path / "coco.json"
    ann_path.write_text(json.dumps(coco))
    class_path = tmp_path / "classes.json"
    class_path.write_text(json.dumps({"0": "car"}))
    return images, ann_path, class_path


def test_validator_flags_bbox_out_of_bounds(tmp_path):
    images, ann, classes = _dataset(tmp_path)
    data = json.loads(ann.read_text())
    data["annotations"][0]["bbox"] = [95, 70, 20, 20]
    ann.write_text(json.dumps(data))
    result = validate_dataset(images, ann, classes, expected_images=10)
    assert not result["valid"]
    assert any(item["type"] == "bbox_out_of_bounds" for item in result["errors"])


def test_validator_flags_non_finite_bbox_instead_of_crashing(tmp_path):
    images, ann, classes = _dataset(tmp_path)
    data = json.loads(ann.read_text())
    data["annotations"][0]["bbox"] = [10, 10, float("nan"), 20]
    ann.write_text(json.dumps(data))
    result = validate_dataset(images, ann, classes, expected_images=10)
    assert any(item["type"] == "invalid_bbox" for item in result["errors"])


def test_prepare_writes_yolo_labels_and_has_no_source_group_leakage(tmp_path):
    images, ann, classes = _dataset(tmp_path)
    out = tmp_path / "prepared"
    manifest = prepare_dataset(images, ann, classes, out, expected_images=10, seed=24)
    assert manifest["image_count"] == 10
    assert not any(manifest["source_group_overlap"].values())
    assert (out / "data.yaml").is_file()
    assert len(list(out.glob("labels/*/*.txt"))) == 10
    label = next(out.glob("labels/*/*.txt"))
    assert label.read_text().startswith("0 ")


def test_validator_rejects_unsafe_annotation_path(tmp_path):
    images, ann, classes = _dataset(tmp_path)
    data = json.loads(ann.read_text())
    data["images"][0]["file_name"] = "../outside.jpg"
    ann.write_text(json.dumps(data))
    result = validate_dataset(images, ann, classes, expected_images=10)
    assert any(item["type"] == "unsafe_file_name" for item in result["errors"])


def test_prepare_refuses_to_fake_source_groups(tmp_path):
    images, ann, classes = _dataset(tmp_path)
    data = json.loads(ann.read_text())
    for image in data["images"]:
        image.pop("source_group")
    ann.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="source_group metadata"):
        prepare_dataset(images, ann, classes, tmp_path / "prepared", expected_images=10)
