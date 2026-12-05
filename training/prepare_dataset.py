"""Create source-grouped train/val/test YOLO labels and a reproducible manifest."""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import shutil
from pathlib import Path
from typing import Any

import yaml

try:  # Support both ``python -m training.prepare_dataset`` and direct execution.
    from .validate_dataset import _read_class_map, validate_dataset
except ImportError:  # pragma: no cover - direct script entry point
    from validate_dataset import _read_class_map, validate_dataset


def prepare_dataset(images_dir: str | Path, annotations_path: str | Path, class_map_path: str | Path, output_dir: str | Path, *, expected_images: int | None = 1000, seed: int = 24, ratios: dict[str, float] | None = None) -> dict[str, Any]:
    report = validate_dataset(images_dir, annotations_path, class_map_path, expected_images)
    if not report["valid"]:
        raise ValueError(f"Dataset validation failed: {len(report['errors'])} errors, {len(report['corrupt_images'])} corrupt, {len(report['missing_images'])} missing")
    ratios = ratios or {"train": 0.8, "val": 0.1, "test": 0.1}
    if set(ratios) != {"train", "val", "test"} or any(v <= 0 for v in ratios.values()) or abs(sum(ratios.values()) - 1) > 1e-8:
        raise ValueError("ratios must be positive train/val/test proportions summing to 1")
    root, out = Path(images_dir), Path(output_dir)
    classes = _read_class_map(Path(class_map_path))
    coco = json.loads(Path(annotations_path).read_text(encoding="utf-8"))
    class_id_by_name = {name.strip().lower(): class_id for class_id, name in classes.items()}
    category_map = {}
    for category in coco.get("categories", []):
        category_id = int(category["id"])
        class_name = str(category.get("name", "")).strip().lower()
        if class_name not in class_id_by_name:
            raise ValueError(f"COCO category {category_id} ({class_name!r}) has no matching class-map entry")
        category_map[category_id] = class_id_by_name[class_name]
    annotations: dict[int, list[dict[str, Any]]] = {}
    for ann in coco.get("annotations", []):
        annotations.setdefault(int(ann["image_id"]), []).append(ann)
    grouped: dict[str, list[dict[str, Any]]] = {}
    duplicate_names = {item["file_name"] for item in report["duplicate_images"]}
    for image in coco["images"]:
        if str(image.get("file_name")) in duplicate_names:
            continue
        group = _get_source_group(image)
        if not group:
            raise ValueError(
                f"image {image.get('file_name')} has no source/video/sequence group; "
                "provide source_group metadata to prevent frame leakage"
            )
        grouped.setdefault(group, []).append(image)
    rng = random.Random(seed)
    groups = list(grouped)
    rng.shuffle(groups)
    target = {name: len(coco["images"]) * ratio for name, ratio in ratios.items()}
    assigned: dict[str, list[str]] = {name: [] for name in ratios}
    counts = {name: 0 for name in ratios}
    for group in groups:
        split = min(ratios, key=lambda name: (counts[name] / max(target[name], 1), name))
        assigned[split].append(group)
        counts[split] += len(grouped[group])

    rows = []
    for split, split_groups in assigned.items():
        split_root = out / "images" / split
        labels_root = out / "labels" / split
        split_root.mkdir(parents=True, exist_ok=True)
        labels_root.mkdir(parents=True, exist_ok=True)
        for group in split_groups:
            for image in grouped[group]:
                rel = Path(image["file_name"])
                source = root / rel
                destination = split_root / rel
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, destination)
                w, h = int(image["width"]), int(image["height"])
                lines = []
                for ann in annotations.get(int(image["id"]), []):
                    cat = int(ann["category_id"])
                    if cat not in category_map:
                        raise ValueError(f"category_id {cat} absent from COCO categories")
                    x, y, bw, bh = map(float, ann["bbox"])
                    cx, cy = (x + bw / 2) / w, (y + bh / 2) / h
                    lines.append(f"{category_map[cat]} {cx:.8f} {cy:.8f} {bw / w:.8f} {bh / h:.8f}")
                label_rel = rel.with_suffix(".txt")
                label_path = labels_root / label_rel
                label_path.parent.mkdir(parents=True, exist_ok=True)
                label_path.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")
                rows.append({"image_id": int(image["id"]), "file_name": rel.as_posix(),
                             "output_image": str((Path("images") / split / rel.name).as_posix()),
                             "output_label": str((Path("labels") / split / label_rel).as_posix()),
                             "source_group": group, "split": split,
                             "sha256": hashlib.sha256(source.read_bytes()).hexdigest()})
    names = [classes[i] for i in sorted(classes)]
    data_yaml = {"path": str(out.resolve()), "train": "images/train", "val": "images/val",
                 "test": "images/test", "nc": len(names), "names": names}
    (out / "data.yaml").write_text(yaml.safe_dump(data_yaml, sort_keys=False, allow_unicode=True), encoding="utf-8")
    used_groups = {split: set(gs) for split, gs in assigned.items()}
    manifest = {"seed": seed, "expected_images": expected_images, "source_image_count": len(coco["images"]),
                "excluded_duplicates": report["duplicate_images"], "image_count": len(rows),
                "split_group_counts": {k: len(v) for k, v in assigned.items()},
                "split_image_counts": counts, "source_group_overlap": {
                    "train_val": sorted(used_groups["train"] & used_groups["val"]),
                    "train_test": sorted(used_groups["train"] & used_groups["test"]),
                    "val_test": sorted(used_groups["val"] & used_groups["test"])},
                "class_map": {str(k): v for k, v in classes.items()}, "images": rows}
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    return manifest


def _source_group(file_name: str) -> str:
    """Deprecated private helper retained for backwards compatibility."""
    return Path(file_name).stem


def _get_source_group(image: dict[str, Any]) -> str | None:
    for key in ("source_group", "videoName", "video_name", "sequence", "sequence_id"):
        value = image.get(key)
        if value:
            return str(value)
    attributes = image.get("attributes")
    if isinstance(attributes, dict):
        for key in ("videoName", "video_name", "sequence", "sequence_id"):
            if attributes.get(key):
                return str(attributes[key])
    return None


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--images", required=True)
    parser.add_argument("--annotations", required=True)
    parser.add_argument("--class-map", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--expected-images", type=int, default=1000)
    parser.add_argument("--seed", type=int, default=24)
    args = parser.parse_args()
    manifest = prepare_dataset(args.images, args.annotations, args.class_map, args.output,
                               expected_images=args.expected_images, seed=args.seed)
    print(json.dumps({"image_count": manifest["image_count"], "split_image_counts": manifest["split_image_counts"],
                      "source_group_overlap": manifest["source_group_overlap"]}, indent=2))


if __name__ == "__main__":
    main()
