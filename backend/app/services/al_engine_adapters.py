"""Backend Active Learning Engine Adapters (bridges to ai_engine.active_learning when available).

Strictly follows contracts/active_learning_interface.py and docs2/M24_Active_Learning_Dac_ta.docx.
Never touches ai_engine/** files (agent-1 ownership) and NEVER invokes SAHI or DINO.
"""
from __future__ import annotations

import hashlib
import importlib
import json
import math
import random
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

import numpy as np

# Ensure repository root is importable so `contracts.*` and `ai_engine.*` resolve
_REPO_ROOT = Path(__file__).resolve().parents[3]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from contracts.active_learning_interface import (  # noqa: E402
    DEFAULT_AL_CONFIG,
    DEFAULT_CONFIG_HASH,
    FEATURE_VERSION,
    HEURISTIC_VERSION_ID,
    LABEL_RULE_VERSION,
    BoxInput,
    CriticScoreResult,
    ErrorLabelResult,
    FeatureVector,
    FeedbackSample,
    ImageV0Input,
    PoolCandidate,
    SelectionItem,
    SelectionResult,
    TrainedModelArtifact,
    TrainGateResult,
    compute_config_hash,
)


def _try_import_ai_module(module_name: str) -> Any | None:
    try:
        return importlib.import_module(module_name)
    except Exception:
        return None


def compute_iou_xyxy(a: BoxInput, b: BoxInput) -> float:
    ix1 = max(a.x1, b.x1)
    iy1 = max(a.y1, b.y1)
    ix2 = min(a.x2, b.x2)
    iy2 = min(a.y2, b.y2)
    iw = max(0.0, ix2 - ix1)
    ih = max(0.0, iy2 - iy1)
    inter = iw * ih
    if inter <= 0.0:
        return 0.0
    area_a = max(0.0, a.x2 - a.x1) * max(0.0, a.y2 - a.y1)
    area_b = max(0.0, b.x2 - b.x1) * max(0.0, b.y2 - b.y1)
    union = area_a + area_b - inter
    return inter / union if union > 0.0 else 0.0


