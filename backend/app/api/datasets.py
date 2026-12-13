"""Datasets API router: create, multipart image/ZIP upload, list & filter (A3-01 / A3-02)."""
from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from sqlalchemy.orm import Session

from app.db.models import Dataset
from app.db.session import get_db
from app.repositories.dataset_repo import DatasetRepository
from app.repositories.event_repo import EventRepository
from app.schemas.common import (
    ActionEventRead,
    DatasetCreate,
    DatasetRead,
    ImageRead,
    ImageState,
    QualityStatus,
    RiskBucket,
)
from app.services.dataset_service import ingest_uploaded_files

router = APIRouter(prefix="/datasets", tags=["datasets"])


@router.post(
    "",
    response_model=DatasetRead,
    status_code=status.HTTP_201_CREATED,
    summary="Tạo Dataset BDD100K mới",
)
def create_dataset(
    payload: DatasetCreate,
    db: Session = Depends(get_db),
) -> DatasetRead:
    """Create a dataset with BDD100K class_map and split (`train`/`val`/`calibration`/`test`)."""
    repo = DatasetRepository(db)
    dataset = Dataset(
        name=payload.name,
        description=payload.description,
        split=payload.split.value,
        class_map=payload.class_map,
        storage_path=payload.storage_path,
    )
    created = repo.create_dataset(dataset)
    return DatasetRead.model_validate(created)


@router.post(
    "/{dataset_id}/upload",
    status_code=status.HTTP_201_CREATED,
    summary="Upload ảnh hoặc file ZIP (lọc ảnh hỏng, trùng SHA-256, chặn ZIP traversal)",
)
async def upload_dataset_files(
    dataset_id: uuid.UUID,
    files: list[UploadFile] = File(
        ..., description="Một hoặc nhiều ảnh (.jpg/.png) hoặc file .zip"
    ),
    source_group: str | None = Form(
        default=None, description="Nhóm video/sequence để chống data leakage"
    ),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    repo = DatasetRepository(db)
    dataset = repo.get_dataset(dataset_id)
    if dataset is None:
        raise HTTPException(status_code=404, detail="Dataset not found")
    return await ingest_uploaded_files(
        db=db, dataset=dataset, files=files, source_group=source_group
    )


@router.get("", response_model=list[DatasetRead], summary="Danh sách toàn bộ Datasets")
def list_datasets(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> list[DatasetRead]:
    repo = DatasetRepository(db)
    return [DatasetRead.model_validate(d) for d in repo.list_datasets(limit=limit, offset=offset)]


@router.get("/{dataset_id}", response_model=DatasetRead, summary="Chi tiết 1 Dataset")
def get_dataset(dataset_id: uuid.UUID, db: Session = Depends(get_db)) -> DatasetRead:
    repo = DatasetRepository(db)
    dataset = repo.get_dataset(dataset_id)
    if dataset is None:
        raise HTTPException(status_code=404, detail="Dataset not found")
    return DatasetRead.model_validate(dataset)


@router.get(
    "/{dataset_id}/images",
    response_model=list[ImageRead],
    summary=(
        "Danh sách ảnh trong Dataset (hỗ trợ lọc quality_status: "
        "PASS/NEEDS_REVIEW/FAIL, status, risk_bucket, audit_selected)"
    ),
)
def list_dataset_images(
    dataset_id: uuid.UUID,
    quality_status: QualityStatus | None = Query(
        default=None,
        description="Lọc ảnh Đạt (PASS), Cần review (NEEDS_REVIEW), Lỗi (FAIL), Chờ (PENDING)",
    ),
    status_filter: ImageState | None = Query(default=None, alias="status"),
    risk_bucket: RiskBucket | None = Query(default=None),
    audit_selected: bool | None = Query(default=None),
    valid_only: bool = Query(default=False),
    limit: int = Query(default=100, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> list[ImageRead]:
    repo = DatasetRepository(db)
    if repo.get_dataset(dataset_id) is None:
        raise HTTPException(status_code=404, detail="Dataset not found")
    images = repo.list_images(
        dataset_id=dataset_id,
        status=status_filter.value if status_filter else None,
        quality_status=quality_status.value if quality_status else None,
        risk_bucket=risk_bucket.value if risk_bucket else None,
        audit_selected=audit_selected,
        valid_only=valid_only,
        limit=limit,
        offset=offset,
    )
    return [ImageRead.model_validate(img) for img in images]


@router.get(
    "/{dataset_id}/trace",
    response_model=list[ActionEventRead],
    summary="Lấy lịch sử Agent Trace (ActionEvent) của cả Dataset trong 1 truy vấn",
)
def list_dataset_trace(
    dataset_id: uuid.UUID,
    limit: int = Query(default=300, ge=1, le=1000),
    db: Session = Depends(get_db),
) -> list[ActionEventRead]:
    """Return recent ActionEvents across all images in a dataset without N+1 requests."""
    if DatasetRepository(db).get_dataset(dataset_id) is None:
        raise HTTPException(status_code=404, detail="Dataset not found")
    events = EventRepository(db).list_trace_for_dataset(dataset_id, limit=limit)
    return [ActionEventRead.model_validate(ev) for ev in events]
