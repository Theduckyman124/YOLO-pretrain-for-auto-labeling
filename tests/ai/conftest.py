"""Synthetic data for the Active Learning algorithms (never BDD100K evidence)."""

import hashlib
from copy import deepcopy

import pytest

from ai_engine.active_learning import LABEL_RULE_VERSION, extract_v0_features, train_critic


@pytest.fixture
def al_feedback_factory():
    def make(count, split, *, invert=False):
        rows = []
        for index in range(count):
            y = index % 2
            low = (1 - y) if invert else y
            name = f"{split}-{index:04d}"
            features = extract_v0_features(
                {
                    "width": 100,
                    "height": 100,
                    "boxes": [
                        {
                            "id": "b",
                            "class_id": 0,
                            "xyxy": [10, 10, 50, 50],
                            "confidence": 0.2 if low else 0.9,
                        }
                    ],
                },
                class_map={"0": "car"},
            )
            rows.append(
                {
                    "image_id": name,
                    "v0_id": name + "-v0",
                    "verified_version_id": name + "-verified",
                    "source_group": name + "-group",
                    "sha256": hashlib.sha256(name.encode()).hexdigest(),
                    "split": split,
                    "y": y,
                    "status": "VERIFIED",
                    "complete": True,
                    "is_active": True,
                    "label_rule_version": LABEL_RULE_VERSION,
                    "match_iou_threshold": 0.5,
                    "features": features,
                }
            )
        return rows

    return make


@pytest.fixture
def al_trained(al_feedback_factory, tmp_path):
    return train_critic(
        al_feedback_factory(100, "train"), al_feedback_factory(30, "cal"), output_dir=tmp_path
    )


@pytest.fixture
def al_test_pool():
    rows = []
    for index in range(8):
        name = f"test-{index:03d}"
        boxes = [
            {
                "id": "b",
                "class_id": 0,
                "xyxy": [10, 10, 50, 50],
                "confidence": 0.2 if index % 2 else 0.9,
            }
        ]
        reviewed = deepcopy(boxes)
        if index % 2:
            reviewed.append({"id": "missing", "class_id": 0, "xyxy": [60, 60, 90, 90]})
        rows.append(
            {
                "image_id": name,
                "v0_id": name + "-v0",
                "verified_version_id": name + "-verified",
                "source_group": name + "-scene",
                "sha256": hashlib.sha256(name.encode()).hexdigest(),
                "split": "test",
                "class_map": {"0": "car"},
                "v0": {
                    "id": name + "-v0",
                    "version_tag": "v0",
                    "width": 100,
                    "height": 100,
                    "boxes": boxes,
                },
                "verified": {
                    "id": name + "-verified",
                    "status": "VERIFIED",
                    "complete": True,
                    "boxes": reviewed,
                },
            }
        )
    return rows
