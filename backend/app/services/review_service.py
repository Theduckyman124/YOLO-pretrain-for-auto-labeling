"""Unified Web & CVAT Review submission, IoU diff, v2 AL feedback & MemoryStat (T09)."""
from __future__ import annotations

import hashlib
import json
import uuid

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import (
    ActionEvent,
    AnnotationVersion,
    Box,
    CriticFeedback,
    Dataset,
    Image,
    MemoryStat,
    ReviewEvent,
)
from app.repositories.al_repository import ActiveLearningRepository
from app.repositories.annotation_repo import AnnotationRepository
from app.repositories.event_repo import EventRepository
from app.repositories.memory_repo import MemoryRepository
from app.schemas.common import BoxIn, ImageState
from app.services.al_engine_adapters import BoxInput, compute_v0_error_label

IOU_MATCH_THRESHOLD = 0.5
IOU_EXACT_THRESHOLD = 0.90


def compute_iou(
    a: tuple[float, float, float, float],
    b: tuple[float, float, float, float],
) -> float:
    ax1, ay1, ax2, ay2 = a
    bx1, by1, bx2, by2 = b
    ix1, iy1 = max(ax1, bx1), max(ay1, by1)
    ix2, iy2 = min(ax2, bx2), min(ay2, by2)
    iw, ih = max(0.0, ix2 - ix1), max(0.0, iy2 - iy1)
    inter = iw * ih
    if inter <= 0.0:
        return 0.0
    area_a = max(0.0, ax2 - ax1) * max(0.0, ay2 - ay1)
    area_b = max(0.0, bx2 - bx1) * max(0.0, by2 - by1)
    union = area_a + area_b - inter
    return inter / union if union > 0.0 else 0.0


def evaluate_boxes_against_gt(
    pred_boxes: list[tuple[int, float, float, float, float]],
    gt_boxes: list[tuple[int, float, float, float, float]],
) -> dict[str, float | int]:
    """Greedy IoU matching between predicted boxes and verified GT boxes."""
    matched_gt: set[int] = set()
    tp = 0
    modified = 0

    for p_cls, px1, py1, px2, py2 in pred_boxes:
        best_iou = 0.0
        best_idx = -1
        for idx, (g_cls, gx1, gy1, gx2, gy2) in enumerate(gt_boxes):
            if idx in matched_gt or g_cls != p_cls:
                continue
            iou = compute_iou((px1, py1, px2, py2), (gx1, gy1, gx2, gy2))
            if iou > best_iou:
                best_iou = iou
                best_idx = idx
        if best_idx >= 0 and best_iou >= IOU_MATCH_THRESHOLD:
            matched_gt.add(best_idx)
            tp += 1
            if best_iou < IOU_EXACT_THRESHOLD:
                modified += 1

    fp = len(pred_boxes) - tp  # Removed by reviewer
    fn = len(gt_boxes) - tp  # Added by reviewer

    precision = tp / (tp + fp) if (tp + fp) > 0 else (1.0 if len(gt_boxes) == 0 else 0.0)
    recall = tp / (tp + fn) if (tp + fn) > 0 else (1.0 if len(pred_boxes) == 0 else 0.0)
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0
    denom = max(len(pred_boxes), len(gt_boxes), 1)
    edit_rate = round((fn + modified + fp) / denom, 4)
    fp_rate = round(fp / len(pred_boxes), 4) if pred_boxes else 0.0

    return {
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "added_boxes": fn,
        "modified_boxes": modified,
        "removed_boxes": fp,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
        "edit_rate": edit_rate,
        "fp_rate": fp_rate,
    }