# ---------------------------------------------------------------------------
# 1. Feature Extraction from immutable v0 (T02 adapter)
# ---------------------------------------------------------------------------
def extract_v0_features(
    item: ImageV0Input,
    config: dict[str, Any] | None = None,
) -> FeatureVector:
    mod = _try_import_ai_module("ai_engine.active_learning.features")
    if mod is not None and hasattr(mod, "extract_features"):
        res = mod.extract_features(item, config=config)
        if isinstance(res, FeatureVector):
            return res

    cfg = config or DEFAULT_AL_CONFIG
    thresholds = cfg.get("heuristic_thresholds", DEFAULT_AL_CONFIG["heuristic_thresholds"])
    low_conf_thr = float(thresholds.get("low_conf_threshold", 0.45))
    small_ratio_thr = float(thresholds.get("small_box_area_ratio", 0.01))
    dense_thr = int(thresholds.get("dense_box_count", 15))
    dup_iou_thr = float(thresholds.get("duplicate_iou_threshold", 0.70))

    boxes = list(item.boxes)
    num_boxes = len(boxes)
    missing_signals: list[str] = []

    confs = [float(b.confidence) for b in boxes if b.confidence is not None]
    if num_boxes > 0 and not confs:
        missing_signals.append("missing_confidence")
    elif num_boxes > 0 and len(confs) < num_boxes:
        missing_signals.append("partial_missing_confidence")

    conf_min = round(min(confs), 6) if confs else None
    conf_mean = round(sum(confs) / len(confs), 6) if confs else None

    has_dims = (
        item.width is not None
        and item.height is not None
        and item.width > 0
        and item.height > 0
    )
    img_area = float(item.width * item.height) if has_dims else 0.0
    if not has_dims:
        missing_signals.append("missing_image_dimensions")

    small_count = 0
    invalid_count = 0
    for b in boxes:
        invalid = False
        if b.x2 <= b.x1 or b.y2 <= b.y1 or b.x1 < 0.0 or b.y1 < 0.0:
            invalid = True
        if has_dims and (b.x2 > float(item.width) + 1e-3 or b.y2 > float(item.height) + 1e-3):
            invalid = True
        if item.valid_class_ids is not None and b.class_id not in item.valid_class_ids:
            invalid = True
        if b.confidence is not None and (b.confidence < 0.0 or b.confidence > 1.0):
            invalid = True
        if invalid:
            invalid_count += 1
        elif has_dims and img_area > 0.0:
            area = max(0.0, b.x2 - b.x1) * max(0.0, b.y2 - b.y1)
            if (area / img_area) < small_ratio_thr:
                small_count += 1

    duplicate_pair_count = 0
    for i in range(num_boxes):
        for j in range(i + 1, num_boxes):
            if boxes[i].class_id == boxes[j].class_id:
                if compute_iou_xyxy(boxes[i], boxes[j]) >= dup_iou_thr:
                    duplicate_pair_count += 1

    small_box_ratio = round(small_count / num_boxes, 6) if num_boxes > 0 else 0.0

    flag_e = 1 if num_boxes == 0 else 0
    flag_l = 1 if any(c < low_conf_thr for c in confs) else 0
    flag_m = 1 if small_count > 0 else 0
    flag_d = 1 if num_boxes >= dense_thr else 0
    flag_q = 1 if (invalid_count > 0 or duplicate_pair_count > 0) else 0

    return FeatureVector(
        image_id=item.image_id,
        v0_id=item.v0_id,
        feature_version=str(cfg.get("feature_version", FEATURE_VERSION)),
        num_boxes=num_boxes,
        conf_min=conf_min,
        conf_mean=conf_mean,
        small_box_ratio=small_box_ratio,
        invalid_box_count=invalid_count,
        duplicate_pair_count=duplicate_pair_count,
        flag_e_empty=flag_e,
        flag_l_low_conf=flag_l,
        flag_m_small_box=flag_m,
        flag_d_dense=flag_d,
        flag_q_quality_or_dup=flag_q,
        missing_signals=missing_signals,
        extra={"small_box_count": small_count},
    )


# ---------------------------------------------------------------------------
# 2. Heuristic & Learned Critic Scoring (T03 / T13 adapter)
# ---------------------------------------------------------------------------
def _reasons_from_flags(features: FeatureVector) -> list[str]:
    reasons: list[str] = []
    if features.flag_e_empty:
        reasons.append("ảnh không có box (E)")
    if features.flag_l_low_conf:
        reasons.append("confidence thấp < 0.45 (L)")
    if features.flag_m_small_box:
        reasons.append("box nhỏ < 1% diện tích ảnh (M)")
    if features.flag_d_dense:
        reasons.append("mật độ cao >= 15 box (D)")
    if features.flag_q_quality_or_dup:
        reasons.append("box lỗi hoặc trùng lặp cùng lớp IoU >= 0.7 (Q)")
    if features.missing_signals:
        reasons.append(f"thiếu dữ liệu tín hiệu: {', '.join(features.missing_signals)}")
    if not reasons:
        reasons.append("không có cờ bất thường v0")
    return reasons


