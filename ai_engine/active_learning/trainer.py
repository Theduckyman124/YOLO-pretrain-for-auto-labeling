"""Leakage guards, Logistic Regression, activation gates and safe JSON artifacts.

The backend owns activation/rollback transactions. This module only returns a
candidate and a gate decision; rejected candidates never replace the active model.
"""

import hashlib
import json
import math
import os
import re
import tempfile
from collections import Counter
from copy import deepcopy
from pathlib import Path

from .config import FEATURE_VERSION, LABEL_RULE_VERSION, ALConfig, canonical_json, content_hash
from .features import finite_number
from .heuristic_scorer import score_heuristic
from .sampler import identifier, rank_and_audit, validate_budget_seed

NUMERIC_FEATURES = (
    "num_boxes",
    "conf_min",
    "conf_mean",
    "small_box_ratio",
    "invalid_box_count",
    "duplicate_pair_count",
)
OPTIONAL_FEATURES = ("conf_min", "conf_mean", "small_box_ratio")
MODEL_FEATURES = (
    NUMERIC_FEATURES + ("missing_signals",) + tuple(f"{name}_missing" for name in OPTIONAL_FEATURES)
)


def feature_vector(features, config):
    if features.get("feature_version") != FEATURE_VERSION:
        raise ValueError("unsupported feature_version")
    if (
        features.get("config_hash") != config.config_hash
        or features.get("config") != config.to_dict()
    ):
        raise ValueError("feature config mismatch")
    result = []
    for key in NUMERIC_FEATURES:
        if key not in features:
            raise ValueError(f"missing feature: {key}")
        value = features[key]
        if value is None and key in OPTIONAL_FEATURES:
            result.append(0.0)
            continue
        value = finite_number(value)
        if value is None or value < 0:
            raise ValueError(f"invalid numeric feature: {key}")
        if key in OPTIONAL_FEATURES and value > 1:
            raise ValueError(f"{key} must be in [0, 1]")
        if key not in OPTIONAL_FEATURES and not value.is_integer():
            raise ValueError(f"{key} must be an integer")
        result.append(value)
    if type(features.get("missing_signals")) is not bool:
        raise ValueError("missing_signals must be a boolean")
    result.append(float(features["missing_signals"]))
    result.extend(float(features[key] is None) for key in OPTIONAL_FEATURES)
    return result


def _validate_rows(rows, expected_split, config):
    normalized = []
    for source in rows:
        row = deepcopy(source)
        split = str(row.get("split", "")).lower()
        if split == "test":
            raise ValueError("test leakage: test may not enter training or calibration")
        if split == "calibration":
            split = "cal"
        if split != expected_split:
            raise ValueError(f"expected split={expected_split}, got {split}")
        if row.get("status") != "VERIFIED" or row.get("complete") is not True:
            raise ValueError("training accepts only complete VERIFIED feedback")
        if row.get("is_active", True) is not True:
            raise ValueError("superseded feedback must not enter a training snapshot")
        if type(row.get("y")) is not int or row["y"] not in (0, 1):
            raise ValueError("y must be a binary integer")
        if row.get("match_iou_threshold") != config.match_iou_threshold:
            raise ValueError("feedback matching threshold differs from training configuration")
        if row.get("label_rule_version") != LABEL_RULE_VERSION:
            raise ValueError("label_rule_version mismatch")
        for key in ("image_id", "v0_id", "verified_version_id", "source_group"):
            row[key] = identifier(row.get(key))
        digest = row.get("sha256", "")
        if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-fA-F]{64}", digest):
            raise ValueError("sha256 image hash is required for leakage checks")
        row["sha256"], row["split"] = digest.lower(), split
        feature_vector(row["features"], config)
        normalized.append(row)
    return sorted(normalized, key=lambda row: row["image_id"])


def _snapshot(rows):
    snapshot = {
        "rows": [
            {
                key: row[key]
                for key in (
                    "image_id",
                    "v0_id",
                    "verified_version_id",
                    "source_group",
                    "sha256",
                    "split",
                    "y",
                    "label_rule_version",
                    "match_iou_threshold",
                    "features",
                )
            }
            for row in rows
        ]
    }
    snapshot["manifest_hash"] = content_hash(snapshot)
    return snapshot


def selection_metrics(selected_ids, labels):
    errors = sum(labels.values())
    found = sum(labels[image_id] for image_id in selected_ids)
    return {
        "selected_count": len(selected_ids),
        "errors_selected": found,
        "total_errors": errors,
        "yield@B": found / len(selected_ids) if selected_ids else "N/A",
        "recall@B": found / errors if errors else "N/A",
    }


