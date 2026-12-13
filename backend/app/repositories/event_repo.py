"""ActionEvent & ReviewEvent repository (PostgreSQL, idempotent reviews)."""
from __future__ import annotations

import uuid
from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import ActionEvent, Image, ReviewEvent


class EventRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def log_action(self, event: ActionEvent) -> ActionEvent:
        self.db.add(event)
        self.db.commit()
        self.db.refresh(event)
        return event

    def list_trace_for_image(self, image_id: uuid.UUID) -> Sequence[ActionEvent]:
        stmt = (
            select(ActionEvent)
            .where(ActionEvent.image_id == image_id)
            .order_by(ActionEvent.step_index.asc(), ActionEvent.created_at.asc())
        )
        return self.db.scalars(stmt).all()

    def list_trace_for_dataset(
        self, dataset_id: uuid.UUID, limit: int = 300
    ) -> Sequence[ActionEvent]:
        stmt = (
            select(ActionEvent)
            .join(Image, ActionEvent.image_id == Image.id)
            .where(Image.dataset_id == dataset_id)
            .order_by(ActionEvent.created_at.desc(), ActionEvent.step_index.desc())
            .limit(limit)
        )
        return self.db.scalars(stmt).all()

    def get_review_by_review_id(self, review_id: uuid.UUID) -> ReviewEvent | None:
        """Lookup by idempotency key review_id (AC09 / R07)."""
        stmt = select(ReviewEvent).where(ReviewEvent.review_id == review_id)
        return self.db.scalars(stmt).first()

    def get_review_by_idempotency_key(self, idempotency_key: str) -> ReviewEvent | None:
        """Lookup by explicit v2 idempotency_key (T09 / N03)."""
        stmt = select(ReviewEvent).where(ReviewEvent.idempotency_key == idempotency_key)
        return self.db.scalars(stmt).first()

    def create_review(self, review: ReviewEvent) -> ReviewEvent:
        self.db.add(review)
        self.db.commit()
        self.db.refresh(review)
        return review
