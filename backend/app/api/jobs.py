"""Async Jobs API router with JobItem checkpoints (A3-02 / A3-04)."""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Image, Job, JobItem
from app.db.session import get_db
from app.repositories.dataset_repo import DatasetRepository
from app.repositories.job_repo import JobRepository
from app.schemas.common import ImageState, JobCreate, JobItemRead, JobRead
from app.services.job_worker import submit_job

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.post(
    "",
    response_model=JobRead,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Tạo Async Job xử lý dataset (HTTP 202 + checkpoint JobItem)",
)
def create_job(
    payload: JobCreate,
    db: Session = Depends(get_db),
) -> JobRead:
    """Create an async annotation job (AC02) and seed per-image JobItem checkpoints."""
    dataset_repo = DatasetRepository(db)
    dataset = dataset_repo.get_dataset(payload.dataset_id)
    if dataset is None:
        raise HTTPException(status_code=404, detail="Dataset not found")

    valid_images = db.scalars(
        select(Image).where(Image.dataset_id == payload.dataset_id, Image.is_valid.is_(True))
    ).all()

    job = Job(
        dataset_id=payload.dataset_id,
        status="QUEUED",
        max_actions=payload.max_actions,
        budget_ms=payload.budget_ms,
        audit_seed=payload.audit_seed,
        audit_ratio=payload.audit_ratio,
        model_version=payload.model_version,
        total_count=len(valid_images),
        config_snapshot=payload.model_dump(mode="json"),
    )
    db.add(job)
    db.flush()

    for img in valid_images:
        db.add(JobItem(job_id=job.id, image_id=img.id, state="VALIDATED"))

    db.commit()
    db.refresh(job)
    submit_job(job.id)
    return JobRead.model_validate(job)


@router.get("", response_model=list[JobRead], summary="Danh sách Jobs")
def list_jobs(
    dataset_id: uuid.UUID | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> list[JobRead]:
    repo = JobRepository(db)
    return [
        JobRead.model_validate(j)
        for j in repo.list_jobs(dataset_id=dataset_id, limit=limit, offset=offset)
    ]


@router.get("/{job_id}", response_model=JobRead, summary="Polling trạng thái & progress của Job")
def get_job(job_id: uuid.UUID, db: Session = Depends(get_db)) -> JobRead:
    repo = JobRepository(db)
    job = repo.get_job(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    return JobRead.model_validate(job)


@router.get(
    "/{job_id}/items",
    response_model=list[JobItemRead],
    summary="Xem checkpoint JobItem của từng ảnh trong Job",
)
def list_job_items(
    job_id: uuid.UUID,
    state: ImageState | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[JobItemRead]:
    repo = JobRepository(db)
    if repo.get_job(job_id) is None:
        raise HTTPException(status_code=404, detail="Job not found")
    items = repo.list_job_items(job_id=job_id, state=state.value if state else None)
    return [JobItemRead.model_validate(item) for item in items]


@router.post("/{job_id}/cancel", response_model=JobRead, summary="Hủy Job đang chờ/chạy")
def cancel_job(job_id: uuid.UUID, db: Session = Depends(get_db)) -> JobRead:
    repo = JobRepository(db)
    job = repo.get_job(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    if job.status in ("COMPLETED", "COMPLETED_WITH_ERRORS", "CANCELLED"):
        return JobRead.model_validate(job)
    job.status = "CANCELLED"
    for item in repo.list_job_items(job_id=job_id):
        if item.state in (
            "CREATED",
            "VALIDATED",
            "DETECTING",
            "CRITIQUING",
            "ROUTING",
            "REPAIRING",
        ):
            item.state = "CANCELLED"
    db.commit()
    db.refresh(job)
    return JobRead.model_validate(job)


@router.post(
    "/{job_id}/retry",
    response_model=JobRead,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Chạy lại các ảnh lỗi/bị hủy trong Job",
)
def retry_job(job_id: uuid.UUID, db: Session = Depends(get_db)) -> JobRead:
    """Re-queue failed or cancelled items in a job (AC11)."""
    repo = JobRepository(db)
    job = repo.get_job(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    for item in repo.list_job_items(job_id=job_id):
        if item.state in (
            "FAILED",
            "CANCELLED",
            "DETECTING",
            "CRITIQUING",
            "ROUTING",
            "REPAIRING",
        ):
            item.state = "VALIDATED"
            item.retry_count += 1
            item.error_message = None
    job.status = "QUEUED"
    job.error_message = None
    db.commit()
    db.refresh(job)
    submit_job(job.id)
    return JobRead.model_validate(job)
