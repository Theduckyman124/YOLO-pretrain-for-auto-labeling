"""Critic Retrain Worker, Anti-Leakage Snapshot, Activation Gate & Rollback (T12)."""
from __future__ import annotations

import hashlib
import logging
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.config import settings
from app.db.models import (
    AnnotationVersion,
    Benchmark,
    CriticVersion,
    Dataset,
    Image,
)
from app.db.session import SessionLocal
from app.repositories.al_repository import ActiveLearningRepository
from app.schemas.active_learning import (
    ALTrainResponse,
    CriticActivationLogRead,
    CriticRollbackResponse,
    CriticVersionRead,
    CriticVersionsListResponse,
)
from app.services.al_engine_adapters import (
    DEFAULT_AL_CONFIG,
    DEFAULT_CONFIG_HASH,
    BoxInput,
    FeedbackSample,
    ImageV0Input,
    extract_v0_features,
    score_v0_heuristic,
    score_v0_learned,
    train_and_evaluate_critic,
)
from app.services.al_round_service import load_critic_model_params
from contracts.active_learning_interface import compute_manifest_hash

logger = logging.getLogger("m24.al_train_worker")


def _al_models_dir() -> Path:
    models_dir = Path(settings.storage_dir) / "al_models"
    models_dir.mkdir(parents=True, exist_ok=True)
    return models_dir


def _build_snapshot_manifest(entries: list[dict[str, Any]], split_name: str) -> dict[str, Any]:
    groups = sorted({str(e["source_group"]) for e in entries if e.get("source_group")})
    return {
        "manifest_hash": compute_manifest_hash(entries),
        "split": split_name,
        "excluded_splits": ["test"],
        "count": len(entries),
        "pos_count": sum(1 for e in entries if e["y"] == 1),
        "neg_count": sum(1 for e in entries if e["y"] == 0),
        "source_groups": groups,
        "entries": entries,
    }


