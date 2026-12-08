"""Metrics & Benchmark API router (A3-06, AC16)."""
from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import ActionEvent, Benchmark, Image, ReviewEvent
from app.db.session import get_db
from app.repositories.dataset_repo import DatasetRepository
from app.repositories.memory_repo import MemoryRepository
from app.schemas.common import BenchmarkCreate, BenchmarkRead, QualityStatus, compute_quality_status

router = APIRouter(tags=["metrics"])


@router.get(
    "/datasets/{dataset_id}/metrics",
    summary="Tổng hợp chỉ số Dataset (trạng thái, 4 cờ rủi ro, edit_rate, latency, benchmark)",
)
def get_dataset_metrics(
    dataset_id: uuid.UUID, db: Session = Depends(get_db)
) -> dict[str, Any]:
    """Aggregate dataset processing counts, review edit_rate, latency, and linked benchmarks."""
    ds_repo = DatasetRepository(db)
    dataset = ds_repo.get_dataset(dataset_id)
    if dataset is None:
        raise HTTPException(status_code=404, detail="Dataset not found")

    status_rows = db.execute(
        select(Image.status, Image.is_valid, func.count(Image.id))
        .where(Image.dataset_id == dataset_id)
        .group_by(Image.status, Image.is_valid)
    ).all()
    status_counts: dict[str, int] = {}
    quality_counts = {
        QualityStatus.PASS.value: 0,
        QualityStatus.NEEDS_REVIEW.value: 0,
        QualityStatus.FAIL.value: 0,
        QualityStatus.PENDING.value: 0,
    }
    for st, valid_flag, cnt in status_rows:
        status_counts[st] = status_counts.get(st, 0) + int(cnt)
        q_bucket = compute_quality_status(st, bool(valid_flag)).value
        quality_counts[q_bucket] += int(cnt)

    evaluated_count = (
        quality_counts[QualityStatus.PASS.value]
        + quality_counts[QualityStatus.NEEDS_REVIEW.value]
    )
    pass_rate = (
        round(quality_counts[QualityStatus.PASS.value] / evaluated_count, 4)
        if evaluated_count > 0
        else None
    )
    risk_counts = dict(
        db.execute(
            select(Image.risk_bucket, func.count(Image.id))
            .where(Image.dataset_id == dataset_id, Image.risk_bucket.is_not(None))
            .group_by(Image.risk_bucket)
        ).all()
    )
    audit_count = (
        db.scalar(
            select(func.count(Image.id)).where(
                Image.dataset_id == dataset_id, Image.audit_selected.is_(True)
            )
        )
        or 0
    )
    review_agg = db.execute(
        select(
            func.count(ReviewEvent.id),
            func.avg(ReviewEvent.edit_rate),
            func.coalesce(func.sum(ReviewEvent.added_boxes), 0),
            func.coalesce(func.sum(ReviewEvent.modified_boxes), 0),
            func.coalesce(func.sum(ReviewEvent.removed_boxes), 0),
        ).where(
            ReviewEvent.dataset_id == dataset_id,
            ReviewEvent.complete.is_(True),
        )
    ).one()
    avg_latency_ms = db.scalar(
        select(func.avg(ActionEvent.latency_ms))
        .join(Image, ActionEvent.image_id == Image.id)
        .where(Image.dataset_id == dataset_id)
    )
    benchmarks = [
        BenchmarkRead.model_validate(b).model_dump(mode="json")
        for b in MemoryRepository(db).list_benchmarks(dataset_id=dataset_id)
    ]

    return {
        "dataset_id": str(dataset_id),
        "split": dataset.split,
        "valid_images": dataset.valid_images,
        "corrupt_files": dataset.corrupt_files,
        "duplicate_files": dataset.duplicate_files,
        "audit_selected_count": audit_count,
        "quality_summary": {
            "pass_count": quality_counts[QualityStatus.PASS.value],
            "needs_review_count": quality_counts[QualityStatus.NEEDS_REVIEW.value],
            "fail_count": quality_counts[QualityStatus.FAIL.value],
            "pending_count": quality_counts[QualityStatus.PENDING.value],
            "evaluated_count": evaluated_count,
            "pass_rate": pass_rate,
        },
        "status_counts": status_counts,
        "risk_bucket_counts": risk_counts,
        "verified_reviews_count": review_agg[0],
        "avg_edit_rate": round(float(review_agg[1]), 4) if review_agg[1] is not None else None,
        "box_edits_summary": {
            "added": int(review_agg[2]),
            "modified": int(review_agg[3]),
            "removed": int(review_agg[4]),
        },
        "avg_latency_ms": round(float(avg_latency_ms), 2) if avg_latency_ms is not None else None,
        "ground_truth_status": "available" if benchmarks else "no_ground_truth",
        "benchmarks": benchmarks,
    }


@router.post(
    "/benchmarks",
    response_model=BenchmarkRead,
    status_code=status.HTTP_201_CREATED,
    summary="Lưu kết quả Benchmark trên tập GT độc lập",
)
def create_benchmark(
    payload: BenchmarkCreate, db: Session = Depends(get_db)
) -> BenchmarkRead:
    repo = MemoryRepository(db)
    benchmark = Benchmark(
        dataset_id=payload.dataset_id,
        job_id=payload.job_id,
        name=payload.name,
        method=payload.method,
        split=payload.split.value,
        model_version=payload.model_version,
        checkpoint_path=payload.checkpoint_path,
        image_count=payload.image_count,
        precision=payload.precision,
        recall=payload.recall,
        f1=payload.f1,
        delta_f1=payload.delta_f1,
        new_fp_rate=payload.new_fp_rate,
        edit_rate=payload.edit_rate,
        avg_latency_ms=payload.avg_latency_ms,
        unavailable_tools=payload.unavailable_tools,
        details=payload.details,
    )
    return BenchmarkRead.model_validate(repo.create_benchmark(benchmark))


@router.get("/benchmarks", response_model=list[BenchmarkRead], summary="Danh sách Benchmarks")
def list_benchmarks(
    dataset_id: uuid.UUID | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[BenchmarkRead]:
    repo = MemoryRepository(db)
    return [
        BenchmarkRead.model_validate(b)
        for b in repo.list_benchmarks(dataset_id=dataset_id)
    ]
