"""T05 Tests: PostgreSQL 16 migration 0002, v0 immutability triggers & concurrency locks (N03/N06)."""
from __future__ import annotations

import uuid

import pytest
from alembic import command
from sqlalchemy import inspect, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.models import (
    CriticFeedback,
    CriticScore,
    CriticVersion,
    LearningRound,
    LearningRoundSelection,
)
from app.repositories.al_repository import ActiveLearningRepository
from contracts.active_learning_interface import DEFAULT_CONFIG_HASH, LABEL_RULE_VERSION
from tests.backend.conftest import (
    TEST_DATABASE_URL,
    make_alembic_config,
    seed_dataset_with_v0_images,
)


def test_migration_0002_tables_seed_and_in_review_status(pg_engine, db_session: Session) -> None:
    inspector = inspect(pg_engine)
    tables = set(inspector.get_table_names())
    expected_v1 = {
        "datasets",
        "images",
        "jobs",
        "job_items",
        "annotation_versions",
        "boxes",
        "action_events",
        "review_events",
        "memory_stats",
        "benchmarks",
    }
    expected_v2 = {
        "critic_versions",
        "critic_scores",
        "learning_rounds",
        "learning_round_selections",
        "critic_feedbacks",
        "critic_activation_logs",
    }
    assert expected_v1.issubset(tables)
    assert expected_v2.issubset(tables)

    # Seeded heuristic_v0 is active
    al_repo = ActiveLearningRepository(db_session)
    active = al_repo.get_active_critic_version()
    assert active is not None
    assert active.version_id == "heuristic_v0"
    assert active.is_active is True

    # images.status accepts IN_REVIEW
    ds, items = seed_dataset_with_v0_images(
        db_session,
        image_specs=[{"filename": "in_review.jpg", "status": "IN_REVIEW", "boxes": []}],
    )
    assert items[0][0].status == "IN_REVIEW"


def test_v0_immutability_triggers_intact_after_0002(db_session: Session) -> None:
    _, items = seed_dataset_with_v0_images(
        db_session,
        image_specs=[
            {
                "filename": "immutable.jpg",
                "boxes": [{"class_id": 2, "x1": 10, "y1": 10, "x2": 100, "y2": 100}],
            }
        ],
    )
    _, v0 = items[0]
    v0_box_id = v0.boxes[0].id

    # UPDATE on v0 version must fail with CheckViolation
    with pytest.raises(IntegrityError):
        db_session.execute(
            text("UPDATE annotation_versions SET version_tag = 'hacked' WHERE id = :vid"),
            {"vid": v0.id},
        )
        db_session.commit()
    db_session.rollback()

    # DELETE on v0 box must fail with CheckViolation
    with pytest.raises(IntegrityError):
        db_session.execute(
            text("DELETE FROM boxes WHERE id = :bid"),
            {"bid": v0_box_id},
        )
        db_session.commit()
    db_session.rollback()