def ranking_metrics(rows, scores, budget_b, seed):
    from sklearn.metrics import auc, precision_recall_curve

    if len(rows) != len(scores):
        raise ValueError("score count mismatch")
    labels = {row["image_id"]: row["y"] for row in rows}
    pool = [
        {"image_id": row["image_id"], "score": score}
        for row, score in zip(rows, scores, strict=True)
    ]
    selected = rank_and_audit(pool, budget_b, seed)
    metrics = selection_metrics([row["image_id"] for row in selected], labels)
    if rows and len(set(labels.values())) == 2:
        precision, recall, _ = precision_recall_curve([row["y"] for row in rows], scores)
        metrics["pr_auc"] = float(auc(recall, precision))
    else:
        metrics["pr_auc"] = "N/A"
    metrics["pr_auc_definition"] = "trapezoidal precision-recall area (not average precision)"
    return metrics


def validate_model(model, *, require_gate=True):
    if model.get("artifact_format") != "m24-logistic-json-v1":
        raise ValueError("unsupported artifact_format")
    if require_gate and model.get("gate_passed") is not True:
        raise ValueError("model has not passed the activation gate")
    config = ALConfig(**model["config"])
    if (
        model.get("config_hash") != config.config_hash
        or model.get("feature_version") != FEATURE_VERSION
    ):
        raise ValueError("artifact feature/config mismatch")
    if model.get("feature_names") != list(MODEL_FEATURES):
        raise ValueError("artifact feature order mismatch")
    if model.get("label_rule_version") != LABEL_RULE_VERSION:
        raise ValueError("artifact label rule mismatch")
    for key in ("coefficients", "scaler_mean", "scaler_scale"):
        values = model.get(key)
        if not isinstance(values, list) or len(values) != len(MODEL_FEATURES):
            raise ValueError(f"invalid artifact vector: {key}")
        if any(finite_number(v) is None for v in values):
            raise ValueError(f"nonfinite artifact vector: {key}")
    if any(v <= 0 for v in model["scaler_scale"]) or finite_number(model.get("intercept")) is None:
        raise ValueError("invalid scaler/intercept")
    identifier(model.get("version_id"))
    return config


def score_with_model(features, model):
    config = validate_model(model)
    vector = feature_vector(features, config)
    contributions = [
        ((x - mean) / scale) * weight
        for x, mean, scale, weight in zip(
            vector, model["scaler_mean"], model["scaler_scale"], model["coefficients"], strict=True
        )
    ]
    logit = math.fsum(contributions) + model["intercept"]
    if not math.isfinite(logit):
        raise ValueError("nonfinite model inference")
    score = (
        100 / (1 + math.exp(-logit))
        if logit >= 0
        else 100 * math.exp(logit) / (1 + math.exp(logit))
    )
    ranked = sorted(
        zip(MODEL_FEATURES, contributions, strict=True), key=lambda pair: (-abs(pair[1]), pair[0])
    )
    reasons = [f"{name}: {value:+.3f}" for name, value in ranked[:3]]
    if features["missing_signals"]:
        reasons.append("thiếu tín hiệu đầu vào")
    return {
        "score": score,
        "score_type": "ranking_score",
        "critic_version": model["version_id"],
        "feature_version": FEATURE_VERSION,
        "config_hash": config.config_hash,
        "has_missing_signals": features["missing_signals"],
        "reasons": reasons,
        "contributions": dict(zip(MODEL_FEATURES, contributions, strict=True)),
    }


