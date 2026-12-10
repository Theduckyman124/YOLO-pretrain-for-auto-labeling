"""Active Learning Round Service & Idempotent Background Worker (T06 / N02 / N07).

Guarantees:
  - Operates strictly on immutable v0 snapshots.
  - NEVER calls SAHI or DINO (completely isolated from v1 Orchestrator routing).
  - Excludes split == 'test', already VERIFIED images, and images with open reviews in other rounds.
  - Checkpoints CriticScore per image and skips duplicate selections on retry.
"""
from __future__ import annotations

import hashlib
import json
import logging
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session, selectinload

from app.db.models import (
    AnnotationVersion,
    CriticFeedback,
    CriticScore,
    CriticVersion,
    Dataset,
    Image,
    LearningRound,
    LearningRoundSelection,
)
from app.db.session import SessionLocal
from app.repositories.al_repository import ActiveLearningRepository
from app.schemas.active_learning import (
    ALQueueItemRead,
    SelectionReviewStatus,
    SelectionSourceType,
)
from app.schemas.common import ImageState, SplitType, compute_quality_status
from app.services.al_engine_adapters import (
    DEFAULT_CONFIG_HASH,
    BoxInput,
    ImageV0Input,
    PoolCandidate,
    extract_v0_features,
    score_v0_heuristic,
    score_v0_learned,
    select_budget_batch,
)
from contracts.active_learning_interface import compute_manifest_hash

logger = logging.getLogger("m24.al_round_worker")


def _parse_class_ids(class_map: dict[str, Any] | None) -> set[int]:
    out: set[int] = set()
    for k in (class_map or {}).keys():
        try:
            out.add(int(k))
        except (TypeError, ValueError):
            continue
    return out


def load_critic_model_params(cv: CriticVersion) -> tuple[dict[str, Any] | None, str | None]:
    """Load & verify SHA-256 of a logistic_regression Critic artifact if active."""
    if cv.model_type != "logistic_regression":
        return None, None
    if not cv.artifact_path:
        return (
            None,
            f"CriticVersion '{cv.version_id}' missing artifact_path; fallback to heuristic.",
        )
    path = Path(cv.artifact_path)
    if not path.is_file():
        return None, f"Artifact file '{path}' not found; fallback to heuristic."
    raw = path.read_bytes()
    actual_hash = hashlib.sha256(raw).hexdigest()
    if cv.artifact_hash and actual_hash != cv.artifact_hash:
        return (
            None,
            f"Artifact hash mismatch for '{cv.version_id}' ({actual_hash} != {cv.artifact_hash}); "
            "fallback to heuristic.",
        )
    try:
        payload = json.loads(raw.decode("utf-8"))
        return payload.get("model_params"), None
    except Exception as exc:
        return None, f"Failed to parse model artifact '{path}': {exc}; fallback to heuristic."


def create_learning_round(
    db: Session,
    dataset: Dataset,
    budget_b: int,
    seed: int = 42,
    critic_version_id: str | None = None,
) -> LearningRound:
    al_repo = ActiveLearningRepository(db)
    al_repo.ensure_heuristic_seeded(DEFAULT_CONFIG_HASH)

    if critic_version_id is not None:
        cv = al_repo.get_critic_version(critic_version_id)
        if cv is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"CriticVersion '{critic_version_id}' not found.",
            )
    else:
        cv = al_repo.get_active_critic_version() or al_repo.ensure_heuristic_seeded(
            DEFAULT_CONFIG_HASH
        )

    rnd = LearningRound(
        dataset_id=dataset.id,
        round_index=al_repo.next_round_index(dataset.id),
        budget_b=budget_b,
        seed=seed,
        critic_version=cv.version_id,
        config_hash=cv.config_hash or DEFAULT_CONFIG_HASH,
        status="QUEUED",
        pool_manifest={},
        metrics_summary={"score_type": "ranking_score"},
    )
    db.add(rnd)
    db.commit()
    db.refresh(rnd)
    return rnd


