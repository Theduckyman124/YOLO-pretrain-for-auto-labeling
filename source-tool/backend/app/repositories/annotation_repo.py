"""AnnotationVersion & Box repository with v0 immutability guard."""
from __future__ import annotations

import uuid
from collections.abc import Sequence

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.db.models import AnnotationVersion, Box


class AnnotationRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_version(self, version_id: uuid.UUID) -> AnnotationVersion | None:
        stmt = (
            select(AnnotationVersion)
            .options(selectinload(AnnotationVersion.boxes))
            .where(AnnotationVersion.id == version_id)
        )
        return self.db.scalars(stmt).first()

    def list_versions_for_image(
        self, image_id: uuid.UUID
    ) -> Sequence[AnnotationVersion]:
        stmt = (
            select(AnnotationVersion)
            .options(selectinload(AnnotationVersion.boxes))
            .where(AnnotationVersion.image_id == image_id)
            .order_by(AnnotationVersion.version_number.asc())
        )
        return self.db.scalars(stmt).all()

    def next_version_number(self, image_id: uuid.UUID) -> int:
        stmt = select(func.max(AnnotationVersion.version_number)).where(
            AnnotationVersion.image_id == image_id
        )
        current_max = self.db.scalar(stmt)
        return 0 if current_max is None else current_max + 1

    def create_version_with_boxes(
        self, version: AnnotationVersion, boxes: list[Box]
    ) -> AnnotationVersion:
        """Create an immutable snapshot version and its boxes atomically."""
        if version.is_baseline and version.status != "PROVISIONAL":
            raise ValueError("Baseline v0 version must have status='PROVISIONAL'.")
        version.boxes = boxes
        self.db.add(version)
        self.db.commit()
        self.db.refresh(version)
        return version