def run_critic_retrain(
    dataset_id: uuid.UUID | None = None,
    cal_budget_b: int = 10,
    cal_seed: int = 42,
    actor: str = "system",
    candidate_version_id: str | None = None,
    db_session: Session | None = None,
) -> ALTrainResponse:
    """Build train/cal snapshot, check gates, register CriticVersion & activate if passed."""
    owns_session = db_session is None
    db = db_session if db_session is not None else SessionLocal()
    try:
        al_repo = ActiveLearningRepository(db)
        al_repo.ensure_heuristic_seeded(DEFAULT_CONFIG_HASH)
        active_cv = al_repo.get_active_critic_version()
        assert active_cv is not None

        # 1. Fetch active VERIFIED feedbacks strictly excluding split == 'test' (N06)
        feedbacks = list(al_repo.list_active_feedbacks_for_training(dataset_id=dataset_id))
        if any(fb.split == "test" for fb in feedbacks):
            raise RuntimeError(
                "Anti-leakage guard triggered: test feedback entered training query!"
            )

        if not feedbacks:
            reason = "Data Gate not satisfied: 0 active verified feedbacks available."
            al_repo.log_gate_rejection(
                active_version_id=active_cv.version_id,
                candidate_version_id=None,
                actor=actor,
                reason=reason,
                metrics_snapshot={"train_total": 0, "cal_total": 0},
            )
            db.commit()
            return ALTrainResponse(
                status="FALLBACK_KEPT_ACTIVE",
                active_version_id=active_cv.version_id,
                candidate_version_id=None,
                data_gate_passed=False,
                activation_gate_passed=False,
                activated=False,
                reason=reason,
                train_count=0,
                cal_count=0,
            )

        # Load corresponding images, datasets & v0 boxes
        v0_ids = list({fb.v0_id for fb in feedbacks})
        img_ids = list({fb.image_id for fb in feedbacks})
        ds_ids = list({fb.dataset_id for fb in feedbacks})

        v0_versions = db.scalars(
            select(AnnotationVersion)
            .options(selectinload(AnnotationVersion.boxes))
            .where(AnnotationVersion.id.in_(v0_ids))
        ).all()
        v0_by_id = {v.id: v for v in v0_versions}

        imgs = db.scalars(select(Image).where(Image.id.in_(img_ids))).all()
        img_by_id = {img.id: img for img in imgs}

        datasets = db.scalars(select(Dataset).where(Dataset.id.in_(ds_ids))).all()
        ds_by_id = {ds.id: ds for ds in datasets}

        active_model_params, _ = load_critic_model_params(active_cv)

        train_samples: list[FeedbackSample] = []
        cal_samples: list[FeedbackSample] = []
        active_cal_scores: list[float] = []
        train_entries: list[dict[str, Any]] = []
        cal_entries: list[dict[str, Any]] = []

        for fb in feedbacks:
            img = img_by_id.get(fb.image_id)
            v0 = v0_by_id.get(fb.v0_id)
            ds = ds_by_id.get(fb.dataset_id)
            if img is None or v0 is None:
                continue
            # Double-check both Image.split and Dataset.split != 'test'
            if img.split == "test" or (ds is not None and ds.split == "test"):
                continue

            valid_cids: set[int] | None = None
            if ds is not None and ds.class_map:
                valid_cids = {int(k) for k in ds.class_map.keys() if str(k).isdigit()}

            v0_in = ImageV0Input(
                image_id=str(img.id),
                v0_id=str(v0.id),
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
                    for b in v0.boxes
                ],
                valid_class_ids=valid_cids,
            )
            fv = extract_v0_features(v0_in)
            h_score = score_v0_heuristic(fv).score

            sample = FeedbackSample(
                image_id=str(img.id),
                v0_id=str(v0.id),
                split=fb.split,
                source_group=fb.source_group or img.source_group,
                y=int(fb.y),
                feature_vector=fv.to_numeric_vector(),
                heuristic_score=h_score,
            )
            entry = {
                "image_id": str(img.id),
                "v0_id": str(v0.id),
                "sha256": img.sha256,
                "split": fb.split,
                "source_group": sample.source_group,
                "y": int(fb.y),
            }

            if fb.split == "train":
                train_samples.append(sample)
                train_entries.append(entry)
            elif fb.split in ("calibration", "val"):
                cal_samples.append(sample)
                cal_entries.append(entry)
                if active_model_params is not None:
                    a_score = score_v0_learned(
                        fv,
                        model_params=active_model_params,
                        critic_version=active_cv.version_id,
                        config_hash=active_cv.config_hash,
                    ).score
                else:
                    a_score = h_score
                active_cal_scores.append(a_score)

        # Enforce disjoint source_group between train and cal (N06 / R14)
        train_groups = {s.source_group for s in train_samples if s.source_group}
        cal_groups = {s.source_group for s in cal_samples if s.source_group}
        overlap = sorted(train_groups & cal_groups)
        if overlap:
            reason = (
                f"Anti-leakage gate rejected retrain: overlapping source_group between "
                f"train and calibration: {overlap}"
            )
            al_repo.log_gate_rejection(
                active_version_id=active_cv.version_id,
                candidate_version_id=None,
                actor=actor,
                reason=reason,
                metrics_snapshot={"overlapping_source_groups": overlap},
            )
            db.commit()
            return ALTrainResponse(
                status="REJECTED_LEAKAGE_KEPT_ACTIVE",
                active_version_id=active_cv.version_id,
                data_gate_passed=False,
                activation_gate_passed=False,
                activated=False,
                reason=reason,
                train_count=len(train_samples),
                cal_count=len(cal_samples),
            )

        cfg = {
            **DEFAULT_AL_CONFIG,
            "retrain_gate": {
                **DEFAULT_AL_CONFIG["retrain_gate"],
                "cal_budget_b": cal_budget_b,
                "cal_seed": cal_seed,
            },
        }
        ts_tag = datetime.now(UTC).strftime("%Y%m%d%H%M%S")
        cand_vid = candidate_version_id or f"logreg_{ts_tag}_{uuid.uuid4().hex[:6]}"

        gate_result, artifact = train_and_evaluate_critic(
            train_samples=train_samples,
            cal_samples=cal_samples,
            active_cal_scores=active_cal_scores,
            config=cfg,
            candidate_version_id=cand_vid,
        )

        train_manifest = _build_snapshot_manifest(train_entries, "train")
        cal_manifest = _build_snapshot_manifest(cal_entries, "calibration")
        cal_metrics = {
            "train_total": gate_result.train_total,
            "train_pos": gate_result.train_pos,
            "train_neg": gate_result.train_neg,
            "cal_total": gate_result.cal_total,
            "cal_pos": gate_result.cal_pos,
            "cal_neg": gate_result.cal_neg,
            "candidate_pr_auc": gate_result.candidate_pr_auc,
            "active_pr_auc": gate_result.active_pr_auc,
            "candidate_yield_at_b": gate_result.candidate_yield_at_b,
            "active_yield_at_b": gate_result.active_yield_at_b,
            "cal_budget_b": gate_result.cal_budget_b,
            "cal_seed": gate_result.cal_seed,
            "score_type": "ranking_score",
        }

        if not gate_result.data_gate_passed or artifact is None:
            al_repo.log_gate_rejection(
                active_version_id=active_cv.version_id,
                candidate_version_id=None,
                actor=actor,
                reason=gate_result.reason,
                metrics_snapshot=cal_metrics,
            )
            db.commit()
            return ALTrainResponse(
                status="FALLBACK_KEPT_ACTIVE",
                active_version_id=active_cv.version_id,
                candidate_version_id=None,
                data_gate_passed=False,
                activation_gate_passed=False,
                activated=False,
                reason=gate_result.reason,
                train_count=gate_result.train_total,
                cal_count=gate_result.cal_total,
                cal_metrics=cal_metrics,
            )

        # Save model artifact & verify SHA-256 hash
        artifact_path = _al_models_dir() / f"{artifact.version_id}.json"
        artifact_path.write_bytes(artifact.artifact_bytes)
        written_hash = hashlib.sha256(artifact_path.read_bytes()).hexdigest()
        if written_hash != artifact.artifact_hash:
            raise RuntimeError("Artifact SHA-256 verification failed after write.")

        new_cv = CriticVersion(
            version_id=artifact.version_id,
            model_type=artifact.model_type,
            artifact_path=str(artifact_path),
            artifact_hash=artifact.artifact_hash,
            feature_version=artifact.feature_version,
            config_hash=artifact.config_hash,
            train_manifest=train_manifest,
            cal_manifest=cal_manifest,
            cal_metrics=cal_metrics,
            gate_passed=gate_result.activation_gate_passed,
            gate_reason=gate_result.reason,
            parent_version_id=active_cv.version_id,
            is_active=False,
        )
        db.add(new_cv)
        db.flush()

        if gate_result.activation_gate_passed:
            al_repo.switch_active_critic_version(
                target_version_id=new_cv.version_id,
                action="ACTIVATE",
                actor=actor,
                reason=gate_result.reason,
                metrics_snapshot=cal_metrics,
            )
            db.commit()
            return ALTrainResponse(
                status="ACTIVATED",
                active_version_id=new_cv.version_id,
                candidate_version_id=new_cv.version_id,
                data_gate_passed=True,
                activation_gate_passed=True,
                activated=True,
                reason=gate_result.reason,
                train_count=gate_result.train_total,
                cal_count=gate_result.cal_total,
                cal_metrics=cal_metrics,
            )

        al_repo.log_gate_rejection(
            active_version_id=active_cv.version_id,
            candidate_version_id=new_cv.version_id,
            actor=actor,
            reason=gate_result.reason,
            metrics_snapshot=cal_metrics,
        )
        db.commit()
        return ALTrainResponse(
            status="REJECTED_GATE_KEPT_ACTIVE",
            active_version_id=active_cv.version_id,
            candidate_version_id=new_cv.version_id,
            data_gate_passed=True,
            activation_gate_passed=False,
            activated=False,
            reason=gate_result.reason,
            train_count=gate_result.train_total,
            cal_count=gate_result.cal_total,
            cal_metrics=cal_metrics,
        )
    finally:
        if owns_session:
            db.close()