def run_learning_round_worker(
    round_id: uuid.UUID,
    db_session: Session | None = None,
    scorer_override: Any | None = None,
) -> LearningRound | None:
    """Execute or idempotently retry scoring + budget selection for a LearningRound (T06 / N07)."""
    owns_session = db_session is None
    db = db_session if db_session is not None else SessionLocal()
    try:
        al_repo = ActiveLearningRepository(db)
        rnd = al_repo.get_round(round_id)
        if rnd is None:
            logger.error("LearningRound %s not found.", round_id)
            return None

        dataset = db.get(Dataset, rnd.dataset_id)
        if dataset is None:
            rnd.status = "FAILED"
            rnd.error_message = f"Dataset {rnd.dataset_id} not found."
            rnd.finished_at = datetime.now(UTC)
            db.commit()
            return rnd

        rnd.status = "SCORING"
        rnd.started_at = rnd.started_at or datetime.now(UTC)
        rnd.error_message = None
        db.commit()

        cv = al_repo.get_critic_version(rnd.critic_version)
        if cv is None:
            cv = al_repo.ensure_heuristic_seeded(DEFAULT_CONFIG_HASH)
            rnd.critic_version = cv.version_id
            rnd.config_hash = cv.config_hash

        model_params, fallback_warning = load_critic_model_params(cv)
        effective_critic_version = cv.version_id
        effective_config_hash = cv.config_hash or DEFAULT_CONFIG_HASH
        if fallback_warning is not None:
            logger.warning("Round %s: %s", round_id, fallback_warning)
            heuristic_cv = al_repo.ensure_heuristic_seeded(DEFAULT_CONFIG_HASH)
            effective_critic_version = heuristic_cv.version_id
            effective_config_hash = heuristic_cv.config_hash
            model_params = None

        # Existing selections for THIS round (in case of idempotent retry)
        existing_selections = list(al_repo.list_selections_for_round(round_id))
        existing_selected_ids = {s.image_id for s in existing_selections}

        # Images locked in OTHER rounds with open reviews (PENDING / IN_REVIEW)
        other_open_stmt = (
            select(LearningRoundSelection.image_id)
            .join(LearningRound, LearningRound.id == LearningRoundSelection.round_id)
            .where(
                LearningRound.dataset_id == dataset.id,
                LearningRoundSelection.round_id != round_id,
                LearningRoundSelection.review_status.in_(["PENDING", "IN_REVIEW"]),
            )
        )
        other_open_image_ids = set(db.scalars(other_open_stmt).all())

        # Load valid images + versions + boxes
        imgs = db.scalars(
            select(Image)
            .options(selectinload(Image.versions).selectinload(AnnotationVersion.boxes))
            .where(Image.dataset_id == dataset.id, Image.is_valid.is_(True))
            .order_by(Image.external_image_id.asc())
        ).all()

        valid_class_ids = _parse_class_ids(dataset.class_map)
        candidates: list[PoolCandidate] = []
        manifest_entries: list[dict[str, Any]] = []
        scoring_errors: list[dict[str, str]] = []
        source_groups: set[str] = set()

        for img in imgs:
            effective_split = img.split if img.split != "unassigned" else dataset.split
            if effective_split == "test" or dataset.split == "test":
                continue

            baseline_v0 = next(
                (v for v in img.versions if v.is_baseline or v.version_number == 0),
                None,
            )
            if baseline_v0 is None:
                continue

            has_verified_version = any(v.status == "VERIFIED" for v in img.versions)
            is_verified = (img.status == ImageState.VERIFIED.value) or has_verified_version
            if is_verified and img.id not in existing_selected_ids:
                continue

            if img.id in other_open_image_ids:
                continue

            # Idempotent checkpoint lookup: reuse CriticScore if already computed
            try:
                score_row = al_repo.get_critic_score(
                    v0_id=baseline_v0.id,
                    critic_version=effective_critic_version,
                    config_hash=effective_config_hash,
                )
                if score_row is None:
                    v0_input = ImageV0Input(
                        image_id=str(img.id),
                        v0_id=str(baseline_v0.id),
                        width=img.width,
                        height=img.height,
                        boxes=[
                            BoxInput(
                                class_id=b.class_id,
                                x1=float(b.x1),
                                y1=float(b.y1),
                                x2=float(b.x2),
                                y2=float(b.y2),
                                confidence=b.confidence,
                                box_id=str(b.id),
                                class_name=b.class_name,
                            )
                            for b in baseline_v0.boxes
                        ],
                        valid_class_ids=valid_class_ids or None,
                    )
                    if scorer_override is not None:
                        score_res = scorer_override(v0_input)
                    else:
                        fv = extract_v0_features(v0_input)
                        if model_params is not None:
                            score_res = score_v0_learned(
                                fv,
                                model_params=model_params,
                                critic_version=effective_critic_version,
                                config_hash=effective_config_hash,
                            )
                        else:
                            score_res = score_v0_heuristic(
                                fv,
                                critic_version=effective_critic_version,
                            )
                    score_row = al_repo.upsert_critic_score_idempotent(
                        CriticScore(
                            image_id=img.id,
                            v0_id=baseline_v0.id,
                            critic_version=effective_critic_version,
                            feature_version=score_res.feature_version,
                            config_hash=effective_config_hash,
                            features=score_res.features,
                            score=score_res.score,
                            score_type="ranking_score",
                            risk_flags=score_res.risk_flags,
                            reasons=score_res.reasons,
                            missing_signals=score_res.missing_signals,
                        )
                    )
                    db.commit()  # Per-image checkpoint so retry skips already scored images
            except Exception as exc:
                db.rollback()
                logger.exception("Round %s scoring failed for image %s", round_id, img.id)
                scoring_errors.append({"image_id": str(img.id), "error": str(exc)})
                # Reload round after rollback
                rnd = al_repo.get_round(round_id)
                assert rnd is not None
                continue

            if img.source_group:
                source_groups.add(img.source_group)
            manifest_entries.append(
                {
                    "image_id": str(img.id),
                    "v0_id": str(baseline_v0.id),
                    "sha256": img.sha256,
                    "split": effective_split,
                    "source_group": img.source_group,
                }
            )
            candidates.append(
                PoolCandidate(
                    image_id=str(img.id),
                    v0_id=str(baseline_v0.id),
                    score=float(score_row.score),
                    split=effective_split,
                    is_verified=False,
                    has_open_review=False,
                    reasons=list(score_row.reasons or []),
                    critic_score_id=str(score_row.id),
                )
            )

        rnd = al_repo.get_round(round_id)
        assert rnd is not None

        if not candidates and scoring_errors:
            rnd.status = "FAILED"
            rnd.error_message = f"All {len(scoring_errors)} candidate images failed scoring."
            rnd.metrics_summary = {
                "score_type": "ranking_score",
                "scoring_errors": scoring_errors,
                "fallback_warning": fallback_warning,
            }
            rnd.finished_at = datetime.now(UTC)
            db.commit()
            return rnd

        rnd.status = "SELECTING"
        rnd.pool_size = len(candidates)
        rnd.pool_manifest = {
            "manifest_hash": compute_manifest_hash(manifest_entries),
            "excluded_splits": ["test"],
            "count": len(manifest_entries),
            "source_groups": sorted(source_groups),
            "entries": manifest_entries,
        }
        db.flush()

        # Idempotent selection: if selections were already locked for this round, keep them!
        if existing_selections:
            top_count = sum(1 for s in existing_selections if s.selection_source == "top_risk")
            audit_count = sum(1 for s in existing_selections if s.selection_source == "audit")
            rnd.selected_count = len(existing_selections)
            rnd.top_risk_count = top_count
            rnd.audit_count = audit_count
        else:
            sel_res = select_budget_batch(
                candidates=candidates,
                budget_b=rnd.budget_b,
                seed=rnd.seed,
            )
            img_map = {str(img.id): img for img in imgs}
            for item in sel_res.items:
                img_uuid = uuid.UUID(item.image_id)
                v0_uuid = uuid.UUID(item.v0_id)
                cs_uuid = uuid.UUID(item.critic_score_id) if item.critic_score_id else None
                ins_stmt = (
                    pg_insert(LearningRoundSelection)
                    .values(
                        id=uuid.uuid4(),
                        round_id=rnd.id,
                        image_id=img_uuid,
                        v0_id=v0_uuid,
                        critic_score_id=cs_uuid,
                        rank=item.rank,
                        selection_source=item.selection_source,
                        score=item.score,
                        reasons=item.reasons,
                        review_status="PENDING",
                    )
                    .on_conflict_do_nothing(index_elements=["round_id", "image_id"])
                )
                db.execute(ins_stmt)
                target_img = img_map.get(item.image_id)
                if target_img is not None and target_img.status in (
                    ImageState.PROVISIONAL.value,
                    ImageState.VALIDATED.value,
                    ImageState.CREATED.value,
                ):
                    target_img.status = ImageState.REVIEW_REQUIRED.value

            rnd.selected_count = sel_res.selected_count
            rnd.top_risk_count = sel_res.top_risk_count
            rnd.audit_count = sel_res.audit_count

        rnd.metrics_summary = {
            "score_type": "ranking_score",
            "effective_critic_version": effective_critic_version,
            "fallback_warning": fallback_warning,
            "scoring_error_count": len(scoring_errors),
            "scoring_errors": scoring_errors[:20],
        }
        if scoring_errors:
            rnd.status = "COMPLETED_WITH_ERRORS"
        elif rnd.selected_count == 0:
            rnd.status = "COMPLETED"
        else:
            rnd.status = "READY"
        rnd.finished_at = datetime.now(UTC)
        db.commit()
        db.refresh(rnd)
        return rnd
    except Exception as exc:
        logger.exception("Unhandled error in AL round worker %s", round_id)
        db.rollback()
        rnd = db.get(LearningRound, round_id)
        if rnd is not None:
            rnd.status = "FAILED"
            rnd.error_message = str(exc)
            rnd.finished_at = datetime.now(UTC)
            db.commit()
        return rnd
    finally:
        if owns_session:
            db.close()