def compute_review_payload_hash(
    image_id: uuid.UUID,
    reviewed_version_id: uuid.UUID | None,
    complete: bool,
    source: str,
    boxes_in: list[BoxIn],
) -> str:
    """Deterministic SHA-256 hash of a review submission payload for idempotency conflict checks."""
    canonical_boxes = sorted(
        [
            {
                "class_id": b.class_id,
                "x1": round(float(b.x1), 4),
                "y1": round(float(b.y1), 4),
                "x2": round(float(b.x2), 4),
                "y2": round(float(b.y2), 4),
            }
            for b in boxes_in
        ],
        key=lambda d: (d["class_id"], d["x1"], d["y1"], d["x2"], d["y2"]),
    )
    body = {
        "image_id": str(image_id),
        "reviewed_version_id": str(reviewed_version_id) if reviewed_version_id else None,
        "complete": bool(complete),
        "source": source,
        "boxes": canonical_boxes,
    }
    raw = json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _parse_valid_class_ids(class_map: dict | None) -> set[int]:
    valid: set[int] = set()
    for k in (class_map or {}).keys():
        try:
            valid.add(int(k))
        except (TypeError, ValueError):
            continue
    return valid


def _validate_review_boxes(dataset: Dataset, image: Image, boxes_in: list[BoxIn]) -> None:
    """Validate boxes against dataset.class_map and image dimensions (HTTP 422 on invalid input)."""
    valid_classes = _parse_valid_class_ids(dataset.class_map)
    for idx, b in enumerate(boxes_in):
        if valid_classes and b.class_id not in valid_classes:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=(
                    f"Box[{idx}] has class_id={b.class_id} which is not in dataset class_map "
                    f"({sorted(valid_classes)})."
                ),
            )
        if b.x1 < 0.0 or b.y1 < 0.0 or b.x2 <= b.x1 or b.y2 <= b.y1:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Box[{idx}] has invalid coordinates ({b.x1}, {b.y1}, {b.x2}, {b.y2}).",
            )
        if image.width is not None and image.width > 0 and b.x2 > float(image.width) + 1e-3:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Box[{idx}] x2={b.x2} exceeds image width={image.width}.",
            )
        if image.height is not None and image.height > 0 and b.y2 > float(image.height) + 1e-3:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Box[{idx}] y2={b.y2} exceeds image height={image.height}.",
            )


def _belongs_to_v0_lineage(
    target: AnnotationVersion,
    baseline_v0: AnnotationVersion | None,
    versions_by_id: dict[uuid.UUID, AnnotationVersion],
) -> bool:
    if baseline_v0 is None:
        return True
    cur: AnnotationVersion | None = target
    visited: set[uuid.UUID] = set()
    while cur is not None:
        if cur.id == baseline_v0.id:
            return True
        if cur.id in visited:
            return False
        visited.add(cur.id)
        if cur.parent_version_id is None:
            return False
        cur = versions_by_id.get(cur.parent_version_id)
    return False


def _find_last_repair_action(db: Session, image_id: uuid.UUID) -> tuple[str | None, int]:
    stmt = (
        select(ActionEvent)
        .where(
            ActionEvent.image_id == image_id,
            ActionEvent.action.in_(["SAHI", "DINO", "REVIEW", "STOP"]),
        )
        .order_by(ActionEvent.created_at.desc())
        .limit(1)
    )
    ev = db.scalars(stmt).first()
    if ev is None:
        return None, 0
    return ev.action, ev.latency_ms


