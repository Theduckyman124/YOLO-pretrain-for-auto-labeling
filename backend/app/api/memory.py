"""MemoryStat API router (A3-05)."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.repositories.memory_repo import MemoryRepository
from app.schemas.common import MemoryStatRead, RiskBucket

router = APIRouter(prefix="/memory", tags=["memory"])


@router.get(
    "",
    response_model=list[MemoryStatRead],
    summary="Xem bảng kinh nghiệm MemoryStat theo (risk_bucket, action)",
)
def list_memory_stats(
    risk_bucket: RiskBucket | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[MemoryStatRead]:
    """Return MemoryStat table per (risk_bucket, action) including cold_prior vs observed."""
    repo = MemoryRepository(db)
    stats = repo.list_memory_stats(
        risk_bucket=risk_bucket.value if risk_bucket else None
    )
    return [MemoryStatRead.model_validate(s) for s in stats]