def list_critic_versions_and_logs(db: Session) -> CriticVersionsListResponse:
    al_repo = ActiveLearningRepository(db)
    al_repo.ensure_heuristic_seeded(DEFAULT_CONFIG_HASH)
    db.commit()

    active_cv = al_repo.get_active_critic_version()
    versions = list(al_repo.list_critic_versions())
    logs = list(al_repo.list_activation_logs(limit=50))
    return CriticVersionsListResponse(
        active_version_id=active_cv.version_id if active_cv else "heuristic_v0",
        versions=[CriticVersionRead.model_validate(v) for v in versions],
        activation_logs=[CriticActivationLogRead.model_validate(lg) for lg in logs],
    )


def rollback_critic_version(
    db: Session,
    target_version_id: str,
    actor: str,
    reason: str,
) -> CriticRollbackResponse:
    al_repo = ActiveLearningRepository(db)
    target = al_repo.get_critic_version(target_version_id)
    if target is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"CriticVersion '{target_version_id}' not found.",
        )

    if target.model_type == "logistic_regression":
        _, warn = load_critic_model_params(target)
        if warn is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Cannot rollback to '{target_version_id}': {warn}",
            )

    _, log, prev_id = al_repo.switch_active_critic_version(
        target_version_id=target_version_id,
        action="ROLLBACK",
        actor=actor,
        reason=reason,
        metrics_snapshot=dict(target.cal_metrics or {}),
    )
    db.commit()
    db.refresh(log)
    return CriticRollbackResponse(
        status="ROLLED_BACK",
        previous_active_version_id=prev_id,
        active_version_id=target_version_id,
        log=CriticActivationLogRead.model_validate(log),
    )


def list_al_benchmarks(
    db: Session,
    dataset_id: uuid.UUID | None = None,
) -> dict[str, Any]:
    """Return Active Learning benchmark records honestly (never fabricate when missing GT)."""
    stmt = select(Benchmark).order_by(Benchmark.created_at.desc())
    if dataset_id is not None:
        stmt = stmt.where(Benchmark.dataset_id == dataset_id)
    rows = db.scalars(stmt).all()
    al_rows = [
        r
        for r in rows
        if r.method.startswith("al_")
        or (isinstance(r.details, dict) and ("yield_at_b" in r.details or "methods" in r.details))
    ]
    if not al_rows:
        return {
            "status": "NOT_TESTED_MISSING_GT",
            "message": (
                "Chưa có báo cáo benchmark Active Learning trên tập test frozen "
                "(hoặc thiếu nhãn tham chiếu GT đã xác minh)."
            ),
            "reports": [],
        }
    return {
        "status": "COMPLETED",
        "reports": [
            {
                "id": str(r.id),
                "dataset_id": str(r.dataset_id) if r.dataset_id else None,
                "name": r.name,
                "method": r.method,
                "split": r.split,
                "model_version": r.model_version,
                "image_count": r.image_count,
                "details": r.details,
                "created_at": r.created_at.isoformat(),
            }
            for r in al_rows
        ],
    }
