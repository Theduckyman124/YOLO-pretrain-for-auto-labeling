"""T09 Tests: Unified Web & CVAT Review (409/422/Idempotency/VERIFIED/CriticFeedback — N03/N05)."""
from __future__ import annotations

import io
import json
import uuid
import zipfile

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import AnnotationVersion, CriticFeedback, ReviewEvent
from tests.backend.conftest import seed_dataset_with_v0_images


def test_web_review_partial_vs_verified_409_422_and_idempotency(
    api_client: TestClient, db_session: Session
) -> None:
    ds, items = seed_dataset_with_v0_images(
        db_session,
        image_specs=[
            {
                "filename": "car_scene.jpg",
                "width": 1280,
                "height": 720,
                "status": "REVIEW_REQUIRED",
                "boxes": [{"class_id": 2, "x1": 100, "y1": 100, "x2": 300, "y2": 300}],
            }
        ],
    )
    img, v0 = items[0]

    # 1. Partial review (complete=False) -> PROVISIONAL draft only, IN_REVIEW, 0 critic_feedbacks
    draft_resp = api_client.post(
        f"/images/{img.id}/reviews",
        json={
            "review_id": str(uuid.uuid4()),
            "idempotency_key": "web-draft-1",
            "reviewed_version_id": str(v0.id),
            "complete": False,
            "reviewer": "rev_a",
            "boxes": [
                {"class_id": 2, "class_name": "car", "x1": 100, "y1": 100, "x2": 300, "y2": 300}
            ],
        },
    )
    assert draft_resp.status_code == 201, draft_resp.text
    draft_data = draft_resp.json()
    assert draft_data["complete"] is False
    assert draft_data["feedback_id"] is None
    assert draft_data["memory_updated"] is False
    assert db_session.scalars(select(CriticFeedback)).all() == []
    db_session.refresh(img)
    assert img.status == "IN_REVIEW"

    # 2. Stale reviewed_version_id (passing v0 after draft_1 was created) -> 409 Conflict
    stale_resp = api_client.post(
        f"/images/{img.id}/reviews",
        json={
            "review_id": str(uuid.uuid4()),
            "idempotency_key": "web-stale-1",
            "reviewed_version_id": str(v0.id),
            "complete": True,
            "boxes": [
                {"class_id": 2, "class_name": "car", "x1": 100, "y1": 100, "x2": 300, "y2": 300}
            ],
        },
    )
    assert stale_resp.status_code == 409

    # 3. Invalid box out-of-bounds (x2 > width) -> 422
    oob_resp = api_client.post(
        f"/images/{img.id}/reviews",
        json={
            "review_id": str(uuid.uuid4()),
            "idempotency_key": "web-oob-1",
            "reviewed_version_id": draft_data["result_version_id"],
            "complete": True,
            "boxes": [
                {"class_id": 2, "class_name": "car", "x1": 100, "y1": 100, "x2": 1500, "y2": 300}
            ],
        },
    )
    assert oob_resp.status_code == 422

    # 4. Unknown class_id (99 not in BDD100K 0..9) -> 422
    bad_cls_resp = api_client.post(
        f"/images/{img.id}/reviews",
        json={
            "review_id": str(uuid.uuid4()),
            "idempotency_key": "web-badcls-1",
            "reviewed_version_id": draft_data["result_version_id"],
            "complete": True,
            "boxes": [
                {"class_id": 99, "class_name": "ufo", "x1": 100, "y1": 100, "x2": 200, "y2": 200}
            ],
        },
    )
    assert bad_cls_resp.status_code == 422

    # 5. Full review (complete=True) adding a missed box -> VERIFIED + critic_feedbacks (y=1)
    full_payload = {
        "review_id": str(uuid.uuid4()),
        "idempotency_key": "web-full-1",
        "reviewed_version_id": draft_data["result_version_id"],
        "complete": True,
        "reviewer": "rev_a",
        "boxes": [
            {"class_id": 2, "class_name": "car", "x1": 100, "y1": 100, "x2": 300, "y2": 300},
            {"class_id": 4, "class_name": "person", "x1": 400, "y1": 200, "x2": 480, "y2": 380},
        ],
    }
    full_resp = api_client.post(f"/images/{img.id}/reviews", json=full_payload)
    assert full_resp.status_code == 201, full_resp.text
    full_data = full_resp.json()
    assert full_data["complete"] is True
    assert full_data["error_label_y"] == 1
    assert full_data["feedback_id"] is not None
    assert full_data["idempotent_replay"] is False

    # 6. Idempotent replay (same idempotency_key + same payload) -> replay, no duplicate records
    replay_resp = api_client.post(f"/images/{img.id}/reviews", json=full_payload)
    assert replay_resp.status_code == 201
    assert replay_resp.json()["idempotent_replay"] is True
    assert replay_resp.json()["result_version_id"] == full_data["result_version_id"]

    # 7. Same idempotency_key + DIFFERENT payload -> 409 Conflict
    conflict_payload = {
        **full_payload,
        "boxes": [
            {"class_id": 2, "class_name": "car", "x1": 100, "y1": 100, "x2": 300, "y2": 300}
        ],
    }
    conflict_resp = api_client.post(f"/images/{img.id}/reviews", json=conflict_payload)
    assert conflict_resp.status_code == 409

    # 8. Re-reviewing with latest VERIFIED version_id -> append-only feedback supersedes old y=1 with y=0
    rereview_resp = api_client.post(
        f"/images/{img.id}/reviews",
        json={
            "review_id": str(uuid.uuid4()),
            "idempotency_key": "web-full-2",
            "reviewed_version_id": full_data["result_version_id"],
            "complete": True,
            "reviewer": "rev_lead",
            "boxes": [
                {"class_id": 2, "class_name": "car", "x1": 102, "y1": 102, "x2": 298, "y2": 298}
            ],
        },
    )
    assert rereview_resp.status_code == 201
    assert rereview_resp.json()["error_label_y"] == 0

    all_fbs = db_session.scalars(
        select(CriticFeedback).where(CriticFeedback.v0_id == v0.id).order_by(CriticFeedback.created_at)
    ).all()
    assert len(all_fbs) == 2
    assert all_fbs[0].is_active is False and all_fbs[0].superseded_by_id == all_fbs[1].id
    assert all_fbs[1].is_active is True and all_fbs[1].y == 0

    # Verify v0 boxes remain untouched
    v0_ref = db_session.get(AnnotationVersion, v0.id)
    assert v0_ref is not None and len(v0_ref.boxes) == 1


