"""Review Queue & Human Review Feedback API router (A3-05 / A3-06)."""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.repositories.dataset_repo import DatasetRepository
from app.schemas.common import (
    ImageRead,
    ImageState,
    QualityStatus,
    ReviewCreate,
    ReviewRead,
    RiskBucket,
)
from app.services.review_service import process_review_submission

router = APIRouter(tags=["reviews"])


@router.get(
    "/datasets/{dataset_id}/review-queue",
    response_model=list[ImageRead],
    summary=(
        "Hàng đợi kiểm duyệt ảnh kém (mặc định lọc quality_status=NEEDS_REVIEW; "
        "hỗ trợ lọc PASS/NEEDS_REVIEW, status, 4 cờ rủi ro, audit_selected)"
    ),
)
def get_review_queue(
    dataset_id: uuid.UUID,
    quality_status: QualityStatus | None = Query(
        default=None,
        description="Mặc định trả NEEDS_REVIEW nếu không truyền status lẫn quality_status.",
    ),
    status_filter: ImageState | None = Query(default=None, alias="status"),
    risk_bucket: RiskBucket | None = Query(default=None),
    audit_selected: bool | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> list[ImageRead]:
    ds_repo = DatasetRepository(db)
    if ds_repo.get_dataset(dataset_id) is None:
        raise HTTPException(status_code=404, detail="Dataset not found")
    effective_quality = (
        quality_status.value
        if quality_status is not None
        else (QualityStatus.NEEDS_REVIEW.value if status_filter is None else None)
    )
    images = ds_repo.list_images(
        dataset_id=dataset_id,
        status=status_filter.value if status_filter else None,
        quality_status=effective_quality,
        risk_bucket=risk_bucket.value if risk_bucket else None,
        audit_selected=audit_selected,
        valid_only=True,
        limit=limit,
        offset=offset,
    )
    return [ImageRead.model_validate(img) for img in images]


@router.post(
    "/images/{image_id}/reviews",
    response_model=ReviewRead,
    status_code=status.HTTP_201_CREATED,
    summary=(
        "Gửi kết quả duyệt nhãn (idempotent theo review_id, "
        "complete=true tạo VERIFIED & cập nhật MemoryStat)"
    ),
)
def submit_review(
    image_id: uuid.UUID,
    payload: ReviewCreate,
    db: Session = Depends(get_db),
) -> ReviewRead:
    """Submit a Web/CVAT review with strict idempotency on review_id (AC08, AC09).

    - Replay with same review_id returns existing ReviewEvent with idempotent_replay=True.
    - complete=False saves a PROVISIONAL draft only (never VERIFIED, never touches MemoryStat).
    - complete=True creates a separate VERIFIED version, computes IoU edit_rate/delta_f1,
      and updates MemoryStat only when split != 'test'.
    """
    ds_repo = DatasetRepository(db)
    image = ds_repo.get_image(image_id)
    if image is None:
        raise HTTPException(status_code=404, detail="Image not found")
    dataset = ds_repo.get_dataset(image.dataset_id)
    if dataset is None:
        raise HTTPException(status_code=404, detail="Dataset not found")

    review, is_replay, feedback = process_review_submission(
        db=db,
        dataset=dataset,
        image=image,
        review_id=payload.review_id,
        boxes_in=payload.boxes,
        complete=payload.complete,
        source=payload.source,
        reviewer=payload.reviewer,
        base_version_id=payload.base_version_id,
        reviewed_version_id=payload.reviewed_version_id,
        idempotency_key=payload.idempotency_key,
        round_id=payload.round_id,
        notes=payload.notes,
    )
    dto = ReviewRead.model_validate(review)
    dto.idempotent_replay = is_replay
    if feedback is not None:
        dto.feedback_id = feedback.id
        dto.error_label_y = int(feedback.y)
    return dto