def score_v0_heuristic(
    features: FeatureVector,
    config: dict[str, Any] | None = None,
    critic_version: str = HEURISTIC_VERSION_ID,
) -> CriticScoreResult:
    mod = _try_import_ai_module("ai_engine.active_learning.heuristic_scorer")
    if mod is not None and hasattr(mod, "score_image"):
        res = mod.score_image(features, config=config, critic_version=critic_version)
        if isinstance(res, CriticScoreResult):
            return res

    cfg = config or DEFAULT_AL_CONFIG
    weights = cfg.get("heuristic_weights", DEFAULT_AL_CONFIG["heuristic_weights"])
    raw_score = (
        int(weights.get("E_empty", 30)) * features.flag_e_empty
        + int(weights.get("L_low_conf", 25)) * features.flag_l_low_conf
        + int(weights.get("M_small_box", 20)) * features.flag_m_small_box
        + int(weights.get("D_dense", 15)) * features.flag_d_dense
        + int(weights.get("Q_quality_or_dup", 10)) * features.flag_q_quality_or_dup
    )
    score = float(max(0.0, min(100.0, float(raw_score))))
    risk_flags = {
        "E": features.flag_e_empty,
        "L": features.flag_l_low_conf,
        "M": features.flag_m_small_box,
        "D": features.flag_d_dense,
        "Q": features.flag_q_quality_or_dup,
    }
    return CriticScoreResult(
        image_id=features.image_id,
        v0_id=features.v0_id,
        critic_version=critic_version,
        feature_version=features.feature_version,
        config_hash=compute_config_hash(cfg) if config is not None else DEFAULT_CONFIG_HASH,
        score=round(score, 4),
        score_type="ranking_score",
        risk_flags=risk_flags,
        reasons=_reasons_from_flags(features),
        features={
            "num_boxes": features.num_boxes,
            "conf_min": features.conf_min,
            "conf_mean": features.conf_mean,
            "small_box_ratio": features.small_box_ratio,
            "invalid_box_count": features.invalid_box_count,
            "duplicate_pair_count": features.duplicate_pair_count,
            "vector": features.to_numeric_vector(),
        },
        missing_signals=list(features.missing_signals),
    )


def score_v0_learned(
    features: FeatureVector,
    model_params: dict[str, Any],
    critic_version: str,
    config_hash: str,
) -> CriticScoreResult:
    """Compute ranking_score [0..100] using a saved Logistic Regression Critic artifact."""
    vec = np.asarray(features.to_numeric_vector(), dtype=np.float64)
    mean = np.asarray(model_params["scaler_mean"], dtype=np.float64)
    scale = np.asarray(model_params["scaler_scale"], dtype=np.float64)
    weights = np.asarray(model_params["weights"], dtype=np.float64)
    bias = float(model_params["bias"])

    safe_scale = np.where(scale > 1e-8, scale, 1.0)
    x_norm = (vec - mean) / safe_scale
    logit = float(np.dot(x_norm, weights) + bias)
    # Numerically stable sigmoid -> ranking score in [0, 100] (NOT calibrated probability)
    if logit >= 0:
        sig = 1.0 / (1.0 + math.exp(-logit))
    else:
        e = math.exp(logit)
        sig = e / (1.0 + e)
    score = round(max(0.0, min(100.0, sig * 100.0)), 4)

    risk_flags = {
        "E": features.flag_e_empty,
        "L": features.flag_l_low_conf,
        "M": features.flag_m_small_box,
        "D": features.flag_d_dense,
        "Q": features.flag_q_quality_or_dup,
    }
    reasons = [f"Critic học lại ({critic_version})"] + _reasons_from_flags(features)
    return CriticScoreResult(
        image_id=features.image_id,
        v0_id=features.v0_id,
        critic_version=critic_version,
        feature_version=features.feature_version,
        config_hash=config_hash,
        score=score,
        score_type="ranking_score",
        risk_flags=risk_flags,
        reasons=reasons,
        features={
            "num_boxes": features.num_boxes,
            "conf_min": features.conf_min,
            "conf_mean": features.conf_mean,
            "small_box_ratio": features.small_box_ratio,
            "invalid_box_count": features.invalid_box_count,
            "duplicate_pair_count": features.duplicate_pair_count,
            "vector": features.to_numeric_vector(),
        },
        missing_signals=list(features.missing_signals),
    )