def get_round_queue(
    db: Session,
    round_id: uuid.UUID,
    selection_source: str | None = None,
    review_status: str | None = None,
) -> list[ALQueueItemRead]:
    al_repo = ActiveLearningRepository(db)
    rnd = al_repo.get_round(round_id)
    if rnd is None:
        raise HTTPException(status_code=404, detail="LearningRound not found")

    selections = list(al_repo.list_selections_for_round(round_id))
    if selection_source is not None:
        selections = [s for s in selections if s.selection_source == selection_source]
    if review_status is not None:
        selections = [s for s in selections if s.review_status == review_status]
    if not selections:
        return []

    image_ids = [s.image_id for s in selections]
    score_ids = [s.critic_score_id for s in selections if s.critic_score_id is not None]

    imgs = db.scalars(
        select(Image)
        .options(selectinload(Image.versions))
        .where(Image.id.in_(image_ids))
    ).all()
    img_by_id = {img.id: img for img in imgs}

    scores = (
        db.scalars(select(CriticScore).where(CriticScore.id.in_(score_ids))).all()
        if score_ids
        else []
    )
    score_by_id = {sc.id: sc for sc in scores}

    feedbacks = db.scalars(
        select(CriticFeedback).where(
            CriticFeedback.image_id.in_(image_ids),
            CriticFeedback.is_active.is_(True),
        )
    ).all()
    fb_by_img = {fb.image_id: fb for fb in feedbacks}

    items: list[ALQueueItemRead] = []
    for sel in selections:
        img = img_by_id.get(sel.image_id)
        if img is None:
            continue
        sorted_versions = sorted(img.versions, key=lambda v: v.version_number)
        latest_vid = sorted_versions[-1].id if sorted_versions else sel.v0_id
        cs = score_by_id.get(sel.critic_score_id) if sel.critic_score_id else None
        fb = fb_by_img.get(img.id)

        items.append(
            ALQueueItemRead(
                selection_id=sel.id,
                round_id=sel.round_id,
                image_id=img.id,
                external_image_id=img.external_image_id,
                filename=img.filename,
                width=img.width,
                height=img.height,
                split=SplitType(img.split),
                v0_id=sel.v0_id,
                latest_version_id=latest_vid,
                verified_version_id=sel.verified_version_id,
                rank=sel.rank,
                selection_source=SelectionSourceType(sel.selection_source),
                score=round(float(sel.score), 4),
                score_type="ranking_score",
                risk_flags=dict(cs.risk_flags) if cs is not None else {},
                reasons=list(sel.reasons or (cs.reasons if cs is not None else [])),
                missing_signals=list(cs.missing_signals) if cs is not None else [],
                review_status=SelectionReviewStatus(sel.review_status),
                image_status=ImageState(img.status),
                quality_status=compute_quality_status(img.status, img.is_valid),
                critic_version=cs.critic_version if cs is not None else rnd.critic_version,
                error_label_y=int(fb.y) if fb is not None else None,
            )
        )
    return items


def claim_selection_for_review(
    db: Session,
    round_id: uuid.UUID,
    image_id: uuid.UUID,
) -> ALQueueItemRead:
    stmt = select(LearningRoundSelection).where(
        LearningRoundSelection.round_id == round_id,
        LearningRoundSelection.image_id == image_id,
    )
    sel = db.scalars(stmt).first()
    if sel is None:
        raise HTTPException(
            status_code=404,
            detail=f"Selection for image {image_id} in round {round_id} not found.",
        )
    if sel.review_status == "VERIFIED":
        raise HTTPException(
            status_code=409,
            detail="Selection is already VERIFIED.",
        )
    sel.review_status = "IN_REVIEW"
    img = db.get(Image, image_id)
    if img is not None and img.status != ImageState.VERIFIED.value:
        img.status = ImageState.IN_REVIEW.value
    ActiveLearningRepository(db).refresh_round_progress(round_id)
    db.commit()

    queue = get_round_queue(db, round_id)
    found = next((q for q in queue if q.image_id == image_id), None)
    assert found is not None
    return found
