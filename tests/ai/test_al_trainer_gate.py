import hashlib
from copy import deepcopy
from pathlib import Path

import numpy as np
import pytest
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from ai_engine.active_learning import ALConfig, load_model, score_with_model, train_critic
from ai_engine.active_learning.trainer import feature_vector


def test_insufficient_data_preserves_active_and_writes_nothing(al_feedback_factory, tmp_path):
    result = train_critic(
        al_feedback_factory(99, "train"), al_feedback_factory(30, "cal"), output_dir=tmp_path
    )
    assert result["gate_passed"] is False
    assert result["gate_reason"] == "insufficient_data"
    assert result["active_version"] == "heuristic_v0"
    assert result["artifact"] is None
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize(
    "bad_kind", ["test", "group", "hash", "image", "incomplete", "superseded", "rule", "config"]
)
def test_leakage_and_feedback_guards_before_training(al_feedback_factory, bad_kind):
    train, cal = al_feedback_factory(100, "train"), al_feedback_factory(30, "cal")
    if bad_kind == "test":
        cal[0]["split"] = "test"
    if bad_kind == "group":
        cal[0]["source_group"] = train[0]["source_group"]
    if bad_kind == "hash":
        cal[0]["sha256"] = train[0]["sha256"]
    if bad_kind == "image":
        cal[0]["image_id"] = train[0]["image_id"]
    if bad_kind == "incomplete":
        train[0]["complete"] = False
    if bad_kind == "superseded":
        train[0]["is_active"] = False
    if bad_kind == "rule":
        train[0]["label_rule_version"] = "unknown"
    if bad_kind == "config":
        train[0]["features"]["config_hash"] = "unknown"
    with pytest.raises(ValueError):
        train_critic(train, cal)


def test_per_class_gate(al_feedback_factory):
    train = al_feedback_factory(100, "train")
    for row in train:
        row["y"] = 0
    result = train_critic(train, al_feedback_factory(30, "cal"))
    assert result["gate_reason"] == "insufficient_data"


def test_pass_artifact_roundtrip_hash_and_train_only_scaler(al_feedback_factory, al_trained):
    result = al_trained
    assert result["gate_passed"] is True
    path = Path(result["artifact_path"])
    assert hashlib.sha256(path.read_bytes()).hexdigest() == result["artifact_hash"]
    model = load_model(path, expected_hash=result["artifact_hash"])
    train, cal = al_feedback_factory(100, "train"), al_feedback_factory(30, "cal")
    before = deepcopy(model)
    config = ALConfig()
    x = [feature_vector(row["features"], config) for row in train]
    y = [row["y"] for row in train]
    reference = Pipeline(
        [
            ("scaler", StandardScaler()),
            (
                "classifier",
                LogisticRegression(random_state=24, max_iter=1000, class_weight="balanced"),
            ),
        ]
    ).fit(x, y)
    scores = [score_with_model(row["features"], model)["score"] for row in cal]
    expected = (
        reference.predict_proba([feature_vector(row["features"], config) for row in cal])[:, 1]
        * 100
    )
    np.testing.assert_allclose(scores, expected)
    np.testing.assert_allclose(model["scaler_mean"], np.mean(x, axis=0))
    assert model == before
    assert result["active_version"] == "heuristic_v0"
    with pytest.raises(ValueError, match="hash mismatch"):
        load_model(path, expected_hash="0" * 64)
    path.write_text(path.read_text() + " ")
    with pytest.raises(ValueError, match="hash mismatch"):
        load_model(path, expected_hash=result["artifact_hash"])


def test_failed_cal_gate_retains_active_model(al_feedback_factory, al_trained):
    active = al_trained["artifact"]
    before = deepcopy(active)
    result = train_critic(
        al_feedback_factory(100, "train", invert=True),
        al_feedback_factory(30, "cal"),
        active_model=active,
    )
    assert result["gate_passed"] is False
    assert result["gate_reason"] == "cal_gate_failed"
    assert result["active_version"] == active["version_id"]
    assert active == before
    with pytest.raises(ValueError, match="activation gate"):
        score_with_model(al_feedback_factory(1, "cal")[0]["features"], result["artifact"])


def test_undefined_yield_never_activates(al_feedback_factory):
    result = train_critic(
        al_feedback_factory(100, "train"), al_feedback_factory(30, "cal"), budget_b=0
    )
    assert not result["gate_passed"]
    assert result["gate_reason"] == "undefined_cal_metrics"


def test_repeat_training_and_artifact_metadata_validation(al_feedback_factory, al_trained):
    repeated = train_critic(al_feedback_factory(100, "train"), al_feedback_factory(30, "cal"))
    assert repeated["artifact_hash"] == al_trained["artifact_hash"]
    model = deepcopy(al_trained["artifact"])
    model["scaler_scale"][0] = 0
    with pytest.raises(ValueError, match="scaler"):
        score_with_model(al_feedback_factory(1, "cal")[0]["features"], model)


def test_matching_threshold_must_match_feedback(al_feedback_factory):
    train, cal = al_feedback_factory(100, "train"), al_feedback_factory(30, "cal")
    train[0]["match_iou_threshold"] = 0.7
    with pytest.raises(ValueError, match="matching threshold"):
        train_critic(train, cal)


def test_gate_checks_both_metrics_independently(al_feedback_factory, monkeypatch):
    import ai_engine.active_learning.trainer as trainer

    for new, old in (
        ({"pr_auc": 0.8, "yield@B": 0.4}, {"pr_auc": 0.7, "yield@B": 0.5}),
        ({"pr_auc": 0.6, "yield@B": 0.6}, {"pr_auc": 0.7, "yield@B": 0.5}),
    ):
        metrics = iter((new, old))
        monkeypatch.setattr(
            trainer, "ranking_metrics", lambda *a, _metrics=metrics, **k: next(_metrics)
        )
        result = train_critic(al_feedback_factory(100, "train"), al_feedback_factory(30, "cal"))
        assert result["gate_reason"] == "cal_gate_failed"
        assert result["active_version"] == "heuristic_v0"
