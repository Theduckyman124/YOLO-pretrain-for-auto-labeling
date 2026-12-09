"""Versioned, explainable heuristic ranking; scores are not calibrated probabilities."""

from .config import FEATURE_VERSION, ALConfig

WEIGHTS = {"E": 30, "L": 25, "M": 20, "D": 15, "Q": 10}
REASONS = {
    "E": "ảnh không có box",
    "L": "confidence thấp",
    "M": "box nhỏ",
    "D": "mật độ box cao",
    "Q": "box không hợp lệ hoặc trùng lắp",
}


def score_heuristic(features, *, config=None):
    config = config or ALConfig(**features["config"])
    if features.get("feature_version") != FEATURE_VERSION:
        raise ValueError("unsupported feature_version")
    if features.get("config_hash") != config.config_hash:
        raise ValueError("feature config_hash does not match scorer configuration")
    flags = features.get("flags", {})
    if set(flags) != set(WEIGHTS) or any(
        type(v) is not int or v not in (0, 1) for v in flags.values()
    ):
        raise ValueError("features must provide all five binary flags E/L/M/D/Q")
    risk_flags = [name for name in WEIGHTS if flags[name]]
    reasons = [REASONS[name] for name in risk_flags]
    missing = bool(features.get("missing_signals"))
    if missing:
        reasons.append("thiếu tín hiệu đầu vào")
    return {
        "score": min(100, sum(WEIGHTS[name] for name in risk_flags)),
        "risk_flags": risk_flags,
        "reasons": reasons,
        "has_missing_signals": missing,
        "missing_signal_reasons": list(features.get("missing_signal_reasons", [])),
        "score_type": "ranking_score",
        "critic_version": "heuristic_v0",
        "feature_version": FEATURE_VERSION,
        "config_hash": config.config_hash,
    }
