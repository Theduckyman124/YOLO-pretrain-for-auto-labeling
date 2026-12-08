"""Orchestrator routing policy using risk bucket, MemoryStat & budgets (A3-04, AC05)."""
from __future__ import annotations

import hashlib
import uuid
from collections.abc import Sequence
from dataclasses import dataclass

from app.db.models import MemoryStat

REPAIR_ACTIONS = ("SAHI", "DINO")


@dataclass(frozen=True)
class RoutingDecision:
    action: str  # SAHI | DINO | REVIEW | STOP
    utility_score: float | None
    reason: str
    tool_status: str = "ok"  # ok | budget_exceeded | skipped


def should_audit_low_risk(
    image_id: uuid.UUID,
    audit_seed: int,
    audit_ratio: float,
) -> bool:
    """Deterministic audit sampler for LOW_RISK images controlled by audit_seed (AC05)."""
    if audit_ratio <= 0.0:
        return False
    if audit_ratio >= 1.0:
        return True
    digest = hashlib.sha256(f"{audit_seed}:{image_id}".encode()).digest()
    unit_value = int.from_bytes(digest[:8], "big") / float(1 << 64)
    return unit_value < audit_ratio


def compute_action_utility(stat: MemoryStat) -> float:
    """Expected utility balancing delta_f1 gain against FP rate and latency cost.

    Calibrated so on cold-start priors:
      - SMALL_DENSE       -> prefers SAHI
      - MISSING_SUSPECTED -> prefers DINO
      - AMBIGUOUS         -> prefers REVIEW
      - LOW_RISK          -> STOP
    """
    cost_sec = max(0.0, float(stat.avg_cost_ms)) / 1000.0
    return round(float(stat.delta_f1) - 0.4 * float(stat.fp_rate) - 0.005 * cost_sec, 6)


def choose_next_action(
    risk_bucket: str,
    memory_stats: Sequence[MemoryStat],
    *,
    tried_actions: set[str],
    actions_used: int,
    max_actions: int,
    budget_used_ms: int,
    budget_ms: int,
) -> RoutingDecision:
    """Select next action (SAHI / DINO / REVIEW / STOP) within budget constraints."""
    if risk_bucket == "LOW_RISK":
        return RoutingDecision(
            action="STOP",
            utility_score=0.0,
            reason="LOW_RISK image kept at baseline v0 without extra repair.",
        )

    if actions_used >= max_actions:
        return RoutingDecision(
            action="REVIEW",
            utility_score=0.0,
            reason=f"max_actions limit reached ({actions_used}/{max_actions}); routing to review.",
            tool_status="budget_exceeded",
        )

    remaining_ms = budget_ms - budget_used_ms
    if budget_ms > 0 and remaining_ms <= 0:
        return RoutingDecision(
            action="REVIEW",
            utility_score=0.0,
            reason=(
                f"budget_ms limit reached ({budget_used_ms}/{budget_ms} ms); "
                "routing to review."
            ),
            tool_status="budget_exceeded",
        )

    stats_by_action = {
        s.action: s for s in memory_stats if s.risk_bucket == risk_bucket
    }

    candidates: list[tuple[float, str, str]] = []
    for action in REPAIR_ACTIONS:
        if action in tried_actions:
            continue
        stat = stats_by_action.get(action)
        if stat is None:
            utility = 0.01
            source = "default_fallback"
            est_cost = 0.0
        else:
            utility = compute_action_utility(stat)
            source = stat.stat_source
            est_cost = float(stat.avg_cost_ms)

        # Skip tools whose expected latency exceeds remaining budget
        if budget_ms > 0 and est_cost > remaining_ms:
            continue
        candidates.append((utility, action, f"{source}, est_cost={est_cost:.0f}ms"))

    if not candidates:
        return RoutingDecision(
            action="REVIEW",
            utility_score=0.0,
            reason=(
                f"No eligible repair tools left for {risk_bucket} within remaining "
                f"budget ({remaining_ms} ms); routing to REVIEW_REQUIRED."
            ),
            tool_status="skipped",
        )

    # Sort descending by utility score; tie-break prefers SAHI for SMALL_DENSE, DINO for MISSING
    def _tie_key(item: tuple[float, str, str]) -> tuple[float, int]:
        util, act, _ = item
        bonus = 1 if (risk_bucket == "SMALL_DENSE" and act == "SAHI") or (
            risk_bucket == "MISSING_SUSPECTED" and act == "DINO"
        ) else 0
        return (util, bonus)

    best_utility, best_action, meta = max(candidates, key=_tie_key)

    review_stat = stats_by_action.get("REVIEW")
    review_utility = compute_action_utility(review_stat) if review_stat is not None else 0.0

    # If risk is AMBIGUOUS and REVIEW has strictly higher utility than repair tools
    if risk_bucket == "AMBIGUOUS" and review_utility > best_utility:
        return RoutingDecision(
            action="REVIEW",
            utility_score=review_utility,
            reason=(
                f"AMBIGUOUS image: REVIEW utility ({review_utility:.4f}) > "
                f"{best_action} ({best_utility:.4f})."
            ),
        )

    return RoutingDecision(
        action=best_action,
        utility_score=best_utility,
        reason=(
            f"Selected {best_action} for {risk_bucket} "
            f"(utility={best_utility:.4f}, {meta})."
        ),
    )
