"""T12 Tests: Critic Retrain Data Gate, Anti-Leakage, Activation Gate & Rollback (N06/N08)."""
from __future__ import annotations

import hashlib
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.db.models import CriticFeedback
from contracts.active_learning_interface import LABEL_RULE_VERSION
from tests.backend.conftest import seed_dataset_with_v0_images


def _seed_feedback_dataset(
    db: Session,
    *,
    train_pos: int,
    train_neg: int,
    cal_pos: int,
    cal_neg: int,
    test_count: int = 10,
    overlap_group: bool = False,
):
    """Create separable v0 + VERIFIED feedbacks so Logistic Regression beats or equals heuristic."""
    specs = []
    labels = []

    # High-error signal: dense boxes (num_boxes=6, conf=0.55 -> heuristic gives S=0!
    # while Logistic Regression learns num_boxes / conf_mean separates y=1 from y=0!)
    def _pos_boxes():
        return [
            {
                "class_id": 2,
                "x1": 50 + k * 120,
                "y1": 100,
                "x2": 150 + k * 120,
                "y2": 260,
                "confidence": 0.52,
            }
            for k in range(6)
        ]

    def _neg_boxes():
        return [
            {"class_id": 2, "x1": 200, "y1": 150, "x2": 600, "y2": 500, "confidence": 0.96}
        ]

    for i in range(train_pos):
        specs.append(
            {
                "filename": f"tr_pos_{i}.jpg",
                "split": "train",
                "source_group": "train_grp_A",
                "boxes": _pos_boxes(),
            }
        )
        labels.append(("train", "train_grp_A", 1))
    for i in range(train_neg):
        specs.append(
            {
                "filename": f"tr_neg_{i}.jpg",
                "split": "train",
                "source_group": "train_grp_B",
                "boxes": _neg_boxes(),
            }
        )
        labels.append(("train", "train_grp_B", 0))

    cal_grp = "train_grp_A" if overlap_group else "cal_grp_C"
    for i in range(cal_pos):
        specs.append(
            {
                "filename": f"cal_pos_{i}.jpg",
                "split": "calibration",
                "source_group": cal_grp,
                "boxes": _pos_boxes(),
            }
        )
        labels.append(("calibration", cal_grp, 1))
    for i in range(cal_neg):
        specs.append(
            {
                "filename": f"cal_neg_{i}.jpg",
                "split": "calibration",
                "source_group": cal_grp,
                "boxes": _neg_boxes(),
            }
        )
        labels.append(("calibration", cal_grp, 0))

    for i in range(test_count):
        specs.append(
            {
                "filename": f"test_{i}.jpg",
                "split": "test",
                "source_group": "test_grp_Z",
                "boxes": _pos_boxes(),
            }
        )
        labels.append(("test", "test_grp_Z", 1))

    ds, items = seed_dataset_with_v0_images(db, name="retrain_ds", image_specs=specs)
    for (img, v0), (sp, grp, y_val) in zip(items, labels, strict=True):
        db.add(
            CriticFeedback(
                dataset_id=ds.id,
                image_id=img.id,
                v0_id=v0.id,
                verified_version_id=v0.id,
                label_rule_version=LABEL_RULE_VERSION,
                y=y_val,
                split=sp,
                source_group=grp,
                is_active=True,
            )
        )
    db.commit()
    return ds


def test_retrain_data_gate_fallback_and_anti_leakage_overlap(
    api_client: TestClient, db_session: Session
) -> None:
    # 1. Insufficient data -> fallback keeps heuristic_v0 active + logs REJECT_GATE
    ds_small = _seed_feedback_dataset(
        db_session, train_pos=5, train_neg=5, cal_pos=2, cal_neg=2, test_count=5
    )
    resp = api_client.post(
        "/al/train",
        json={"dataset_id": str(ds_small.id), "run_sync": True, "actor": "tester"},
    )
    assert resp.status_code == 202, resp.text
    body = resp.json()
    assert body["status"] == "FALLBACK_KEPT_ACTIVE"
    assert body["active_version_id"] == "heuristic_v0"
    assert body["data_gate_passed"] is False
    assert body["activated"] is False

    # 2. Overlapping source_group between train and calibration -> REJECTED_LEAKAGE_KEPT_ACTIVE
    ds_leak = _seed_feedback_dataset(
        db_session,
        train_pos=50,
        train_neg=50,
        cal_pos=15,
        cal_neg=15,
        test_count=5,
        overlap_group=True,
    )
    leak_resp = api_client.post(
        "/al/train",
        json={"dataset_id": str(ds_leak.id), "run_sync": True, "actor": "tester"},
    )
    assert leak_resp.status_code == 202
    assert leak_resp.json()["status"] == "REJECTED_LEAKAGE_KEPT_ACTIVE"
    assert leak_resp.json()["active_version_id"] == "heuristic_v0"


def test_retrain_activation_gate_artifact_hash_and_rollback(
    api_client: TestClient, db_session: Session
) -> None:
    ds = _seed_feedback_dataset(
        db_session,
        train_pos=55,
        train_neg=55,
        cal_pos=15,
        cal_neg=15,
        test_count=10,
        overlap_group=False,
    )

    resp = api_client.post(
        "/al/train",
        json={
            "dataset_id": str(ds.id),
            "cal_budget_b": 10,
            "cal_seed": 42,
            "actor": "ml_ops",
            "candidate_version_id": "logreg_v1_test",
            "run_sync": True,
        },
    )
    assert resp.status_code == 202, resp.text
    body = resp.json()
    assert body["status"] == "ACTIVATED"
    assert body["data_gate_passed"] is True
    assert body["activation_gate_passed"] is True
    assert body["activated"] is True
    assert body["active_version_id"] == "logreg_v1_test"
    assert body["train_count"] == 110
    assert body["cal_count"] == 30  # 10 split='test' rows strictly excluded!

    # Inspect versions, manifests, SHA-256 artifact_hash & activation logs
    v_resp = api_client.get("/al/critic-versions")
    assert v_resp.status_code == 200
    v_data = v_resp.json()
    assert v_data["active_version_id"] == "logreg_v1_test"
    cand = next(v for v in v_data["versions"] if v["version_id"] == "logreg_v1_test")
    assert cand["is_active"] is True
    assert cand["artifact_path"] is not None
    assert cand["artifact_hash"] is not None
    assert Path(cand["artifact_path"]).is_file()
    actual_sha = hashlib.sha256(Path(cand["artifact_path"]).read_bytes()).hexdigest()
    assert actual_sha == cand["artifact_hash"]
    # Strictly 0 test images in train & cal manifests (N06)
    assert all(e["split"] != "test" for e in cand["train_manifest"]["entries"])
    assert all(e["split"] != "test" for e in cand["cal_manifest"]["entries"])
    assert any(lg["action"] == "ACTIVATE" for lg in v_data["activation_logs"])

    # Rollback to heuristic_v0 with audit log (N08)
    rb_resp = api_client.post(
        "/al/critic-versions/heuristic_v0/rollback",
        json={"actor": "admin_ops", "reason": "Rollback verification test"},
    )
    assert rb_resp.status_code == 200, rb_resp.text
    rb_body = rb_resp.json()
    assert rb_body["previous_active_version_id"] == "logreg_v1_test"
    assert rb_body["active_version_id"] == "heuristic_v0"
    assert rb_body["log"]["action"] == "ROLLBACK"

    # Benchmarks endpoint honestly reports missing GT when no benchmark exists
    bm_resp = api_client.get("/al/benchmarks")
    assert bm_resp.status_code == 200
    assert bm_resp.json()["status"] == "NOT_TESTED_MISSING_GT"
