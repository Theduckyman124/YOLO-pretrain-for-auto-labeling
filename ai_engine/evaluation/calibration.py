"""Cold-start action priors and guarded online smoothing."""

from __future__ import annotations

from typing import Any, Mapping

RISK_BUCKETS = ("SMALL_DENSE", "MISSING_SUSPECTED", "AMBIGUOUS", "LOW_RISK")
ACTIONS = ("SAHI", "DINO", "REVIEW", "STOP")

# Conservative routing priors. These are explicit defaults, not learned results.
COLD_PRIOR = {
    risk: {action: {"n": 0, "k": 0.0, "delta_f1": 0.0, "fp_rate": 0.0,
                   "avg_cost_ms": None, "source": "cold_prior"} for action in ACTIONS}
    for risk in RISK_BUCKETS
}


def smoothed_mean(observed_n: int, observed_mean: float, prior_mean: float, prior_strength: float = 5.0) -> float:
    if observed_n < 0 or prior_strength < 0:
        raise ValueError("counts and prior_strength must be non-negative")
    return (observed_n * observed_mean + prior_strength * prior_mean) / (observed_n + prior_strength) if observed_n + prior_strength else 0.0


def update_memory(current: Mapping[str, Any] | None, observation: Mapping[str, Any], *, split: str, prior_strength: float = 5.0) -> dict[str, Any]:
    if split.lower() == "test":
        raise ValueError("Memory calibration from split='test' is forbidden")
    n = int((current or {}).get("n", 0))
    if n < 0:
        raise ValueError("current n must be non-negative")
    delta = float(observation["delta_f1"])
    fp_rate = float(observation["fp_rate"])
    cost = float(observation["cost_ms"])
    prior = float((current or {}).get("prior_mean", 0.0))
    old_delta = float((current or {}).get("delta_f1", prior))
    old_fp = float((current or {}).get("fp_rate", 0.0))
    old_cost = float((current or {}).get("avg_cost_ms", cost))
    next_n = n + 1
    return {"n": next_n, "k": float((current or {}).get("k", 0.0)) + float(observation.get("k", 0.0)),
            "delta_f1": smoothed_mean(next_n, (n * old_delta + delta) / next_n, prior, prior_strength),
            "fp_rate": (n * old_fp + fp_rate) / next_n,
            "avg_cost_ms": (n * old_cost + cost) / next_n,
            "source": "val_calibration" if split.lower() in {"val", "validation", "calibration"} else "observed"}
