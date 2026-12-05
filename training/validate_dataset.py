"""Validate BDD100K image and COCO annotation inputs without modifying them."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from collections import Counter
from pathlib import Path
from typing import Any

from PIL import Image, UnidentifiedImageError

IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


def validate_dataset(images_dir: str | Path, annotations_path: str | Path, class_map_path: str | Path, expected_images: int | None = 1000) -> dict[str, Any]:
    root = Path(images_dir)
    annotations_path, class_map_path = Path(annotations_path), Path(class_map_path)
    if not root.is_dir():
        raise FileNotFoundError(f"images_dir does not exist: {root}")
    if not annotations_path.is_file():
        raise FileNotFoundError(f"COCO annotations not found: {annotations_path}")
    if not class_map_path.is_file():
        raise FileNotFoundError(f"class_map not found: {class_map_path}")
    class_map = _read_class_map(class_map_path)
    coco = json.loads(annotations_path.read_text(encoding="utf-8"))
    images = coco.get("images", [])
    annotations = coco.get("annotations", [])
    categories = {int(category["id"]): str(category.get("name", "")).strip().lower()
                  for category in coco.get("categories", [])}
    allowed_names = {name.strip().lower() for name in class_map.values()}
    by_image: dict[int, list[dict[str, Any]]] = {int(image["id"]): [] for image in images}
    image_by_id = {int(image["id"]): image for image in images}
    errors: list[dict[str, Any]] = []
    warnings: list[str] = []
    for ann in annotations:
        image_id = int(ann.get("image_id", -1))
        if image_id not in by_image:
            errors.append({"type": "unknown_image_id", "annotation_id": ann.get("id"), "image_id": image_id})
            continue
        cat_id = int(ann.get("category_id", -1))
        if cat_id not in categories or categories[cat_id] not in allowed_names:
            errors.append({"type": "unknown_class_id", "annotation_id": ann.get("id"),
                           "category_id": cat_id, "category_name": categories.get(cat_id)})
        bbox = ann.get("bbox", [])
        image = image_by_id[image_id]
        try:
            bbox_values = [float(v) for v in bbox]
        except (TypeError, ValueError):
            bbox_values = []
        if len(bbox_values) != 4 or not all(math.isfinite(v) for v in bbox_values) or any(v < 0 for v in bbox_values):
            errors.append({"type": "invalid_bbox", "annotation_id": ann.get("id"), "bbox": bbox})
            continue
        x, y, width, height = bbox_values
        if width <= 0 or height <= 0 or x + width > int(image["width"]) or y + height > int(image["height"]):
            errors.append({"type": "bbox_out_of_bounds", "annotation_id": ann.get("id"), "bbox": bbox, "image_id": image_id})
        by_image[image_id].append(ann)

    hashes: dict[str, str] = {}
    corrupt, missing, duplicates = [], [], []
    image_rows = []
    seen_names = set()
    files = sorted(p for p in root.rglob("*") if p.is_file() and p.suffix.lower() in IMAGE_SUFFIXES)
    if expected_images is not None and len(images) != expected_images:
        warnings.append(f"Expected {expected_images} annotation images, found {len(images)}")
    for image in images:
        file_name = str(image.get("file_name", ""))
        rel = Path(file_name)
        if rel.is_absolute() or ".." in rel.parts:
            errors.append({"type": "unsafe_file_name", "file_name": file_name})
            continue
        path = root / rel
        seen_names.add(rel.as_posix())
        if not path.is_file():
            missing.append(file_name)
            continue
        try:
            with Image.open(path) as im:
                im.verify()
            with Image.open(path) as im:
                width, height = im.size
        except (UnidentifiedImageError, OSError, ValueError) as exc:
            corrupt.append({"file_name": file_name, "reason": str(exc)})
            continue
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest in hashes:
            duplicates.append({"file_name": file_name, "duplicate_of": hashes[digest], "sha256": digest})
        else:
            hashes[digest] = file_name
        if int(image.get("width", width)) != width or int(image.get("height", height)) != height:
            errors.append({"type": "dimension_mismatch", "file_name": file_name,
                           "coco": [image.get("width"), image.get("height")], "actual": [width, height]})
        image_rows.append({"image_id": int(image["id"]), "file_name": file_name, "width": width,
                           "height": height, "sha256": digest, "annotation_count": len(by_image[int(image["id"])])})

    if len(files) != len(images):
        warnings.append(f"Image directory has {len(files)} supported files; COCO has {len(images)} image entries")
    return {"image_count": len(images), "discovered_image_files": len(files),
            "annotation_count": len(annotations), "class_map": class_map,
            "class_histogram": dict(Counter(str(a.get("category_id")) for a in annotations)),
            "images": image_rows, "corrupt_images": corrupt, "missing_images": missing,
            "duplicate_images": duplicates, "errors": errors, "warnings": warnings,
            "valid": not errors and not corrupt and not missing}


def _read_class_map(path: Path) -> dict[int, str]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, dict) and "classes" in data:
        data = data["classes"]
    if isinstance(data, list):
        return {int(item["id"]): str(item["name"]) for item in data}
    return {int(key): str(value.get("name") if isinstance(value, dict) else value) for key, value in data.items()}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--images", required=True)
    parser.add_argument("--annotations", required=True)
    parser.add_argument("--class-map", required=True)
    parser.add_argument("--expected-images", type=int, default=1000)
    parser.add_argument("--output", default="dataset_validation.json")
    args = parser.parse_args()
    report = validate_dataset(args.images, args.annotations, args.class_map, args.expected_images)
    Path(args.output).write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: report[k] for k in ("image_count", "annotation_count", "valid", "errors", "warnings")}, indent=2))
    if not report["valid"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
