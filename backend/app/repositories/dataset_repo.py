"""Dataset & Image repository (PostgreSQL)."""
from __future__ import annotations

import uuid
from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Dataset, Image


class DatasetRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create_dataset(self, dataset: Dataset) -> Dataset:
        self.db.add(dataset)
        self.db.commit()
        self.db.refresh(dataset)
        return dataset

    def get_dataset(self, dataset_id: uuid.UUID) -> Dataset | None:
        return self.db.get(Dataset, dataset_id)

    def list_datasets(self, limit: int = 50, offset: int = 0) -> Sequence[Dataset]:
        stmt = (
            select(Dataset)
            .order_by(Dataset.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        return self.db.scalars(stmt).all()

    def get_image(self, image_id: uuid.UUID) -> Image | None:
        return self.db.get(Image, image_id)

    def list_images(
        self,
        dataset_id: uuid.UUID,
        status: str | None = None,
        risk_bucket: str | None = None,
        audit_selected: bool | None = None,
        valid_only: bool = False,
        limit: int = 100,
        offset: int = 0,
    ) -> Sequence[Image]:
        stmt = select(Image).where(Image.dataset_id == dataset_id)
        if status is not None:
            stmt = stmt.where(Image.status == status)
        if risk_bucket is not None:
            stmt = stmt.where(Image.risk_bucket == risk_bucket)
        if audit_selected is not None:
            stmt = stmt.where(Image.audit_selected == audit_selected)
        if valid_only:
            stmt = stmt.where(Image.is_valid.is_(True))
        stmt = stmt.order_by(Image.external_image_id.asc()).limit(limit).offset(offset)
        return self.db.scalars(stmt).all()
