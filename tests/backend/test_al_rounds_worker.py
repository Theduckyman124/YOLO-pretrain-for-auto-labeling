"""T06 Tests: AL Rounds API, Top-Risk + Audit Sampler, SAHI/DINO Isolation & Retry Idempotency (N02/N07)."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import CriticScore, LearningRoundSelection
from app.services import engine_adapters, orchestrator
from app.services.al_round_service import run_learning_round_worker
from tests.backend.conftest import seed_dataset_with_v0_images


def test_al_round_selection_50_pool_budget_10_and_zero_sahi_dino_calls(
    api_client: TestClient,
    db_session: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Assert 0 calls to SAHI, DINO, or v1 Orchestrator pipeline (N07 / R17)
    def _forbid(*args, **kwargs):
        raise AssertionError("SAHI/DINO/Orchestrator MUST NEVER be invoked by Active Learning rounds!")

    monkeypatch.setattr(engine_adapters, "run_repair_tool", _forbid)
    monkeypatch.setattr(engine_adapters.SAHIAdapter, "predict", _forbid)
    monkeypatch.setattr(engine_adapters.GroundingDINOAdapter, "predict", _forbid)
    monkeypatch.setattr(orchestrator, "choose_next_action", _forbid)

    # Seed 50 eligible train images + 5 split='test' images + 2 already VERIFIED images
    specs = []
    for i in range(50):
        if i < 10:
            # Empty images -> E=1 -> S=30
            boxes = []
        elif i < 20:
            # Low conf + small box -> L=1, M=1 -> S=45
            boxes = [{"class_id": 2, "x1": 10, "y1": 10, "x2": 50, "y2": 50, "confidence": 0.30}]
        else:
            # Normal box -> S=0
            boxes = [{"class_id": 2, "x1": 100, "y1": 100, "x2": 500, "y2": 500, "confidence": 0.90}]
        specs.append({"filename": f"pool_{i:03d}.jpg", "split": "train", "boxes": boxes})

    for i in range(5):
        specs.append({"filename": f"test_only_{i}.jpg", "split": "test", "boxes": []})
    for i in range(2):
        specs.append(
            {"filename": f"verified_{i}.jpg", "split": "train", "status": "VERIFIED", "boxes": []}
        )

    ds, items = seed_dataset_with_v0_images(db_session, image_specs=specs)
    test_ids = {str(img.id) for img, _ in items if img.split == "test"}
    verified_ids = {str(img.id) for img, _ in items if img.status == "VERIFIED"}

    resp = api_client.post(
        "/al/rounds",
        json={"dataset_id": str(ds.id), "budget_b": 10, "seed": 42, "run_sync": True},
    )
    assert resp.status_code == 202, resp.text
    rnd = resp.json()
    assert rnd["status"] == "READY"
    assert rnd["pool_size"] == 50
    assert rnd["selected_count"] == 10
    assert rnd["top_risk_count"] == 8
    assert rnd["audit_count"] == 2

    q_resp = api_client.get(f"/al/rounds/{rnd['id']}/queue")
    assert q_resp.status_code == 200
    queue = q_resp.json()
    assert len(queue) == 10
    selected_ids = {q["image_id"] for q in queue}
    assert len(selected_ids) == 10
    assert selected_ids.isdisjoint(test_ids)
    assert selected_ids.isdisjoint(verified_ids)
    assert all(q["score_type"] == "ranking_score" for q in queue)
    assert all(0.0 <= q["score"] <= 100.0 for q in queue)

    top_items = [q for q in queue if q["selection_source"] == "top_risk"]
    audit_items = [q for q in queue if q["selection_source"] == "audit"]
    assert len(top_items) == 8
    assert len(audit_items) == 2
    assert all(item["score"] == 45.0 for item in top_items)

    # Round 2 immediately while Round 1 selections are open -> selects 10 DIFFERENT images (no overlap!)
    resp2 = api_client.post(
        "/al/rounds",
        json={"dataset_id": str(ds.id), "budget_b": 10, "seed": 42, "run_sync": True},
    )
    assert resp2.status_code == 202
    rnd2 = resp2.json()
    assert rnd2["pool_size"] == 40
    assert rnd2["selected_count"] == 10
    q2 = api_client.get(f"/al/rounds/{rnd2['id']}/queue").json()
    assert selected_ids.isdisjoint({q["image_id"] for q in q2})


def test_al_round_edge_cases_b0_b1_and_idempotent_retry(
    api_client: TestClient, db_session: Session
) -> None:
    ds, items = seed_dataset_with_v0_images(
        db_session,
        image_specs=[
            {"filename": f"edge_{i}.jpg", "split": "train", "boxes": []} for i in range(4)
        ],
    )

    # B=0 -> 0 selected
    r0 = api_client.post(
        "/al/rounds",
        json={"dataset_id": str(ds.id), "budget_b": 0, "seed": 42, "run_sync": True},
    )
    assert r0.status_code == 202
    assert r0.json()["selected_count"] == 0
    assert r0.json()["status"] == "COMPLETED"

    # B=1 -> 1 top_risk, 0 audit
    r1 = api_client.post(
        "/al/rounds",
        json={"dataset_id": str(ds.id), "budget_b": 1, "seed": 42, "run_sync": True},
    )
    assert r1.status_code == 202
    body1 = r1.json()
    assert body1["selected_count"] == 1
    assert body1["top_risk_count"] == 1
    assert body1["audit_count"] == 0

    # Fault injection on 1 image during scoring, then idempotent retry (0 duplicate scores/selections)
    r2_create = api_client.post(
        "/al/rounds",
        json={"dataset_id": str(ds.id), "budget_b": 3, "seed": 7, "run_sync": False},
    )
    # Create fresh round directly without running background task yet
    assert r2_create.status_code == 202
    round_id = r2_create.json()["id"]

    # Simulate partial failure on the first call
    from app.services.al_engine_adapters import extract_v0_features, score_v0_heuristic

    fail_once = {"failed": False}

    def _flaky_scorer(v0_input):
        if not fail_once["failed"]:
            fail_once["failed"] = True
            raise RuntimeError("Simulated transient scorer timeout")
        return score_v0_heuristic(extract_v0_features(v0_input))

    import uuid as _uuid

    res_partial = run_learning_round_worker(
        _uuid.UUID(round_id), db_session=db_session, scorer_override=_flaky_scorer
    )
    assert res_partial is not None
    # Note: remaining 3 images already had scores cached from r0/r1, so test retry idempotency directly
    scores_before = len(db_session.scalars(select(CriticScore)).all())
    sels_before = len(
        db_session.scalars(
            select(LearningRoundSelection).where(
                LearningRoundSelection.round_id == _uuid.UUID(round_id)
            )
        ).all()
    )

    retry_resp = api_client.post(f"/al/rounds/{round_id}/retry?run_sync=true")
    assert retry_resp.status_code == 202
    assert retry_resp.json()["status"] == "READY"

    scores_after = len(db_session.scalars(select(CriticScore)).all())
    sels_after = len(
        db_session.scalars(
            select(LearningRoundSelection).where(
                LearningRoundSelection.round_id == _uuid.UUID(round_id)
            )
        ).all()
    )
    assert scores_after == scores_before
    assert sels_after == sels_before
