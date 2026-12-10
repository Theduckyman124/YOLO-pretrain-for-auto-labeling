"""Repository for v2 Active Learning tables (versions, scores, rounds, selections, feedbacks)."""
from __future__ import annotations

import uuid
from collections.abc import Sequence
from typing import Any

from sqlalchemy import func, select, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from app.db.models import (
    CriticActivationLog,
    CriticFeedback,
    CriticScore,
    CriticVersion,
    LearningRound,
    LearningRoundSelection,
)


class ActiveLearningRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    # ------------------------------------------------------------------
    # CriticVersion & Activation Logs
    # ------------------------------------------------------------------
    def get_active_critic_version(self) -> CriticVersion | None:
        stmt = select(CriticVersion).where(CriticVersion.is_active.is_(True)).limit(1)
        return self.db.scalars(stmt).first()

    def get_critic_version(self, version_id: str) -> CriticVersion | None:
        return self.db.get(CriticVersion, version_id)

    def ensure_heuristic_seeded(self, config_hash: str) -> CriticVersion:
        existing = self.get_critic_version("heuristic_v0")
        if existing is not None:
            return existing
        has_active = self.get_active_critic_version() is not None
        seed = CriticVersion(
            version_id="heuristic_v0",
            model_type="heuristic",
            artifact_path=None,
            artifact_hash=None,
            feature_version="al_feat_v1",
            config_hash=config_hash,
            train_manifest={},
            cal_manifest={},
            cal_metrics={},
            gate_passed=True,
            gate_reason="Initial seeded heuristic Critic (v2 AL-M0)",
            parent_version_id=None,
            is_active=not has_active,
        )
        self.db.add(seed)
        self.db.flush()
        return seed

    def list_critic_versions(self) -> Sequence[CriticVersion]:
        stmt = select(CriticVersion).order_by(CriticVersion.created_at.desc())
        return self.db.scalars(stmt).all()

    def list_activation_logs(self, limit: int = 50) -> Sequence[CriticActivationLog]:
        stmt = (
            select(CriticActivationLog)
            .order_by(CriticActivationLog.created_at.desc())
            .limit(limit)
        )
        return self.db.scalars(stmt).all()

    def switch_active_critic_version(
        self,
        target_version_id: str,
        action: str,
        actor: str,
        reason: str,
        metrics_snapshot: dict[str, Any] | None = None,
    ) -> tuple[CriticVersion, CriticActivationLog, str | None]:
        """Atomically deactivate current active version, activate target, and append audit log."""
        target = self.get_critic_version(target_version_id)
        if target is None:
            raise ValueError(f"CriticVersion '{target_version_id}' not found.")

        current = self.get_active_critic_version()
        prev_id = current.version_id if current is not None else None

        if current is not None and current.version_id != target_version_id:
            current.is_active = False
            self.db.flush()

        target.is_active = True
        self.db.flush()

        log = CriticActivationLog(
            action=action,
            from_version_id=prev_id,
            to_version_id=target_version_id,
            actor=actor,
            reason=reason,
            metrics_snapshot=metrics_snapshot or {},
        )
        self.db.add(log)
        self.db.flush()
        return target, log, prev_id

    def log_gate_rejection(
        self,
        active_version_id: str | None,
        candidate_version_id: str | None,
        actor: str,
        reason: str,
        metrics_snapshot: dict[str, Any] | None = None,
    ) -> CriticActivationLog:
        log = CriticActivationLog(
            action="REJECT_GATE",
            from_version_id=active_version_id,
            to_version_id=candidate_version_id,
            actor=actor,
            reason=reason,
            metrics_snapshot=metrics_snapshot or {},
        )
        self.db.add(log)
        self.db.flush()
        return log

    # ------------------------------------------------------------------
    # CriticScore (idempotent upsert/lookup by (v0_id, critic_version, config_hash))
    # ------------------------------------------------------------------
    def get_critic_score(
        self,
        v0_id: uuid.UUID,
        critic_version: str,
        config_hash: str,
    ) -> CriticScore | None:
        stmt = select(CriticScore).where(
            CriticScore.v0_id == v0_id,
            CriticScore.critic_version == critic_version,
            CriticScore.config_hash == config_hash,
        )
        return self.db.scalars(stmt).first()

    def upsert_critic_score_idempotent(self, score_obj: CriticScore) -> CriticScore:
        """Insert CriticScore idempotently; returns existing row if already computed."""
        existing = self.get_critic_score(
            v0_id=score_obj.v0_id,
            critic_version=score_obj.critic_version,
            config_hash=score_obj.config_hash,
        )
        if existing is not None:
            return existing

        stmt = (
            pg_insert(CriticScore)
            .values(
                id=score_obj.id or uuid.uuid4(),
                image_id=score_obj.image_id,
                v0_id=score_obj.v0_id,
                critic_version=score_obj.critic_version,
                feature_version=score_obj.feature_version,
                config_hash=score_obj.config_hash,
                features=score_obj.features,
                score=score_obj.score,
                score_type="ranking_score",
                risk_flags=score_obj.risk_flags,
                reasons=score_obj.reasons,
                missing_signals=score_obj.missing_signals,
            )
            .on_conflict_do_nothing(
                index_elements=["v0_id", "critic_version", "config_hash"]
            )
        )
        self.db.execute(stmt)
        self.db.flush()
        found = self.get_critic_score(
            v0_id=score_obj.v0_id,
            critic_version=score_obj.critic_version,
            config_hash=score_obj.config_hash,
        )
        assert found is not None
        return found

    # ------------------------------------------------------------------
    # LearningRound & LearningRoundSelection
    # ------------------------------------------------------------------
    def next_round_index(self, dataset_id: uuid.UUID) -> int:
        stmt = select(func.max(LearningRound.round_index)).where(
            LearningRound.dataset_id == dataset_id
        )
        current = self.db.scalar(stmt)
        return 1 if current is None else int(current) + 1

    def get_round(self, round_id: uuid.UUID) -> LearningRound | None:
        return self.db.get(LearningRound, round_id)

    def list_rounds(
        self,
        dataset_id: uuid.UUID | None = None,
        status: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> Sequence[LearningRound]:
        stmt = select(LearningRound)
        if dataset_id is not None:
            stmt = stmt.where(LearningRound.dataset_id == dataset_id)
        if status is not None:
            stmt = stmt.where(LearningRound.status == status)
        stmt = stmt.order_by(LearningRound.created_at.desc()).limit(limit).offset(offset)
        return self.db.scalars(stmt).all()

    def list_selections_for_round(
        self, round_id: uuid.UUID
    ) -> Sequence[LearningRoundSelection]:
        stmt = (
            select(LearningRoundSelection)
            .where(LearningRoundSelection.round_id == round_id)
            .order_by(LearningRoundSelection.rank.asc())
        )
        return self.db.scalars(stmt).all()

    def list_open_review_image_ids(self, dataset_id: uuid.UUID) -> set[uuid.UUID]:
        """Return image_ids currently locked by PENDING/IN_REVIEW selections in any round."""
        stmt = (
            select(LearningRoundSelection.image_id)
            .join(LearningRound, LearningRound.id == LearningRoundSelection.round_id)
            .where(
                LearningRound.dataset_id == dataset_id,
                LearningRoundSelection.review_status.in_(["PENDING", "IN_REVIEW"]),
            )
        )
        return set(self.db.scalars(stmt).all())

    def get_open_selection_for_image(
        self, image_id: uuid.UUID, round_id: uuid.UUID | None = None
    ) -> LearningRoundSelection | None:
        stmt = select(LearningRoundSelection).where(
            LearningRoundSelection.image_id == image_id,
            LearningRoundSelection.review_status.in_(["PENDING", "IN_REVIEW"]),
        )
        if round_id is not None:
            stmt = stmt.where(LearningRoundSelection.round_id == round_id)
        return self.db.scalars(stmt).first()

    def refresh_round_progress(self, round_id: uuid.UUID) -> LearningRound | None:
        """Recompute verified_count, error_count & status for a round from DB state."""
        rnd = self.get_round(round_id)
        if rnd is None:
            return None
        selections = list(self.list_selections_for_round(round_id))
        verified_sel = [s for s in selections if s.review_status == "VERIFIED"]
        rnd.selected_count = len(selections)
        rnd.verified_count = len(verified_sel)

        # Count active feedbacks with y=1 for images verified in this round
        image_ids = [s.image_id for s in verified_sel]
        if image_ids:
            err_stmt = select(func.count(CriticFeedback.id)).where(
                CriticFeedback.image_id.in_(image_ids),
                CriticFeedback.is_active.is_(True),
                CriticFeedback.y == 1,
            )
            rnd.error_count = int(self.db.scalar(err_stmt) or 0)
        else:
            rnd.error_count = 0

        if rnd.status in ("READY", "IN_PROGRESS", "COMPLETED"):
            if rnd.selected_count > 0 and rnd.verified_count >= rnd.selected_count:
                rnd.status = "COMPLETED"
            elif rnd.verified_count > 0 or any(s.review_status == "IN_REVIEW" for s in selections):
                rnd.status = "IN_PROGRESS"
        self.db.flush()
        return rnd

    # ------------------------------------------------------------------
    # CriticFeedback (append-only, single active per (v0_id, label_rule_version))
    # ------------------------------------------------------------------
    def get_active_feedback(
        self, v0_id: uuid.UUID, label_rule_version: str
    ) -> CriticFeedback | None:
        stmt = select(CriticFeedback).where(
            CriticFeedback.v0_id == v0_id,
            CriticFeedback.label_rule_version == label_rule_version,
            CriticFeedback.is_active.is_(True),
        )
        return self.db.scalars(stmt).first()

    def append_feedback(self, new_fb: CriticFeedback) -> CriticFeedback:
        """Append-only insert: deactivate previous active feedback and link superseded_by_id."""
        prev = self.get_active_feedback(new_fb.v0_id, new_fb.label_rule_version)
        if prev is not None:
            # Deactivate first so partial unique index allows inserting the new active row
            self.db.execute(
                update(CriticFeedback)
                .where(CriticFeedback.id == prev.id)
                .values(is_active=False)
            )
            self.db.flush()

        new_fb.is_active = True
        self.db.add(new_fb)
        self.db.flush()

        if prev is not None:
            self.db.execute(
                update(CriticFeedback)
                .where(CriticFeedback.id == prev.id)
                .values(superseded_by_id=new_fb.id)
            )
            self.db.flush()
        return new_fb

    def list_active_feedbacks_for_training(
        self, dataset_id: uuid.UUID | None = None
    ) -> Sequence[CriticFeedback]:
        """Fetch active feedbacks strictly excluding split == 'test' (N06)."""
        stmt = select(CriticFeedback).where(
            CriticFeedback.is_active.is_(True),
            CriticFeedback.split != "test",
        )
        if dataset_id is not None:
            stmt = stmt.where(CriticFeedback.dataset_id == dataset_id)
        stmt = stmt.order_by(CriticFeedback.created_at.asc())
        return self.db.scalars(stmt).all()
