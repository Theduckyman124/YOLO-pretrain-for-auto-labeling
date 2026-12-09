"""Deterministic review sampling; this module never calls repair tools or the DB."""

import random
from collections import Counter
from copy import deepcopy

from .config import content_hash
from .features import finite_number


def identifier(value):
    if isinstance(value, bool) or not isinstance(value, (str, int)) or not str(value).strip():
        raise ValueError("IDs must be nonempty strings or integers")
    return str(value)


def validate_budget_seed(budget_b, seed):
    if type(budget_b) is not int or type(seed) is not int:
        raise ValueError("budget_b and seed must be integers")


def rank_and_audit(pool, budget_b, seed):
    """Rank an already validated pool, including offline cal/test evaluation.

    This low-level helper does no eligibility filtering. Live workers must use
    select_round_images. Numeric IDs are canonicalized to strings (UUID order).
    """
    validate_budget_seed(budget_b, seed)
    rows, seen = [], set()
    for row in pool:
        image_id = identifier(row["image_id"])
        if image_id in seen:
            raise ValueError("duplicate image_id in ranking pool")
        seen.add(image_id)
        score = finite_number(row.get("score"))
        if score is None or not 0 <= score <= 100:
            raise ValueError("score must be finite and in [0, 100]")
        rows.append({**deepcopy(row), "image_id": image_id, "score": score})
    rows.sort(key=lambda row: (-row["score"], row["image_id"]))
    k = min(max(0, budget_b), len(rows))
    audit_count = max(1, k // 5) if k >= 2 else 0
    top_count = k - audit_count
    selected = [(row, "top") for row in rows[:top_count]]
    # Stable population order makes audit independent of incoming DB row order.
    remainder = sorted(rows[top_count:], key=lambda row: row["image_id"])
    selected += [(row, "audit") for row in random.Random(seed).sample(remainder, audit_count)]
    return [
        {**row, "rank": rank, "selection_source": source}
        for rank, (row, source) in enumerate(selected, 1)
    ]


def select_round_images(pool, budget_b, seed):
    """Filter the live pool and return immutable selections plus a hashed snapshot.

    A row supplies image_id, v0_id, split, score, optional sha256 and review
    metadata. Conflicting duplicates fail; identical duplicates are removed.
    Concurrent reservation of these IDs remains the backend transaction's job.
    """
    validate_budget_seed(budget_b, seed)
    excluded = Counter(
        {
            name: 0
            for name in (
                "test",
                "verified",
                "open_review",
                "invalid_v0",
                "duplicate",
                "invalid_score",
            )
        }
    )
    eligible, seen = [], {}
    for original in pool:
        row = deepcopy(original)
        split = str(row.get("split", "")).lower()
        if split == "test":
            excluded["test"] += 1
            continue
        if split not in {"train", "cal", "calibration", "val", "unassigned"}:
            raise ValueError("unknown or missing split in review pool")
        if (
            str(row.get("status", "")).upper() == "VERIFIED"
            or row.get("verified")
            or str(row.get("review_status", "")).upper() == "VERIFIED"
            or row.get("verified_version_id")
        ):
            excluded["verified"] += 1
            continue
        if (
            row.get("has_open_review")
            or str(row.get("review_status", "")).upper() in {"PENDING", "IN_REVIEW"}
            or str(row.get("status", "")).upper() == "IN_REVIEW"
        ):
            excluded["open_review"] += 1
            continue
        try:
            row["image_id"] = identifier(row.get("image_id"))
            row["v0_id"] = identifier(row.get("v0_id"))
        except ValueError:
            excluded["invalid_v0"] += 1
            continue
        if row.get("v0_valid") is False or row.get("is_baseline") is False:
            excluded["invalid_v0"] += 1
            continue
        score = finite_number(row.get("score"))
        if score is None or not 0 <= score <= 100:
            excluded["invalid_score"] += 1
            continue
        row["score"] = score
        if row["image_id"] in seen:
            if seen[row["image_id"]] != row:
                raise ValueError("conflicting duplicate image_id")
            excluded["duplicate"] += 1
            continue
        seen[row["image_id"]] = row
        eligible.append(row)
    eligible.sort(key=lambda row: row["image_id"])
    manifest = {
        "N": len(eligible),
        "B": budget_b,
        "seed": seed,
        "excluded_counts": dict(excluded),
        "images": [
            {key: row.get(key) for key in ("image_id", "v0_id", "sha256", "split", "score")}
            for row in eligible
        ],
    }
    manifest["manifest_hash"] = content_hash(manifest)
    return {"selections": rank_and_audit(eligible, budget_b, seed), "pool_manifest": manifest}