def test_cvat_coco_roundtrip_confirm_flag_422_and_same_y_rule(
    api_client: TestClient, db_session: Session
) -> None:
    ds, items = seed_dataset_with_v0_images(
        db_session,
        image_specs=[
            {
                "filename": "cvat_ok.jpg",
                "width": 1280,
                "height": 720,
                "boxes": [{"class_id": 2, "x1": 50, "y1": 50, "x2": 250, "y2": 250}],
            },
            {
                "filename": "cvat_err.jpg",
                "width": 1280,
                "height": 720,
                "boxes": [{"class_id": 2, "x1": 50, "y1": 50, "x2": 250, "y2": 250}],
            },
        ],
    )
    img_ok, _ = items[0]
    img_err, _ = items[1]

    # 1. Export COCO JSON and check version mapping fields
    exp_resp = api_client.get(f"/datasets/{ds.id}/export/coco?scope=provisional")
    assert exp_resp.status_code == 200
    coco = exp_resp.json()
    assert len(coco["images"]) == 2
    assert coco["images"][0]["m24_v0_version_id"] is not None
    assert coco["images"][0]["m24_version_id"] is not None

    # 2. Invalid category_id in CVAT import -> 422
    bad_coco = json.loads(json.dumps(coco))
    bad_coco["annotations"][0]["category_id"] = 999
    bad_resp = api_client.post(
        f"/datasets/{ds.id}/import-review",
        files={"file": ("bad.json", json.dumps(bad_coco).encode("utf-8"), "application/json")},
        data={"confirm_full_image": "true", "strict_validation": "true"},
    )
    assert bad_resp.status_code == 422

    # 3. Valid CVAT import with confirm_full_image=False -> PROVISIONAL drafts only, 0 feedbacks
    edited_coco = json.loads(json.dumps(coco))
    # Change class on img_err from 2 (car) -> 9 (truck) to trigger y=1
    for ann in edited_coco["annotations"]:
        if ann["image_id"] == img_err.external_image_id:
            ann["category_id"] = 9

    draft_import = api_client.post(
        f"/datasets/{ds.id}/import-review",
        files={"file": ("draft.json", json.dumps(edited_coco).encode("utf-8"), "application/json")},
        data={"confirm_full_image": "false", "import_batch_id": "batch_draft"},
    )
    assert draft_import.status_code == 200, draft_import.text
    d_body = draft_import.json()
    assert d_body["verified_created"] == 0
    assert d_body["drafts_created"] == 2
    assert d_body["feedbacks_created"] == 0
    assert db_session.scalars(select(CriticFeedback)).all() == []

    # 4. Now export latest (with new m24_latest_version_id) and import with confirm_full_image=True
    exp2 = api_client.get(f"/datasets/{ds.id}/export/coco?scope=provisional").json()
    for ann in exp2["annotations"]:
        if ann["image_id"] == img_err.external_image_id:
            ann["category_id"] = 9

    verified_import = api_client.post(
        f"/datasets/{ds.id}/import-review",
        files={"file": ("ver.json", json.dumps(exp2).encode("utf-8"), "application/json")},
        data={"confirm_full_image": "true", "import_batch_id": "batch_ver"},
    )
    assert verified_import.status_code == 200, verified_import.text
    v_body = verified_import.json()
    assert v_body["verified_created"] == 2
    assert v_body["feedbacks_created"] == 2

    y_map = {r["image_id"]: r["error_label_y"] for r in v_body["reviews"]}
    assert y_map[str(img_ok.id)] == 0
    assert y_map[str(img_err.id)] == 1

    # Re-importing exact same batch_ver is idempotent
    replay_import = api_client.post(
        f"/datasets/{ds.id}/import-review",
        files={"file": ("ver.json", json.dumps(exp2).encode("utf-8"), "application/json")},
        data={"confirm_full_image": "true", "import_batch_id": "batch_ver"},
    )
    assert replay_import.status_code == 200
    assert replay_import.json()["idempotent_replays"] == 2
    assert len(db_session.scalars(select(ReviewEvent)).all()) == 4  # 2 draft + 2 verified


