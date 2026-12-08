"""CVAT-compatible COCO JSON export & import-review service (A3-06, AC10, H3)."""
from __future__ import annotations

import hashlib
import json
import uuid
from datetime import UTC, datetime
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.db.models import AnnotationVersion, Dataset, Image
from app.repositories.dataset_repo import apply_quality_status_filter
from app.schemas.common import BoxIn, compute_quality_status
from app.services.review_service import process_review_submission


def _parse_class_map(class_map: dict[str, Any]) -> dict[int, str]:
    parsed: dict[int, str] = {}
    for k, v in (class_map or {}).items():
        try:
            parsed[int(k)] = str(v)
        except (TypeError, ValueError):
            continue
    return parsed


def build_coco_export(
    db: Session,
    dataset: Dataset,
    scope: str = "provisional",
    quality_status: str | None = None,
) -> dict[str, Any]:
    """Export dataset annotations in CVAT-compatible COCO 1.0 JSON format."""
    class_map = _parse_class_map(dataset.class_map)
    categories = [
        {"id": cid, "name": cname, "supercategory": "bdd100k"}
        for cid, cname in sorted(class_map.items())
    ]

    stmt = (
        select(Image)
        .options(selectinload(Image.versions).selectinload(AnnotationVersion.boxes))
        .where(Image.dataset_id == dataset.id, Image.is_valid.is_(True))
    )
    stmt = apply_quality_status_filter(stmt, quality_status)
    stmt = stmt.order_by(Image.external_image_id.asc())
    images = db.scalars(stmt).all()

    coco_images: list[dict[str, Any]] = []
    coco_annotations: list[dict[str, Any]] = []
    ann_id = 1

    for img in images:
        sorted_versions = sorted(img.versions, key=lambda v: v.version_number)
        selected_version: AnnotationVersion | None = None

        if scope == "verified":
            verified = [v for v in sorted_versions if v.status == "VERIFIED"]
            selected_version = verified[-1] if verified else None
        elif scope == "provisional":
            provisional = [v for v in sorted_versions if v.status == "PROVISIONAL"]
            selected_version = provisional[-1] if provisional else None
        else:  # scope == "all" -> latest verified else latest provisional
            verified = [v for v in sorted_versions if v.status == "VERIFIED"]
            selected_version = (
                verified[-1] if verified else (sorted_versions[-1] if sorted_versions else None)
            )

        if scope == "verified" and selected_version is None:
            continue

        coco_images.append(
            {
                "id": img.external_image_id,
                "file_name": img.filename,
                "width": img.width or 0,
                "height": img.height or 0,
                "m24_image_uuid": str(img.id),
                "status": img.status,
                "quality_status": compute_quality_status(img.status, img.is_valid).value,
                "risk_bucket": img.risk_bucket,
            }
        )

        if selected_version is None:
            continue

        for box in selected_version.boxes:
            w = round(box.x2 - box.x1, 4)
            h = round(box.y2 - box.y1, 4)
            coco_annotations.append(
                {
                    "id": ann_id,
                    "image_id": img.external_image_id,
                    "category_id": box.class_id,
                    "bbox": [round(box.x1, 4), round(box.y1, 4), w, h],
                    "area": round(w * h, 4),
                    "iscrowd": 0,
                    "score": box.confidence,
                    "attributes": {
                        "version_id": str(selected_version.id),
                        "version_tag": selected_version.version_tag,
                        "status": selected_version.status,
                        "provenance": box.provenance,
                    },
                }
            )
            ann_id += 1

    return {
        "info": {
            "description": f"M24 COCO Export ({dataset.name}) - scope={scope}",
            "version": "1.0",
            "date_created": datetime.now(UTC).isoformat(),
            "dataset_id": str(dataset.id),
            "scope": scope,
            "quality_status_filter": quality_status,
        },
        "licenses": [],
        "categories": categories,
        "images": coco_images,
        "annotations": coco_annotations,
    }


