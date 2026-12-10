"""CVAT COCO 1.0 Export (JSON/ZIP + CVAT labels JSON) & import-review API router."""
from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import JSONResponse, Response
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.repositories.dataset_repo import DatasetRepository
from app.schemas.common import QualityStatus
from app.services.coco_service import (
    build_classes_txt,
    build_coco_export,
    build_cvat_export_zip,
    build_cvat_labels_json,
    import_cvat_coco_review,
)

router = APIRouter(prefix="/datasets", tags=["coco-cvat"])


@router.get(
    "/{dataset_id}/export/coco",
    summary=(
        "Xuất COCO 1.0 chuẩn CVAT (category_id 1..N; hỗ trợ bundle=zip kèm cvat_labels.json "
        "và class_map.json)"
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
        default=False, description="True để tải file qua Content-Disposition"
    ),
    bundle: str = Query(
        default="json",
        pattern="^(json|zip)$",
        description=(
            "json: trả COCO 1.0 JSON (category_id 1..N); "
            "zip: tải gói ZIP gồm annotations/instances_default.json, "
            "cvat_labels.json và class_map.json"
        ),
    ),
    db: Session = Depends(get_db),
) -> Response:
    dataset = DatasetRepository(db).get_dataset(dataset_id)
    if dataset is None:
        raise HTTPException(status_code=404, detail="Dataset not found")

    suffix = f"_{quality_status.value.lower()}" if quality_status else ""
    if bundle == "zip":
        zip_bytes = build_cvat_export_zip(
            db=db,
            dataset=dataset,
            scope=scope,
            quality_status=quality_status.value if quality_status else None,
        )
        return Response(
            content=zip_bytes,
            media_type="application/zip",
            headers={
                "Content-Disposition": (
                    f'attachment; filename="m24_{dataset.name}_{scope}{suffix}_cvat.zip"'
                )
            },
        )

    coco_payload = build_coco_export(
        db=db,
        dataset=dataset,
        scope=scope,
        quality_status=quality_status.value if quality_status else None,
    )
    headers: dict[str, str] = {}
    if download:
        headers["Content-Disposition"] = (
            f'attachment; filename="m24_{dataset.name}_{scope}{suffix}_coco.json"'
        )
    return JSONResponse(content=coco_payload, headers=headers)


@router.get(
    "/{dataset_id}/export/cvat-labels",
    summary="Xuất file class/labels JSON chuẩn CVAT (dán vào Labels -> Raw khi tạo Task trên CVAT)",
)
def export_cvat_labels(
    dataset_id: uuid.UUID,
    download: bool = Query(
        default=False, description="True để tải file cvat_labels.json qua Content-Disposition"
    ),
    db: Session = Depends(get_db),
) -> JSONResponse:
    dataset = DatasetRepository(db).get_dataset(dataset_id)
    if dataset is None:
        raise HTTPException(status_code=404, detail="Dataset not found")
    labels_payload = build_cvat_labels_json(dataset)
    headers: dict[str, str] = {}
    if download:
        headers["Content-Disposition"] = (
            f'attachment; filename="m24_{dataset.name}_cvat_labels.json"'
        )
    return JSONResponse(content=labels_payload, headers=headers)


@router.get(
    "/{dataset_id}/export/classes",
    summary=(
        "Tải file danh sách class để upload lên CVAT trước khi import nhãn "
        "(hỗ trợ cvat_json | txt | map)"
    ),
)
def export_classes(
    dataset_id: uuid.UUID,
    format: str = Query(
        default="cvat_json",
        pattern="^(cvat_json|txt|map)$",
        description=(
            "cvat_json: file cvat_labels.json cho CVAT Labels -> Raw; "
            "txt: classes.txt (mỗi dòng 1 lớp); "
            "map: class_map.json (0..9)"
        ),
    ),
    download: bool = Query(default=True, description="True để tải trực tiếp thành file"),
    db: Session = Depends(get_db),
) -> Response:
    dataset = DatasetRepository(db).get_dataset(dataset_id)
    if dataset is None:
        raise HTTPException(status_code=404, detail="Dataset not found")

    if format == "txt":
        headers = (
            {"Content-Disposition": f'attachment; filename="m24_{dataset.name}_classes.txt"'}
            if download
            else {}
        )
        return Response(
            content=build_classes_txt(dataset),
            media_type="text/plain; charset=utf-8",
            headers=headers,
        )

    if format == "map":
        headers = (
            {"Content-Disposition": f'attachment; filename="m24_{dataset.name}_class_map.json"'}
            if download
            else {}
        )
        return JSONResponse(content=dataset.class_map, headers=headers)

    headers = (
        {"Content-Disposition": f'attachment; filename="m24_{dataset.name}_cvat_labels.json"'}
        if download
        else {}
    )
    return JSONResponse(content=build_cvat_labels_json(dataset), headers=headers)


@router.get(
    "/{dataset_id}/export/cvat-bundle",
    summary=(
        "Tải gói ZIP trọn bộ cho CVAT "
        "(annotations/instances_default.json + cvat_labels.json + class_map.json)"
    ),
)
def export_cvat_bundle(
    dataset_id: uuid.UUID,
    scope: str = Query(default="provisional", pattern="^(provisional|verified|all)$"),
    quality_status: QualityStatus | None = Query(default=None),
    db: Session = Depends(get_db),
) -> Response:
    dataset = DatasetRepository(db).get_dataset(dataset_id)
    if dataset is None:
        raise HTTPException(status_code=404, detail="Dataset not found")
    zip_bytes = build_cvat_export_zip(
        db=db,
        dataset=dataset,
        scope=scope,
        quality_status=quality_status.value if quality_status else None,
    )
    suffix = f"_{quality_status.value.lower()}" if quality_status else ""
    return Response(
        content=zip_bytes,
        media_type="application/zip",
        headers={
            "Content-Disposition": (
                f'attachment; filename="m24_{dataset.name}_{scope}{suffix}_cvat.zip"'
            )
        },
    )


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