# ---------------------------------------------------------------------------
# 3. Budget-Constrained Top-Risk + Seeded Audit Sampler (T04 adapter)
# ---------------------------------------------------------------------------
def select_budget_batch(
    candidates: list[PoolCandidate],
    budget_b: int,
    seed: int,
    config: dict[str, Any] | None = None,
) -> SelectionResult:
    mod = _try_import_ai_module("ai_engine.active_learning.sampler")
    if mod is not None and hasattr(mod, "select_batch"):
        res = mod.select_batch(candidates, budget_b=budget_b, seed=seed, config=config)
        if isinstance(res, SelectionResult):
            return res

    cfg = config or DEFAULT_AL_CONFIG
    audit_ratio = float(cfg.get("sampler", {}).get("audit_ratio", 0.20))

    # Strict pool eligibility filter (docs2/ section 03 & N02/N06)
    seen_ids: set[str] = set()
    eligible: list[PoolCandidate] = []
    for cand in candidates:
        if not cand.v0_id:
            continue
        if cand.split == "test":
            continue
        if cand.is_verified or cand.has_open_review:
            continue
        if cand.image_id in seen_ids:
            continue
        seen_ids.add(cand.image_id)
        eligible.append(cand)

    pool_n = len(eligible)
    k = min(max(0, int(budget_b)), pool_n)
    if k == 0:
        return SelectionResult(
            budget_b=budget_b,
            seed=seed,
            eligible_pool_size=pool_n,
            selected_count=0,
            top_risk_count=0,
            audit_count=0,
            items=[],
        )

    if k >= 2:
        audit_a = max(1, math.floor(audit_ratio * k))
        audit_a = min(audit_a, k - 1)
    else:
        audit_a = 0
    top_count = k - audit_a

    # Sort descending by score; break ties ascending by image_id (deterministic)
    ranked = sorted(eligible, key=lambda c: (-float(c.score), str(c.image_id)))
    top_selected = ranked[:top_count]
    remaining = ranked[top_count:]

    rng = random.Random(seed)
    audit_selected = rng.sample(remaining, audit_a) if audit_a > 0 else []

    items: list[SelectionItem] = []
    rank_idx = 1
    for cand in top_selected:
        items.append(
            SelectionItem(
                image_id=cand.image_id,
                v0_id=cand.v0_id,
                rank=rank_idx,
                selection_source="top_risk",
                score=float(cand.score),
                reasons=list(cand.reasons),
                critic_score_id=cand.critic_score_id,
            )
        )
        rank_idx += 1

    for cand in audit_selected:
        audit_reasons = list(cand.reasons) + [f"audit ngẫu nhiên theo seed={seed}"]
        items.append(
            SelectionItem(
                image_id=cand.image_id,
                v0_id=cand.v0_id,
                rank=rank_idx,
                selection_source="audit",
                score=float(cand.score),
                reasons=audit_reasons,
                critic_score_id=cand.critic_score_id,
            )
        )
        rank_idx += 1

    return SelectionResult(
        budget_b=budget_b,
        seed=seed,
        eligible_pool_size=pool_n,
        selected_count=len(items),
        top_risk_count=len(top_selected),
        audit_count=len(audit_selected),
        items=items,
    )


