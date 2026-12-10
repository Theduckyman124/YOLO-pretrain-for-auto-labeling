"""CVAT-compatible COCO JSON export & v2 unified import-review service (T09 / AC10 / N05)."""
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
    """Export dataset annotations in CVAT-compatible COCO 1.0 JSON format with version mapping."""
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
        baseline_v0 = next(
            (v for v in sorted_versions if v.is_baseline or v.version_number == 0), None
        )
        latest_version = sorted_versions[-1] if sorted_versions else None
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
                "m24_v0_version_id": str(baseline_v0.id) if baseline_v0 else None,
                "m24_version_id": str(selected_version.id) if selected_version else None,
                "m24_latest_version_id": str(latest_version.id) if latest_version else None,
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
            "version": "1.1",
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


def _parse_optional_uuid(
    value: Any, field_name: str, errors: list[dict[str, Any]]
) -> uuid.UUID | None:
    if value is None or value == "":
        return None
    try:
        return uuid.UUID(str(value))
    except ValueError:
        errors.append({"type": "invalid_version_uuid", "field": field_name, "value": value})
        return None


def import_cvat_coco_review(
    db: Session,
    dataset: Dataset,
    raw_bytes: bytes,
    reviewer: str = "cvat_reviewer",
    import_batch_id: str | None = None,
    confirm_full_image: bool = False,
    strict_validation: bool = True,
    round_id: uuid.UUID | None = None,
) -> dict[str, Any]:
    """Import reviewed COCO JSON from CVAT using the exact same rules as Web Review (T09 / N05).

    - confirm_full_image=False: saves PROVISIONAL drafts only (no VERIFIED/feedbacks).
    - confirm_full_image=True: creates VERIFIED + critic_feedbacks + updates MemoryStat.
    - strict_validation=True: invalid image/category/bbox mapping raises HTTP 422 before committing.
    - Stale m24_version_id / reviewed_version_id raises HTTP 409 Conflict.
    """
    try:
        coco = json.loads(raw_bytes.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Invalid COCO JSON file: {exc}",
        ) from exc

    if not isinstance(coco, dict) or "images" not in coco or "annotations" not in coco:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="COCO JSON must be an object containing 'images' and 'annotations' arrays.",
        )

    if not isinstance(coco["images"], list) or not isinstance(coco["annotations"], list):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="COCO 'images' and 'annotations' must be lists.",
        )

    class_map = _parse_class_map(dataset.class_map)
    db_images = db.scalars(
        select(Image).where(Image.dataset_id == dataset.id, Image.is_valid.is_(True))
    ).all()
    by_external_id: dict[int, Image] = {img.external_image_id: img for img in db_images}
    by_filename: dict[str, Image] = {img.filename: img for img in db_images}
    by_uuid: dict[str, Image] = {str(img.id): img for img in db_images}

    # Resolve COCO image_id -> DB Image & optional reviewed_version_id mapping
    coco_img_to_db: dict[int, Image] = {}
    reviewed_vid_by_image: dict[uuid.UUID, uuid.UUID | None] = {}
    errors: list[dict[str, Any]] = []

    for entry in coco["images"]:
        if not isinstance(entry, dict) or "id" not in entry:
            errors.append({"type": "invalid_image_entry", "entry": entry})
            continue
        coco_id = entry["id"]
        file_name = entry.get("file_name")
        img_uuid = entry.get("m24_image_uuid")
        matched = (
            (by_uuid.get(str(img_uuid)) if img_uuid else None)
            or by_external_id.get(coco_id)
            or (by_filename.get(file_name) if isinstance(file_name, str) else None)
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
        raw_vid = (
            entry.get("reviewed_version_id")
            or entry.get("m24_version_id")
            or entry.get("m24_latest_version_id")
        )
        reviewed_vid_by_image[matched.id] = _parse_optional_uuid(
            raw_vid, "m24_version_id", errors
        )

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

        target_img = coco_img_to_db[coco_img_id]
        if x < 0 or y < 0 or w <= 0 or h <= 0:
            errors.append({"type": "out_of_bounds_bbox", "index": idx, "bbox": bbox})
            continue
        if (
            target_img.width is not None
            and target_img.width > 0
            and (x + w) > float(target_img.width) + 1e-3
        ) or (
            target_img.height is not None
            and target_img.height > 0
            and (y + h) > float(target_img.height) + 1e-3
        ):
            errors.append(
                {
                    "type": "bbox_exceeds_image_bounds",
                    "index": idx,
                    "bbox": bbox,
                    "image_size": [target_img.width, target_img.height],
                }
            )
            continue

        # Fallback: extract version_id from annotation attributes if image entry didn't include it
        attrs = ann.get("attributes")
        if (
            isinstance(attrs, dict)
            and reviewed_vid_by_image.get(target_img.id) is None
            and attrs.get("version_id")
        ):
            reviewed_vid_by_image[target_img.id] = _parse_optional_uuid(
                attrs.get("version_id"), "attributes.version_id", errors
            )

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

    if strict_validation and errors:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "message": "CVAT COCO import failed strict mapping/bbox validation.",
                "error_count": len(errors),
                "errors": errors,
            },
        )

    batch_key = import_batch_id or hashlib.sha256(raw_bytes).hexdigest()
    verified_count = 0
    draft_count = 0
    replayed_count = 0
    memory_updates = 0
    feedback_count = 0
    reviews_summary: list[dict[str, Any]] = []

    for img in coco_img_to_db.values():
        mode_tag = "verified" if confirm_full_image else "draft"
        idem_key = f"cvat:{dataset.id}:{img.id}:{batch_key[:32]}:{mode_tag}"
        deterministic_review_id = uuid.uuid5(uuid.NAMESPACE_URL, f"m24:{idem_key}")
        review, is_replay, feedback = process_review_submission(
            db=db,
            dataset=dataset,
            image=img,
            review_id=deterministic_review_id,
            boxes_in=boxes_by_image[img.id],
            complete=confirm_full_image,
            source="cvat_import",
            reviewer=reviewer,
            reviewed_version_id=reviewed_vid_by_image.get(img.id),
            idempotency_key=idem_key,
            round_id=round_id,
            notes=(
                f"Imported from CVAT COCO (batch={batch_key[:12]}, "
                f"confirm_full_image={confirm_full_image})"
            ),
        )
        if is_replay:
            replayed_count += 1
        elif confirm_full_image:
            verified_count += 1
            if review.memory_updated:
                memory_updates += 1
            if feedback is not None:
                feedback_count += 1
        else:
            draft_count += 1

        reviews_summary.append(
            {
                "image_id": str(img.id),
                "external_image_id": img.external_image_id,
                "review_id": str(review.review_id),
                "result_version_id": str(review.result_version_id),
                "complete": review.complete,
                "edit_rate": review.edit_rate,
                "memory_updated": review.memory_updated,
                "feedback_id": str(feedback.id) if feedback is not None else None,
                "error_label_y": int(feedback.y) if feedback is not None else None,
                "idempotent_replay": is_replay,
            }
        )

    return {
        "dataset_id": str(dataset.id),
        "import_batch_key": batch_key[:16],
        "confirm_full_image": confirm_full_image,
        "matched_images": len(coco_img_to_db),
        "verified_created": verified_count,
        "drafts_created": draft_count,
        "feedbacks_created": feedback_count,
        "idempotent_replays": replayed_count,
        "memory_updates": memory_updates,
        "error_count": len(errors),
        "errors": errors,
        "reviews": reviews_summary,
    }
