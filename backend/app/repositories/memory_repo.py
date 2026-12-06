"""MemoryStat & Benchmark repository (PostgreSQL)."""
from __future__ import annotations

import uuid
from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Benchmark, MemoryStat


class MemoryRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_memory_stats(
        self, risk_bucket: str | None = None
    ) -> Sequence[MemoryStat]:
        stmt = select(MemoryStat)
        if risk_bucket is not None:
            stmt = stmt.where(MemoryStat.risk_bucket == risk_bucket)
        stmt = stmt.order_by(MemoryStat.risk_bucket.asc(), MemoryStat.action.asc())
        return self.db.scalars(stmt).all()

    def get_stat(self, risk_bucket: str, action: str) -> MemoryStat | None:
        stmt = select(MemoryStat).where(
            MemoryStat.risk_bucket == risk_bucket,
            MemoryStat.action == action,
        )
        return self.db.scalars(stmt).first()

    def create_benchmark(self, benchmark: Benchmark) -> Benchmark:
        self.db.add(benchmark)
        self.db.commit()
        self.db.refresh(benchmark)
        return benchmark

    def list_benchmarks(
        self, dataset_id: uuid.UUID | None = None
    ) -> Sequence[Benchmark]:
        stmt = select(Benchmark)
        if dataset_id is not None:
            stmt = stmt.where(Benchmark.dataset_id == dataset_id)
        stmt = stmt.order_by(Benchmark.created_at.desc())
        return self.db.scalars(stmt).all()