# ---------------------------------------------------------------------------
# 4. Binary Error Label y (1-to-1 greedy same-class IoU >= 0.50 — T10 adapter)
# ---------------------------------------------------------------------------
def compute_v0_error_label(
    v0_id: str,
    verified_version_id: str,
    v0_boxes: list[BoxInput],
    verified_boxes: list[BoxInput],
    iou_threshold: float = 0.50,
) -> ErrorLabelResult:
    """Label a completed VERIFIED review (enforced by review_service)."""
    mod = _try_import_ai_module("ai_engine.active_learning.error_labeler")
    if mod is not None and hasattr(mod, "compute_error_label"):
        def engine_boxes(boxes: list[BoxInput]) -> list[dict[str, Any]]:
            return [
                {
                    "id": box.box_id,
                    "class_id": box.class_id,
                    "xyxy": [box.x1, box.y1, box.x2, box.y2],
                }
                for box in boxes
            ]

        v0_dicts = [
            {
                "id": b.box_id or f"v0_{i:06d}",
                "xyxy": [b.x1, b.y1, b.x2, b.y2],
                "class_id": b.class_id,
            }
            for i, b in enumerate(v0_boxes)
        ]
        ver_dicts = [
            {
                "id": b.box_id or f"ver_{i:06d}",
                "xyxy": [b.x1, b.y1, b.x2, b.y2],
                "class_id": b.class_id,
            }
            for i, b in enumerate(verified_boxes)
        ]
        res = mod.compute_error_label(
            v0_boxes=v0_dicts,
            verified_boxes=ver_dicts,
            verified_status="VERIFIED",
            complete=True,
            iou_threshold=iou_threshold,
            v0_id=v0_id,
            verified_version_id=verified_version_id,
            v0_boxes=engine_boxes(v0_boxes),
            verified_boxes=engine_boxes(verified_boxes),
            verified_status="VERIFIED",
            complete=True,
            iou_threshold=iou_threshold,
        )
        if isinstance(res, ErrorLabelResult):
            return res
        diagnostics = res["error_details"]
        unmatched_v0 = diagnostics["extra_fp_count"]
        unmatched_ver = diagnostics["missed_count"]
        error_types = []
        if not v0_boxes and verified_boxes:
            error_types.append("empty_v0_missed_objects")
        if unmatched_v0 > 0:
            error_types.append("unmatched_v0_fp_or_shift")
        if unmatched_ver > 0:
            error_types.append("unmatched_verified_fn_or_wrong_class")
        return ErrorLabelResult(
            v0_id=v0_id,
            verified_version_id=verified_version_id,
            label_rule_version=res["label_rule_version"],
            y=res["y"],
            matched_count=diagnostics["matched_count"],
            unmatched_v0_count=unmatched_v0,
            unmatched_verified_count=unmatched_ver,
            error_types=error_types,
            details={
                **diagnostics,
                "matched_pairs": res["matched_pairs"],
                "iou_threshold": res["match_iou_threshold"],
                "v0_box_count": len(v0_boxes),
                "verified_box_count": len(verified_boxes),
            },
        )
        if isinstance(res, dict):
            ed = res.get("error_details") or {}
            matched_cnt = int(ed.get("matched_count", 0))
            unmatched_v0_cnt = int(ed.get("extra_fp_count", 0))
            unmatched_ver_cnt = int(ed.get("missed_count", 0))
            err_types: list[str] = []
            if len(v0_boxes) == 0 and len(verified_boxes) > 0:
                err_types.append("empty_v0_missed_objects")
            if unmatched_v0_cnt > 0:
                err_types.append("unmatched_v0_fp_or_shift")
            if unmatched_ver_cnt > 0:
                err_types.append("unmatched_verified_fn_or_wrong_class")
            return ErrorLabelResult(
                v0_id=v0_id,
                verified_version_id=verified_version_id,
                label_rule_version=str(res.get("label_rule_version", LABEL_RULE_VERSION)),
                y=int(res.get("y", 0)),
                matched_count=matched_cnt,
                unmatched_v0_count=unmatched_v0_cnt,
                unmatched_verified_count=unmatched_ver_cnt,
                error_types=err_types,
                details={
                    "iou_threshold": float(res.get("match_iou_threshold", iou_threshold)),
                    "v0_box_count": len(v0_boxes),
                    "verified_box_count": len(verified_boxes),
                    "error_details": ed,
                },
            )

    # Build all valid same-class pairs with IoU >= threshold
    pairs: list[tuple[float, str, str, int, int]] = []
    for i, vb in enumerate(v0_boxes):
        v_key = vb.box_id or f"v0_{i:06d}"
        for j, gb in enumerate(verified_boxes):
            if vb.class_id != gb.class_id:
                continue
            iou = compute_iou_xyxy(vb, gb)
            if iou >= iou_threshold:
                g_key = gb.box_id or f"ver_{j:06d}"
                pairs.append((iou, v_key, g_key, i, j))

    # Highest IoU first; tie-break deterministically by box IDs ascending
    pairs.sort(key=lambda t: (-t[0], t[1], t[2]))

    matched_v0: set[int] = set()
    matched_ver: set[int] = set()
    for _iou, _vk, _gk, i, j in pairs:
        if i in matched_v0 or j in matched_ver:
            continue
        matched_v0.add(i)
        matched_ver.add(j)

    matched_count = len(matched_v0)
    unmatched_v0 = len(v0_boxes) - matched_count
    unmatched_ver = len(verified_boxes) - matched_count
    y = 0 if (unmatched_v0 == 0 and unmatched_ver == 0) else 1

    error_types: list[str] = []
    if len(v0_boxes) == 0 and len(verified_boxes) > 0:
        error_types.append("empty_v0_missed_objects")
    if unmatched_v0 > 0:
        error_types.append("unmatched_v0_fp_or_shift")
    if unmatched_ver > 0:
        error_types.append("unmatched_verified_fn_or_wrong_class")

    return ErrorLabelResult(
        v0_id=v0_id,
        verified_version_id=verified_version_id,
        label_rule_version=LABEL_RULE_VERSION,
        y=y,
        matched_count=matched_count,
        unmatched_v0_count=unmatched_v0,
        unmatched_verified_count=unmatched_ver,
        error_types=error_types,
        details={
            "iou_threshold": iou_threshold,
            "v0_box_count": len(v0_boxes),
            "verified_box_count": len(verified_boxes),
        },
    )