def test_unique_critic_score_and_open_review_lock(db_session: Session) -> None:
    ds, items = seed_dataset_with_v0_images(
        db_session,
        image_specs=[{"filename": "lock.jpg", "boxes": []}],
    )
    img, v0 = items[0]

    # 1. Duplicate CriticScore (v0_id, critic_version, config_hash) rejected
    s1 = CriticScore(
        image_id=img.id,
        v0_id=v0.id,
        critic_version="heuristic_v0",
        feature_version="al_feat_v1",
        config_hash=DEFAULT_CONFIG_HASH,
        score=30.0,
        score_type="ranking_score",
        risk_flags={"E": 1},
        reasons=["empty"],
    )
    db_session.add(s1)
    db_session.commit()

    s2 = CriticScore(
        image_id=img.id,
        v0_id=v0.id,
        critic_version="heuristic_v0",
        feature_version="al_feat_v1",
        config_hash=DEFAULT_CONFIG_HASH,
        score=30.0,
        score_type="ranking_score",
    )
    db_session.add(s2)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()

    # 2. Partial unique index blocks 2 concurrent open reviews (PENDING / IN_REVIEW) across rounds
    r1 = LearningRound(
        dataset_id=ds.id,
        round_index=1,
        budget_b=5,
        seed=42,
        critic_version="heuristic_v0",
        config_hash=DEFAULT_CONFIG_HASH,
        status="READY",
    )
    r2 = LearningRound(
        dataset_id=ds.id,
        round_index=2,
        budget_b=5,
        seed=99,
        critic_version="heuristic_v0",
        config_hash=DEFAULT_CONFIG_HASH,
        status="READY",
    )
    db_session.add_all([r1, r2])
    db_session.commit()

    sel1 = LearningRoundSelection(
        round_id=r1.id,
        image_id=img.id,
        v0_id=v0.id,
        rank=1,
        selection_source="top_risk",
        score=30.0,
        review_status="IN_REVIEW",
    )
    db_session.add(sel1)
    db_session.commit()

    sel2 = LearningRoundSelection(
        round_id=r2.id,
        image_id=img.id,
        v0_id=v0.id,
        rank=1,
        selection_source="top_risk",
        score=30.0,
        review_status="PENDING",
    )
    db_session.add(sel2)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()

    # Once sel1 becomes VERIFIED, inserting a new selection for the image is allowed by partial index
    sel1_ref = db_session.get(LearningRoundSelection, sel1.id)
    assert sel1_ref is not None
    sel1_ref.review_status = "VERIFIED"
    db_session.commit()

    sel3 = LearningRoundSelection(
        round_id=r2.id,
        image_id=img.id,
        v0_id=v0.id,
        rank=1,
        selection_source="audit",
        score=30.0,
        review_status="PENDING",
    )
    db_session.add(sel3)
    db_session.commit()
    assert sel3.id is not None


def test_single_active_critic_version_and_append_only_feedback(db_session: Session) -> None:
    # Two simultaneous is_active=TRUE CriticVersions must be blocked
    bad_cv = CriticVersion(
        version_id="second_active_illegal",
        model_type="logistic_regression",
        feature_version="al_feat_v1",
        config_hash=DEFAULT_CONFIG_HASH,
        gate_passed=True,
        is_active=True,
    )
    db_session.add(bad_cv)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()

    # Append-only feedback superseding
    ds, items = seed_dataset_with_v0_images(
        db_session,
        image_specs=[{"filename": "fb.jpg", "boxes": []}],
    )
    img, v0 = items[0]
    al_repo = ActiveLearningRepository(db_session)

    fb1 = al_repo.append_feedback(
        CriticFeedback(
            dataset_id=ds.id,
            image_id=img.id,
            v0_id=v0.id,
            verified_version_id=v0.id,
            label_rule_version=LABEL_RULE_VERSION,
            y=1,
            split="train",
        )
    )
    fb2 = al_repo.append_feedback(
        CriticFeedback(
            dataset_id=ds.id,
            image_id=img.id,
            v0_id=v0.id,
            verified_version_id=v0.id,
            label_rule_version=LABEL_RULE_VERSION,
            y=0,
            split="train",
        )
    )
    db_session.commit()
    db_session.refresh(fb1)
    db_session.refresh(fb2)

    assert fb1.is_active is False
    assert fb1.superseded_by_id == fb2.id
    assert fb2.is_active is True
    assert fb2.y == 0


def test_alembic_downgrade_and_reupgrade_0002(pg_engine) -> None:
    cfg = make_alembic_config(TEST_DATABASE_URL)
    command.downgrade(cfg, "0001_initial_schema")
    tables_after_down = set(inspect(pg_engine).get_table_names())
    assert "learning_rounds" not in tables_after_down
    assert "annotation_versions" in tables_after_down

    command.upgrade(cfg, "head")
    tables_after_up = set(inspect(pg_engine).get_table_names())
    assert "learning_rounds" in tables_after_up
    assert "critic_versions" in tables_after_up
