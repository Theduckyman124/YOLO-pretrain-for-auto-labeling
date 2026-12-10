"""Image file serving, Annotation Versions (v0/v1/VERIFIED) & Agent Trace API (A3-03)."""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.db.models import AnnotationVersion, Box
from app.db.session import get_db
from app.repositories.annotation_repo import AnnotationRepository
from app.repositories.dataset_repo import DatasetRepository
from app.repositories.event_repo import EventRepository
from app.schemas.common import (
    ActionEventRead,
    AnnotationStatus,
    AnnotationVersionCreate,
    AnnotationVersionRead,
    ImageRead,
)
from app.services.storage_service import read_image_bytes

router = APIRouter(prefix="/images", tags=["annotations"])


@router.get("/{image_id}", response_model=ImageRead, summary="Thông tin chi tiết 1 ảnh")
def get_image(image_id: uuid.UUID, db: Session = Depends(get_db)) -> ImageRead:
    image = DatasetRepository(db).get_image(image_id)
    if image is None:
        raise HTTPException(status_code=404, detail="Image not found")
    return ImageRead.model_validate(image)


@router.get(
    "/{image_id}/file",
    summary="Trả file ảnh gốc từ MinIO / local storage cho FE Annotation Inspector (<canvas>)",
)
def get_image_file(image_id: uuid.UUID, db: Session = Depends(get_db)) -> Response:
    image = DatasetRepository(db).get_image(image_id)
    if image is None:
        raise HTTPException(status_code=404, detail="Image not found")
    try:
        data, content_type = read_image_bytes(image.file_path, image.filename)
    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=404,
            detail="Image binary file not found on object storage.",
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail=f"Unable to read image from object storage: {exc}",
        ) from exc
    return Response(
        content=data,
        media_type=content_type,
        headers={
            "Content-Disposition": f'inline; filename="{image.filename}"',
            "Cache-Control": "private, max-age=3600",
        },
    )


@router.get(
    "/{image_id}/annotations",
    response_model=list[AnnotationVersionRead],
    summary="Lấy toàn bộ phiên bản nhãn (v0 bất biến, v1, ..., VERIFIED) kèm boxes",
)
def get_image_annotations(
    image_id: uuid.UUID, db: Session = Depends(get_db)
) -> list[AnnotationVersionRead]:
    """Return all immutable versions (v0, v1, ..., VERIFIED) with boxes."""
    if DatasetRepository(db).get_image(image_id) is None:
        raise HTTPException(status_code=404, detail="Image not found")
    versions = AnnotationRepository(db).list_versions_for_image(image_id)
    return [AnnotationVersionRead.model_validate(v) for v in versions]


@router.post(
    "/{image_id}/annotations",
    response_model=AnnotationVersionRead,
    status_code=status.HTTP_201_CREATED,
    summary="Tạo phiên bản nhãn mới (v0 bất biến hoặc v1/v2... tách riêng)",
)
def create_image_annotation_version(
    image_id: uuid.UUID,
    payload: AnnotationVersionCreate,
    db: Session = Depends(get_db),
) -> AnnotationVersionRead:
    """Create a new immutable AnnotationVersion snapshot without mutating v0 (AC03/AC06)."""
    ds_repo = DatasetRepository(db)
    image = ds_repo.get_image(image_id)
    if image is None:
        raise HTTPException(status_code=404, detail="Image not found")

    ann_repo = AnnotationRepository(db)
    next_num = ann_repo.next_version_number(image_id)
    is_baseline = payload.is_baseline or (next_num == 0 and payload.source == "yolo_baseline")

    if is_baseline and next_num > 0:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Baseline v0 already exists for this image and cannot be overwritten.",
        )
    if is_baseline and payload.status != AnnotationStatus.PROVISIONAL:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Baseline v0 must always have status='PROVISIONAL'.",
        )

    version_tag = (
        f"v{next_num}"
        if payload.status == AnnotationStatus.PROVISIONAL
        else f"verified_{next_num}"
    )
    version = AnnotationVersion(
        image_id=image_id,
        job_id=payload.job_id,
        parent_version_id=payload.parent_version_id,
        version_number=next_num,
        version_tag=version_tag,
        status=payload.status.value,
        source=payload.source,
        model_version=payload.model_version,
        is_baseline=is_baseline,
        diff_summary=payload.diff_summary,
    )
    boxes = [
        Box(
            class_id=b.class_id,
            class_name=b.class_name,
            x1=b.x1,
            y1=b.y1,
            x2=b.x2,
            y2=b.y2,
            confidence=b.confidence,
            provenance=b.provenance,
            attributes=b.attributes,
        )
        for b in payload.boxes
    ]
    created = ann_repo.create_version_with_boxes(version, boxes)
    if image.status in ("CREATED", "VALIDATED", "DETECTING"):
        image.status = (
            "PROVISIONAL"
            if payload.status == AnnotationStatus.PROVISIONAL
            else "VERIFIED"
        )
        db.commit()
    return AnnotationVersionRead.model_validate(created)


@router.get(
    "/{image_id}/trace",
    response_model=list[ActionEventRead],
    summary="Lấy lịch sử quyết định Agent Trace (ActionEvent) của 1 ảnh",
)
def get_image_trace(
    image_id: uuid.UUID, db: Session = Depends(get_db)
) -> list[ActionEventRead]:
    """Return full agent decision & tool trace for an image."""
    if DatasetRepository(db).get_image(image_id) is None:
        raise HTTPException(status_code=404, detail="Image not found")
    events = EventRepository(db).list_trace_for_image(image_id)
    return [ActionEventRead.model_validate(ev) for ev in events]
