"""Job & JobItem repository (PostgreSQL)."""
from __future__ import annotations

import uuid
from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Job, JobItem


class JobRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create_job(self, job: Job) -> Job:
        self.db.add(job)
        self.db.commit()
        self.db.refresh(job)
        return job

    def get_job(self, job_id: uuid.UUID) -> Job | None:
        return self.db.get(Job, job_id)

    def list_jobs(
        self, dataset_id: uuid.UUID | None = None, limit: int = 50, offset: int = 0
    ) -> Sequence[Job]:
        stmt = select(Job)
        if dataset_id is not None:
            stmt = stmt.where(Job.dataset_id == dataset_id)
        stmt = stmt.order_by(Job.created_at.desc()).limit(limit).offset(offset)
        return self.db.scalars(stmt).all()

    def list_job_items(
        self, job_id: uuid.UUID, state: str | None = None
    ) -> Sequence[JobItem]:
        stmt = select(JobItem).where(JobItem.job_id == job_id)
        if state is not None:
            stmt = stmt.where(JobItem.state == state)
        return self.db.scalars(stmt).all()