def _update_memory_stat(
    db: Session,
    risk_bucket: str,
    action: str,
    delta_f1: float,
    new_fp_rate: float,
    cost_ms: float,
) -> MemoryStat:
    """Update MemoryStat with Bayesian smoothing toward cold-start prior (AC07/AC09)."""
    mem_repo = MemoryRepository(db)
    stat = mem_repo.get_stat(risk_bucket=risk_bucket, action=action)
    if stat is None:
        stat = MemoryStat(
            risk_bucket=risk_bucket,
            action=action,
            n=0,
            k=0,
            delta_f1=0.0,
            fp_rate=0.05,
            avg_cost_ms=0.0,
            prior_n=5.0,
            prior_delta_f1=0.0,
            prior_fp_rate=0.05,
            prior_cost_ms=0.0,
            stat_source="cold_prior",
        )
        db.add(stat)
        db.flush()

    prev_n = stat.n
    new_n = prev_n + 1
    improved = 1 if delta_f1 > 0.0 else 0

    prev_denom = prev_n + stat.prior_n
    obs_delta_sum = (stat.delta_f1 * prev_denom) - (stat.prior_delta_f1 * stat.prior_n)
    obs_fp_sum = (stat.fp_rate * prev_denom) - (stat.prior_fp_rate * stat.prior_n)
    obs_cost_sum = (stat.avg_cost_ms * prev_denom) - (stat.prior_cost_ms * stat.prior_n)

    new_denom = new_n + stat.prior_n
    stat.n = new_n
    stat.k = stat.k + improved
    stat.delta_f1 = round(
        (obs_delta_sum + delta_f1 + stat.prior_delta_f1 * stat.prior_n) / new_denom, 6
    )
    smoothed_fp = (obs_fp_sum + new_fp_rate + stat.prior_fp_rate * stat.prior_n) / new_denom
    stat.fp_rate = round(min(1.0, max(0.0, smoothed_fp)), 6)
    smoothed_cost = (obs_cost_sum + cost_ms + stat.prior_cost_ms * stat.prior_n) / new_denom
    stat.avg_cost_ms = round(max(0.0, smoothed_cost), 2)
    stat.stat_source = "observed"
    return stat