# ---------------------------------------------------------------------------
# 5. PR-AUC, Yield@B & Logistic Regression Critic Retraining (T13 adapter)
# ---------------------------------------------------------------------------
def compute_pr_auc(y_true: list[int], scores: list[float]) -> float:
    """Exact Average Precision (area under PR curve) with deterministic tie-breaking."""
    if not y_true:
        return 0.0
    total_pos = sum(1 for y in y_true if y == 1)
    if total_pos == 0:
        return 0.0
    order = sorted(range(len(y_true)), key=lambda idx: (-float(scores[idx]), idx))
    tp = 0
    ap = 0.0
    for rank_pos, idx in enumerate(order, start=1):
        if y_true[idx] == 1:
            tp += 1
            ap += tp / rank_pos
    return round(ap / total_pos, 6)


def compute_yield_at_b(
    samples: list[FeedbackSample],
    scores: list[float],
    budget_b: int,
    seed: int,
) -> float:
    """Compute yield@B on a calibration pool using the exact same sampler (top_risk + audit)."""
    candidates = [
        PoolCandidate(
            image_id=s.image_id,
            v0_id=s.v0_id,
            score=float(sc),
            split="calibration",
            is_verified=False,
            has_open_review=False,
        )
        for s, sc in zip(samples, scores, strict=True)
    ]
    sel = select_budget_batch(candidates, budget_b=budget_b, seed=seed)
    if sel.selected_count == 0:
        return 0.0
    y_by_img = {s.image_id: s.y for s in samples}
    errors_found = sum(1 for item in sel.items if y_by_img.get(item.image_id, 0) == 1)
    return round(errors_found / sel.selected_count, 6)


def _fit_logistic_regression_numpy(
    x_train: np.ndarray,
    y_train: np.ndarray,
    l2_reg: float = 1.0,
    max_iter: int = 400,
    lr: float = 0.2,
) -> dict[str, Any]:
    """Deterministic L2-regularized Logistic Regression using standardized features."""
    mean = x_train.mean(axis=0)
    scale = x_train.std(axis=0)
    safe_scale = np.where(scale > 1e-8, scale, 1.0)
    xn = (x_train - mean) / safe_scale

    n_samples, n_features = xn.shape
    w = np.zeros(n_features, dtype=np.float64)
    b = 0.0

    for _ in range(max_iter):
        logits = np.clip(xn @ w + b, -30.0, 30.0)
        preds = 1.0 / (1.0 + np.exp(-logits))
        err = preds - y_train
        grad_w = (xn.T @ err) / n_samples + (l2_reg / n_samples) * w
        grad_b = float(np.mean(err))
        w -= lr * grad_w
        b -= lr * grad_b

    return {
        "scaler_mean": [round(float(v), 8) for v in mean],
        "scaler_scale": [round(float(v), 8) for v in safe_scale],
        "weights": [round(float(v), 8) for v in w],
        "bias": round(float(b), 8),
        "l2_reg": l2_reg,
        "max_iter": max_iter,
    }