def import_cvat_coco_review(
    db: Session,
    dataset: Dataset,
    raw_bytes: bytes,
    reviewer: str = "cvat_reviewer",
    import_batch_id: str | None = None,
) -> dict[str, Any]:
    """Import reviewed COCO JSON from CVAT, creating VERIFIED versions idempotently (AC10/AC11)."""
    try:
        coco = json.loads(raw_bytes.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid COCO JSON file: {exc}",
        ) from exc

    if not isinstance(coco, dict) or "images" not in coco or "annotations" not in coco:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="COCO JSON must be an object containing 'images' and 'annotations' arrays.",
        )

    if not isinstance(coco["images"], list) or not isinstance(coco["annotations"], list):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="COCO 'images' and 'annotations' must be lists.",
        )

    class_map = _parse_class_map(dataset.class_map)
    db_images = db.scalars(
        select(Image).where(Image.dataset_id == dataset.id, Image.is_valid.is_(True))
    ).all()
    by_external_id: dict[int, Image] = {img.external_image_id: img for img in db_images}
    by_filename: dict[str, Image] = {img.filename: img for img in db_images}

    # Resolve COCO image_id -> DB Image
    coco_img_to_db: dict[int, Image] = {}
    errors: list[dict[str, Any]] = []
    for entry in coco["images"]:
        if not isinstance(entry, dict) or "id" not in entry:
            errors.append({"type": "invalid_image_entry", "entry": entry})
            continue
        coco_id = entry["id"]
        file_name = entry.get("file_name")
        matched = by_external_id.get(coco_id) or (
            by_filename.get(file_name) if isinstance(file_name, str) else None
        )
        if matched is None:
            errors.append(
                {
                    "type": "unknown_image_id",
                    "coco_image_id": coco_id,
                    "file_name": file_name,
                }
            )
            continue
        coco_img_to_db[coco_id] = matched

    # Group valid COCO annotations per matched DB Image
    boxes_by_image: dict[uuid.UUID, list[BoxIn]] = {
        img.id: [] for img in coco_img_to_db.values()
    }
    for idx, ann in enumerate(coco["annotations"]):
        if not isinstance(ann, dict):
            errors.append({"type": "invalid_annotation", "index": idx})
            continue
        coco_img_id = ann.get("image_id")
        cat_id = ann.get("category_id")
        bbox = ann.get("bbox")
        if coco_img_id not in coco_img_to_db:
            errors.append(
                {
                    "type": "annotation_unknown_image_id",
                    "index": idx,
                    "image_id": coco_img_id,
                }
            )
            continue
        if not isinstance(cat_id, int) or cat_id not in class_map:
            errors.append(
                {
                    "type": "unknown_category_id",
                    "index": idx,
                    "category_id": cat_id,
                }
            )
            continue
        if not isinstance(bbox, list) or len(bbox) != 4:
            errors.append({"type": "invalid_bbox", "index": idx, "bbox": bbox})
            continue

        try:
            x, y, w, h = [float(v) for v in bbox]
        except (TypeError, ValueError):
            errors.append({"type": "non_numeric_bbox", "index": idx, "bbox": bbox})
            continue

        if x < 0 or y < 0 or w <= 0 or h <= 0:
            errors.append({"type": "out_of_bounds_bbox", "index": idx, "bbox": bbox})
            continue

        target_img = coco_img_to_db[coco_img_id]
        boxes_by_image[target_img.id].append(
            BoxIn(
                class_id=cat_id,
                class_name=class_map[cat_id],
                x1=x,
                y1=y,
                x2=x + w,
                y2=y + h,
                confidence=None,
                provenance="cvat_import",
            )
        )

    batch_key = import_batch_id or hashlib.sha256(raw_bytes).hexdigest()
    verified_count = 0
    replayed_count = 0
    memory_updates = 0
    reviews_summary: list[dict[str, Any]] = []

    for img in coco_img_to_db.values():
        deterministic_review_id = uuid.uuid5(
            uuid.NAMESPACE_URL, f"m24:cvat:{dataset.id}:{img.id}:{batch_key}"
        )
        review, is_replay = process_review_submission(
            db=db,
            dataset=dataset,
            image=img,
            review_id=deterministic_review_id,
            boxes_in=boxes_by_image[img.id],
            complete=True,
            source="cvat_import",
            reviewer=reviewer,
            notes=f"Imported from CVAT COCO (batch={batch_key[:12]})",
        )
        if is_replay:
            replayed_count += 1
        else:
            verified_count += 1
            if review.memory_updated:
                memory_updates += 1
        reviews_summary.append(
            {
                "image_id": str(img.id),
                "external_image_id": img.external_image_id,
                "review_id": str(review.review_id),
                "result_version_id": str(review.result_version_id),
                "edit_rate": review.edit_rate,
                "memory_updated": review.memory_updated,
                "idempotent_replay": is_replay,
            }
        )

    return {
        "dataset_id": str(dataset.id),
        "import_batch_key": batch_key[:16],
        "matched_images": len(coco_img_to_db),
        "verified_created": verified_count,
        "idempotent_replays": replayed_count,
        "memory_updates": memory_updates,
        "error_count": len(errors),
        "errors": errors,
        "reviews": reviews_summary,
    }