def process_review_submission(
    db: Session,
    dataset: Dataset,
    image: Image,
    review_id: uuid.UUID,
    boxes_in: list[BoxIn],
    complete: bool,
    source: str,
    reviewer: str,
    base_version_id: uuid.UUID | None = None,
    reviewed_version_id: uuid.UUID | None = None,
    idempotency_key: str | None = None,
    round_id: uuid.UUID | None = None,
    notes: str | None = None,
) -> tuple[ReviewEvent, bool, CriticFeedback | None]:
    """Process a human/CVAT review atomically and enforce all v1 + v2 M24 invariants (T09).

    Returns: (review_event, idempotent_replay, created_or_active_feedback)
    """
    effective_reviewed_vid = reviewed_version_id or base_version_id
    effective_key = idempotency_key or str(review_id)
    payload_hash = compute_review_payload_hash(
        image_id=image.id,
        reviewed_version_id=effective_reviewed_vid,
        complete=complete,
        source=source,
        boxes_in=boxes_in,
    )

    event_repo = EventRepository(db)
    al_repo = ActiveLearningRepository(db)

    # 1. Strict idempotency lookup (same key + same payload -> replay; different payload -> 409)
    existing = event_repo.get_review_by_idempotency_key(effective_key)
    if existing is None:
        existing = event_repo.get_review_by_review_id(review_id)
    if existing is not None:
        if existing.payload_hash is not None and existing.payload_hash != payload_hash:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    f"Idempotency key conflict for '{effective_key}': "
                    "key was already used with a different review payload."
                ),
            )
        existing_fb = db.scalars(
            select(CriticFeedback).where(CriticFeedback.review_event_id == existing.id).limit(1)
        ).first()
        return existing, True, existing_fb

    # 2. Validate boxes against dataset.class_map and image bounds (422)
    _validate_review_boxes(dataset=dataset, image=image, boxes_in=boxes_in)

    # 3. Validate reviewed_version_id strictly against image, v0 lineage & latest version (409)
    ann_repo = AnnotationRepository(db)
    versions = list(ann_repo.list_versions_for_image(image.id))
    versions_by_id = {v.id: v for v in versions}
    baseline_v0 = next((v for v in versions if v.is_baseline or v.version_number == 0), None)

    base_version: AnnotationVersion | None = None
    if effective_reviewed_vid is not None:
        base_version = versions_by_id.get(effective_reviewed_vid)
        if base_version is None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    f"reviewed_version_id={effective_reviewed_vid} does not exist "
                    f"or does not belong to image {image.id}."
                ),
            )
        if not _belongs_to_v0_lineage(base_version, baseline_v0, versions_by_id):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    f"reviewed_version_id={effective_reviewed_vid} is not connected "
                    "to immutable baseline v0 lineage."
                ),
            )
        latest_version = versions[-1]
        if base_version.id != latest_version.id:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    f"Stale reviewed_version_id={effective_reviewed_vid}: "
                    f"latest version is {latest_version.id} ({latest_version.version_tag}). "
                    "Reload latest annotations before submitting."
                ),
            )
    elif versions:
        base_version = versions[-1]

    # 4. Build new AnnotationVersion (PROVISIONAL draft if incomplete; VERIFIED if complete)
    next_num = ann_repo.next_version_number(image.id)
    if next_num == 0:
        next_num = 1  # Keep version_number=0 reserved exclusively for YOLO v0

    version_status = "VERIFIED" if complete else "PROVISIONAL"
    version_source = (
        "cvat_import"
        if source == "cvat_import"
        else ("web_review" if complete else "web_draft")
    )
    box_provenance = "cvat_import" if source == "cvat_import" else "human"

    gt_tuples = [(b.class_id, b.x1, b.y1, b.x2, b.y2) for b in boxes_in]
    base_tuples = (
        [(b.class_id, b.x1, b.y1, b.x2, b.y2) for b in base_version.boxes]
        if base_version is not None
        else []
    )
    eval_base = evaluate_boxes_against_gt(base_tuples, gt_tuples)

    delta_f1: float | None = None
    if baseline_v0 is not None and base_version is not None and baseline_v0.id != base_version.id:
        v0_tuples = [(b.class_id, b.x1, b.y1, b.x2, b.y2) for b in baseline_v0.boxes]
        eval_v0 = evaluate_boxes_against_gt(v0_tuples, gt_tuples)
        delta_f1 = round(float(eval_base["f1"]) - float(eval_v0["f1"]), 4)
    elif base_version is not None:
        delta_f1 = 0.0

    new_version = AnnotationVersion(
        image_id=image.id,
        parent_version_id=base_version.id if base_version is not None else None,
        version_number=next_num,
        version_tag=f"verified_{next_num}" if complete else f"draft_{next_num}",
        status=version_status,
        source=version_source,
        is_baseline=False,
        diff_summary={
            "added": eval_base["added_boxes"],
            "modified": eval_base["modified_boxes"],
            "removed": eval_base["removed_boxes"],
            "edit_rate": eval_base["edit_rate"],
        },
    )
    new_version.boxes = [
        Box(
            class_id=b.class_id,
            class_name=b.class_name,
            x1=b.x1,
            y1=b.y1,
            x2=b.x2,
            y2=b.y2,
            confidence=b.confidence,
            provenance=b.provenance or box_provenance,
            attributes=b.attributes,
        )
        for b in boxes_in
    ]
    db.add(new_version)
    db.flush()

    # 5. Update image status & Active Learning selection state
    open_selection = al_repo.get_open_selection_for_image(image.id, round_id=round_id)
    effective_round_id = round_id or (
        open_selection.round_id if open_selection is not None else None
    )

    if complete:
        image.status = ImageState.VERIFIED.value
        if open_selection is not None:
            open_selection.review_status = "VERIFIED"
            open_selection.verified_version_id = new_version.id
    else:
        if image.status == ImageState.REVIEW_REQUIRED.value:
            image.status = ImageState.IN_REVIEW.value
        if open_selection is not None and open_selection.review_status == "PENDING":
            open_selection.review_status = "IN_REVIEW"

    # 6. v1 MemoryStat update (strictly gated: complete=True and split != 'test')
    effective_split = (
        image.split if image.split != "unassigned" else dataset.split
    )
    is_test_split = (image.split == "test") or (dataset.split == "test")
    evaluated_action, action_latency_ms = _find_last_repair_action(db, image.id)

    memory_updated = False
    memory_skip_reason: str | None = None
    if not complete:
        memory_skip_reason = "incomplete_review"
    elif is_test_split:
        memory_skip_reason = "test_split_blocked"
    elif image.risk_bucket is None or evaluated_action is None:
        memory_skip_reason = "missing_risk_or_action"
    else:
        _update_memory_stat(
            db=db,
            risk_bucket=image.risk_bucket,
            action=evaluated_action,
            delta_f1=delta_f1 or 0.0,
            new_fp_rate=float(eval_base["fp_rate"]),
            cost_ms=float(action_latency_ms),
        )
        memory_updated = True

    review = ReviewEvent(
        review_id=review_id,
        idempotency_key=effective_key,
        payload_hash=payload_hash,
        dataset_id=dataset.id,
        image_id=image.id,
        base_version_id=base_version.id if base_version is not None else None,
        reviewed_version_id=base_version.id if base_version is not None else None,
        result_version_id=new_version.id,
        source=source,
        reviewer=reviewer,
        complete=complete,
        risk_bucket=image.risk_bucket,
        evaluated_action=evaluated_action,
        added_boxes=int(eval_base["added_boxes"]),
        modified_boxes=int(eval_base["modified_boxes"]),
        removed_boxes=int(eval_base["removed_boxes"]),
        edit_rate=float(eval_base["edit_rate"]),
        delta_f1=delta_f1,
        new_fp_rate=float(eval_base["fp_rate"]),
        memory_updated=memory_updated,
        memory_skip_reason=memory_skip_reason,
        notes=notes,
    )
    db.add(review)
    db.flush()

    # 7. v2 Append-only CriticFeedback (ONLY when complete=True & baseline v0 exists)
    created_feedback: CriticFeedback | None = None
    if complete and baseline_v0 is not None:
        v0_box_inputs = [
            BoxInput(
                class_id=b.class_id,
                x1=float(b.x1),
                y1=float(b.y1),
                x2=float(b.x2),
                y2=float(b.y2),
                confidence=b.confidence,
                box_id=str(b.id),
                class_name=b.class_name,
            )
            for b in baseline_v0.boxes
        ]
        ver_box_inputs = [
            BoxInput(
                class_id=b.class_id,
                x1=float(b.x1),
                y1=float(b.y1),
                x2=float(b.x2),
                y2=float(b.y2),
                confidence=b.confidence,
                box_id=str(b.id),
                class_name=b.class_name,
            )
            for b in new_version.boxes
        ]
        err_res = compute_v0_error_label(
            v0_id=str(baseline_v0.id),
            verified_version_id=str(new_version.id),
            v0_boxes=v0_box_inputs,
            verified_boxes=ver_box_inputs,
            iou_threshold=IOU_MATCH_THRESHOLD,
        )
        fb = CriticFeedback(
            dataset_id=dataset.id,
            image_id=image.id,
            v0_id=baseline_v0.id,
            verified_version_id=new_version.id,
            review_event_id=review.id,
            round_id=effective_round_id,
            label_rule_version=err_res.label_rule_version,
            y=err_res.y,
            matched_count=err_res.matched_count,
            unmatched_v0_count=err_res.unmatched_v0_count,
            unmatched_verified_count=err_res.unmatched_verified_count,
            error_types=err_res.error_types,
            split=effective_split,
            source_group=image.source_group,
            is_active=True,
            details=err_res.details,
        )
        created_feedback = al_repo.append_feedback(fb)

    # 8. Refresh round progress counters within the exact same transaction
    if effective_round_id is not None:
        al_repo.refresh_round_progress(effective_round_id)

    db.commit()
    db.refresh(review)
    if created_feedback is not None:
        db.refresh(created_feedback)
    return review, False, created_feedback
