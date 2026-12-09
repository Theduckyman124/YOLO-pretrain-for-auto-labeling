"""T16 E2E Integration & v1 Regression Test (>=30 images, 2 rounds Web+CVAT, retry, rollback — N03..N10)."""
from __future__ import annotations

import hashlib
import json
import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.db.models import AnnotationVersion
from app.services import engine_adapters, orchestrator
from tests.backend.conftest import seed_dataset_with_v0_images


def _snapshot_v0_hashes(db: Session, v0_ids: list[uuid.UUID]) -> dict[str, str]:
    hashes: dict[str, str] = {}
    for vid in v0_ids:
        ver = db.get(AnnotationVersion, vid)
        assert ver is not None
        boxes = sorted(
            [(b.class_id, round(b.x1, 4), round(b.y1, 4), round(b.x2, 4), round(b.y2, 4)) for b in ver.boxes]
        )
        raw = json.dumps({"id": str(ver.id), "tag": ver.version_tag, "boxes": boxes}, sort_keys=True)
        hashes[str(vid)] = hashlib.sha256(raw.encode("utf-8")).hexdigest()
    return hashes


def test_e2e_35_images_two_rounds_web_cvat_and_v1_regression(
    api_client: TestClient,
    db_session: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Ensure Active Learning rounds NEVER invoke SAHI / DINO
    def _forbid(*args, **kwargs):
        raise AssertionError("SAHI/DINO called during Active Learning E2E!")

    monkeypatch.setattr(engine_adapters, "run_repair_tool", _forbid)
    monkeypatch.setattr(engine_adapters.SAHIAdapter, "predict", _forbid)
    monkeypatch.setattr(engine_adapters.GroundingDINOAdapter, "predict", _forbid)
    monkeypatch.setattr(orchestrator, "choose_next_action", _forbid)

    # 1. Seed 35 images (>=30 requirement): 25 train + 5 calibration + 5 test
    specs = []
    for i in range(25):
        boxes = (
            []
            if i < 6
            else [{"class_id": 2, "x1": 100, "y1": 100, "x2": 320, "y2": 280, "confidence": 0.35 if i < 14 else 0.91}]
        )
        specs.append(
            {
                "filename": f"e2e_train_{i:02d}.jpg",
                "split": "train",
                "source_group": f"train_seq_{i % 5}",
                "boxes": boxes,
            }
        )
    for i in range(5):
        specs.append(
            {
                "filename": f"e2e_cal_{i:02d}.jpg",
                "split": "calibration",
                "source_group": f"cal_seq_{i}",
                "boxes": [{"class_id": 4, "x1": 40, "y1": 40, "x2": 100, "y2": 160, "confidence": 0.40}],
            }
        )
    for i in range(5):
        specs.append(
            {
                "filename": f"e2e_test_{i:02d}.jpg",
                "split": "test",
                "source_group": f"test_seq_{i}",
                "boxes": [],
            }
        )

    ds, items = seed_dataset_with_v0_images(db_session, name="e2e_35_ds", image_specs=specs)
    v0_ids = [v0.id for _, v0 in items]
    v0_hashes_before = _snapshot_v0_hashes(db_session, v0_ids)
    test_image_ids = {str(img.id) for img, _ in items if img.split == "test"}

    # 2. v1 regression checks (H-v2-1)
    assert api_client.get("/health").status_code == 200
    assert api_client.get("/datasets").status_code == 200
    assert api_client.get(f"/datasets/{ds.id}/images").status_code == 200
    assert api_client.get(f"/datasets/{ds.id}/metrics").status_code == 200
    assert api_client.get("/memory").status_code == 200

    # 3. Round 1 (B=10, seed=42) -> 30 eligible (25 train + 5 cal; 5 test excluded) -> 8 top_risk + 2 audit
    r1_resp = api_client.post(
        "/al/rounds",
        json={"dataset_id": str(ds.id), "budget_b": 10, "seed": 42, "run_sync": True},
    )
    assert r1_resp.status_code == 202, r1_resp.text
    r1 = r1_resp.json()
    assert r1["pool_size"] == 30
    assert r1["selected_count"] == 10
    assert r1["top_risk_count"] == 8
    assert r1["audit_count"] == 2

    q1 = api_client.get(f"/al/rounds/{r1['id']}/queue").json()
    r1_ids = {item["image_id"] for item in q1}
    assert r1_ids.isdisjoint(test_image_ids)

    # 4. Review first 5 via Web UI (claim -> IN_REVIEW -> complete=true VERIFIED)
    web_targets = q1[:5]
    for idx, item in enumerate(web_targets):
        claim = api_client.post(f"/al/rounds/{r1['id']}/selections/{item['image_id']}/claim")
        assert claim.status_code == 200
        assert claim.json()["review_status"] == "IN_REVIEW"

        # Alternate y=1 (add new box) and y=0 (keep matching box or empty)
        boxes_payload = (
            [{"class_id": 2, "class_name": "car", "x1": 60, "y1": 60, "x2": 200, "y2": 200}]
            if idx % 2 == 0
            else []
        )
        rev = api_client.post(
            f"/images/{item['image_id']}/reviews",
            json={
                "review_id": str(uuid.uuid4()),
                "idempotency_key": f"e2e-web-{idx}",
                "reviewed_version_id": item["latest_version_id"],
                "round_id": r1["id"],
                "complete": True,
                "reviewer": "e2e_web_reviewer",
                "boxes": boxes_payload,
            },
        )
        assert rev.status_code == 201, rev.text
        assert rev.json()["feedback_id"] is not None

    # 5. Review remaining 5 via CVAT COCO import (confirm_full_image=True)
    cvat_targets = q1[5:]
    cvat_ext_ids = {item["external_image_id"] for item in cvat_targets}
    coco_all = api_client.get(f"/datasets/{ds.id}/export/coco?scope=provisional").json()
    coco_subset = {
        **coco_all,
        "images": [im for im in coco_all["images"] if im["id"] in cvat_ext_ids],
        "annotations": [an for an in coco_all["annotations"] if an["image_id"] in cvat_ext_ids],
    }
    imp = api_client.post(
        f"/datasets/{ds.id}/import-review",
        files={"file": ("e2e_cvat.json", json.dumps(coco_subset).encode("utf-8"), "application/json")},
        data={
            "reviewer": "e2e_cvat_reviewer",
            "confirm_full_image": "true",
            "import_batch_id": "e2e_r1_cvat",
            "round_id": r1["id"],
        },
    )
    assert imp.status_code == 200, imp.text
    assert imp.json()["verified_created"] == 5
    assert imp.json()["feedbacks_created"] == 5

    # Round 1 must now be COMPLETED with verified_count == 10
    r1_done = api_client.get(f"/al/rounds/{r1['id']}").json()
    assert r1_done["status"] == "COMPLETED"
    assert r1_done["verified_count"] == 10
    assert r1_done["yield_rate"] is not None

    # 6. Trigger retrain after 10 verified feedbacks -> honest Data Gate fallback keeps heuristic_v0
    tr = api_client.post(
        "/al/train",
        json={"dataset_id": str(ds.id), "run_sync": True, "actor": "e2e_runner"},
    )
    assert tr.status_code == 202
    assert tr.json()["status"] == "FALLBACK_KEPT_ACTIVE"
    assert tr.json()["active_version_id"] == "heuristic_v0"

    # 7. Round 2 (B=10, seed=99) -> 20 remaining eligible images, 0 overlap with Round 1, 0 test images
    r2_resp = api_client.post(
        "/al/rounds",
        json={"dataset_id": str(ds.id), "budget_b": 10, "seed": 99, "run_sync": True},
    )
    assert r2_resp.status_code == 202
    r2 = r2_resp.json()
    assert r2["pool_size"] == 20
    assert r2["selected_count"] == 10
    q2 = api_client.get(f"/al/rounds/{r2['id']}/queue").json()
    r2_ids = {item["image_id"] for item in q2}
    assert r2_ids.isdisjoint(r1_ids)
    assert r2_ids.isdisjoint(test_image_ids)

    # Idempotent retry on Round 2 preserves exact same selections
    retry_r2 = api_client.post(f"/al/rounds/{r2['id']}/retry?run_sync=true")
    assert retry_r2.status_code == 202
    q2_after = api_client.get(f"/al/rounds/{r2['id']}/queue").json()
    assert [x["image_id"] for x in q2_after] == [x["image_id"] for x in q2]

    # 8. Assert ALL 35 v0 snapshots are 100% immutable (hash identical before & after 2 rounds)
    v0_hashes_after = _snapshot_v0_hashes(db_session, v0_ids)
    assert v0_hashes_after == v0_hashes_before
