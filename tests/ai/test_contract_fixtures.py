import json
from pathlib import Path


def test_fixture_coco_has_expected_cvat_fields_and_valid_references():
    coco = json.loads(Path("tests/fixtures/cvat_coco_valid.json").read_text())
    image_ids = {image["id"] for image in coco["images"]}
    category_ids = {category["id"] for category in coco["categories"]}
    assert all(ann["image_id"] in image_ids and ann["category_id"] in category_ids for ann in coco["annotations"])
    assert all(len(ann["bbox"]) == 4 and ann["bbox"][2] > 0 and ann["bbox"][3] > 0 for ann in coco["annotations"])


def test_negative_coco_fixture_is_intentionally_invalid():
    coco = json.loads(Path("tests/fixtures/cvat_coco_invalid_ids.json").read_text())
    assert coco["annotations"][0]["image_id"] not in {image["id"] for image in coco["images"]}
    assert coco["annotations"][0]["category_id"] not in {category["id"] for category in coco["categories"]}