def test_cvat_export_1based_category_id_labels_json_and_zip_bundle(
    api_client: TestClient, db_session: Session
) -> None:
    """Verify class_id=0 ('bike') exports as 1-based category_id=1 for CVAT & includes labels JSON."""
    ds, items = seed_dataset_with_v0_images(
        db_session,
        image_specs=[
            {
                "filename": "night_rain_05.jpg",
                "width": 1280,
                "height": 720,
                "boxes": [
                    {"class_id": 0, "x1": 10, "y1": 20, "x2": 110, "y2": 120},  # bike (class_id=0!)
                    {"class_id": 2, "x1": 200, "y1": 150, "x2": 450, "y2": 360},  # car (class_id=2)
                ],
            }
        ],
    )
    img, _ = items[0]

    # 1. COCO export uses strictly 1-based category_id (>= 1, NEVER 0)
    coco = api_client.get(f"/datasets/{ds.id}/export/coco?scope=provisional").json()
    assert all(cat["id"] >= 1 for cat in coco["categories"])
    assert all(ann["category_id"] >= 1 for ann in coco["annotations"])
    assert all("segmentation" in ann for ann in coco["annotations"])
    cat_name_by_id = {cat["id"]: cat["name"] for cat in coco["categories"]}
    exported_names = [cat_name_by_id[ann["category_id"]] for ann in coco["annotations"]]
    assert exported_names == ["bike", "car"]

    # 2. CVAT Raw Labels JSON endpoint returns all 10 BDD100K classes ready for CVAT Task creation
    labels_resp = api_client.get(f"/datasets/{ds.id}/export/cvat-labels")
    assert labels_resp.status_code == 200
    labels = labels_resp.json()
    assert len(labels) == 10
    assert labels[0]["name"] == "bike"
    assert labels[0]["type"] == "rectangle"
    assert "color" in labels[0] and "attributes" in labels[0]

    # 3. CVAT ZIP bundle contains annotations + cvat_labels.json + class_map.json + README
    zip_resp = api_client.get(f"/datasets/{ds.id}/export/cvat-bundle?scope=provisional")
    assert zip_resp.status_code == 200
    assert zip_resp.headers["content-type"] == "application/zip"
    with zipfile.ZipFile(io.BytesIO(zip_resp.content)) as zf:
        names = set(zf.namelist())
        assert {
            "annotations/instances_default.json",
            "cvat_labels.json",
            "classes.txt",
            "class_map.json",
            "README_CVAT.txt",
        }.issubset(names)
        bundled_coco = json.loads(zf.read("annotations/instances_default.json"))
        assert all(ann["category_id"] >= 1 for ann in bundled_coco["annotations"])

    # 3b. Dedicated /export/classes supports cvat_json, txt & map
    cls_txt = api_client.get(f"/datasets/{ds.id}/export/classes?format=txt")
    assert cls_txt.status_code == 200
    assert cls_txt.text.splitlines()[0] == "bike"
    assert len(cls_txt.text.splitlines()) == 10

    # 4. Simulate CVAT re-exporting with reordered 1-based category IDs (bike=7, car=2)
    cvat_reordered = {
        "categories": [
            {"id": 7, "name": "bike", "supercategory": ""},
            {"id": 2, "name": "car", "supercategory": ""},
        ],
        "images": [
            {
                "id": 1,
                "file_name": "images/night_rain_05.jpg",
                "width": 1280,
                "height": 720,
            }
        ],
        "annotations": [
            {"id": 1, "image_id": 1, "category_id": 7, "bbox": [10, 20, 100, 100]},
            {"id": 2, "image_id": 1, "category_id": 2, "bbox": [200, 150, 250, 210]},
        ],
    }
    imp = api_client.post(
        f"/datasets/{ds.id}/import-review",
        files={
            "file": (
                "instances_default.json",
                json.dumps(cvat_reordered).encode("utf-8"),
                "application/json",
            )
        },
        data={"confirm_full_image": "true", "import_batch_id": "cvat_reordered_ok"},
    )
    assert imp.status_code == 200, imp.text
    body = imp.json()
    assert body["verified_created"] == 1
    # Exact match with v0 (bike=0 and car=2 restored accurately) -> y == 0!
    assert body["reviews"][0]["error_label_y"] == 0

    ver_id = body["reviews"][0]["result_version_id"]
    ver = db_session.get(AnnotationVersion, uuid.UUID(ver_id))
    assert ver is not None
    assert sorted((b.class_id, b.class_name) for b in ver.boxes) == [(0, "bike"), (2, "car")]
