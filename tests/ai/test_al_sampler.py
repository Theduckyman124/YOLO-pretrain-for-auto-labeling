import random
from copy import deepcopy

import pytest

from ai_engine.active_learning import select_round_images


def pool(count=50):
    return [
        {"image_id": f"{i:03d}", "v0_id": f"v0-{i}", "split": "train", "score": 100 - i}
        for i in range(count)
    ]


@pytest.mark.parametrize(
    "n,b,k,audit",
    [
        (50, 10, 10, 2),
        (0, 10, 0, 0),
        (50, 0, 0, 0),
        (50, -1, 0, 0),
        (50, 1, 1, 0),
        (3, 9, 3, 1),
        (2, 2, 2, 1),
    ],
)
def test_budget_edges(n, b, k, audit):
    selected = select_round_images(pool(n), b, 24)["selections"]
    assert len(selected) == len({r["image_id"] for r in selected}) == k
    assert sum(r["selection_source"] == "audit" for r in selected) == audit
    assert [r["rank"] for r in selected] == list(range(1, k + 1))


def test_reproducible_after_pool_permutation_and_seed_changes_audit():
    rows = pool()
    original = deepcopy(rows)
    first = select_round_images(rows, 10, 24)
    random.Random(1).shuffle(rows)
    assert select_round_images(rows, 10, 24) == first
    other = select_round_images(rows, 10, 101)["selections"]
    assert first["selections"][:8] == other[:8]
    assert first["selections"][8:] != other[8:]
    assert sorted(rows, key=lambda r: r["image_id"]) == original


def test_eligibility_snapshot_duplicates_and_tie_break():
    rows = pool(6)
    rows[0]["split"] = "test"
    rows[1]["status"] = "VERIFIED"
    rows[2]["review_status"] = "PENDING"
    rows[3]["v0_id"] = None
    rows[4]["score"] = rows[5]["score"] = 50
    result = select_round_images(rows + [deepcopy(rows[4])], 1, 24)
    assert result["selections"][0]["image_id"] == "004"
    counts = result["pool_manifest"]["excluded_counts"]
    assert all(
        counts[k] == 1 for k in ("test", "verified", "open_review", "invalid_v0", "duplicate")
    )
    assert result["pool_manifest"]["N"] == 2


def test_conflicting_duplicate_and_invalid_score():
    rows = pool(1)
    with pytest.raises(ValueError, match="conflicting"):
        select_round_images(rows + [{**rows[0], "score": 1}], 1, 0)
    rows[0]["score"] = float("nan")
    assert not select_round_images(rows, 1, 0)["selections"]
    with pytest.raises(ValueError, match="integers"):
        select_round_images([], True, 0)