def save_model(model, path):
    """Write JSON atomically, never pickle. Hash the exact bytes for the registry."""
    validate_model(model, require_gate=False)
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    data = canonical_json(model).encode("utf-8")
    handle, temporary = tempfile.mkstemp(prefix=".critic-", dir=path.parent)
    try:
        with os.fdopen(handle, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
    return {"artifact_path": str(path), "artifact_hash": hashlib.sha256(data).hexdigest()}


def load_model(path, *, expected_hash):
    data = Path(path).read_bytes()
    if hashlib.sha256(data).hexdigest() != expected_hash:
        raise ValueError("artifact hash mismatch")
    model = json.loads(data)
    validate_model(model)
    return model


def train_critic(
    train_rows, cal_rows, *, budget_b=10, seed=24, config=None, active_model=None, output_dir=None
):
    """Fit on train only, compare on cal only, return a candidate gate decision.

    Rows require verified IDs, y, split, source_group, sha256, complete/status,
    label_rule_version and feature output. All snapshots and artifacts are JSON.
    Train/cal identity, hash and source-group overlap is rejected before fitting.
    """
    config = config or ALConfig()
    validate_budget_seed(budget_b, seed)
    if active_model is not None and validate_model(active_model).config_hash != config.config_hash:
        raise ValueError("active model config mismatch")
    active_version = active_model["version_id"] if active_model else "heuristic_v0"
    train = _validate_rows(train_rows, "train", config)
    cal = _validate_rows(cal_rows, "cal", config)
    for key in ("image_id", "v0_id", "sha256"):
        values = [row[key] for row in train + cal]
        if len(values) != len(set(values)):
            raise ValueError(f"duplicate {key}: leakage or repeated feedback")
    if {row["source_group"] for row in train} & {row["source_group"] for row in cal}:
        raise ValueError("source_group leakage between train and cal")
    counts = {
        "train": dict(Counter(row["y"] for row in train)),
        "cal": dict(Counter(row["y"] for row in cal)),
    }
    result = {
        "gate_passed": False,
        "gate_reason": "insufficient_data",
        "active_version": active_version,
        "parent_version_id": active_version,
        "data_counts": {"train": len(train), "cal": len(cal), "classes": counts},
        "train_manifest": _snapshot(train),
        "cal_manifest": _snapshot(cal),
        "budget_b": budget_b,
        "seed": seed,
        "config_hash": config.config_hash,
        "artifact": None,
        "artifact_path": None,
        "artifact_hash": None,
    }
    if (
        len(train) < 100
        or len(cal) < 30
        or any(counts["train"].get(y, 0) < 20 for y in (0, 1))
        or any(counts["cal"].get(y, 0) < 5 for y in (0, 1))
    ):
        return result

    import sklearn
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import Pipeline
    from sklearn.preprocessing import StandardScaler

    pipeline = Pipeline(
        [
            ("scaler", StandardScaler()),
            (
                "classifier",
                LogisticRegression(
                    random_state=seed % (2**32), max_iter=1000, class_weight="balanced"
                ),
            ),
        ]
    )
    pipeline.fit(
        [feature_vector(row["features"], config) for row in train], [row["y"] for row in train]
    )
    scaler, classifier = pipeline.named_steps["scaler"], pipeline.named_steps["classifier"]
    if int(classifier.n_iter_.max()) >= classifier.max_iter:
        result["gate_reason"] = "training_not_converged"
        return result
    artifact = {
        "artifact_format": "m24-logistic-json-v1",
        "feature_version": FEATURE_VERSION,
        "feature_names": list(MODEL_FEATURES),
        "label_rule_version": LABEL_RULE_VERSION,
        "config": config.to_dict(),
        "config_hash": config.config_hash,
        "coefficients": classifier.coef_[0].tolist(),
        "intercept": float(classifier.intercept_[0]),
        "scaler_mean": scaler.mean_.tolist(),
        "scaler_scale": scaler.scale_.tolist(),
        "parent_version_id": active_version,
        "seed": seed,
        "budget_b": budget_b,
        "sklearn_version": sklearn.__version__,
        "train_manifest": result["train_manifest"],
        "cal_manifest": result["cal_manifest"],
        "gate_passed": True,
    }
    # Temporary identity permits evaluation; the final identity includes gate evidence.
    artifact["version_id"] = "candidate"
    candidate_scores = [score_with_model(row["features"], artifact)["score"] for row in cal]
    active_scores = [
        (
            score_with_model(row["features"], active_model)
            if active_model
            else score_heuristic(row["features"], config=config)
        )["score"]
        for row in cal
    ]
    new_metrics = ranking_metrics(cal, candidate_scores, budget_b, seed)
    old_metrics = ranking_metrics(cal, active_scores, budget_b, seed)
    valid_metrics = all(
        isinstance(metrics[key], (int, float))
        for metrics in (new_metrics, old_metrics)
        for key in ("pr_auc", "yield@B")
    )
    passed = valid_metrics and all(
        new_metrics[key] >= old_metrics[key] for key in ("pr_auc", "yield@B")
    )
    reason = (
        "passed" if passed else ("cal_gate_failed" if valid_metrics else "undefined_cal_metrics")
    )
    artifact.update(
        gate_passed=passed,
        gate_reason=reason,
        cal_metrics={"candidate": new_metrics, "active": old_metrics},
    )
    del artifact["version_id"]
    artifact["version_id"] = "logistic_" + content_hash(artifact)[:16]
    result.update(
        gate_passed=passed,
        gate_reason=reason,
        artifact=artifact,
        artifact_hash=content_hash(artifact),
        cal_metrics=artifact["cal_metrics"],
        candidate_version=artifact["version_id"],
    )
    if output_dir is not None:
        result.update(save_model(artifact, Path(output_dir) / f"{artifact['version_id']}.json"))
    # active_version intentionally stays unchanged. Backend must activate transactionally.
    return result