def _predict_scores_from_params(model_params: dict[str, Any], x: np.ndarray) -> list[float]:
    mean = np.asarray(model_params["scaler_mean"], dtype=np.float64)
    scale = np.asarray(model_params["scaler_scale"], dtype=np.float64)
    w = np.asarray(model_params["weights"], dtype=np.float64)
    b = float(model_params["bias"])
    safe_scale = np.where(scale > 1e-8, scale, 1.0)
    xn = (x - mean) / safe_scale
    logits = np.clip(xn @ w + b, -30.0, 30.0)
    probs = 1.0 / (1.0 + np.exp(-logits))
    return [round(float(p) * 100.0, 4) for p in probs]


def train_and_evaluate_critic(
    train_samples: list[FeedbackSample],
    cal_samples: list[FeedbackSample],
    active_cal_scores: list[float] | None = None,
    config: dict[str, Any] | None = None,
    candidate_version_id: str | None = None,
    active_scorer_fn: Callable[[FeedbackSample], float] | None = None,
) -> tuple[TrainGateResult, TrainedModelArtifact | None]:
    """Enforce anti-leakage, Data Gate, Logistic Regression fit & cal Activation Gate."""
    cfg = config or DEFAULT_AL_CONFIG
    gate_cfg = cfg.get("retrain_gate", DEFAULT_AL_CONFIG["retrain_gate"])
    min_train_total = int(gate_cfg.get("min_train_total", 100))
    min_train_per_class = int(gate_cfg.get("min_train_per_class", 20))
    min_cal_total = int(gate_cfg.get("min_cal_total", 30))
    min_cal_per_class = int(gate_cfg.get("min_cal_per_class", 5))
    cal_budget_b = int(gate_cfg.get("cal_budget_b", 10))
    cal_seed = int(gate_cfg.get("cal_seed", 42))

    # Anti-leakage assertion: split == 'test' MUST NEVER enter training or calibration
    if any(s.split == "test" for s in train_samples) or any(
        s.split == "test" for s in cal_samples
    ):
        raise ValueError("Anti-leakage violation: split == 'test' samples detected in train/cal!")

    train_groups = {s.source_group for s in train_samples if s.source_group}
    cal_groups = {s.source_group for s in cal_samples if s.source_group}
    overlapping = train_groups & cal_groups
    if overlapping:
        raise ValueError(
            "Anti-leakage violation: overlapping source_group between train and cal: "
            f"{sorted(overlapping)}"
        )

    train_total = len(train_samples)
    train_pos = sum(1 for s in train_samples if s.y == 1)
    train_neg = train_total - train_pos
    cal_total = len(cal_samples)
    cal_pos = sum(1 for s in cal_samples if s.y == 1)
    cal_neg = cal_total - cal_pos

    # 1. Data Gate
    reasons: list[str] = []
    if train_total < min_train_total:
        reasons.append(f"train_total={train_total} < {min_train_total}")
    if train_pos < min_train_per_class or train_neg < min_train_per_class:
        reasons.append(
            f"train class balance (y=1:{train_pos}, y=0:{train_neg}) < {min_train_per_class}"
        )
    if cal_total < min_cal_total:
        reasons.append(f"cal_total={cal_total} < {min_cal_total}")
    if cal_pos < min_cal_per_class or cal_neg < min_cal_per_class:
        reasons.append(
            f"cal class balance (y=1:{cal_pos}, y=0:{cal_neg}) < {min_cal_per_class}"
        )

    if reasons:
        gate = TrainGateResult(
            data_gate_passed=False,
            activation_gate_passed=False,
            reason="Data Gate not satisfied: " + "; ".join(reasons),
            train_total=train_total,
            train_pos=train_pos,
            train_neg=train_neg,
            cal_total=cal_total,
            cal_pos=cal_pos,
            cal_neg=cal_neg,
            cal_budget_b=cal_budget_b,
            cal_seed=cal_seed,
        )
        return gate, None

    # 2. Try agent-1's trainer if available; otherwise use pure-NumPy Logistic Regression
    mod = _try_import_ai_module("ai_engine.active_learning.trainer")
    if mod is not None and hasattr(mod, "train_and_evaluate"):
        artifact = mod.train_and_evaluate(
            train_samples=train_samples,
            cal_samples=cal_samples,
            active_scorer=active_scorer_fn,
            config=cfg,
            candidate_version_id=candidate_version_id,
        )
        if isinstance(artifact, TrainedModelArtifact):
            return artifact.gate_result, artifact

    x_train = np.asarray([s.feature_vector for s in train_samples], dtype=np.float64)
    y_train = np.asarray([s.y for s in train_samples], dtype=np.float64)
    x_cal = np.asarray([s.feature_vector for s in cal_samples], dtype=np.float64)
    y_cal = [int(s.y) for s in cal_samples]

    model_params = _fit_logistic_regression_numpy(x_train, y_train)
    cand_cal_scores = _predict_scores_from_params(model_params, x_cal)

    if active_cal_scores is not None:
        base_cal_scores = [float(v) for v in active_cal_scores]
    elif active_scorer_fn is not None:
        base_cal_scores = [float(active_scorer_fn(s)) for s in cal_samples]
    else:
        base_cal_scores = [float(s.heuristic_score) for s in cal_samples]

    cand_pr_auc = compute_pr_auc(y_cal, cand_cal_scores)
    active_pr_auc = compute_pr_auc(y_cal, base_cal_scores)
    cand_yield = compute_yield_at_b(cal_samples, cand_cal_scores, cal_budget_b, cal_seed)
    active_yield = compute_yield_at_b(cal_samples, base_cal_scores, cal_budget_b, cal_seed)

    passed = (cand_pr_auc >= active_pr_auc) and (cand_yield >= active_yield)
    if passed:
        gate_reason = (
            f"Activation Gate PASSED on cal: PR-AUC {cand_pr_auc:.4f} >= {active_pr_auc:.4f}, "
            f"yield@{cal_budget_b} {cand_yield:.4f} >= {active_yield:.4f}."
        )
    else:
        gate_reason = (
            f"Activation Gate REJECTED on cal: PR-AUC {cand_pr_auc:.4f} vs {active_pr_auc:.4f}, "
            f"yield@{cal_budget_b} {cand_yield:.4f} vs {active_yield:.4f}."
        )

    gate_result = TrainGateResult(
        data_gate_passed=True,
        activation_gate_passed=passed,
        reason=gate_reason,
        train_total=train_total,
        train_pos=train_pos,
        train_neg=train_neg,
        cal_total=cal_total,
        cal_pos=cal_pos,
        cal_neg=cal_neg,
        candidate_pr_auc=cand_pr_auc,
        active_pr_auc=active_pr_auc,
        candidate_yield_at_b=cand_yield,
        active_yield_at_b=active_yield,
        cal_budget_b=cal_budget_b,
        cal_seed=cal_seed,
    )

    params_hash = hashlib.sha256(
        json.dumps(model_params, sort_keys=True).encode()
    ).hexdigest()[:10]
    version_id = candidate_version_id or f"logreg_v_{params_hash}"
    cfg_hash = compute_config_hash(cfg) if config is not None else DEFAULT_CONFIG_HASH
    payload_obj = {
        "version_id": version_id,
        "model_type": "logistic_regression",
        "feature_version": str(cfg.get("feature_version", FEATURE_VERSION)),
        "config_hash": cfg_hash,
        "score_type": "ranking_score",
        "model_params": model_params,
    }
    artifact_bytes = json.dumps(payload_obj, sort_keys=True, separators=(",", ":")).encode("utf-8")
    artifact_hash = hashlib.sha256(artifact_bytes).hexdigest()

    return gate_result, TrainedModelArtifact(
        version_id=version_id,
        model_type="logistic_regression",
        feature_version=str(cfg.get("feature_version", FEATURE_VERSION)),
        config_hash=cfg_hash,
        artifact_bytes=artifact_bytes,
        artifact_hash=artifact_hash,
        gate_result=gate_result,
        model_params=model_params,
    )
