"""CVAT COCO Export & import-review API router (A3-06, AC10, H3)."""
from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.repositories.dataset_repo import DatasetRepository
from app.schemas.common import QualityStatus
from app.services.coco_service import build_coco_export, import_cvat_coco_review

router = APIRouter(prefix="/datasets", tags=["coco-cvat"])


@router.get(
    "/{dataset_id}/export/coco",
    summary=(
        "Xuất file COCO JSON chuẩn CVAT "
        "(scope: provisional|verified|all, tùy chọn lọc quality_status: PASS|NEEDS_REVIEW)"
    ),
)
def export_coco(
    dataset_id: uuid.UUID,
    scope: str = Query(default="provisional", pattern="^(provisional|verified|all)$"),
    quality_status: QualityStatus | None = Query(
        default=None,
        description="Tùy chọn: chỉ xuất ảnh PASS hoặc NEEDS_REVIEW để đưa lên CVAT sửa",
    ),
    download: bool = Query(
        default=False, description="True để tải file .json qua Content-Disposition"
    ),
    db: Session = Depends(get_db),
) -> JSONResponse:
    dataset = DatasetRepository(db).get_dataset(dataset_id)
    if dataset is None:
        raise HTTPException(status_code=404, detail="Dataset not found")
    coco_payload = build_coco_export(
        db=db,
        dataset=dataset,
        scope=scope,
        quality_status=quality_status.value if quality_status else None,
    )
    headers: dict[str, str] = {}
    if download:
        suffix = f"_{quality_status.value.lower()}" if quality_status else ""
        headers["Content-Disposition"] = (
            f'attachment; filename="m24_{dataset.name}_{scope}{suffix}_coco.json"'
        )
    return JSONResponse(content=coco_payload, headers=headers)


@router.post(
    "/{dataset_id}/import-review",
    summary=(
        "Nhập ngược file COCO JSON từ CVAT — chỉ khi confirm_full_image=true "
        "mới tạo VERIFIED, critic_feedbacks & cập nhật MemoryStat (N05)"
    ),
)
async def import_cvat_review(
    dataset_id: uuid.UUID,
    file: UploadFile = File(..., description="File COCO JSON xuất từ CVAT"),
    reviewer: str = Form(default="cvat_reviewer"),
    import_batch_id: str | None = Form(
        default=None, description="Tùy chọn: khóa batch để kiểm soát idempotency"
    ),
    confirm_full_image: bool = Form(
        default=False,
        description=(
            "Bắt buộc true để xác nhận đã review toàn ảnh và tạo VERIFIED/critic_feedbacks; "
            "mặc định false chỉ lưu PROVISIONAL draft."
        ),
    ),
    strict_validation: bool = Form(
        default=True,
        description="True để trả 422 ngay khi thiếu mapping ảnh/class hoặc bbox vượt biên.",
    ),
    round_id: uuid.UUID | None = Form(
        default=None, description="Tùy chọn: liên kết với Active Learning round_id"
    ),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    dataset = DatasetRepository(db).get_dataset(dataset_id)
    if dataset is None:
        raise HTTPException(status_code=404, detail="Dataset not found")
    raw_bytes = await file.read()
    return import_cvat_coco_review(
        db=db,
        dataset=dataset,
        raw_bytes=raw_bytes,
        reviewer=reviewer,
        import_batch_id=import_batch_id,
        confirm_full_image=confirm_full_image,
        strict_validation=strict_validation,
        round_id=round_id,
    )
