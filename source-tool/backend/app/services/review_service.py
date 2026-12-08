"""Review submission, IoU edit-rate diff & MemoryStat smoothing service (A3-05)."""
from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import (
    ActionEvent,
    AnnotationVersion,
    Box,
    Dataset,
    Image,
    MemoryStat,
    ReviewEvent,
)
from app.repositories.annotation_repo import AnnotationRepository
from app.repositories.event_repo import EventRepository
from app.repositories.memory_repo import MemoryRepository
from app.schemas.common import BoxIn, ImageState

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

    # Reconstruct observed sums from smoothed value using prior weights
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
    notes: str | None = None,
) -> tuple[ReviewEvent, bool]:
    """Process a human/CVAT review idempotently and enforce all M24 business rules."""
    event_repo = EventRepository(db)
    existing = event_repo.get_review_by_review_id(review_id)
    if existing is not None:
        return existing, True

    ann_repo = AnnotationRepository(db)
    versions = list(ann_repo.list_versions_for_image(image.id))

    base_version: AnnotationVersion | None = None
    if base_version_id is not None:
        base_version = next((v for v in versions if v.id == base_version_id), None)
    elif versions:
        base_version = versions[-1]

    baseline_v0 = next((v for v in versions if v.is_baseline or v.version_number == 0), None)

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

    if complete:
        image.status = ImageState.VERIFIED.value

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
        dataset_id=dataset.id,
        image_id=image.id,
        base_version_id=base_version.id if base_version is not None else None,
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
    db.commit()
    db.refresh(review)
    return review, False
