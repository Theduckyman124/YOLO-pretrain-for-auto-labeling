"""Two synthetic review rounds exercise the AI handoff without emulating a database."""

from copy import deepcopy

from ai_engine.active_learning import (
    compute_error_label,
    extract_v0_features,
    score_heuristic,
    select_round_images,
    train_critic,
)


def test_two_rounds_review_labels_and_insufficient_data_fallback():
    pool, baselines, feedbacks = [], {}, []
    for index in range(30):
        image_id = f"image-{index:03d}"
        v0 = {
            "width": 100,
            "height": 100,
            "boxes": [
                {
                    "id": "b",
                    "class_id": 0,
                    "xyxy": [10, 10, 50, 50],
                    "confidence": 0.2 if index % 2 else 0.9,
                }
            ],
        }
        baselines[image_id] = deepcopy(v0)
        features = extract_v0_features(v0, class_map={"0": "car"})
        pool.append(
            {
                "image_id": image_id,
                "v0_id": image_id + "-v0",
                "split": "train",
                "status": "PROVISIONAL",
                "features": features,
                **score_heuristic(features),
            }
        )
    before = deepcopy(baselines)
    previous = set()
    for seed in (24, 42):
        chosen = select_round_images(pool, 10, seed)["selections"]
        selected_ids = {row["image_id"] for row in chosen}
        assert len(selected_ids) == 10
        assert not previous & selected_ids
        previous |= selected_ids
        for row in chosen:
            image_id = row["image_id"]
            v0 = baselines[image_id]
            reviewed = deepcopy(v0["boxes"])
            if v0["boxes"][0]["confidence"] < 0.45:
                reviewed.append({"id": "extra", "class_id": 0, "xyxy": [60, 60, 90, 90]})
            label = compute_error_label(
                v0["boxes"], reviewed, verified_status="VERIFIED", complete=True
            )
            feedbacks.append(label)
        # This explicit update stands for backend review completion, not an AI side effect.
        for row in pool:
            if row["image_id"] in selected_ids:
                row["status"] = "VERIFIED"
    assert len(feedbacks) == 20
    assert any(row["y"] for row in feedbacks)
    assert baselines == before
    # With no eligible train/cal snapshot, no activation is allowed.
    assert train_critic([], [])["gate_reason"] == "insufficient_data"
