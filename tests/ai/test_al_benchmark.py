import csv
import json
import statistics
import subprocess
import sys
from copy import deepcopy

import pytest

from ai_engine.active_learning.benchmark import (
    MissingGroundTruthError,
    freeze_benchmark,
    run_benchmark,
)
from ai_engine.active_learning.trainer import selection_metrics


def test_expected_metrics_and_na():
    assert selection_metrics(["a", "b"], {"a": 1, "b": 0, "c": 1})["yield@B"] == 0.5
    assert selection_metrics(["a", "b"], {"a": 1, "b": 0, "c": 1})["recall@B"] == 0.5
    assert selection_metrics([], {"a": 0})["yield@B"] == "N/A"
    assert selection_metrics(["a"], {"a": 0})["recall@B"] == "N/A"


def test_frozen_offline_comparison_reproducible_with_csv(al_test_pool, tmp_path):
    before = deepcopy(al_test_pool)
    manifest = freeze_benchmark(al_test_pool, budget_b=4, dataset_kind="synthetic")
    result = run_benchmark(al_test_pool, manifest=manifest, output_dir=tmp_path)
    assert result == run_benchmark(list(reversed(al_test_pool)), manifest=manifest)
    assert al_test_pool == before
    summary = result["summary"]
    random_runs = [r for r in summary["results"] if r["method"] == "random"]
    assert len(random_runs) == 5
    assert all(r["selected_count"] == 4 for r in summary["results"])
    yields = [r["yield@B"] for r in random_runs]
    assert summary["random_summary"]["yield@B"] == {
        "mean": statistics.mean(yields),
        "std": statistics.pstdev(yields),
    }
    with (tmp_path / "raw.csv").open() as stream:
        raw = list(csv.DictReader(stream))
    assert len(raw) == 6 * len(al_test_pool)
    assert json.loads((tmp_path / "manifest.json").read_text()) == manifest
    assert summary["dataset_kind"] == "synthetic"
    assert summary["review_time_ms"] == "N/A"


def test_changed_data_or_config_rejected(al_test_pool):
    manifest = freeze_benchmark(al_test_pool)
    al_test_pool[0]["v0"]["boxes"][0]["confidence"] = 0.5
    with pytest.raises(ValueError, match="manifest mismatch"):
        run_benchmark(al_test_pool, manifest=manifest)


def test_missing_gt_and_derived_y(al_test_pool):
    al_test_pool[0]["y"] = 1
    with pytest.raises(ValueError, match="supplied y"):
        freeze_benchmark(al_test_pool)
    del al_test_pool[0]["verified"]
    with pytest.raises(MissingGroundTruthError, match="Chưa kiểm tra"):
        freeze_benchmark(al_test_pool)


def test_learned_model_and_held_out_leakage(al_test_pool, al_trained):
    model = al_trained["artifact"]
    manifest = freeze_benchmark(al_test_pool, model=model, budget_b=4)
    summary = run_benchmark(al_test_pool, manifest=manifest, model=model)["summary"]
    assert summary["learned_status"] == "evaluated"
    assert len(summary["results"]) == 7
    al_test_pool[0]["source_group"] = model["train_manifest"]["rows"][0]["source_group"]
    with pytest.raises(ValueError, match="test leakage"):
        freeze_benchmark(al_test_pool, model=model)


@pytest.mark.parametrize("budget", [0, 10])
def test_empty_test_pool_na(budget):
    manifest = freeze_benchmark([], budget_b=budget)
    result = run_benchmark([], manifest=manifest)
    assert all(r["yield@B"] == r["recall@B"] == "N/A" for r in result["summary"]["results"])


def test_cli_freeze_then_run(al_test_pool, tmp_path):
    source, manifest, output = tmp_path / "input.json", tmp_path / "frozen.json", tmp_path / "out"
    source.write_text(json.dumps(al_test_pool))
    command = [sys.executable, "-m", "ai_engine.active_learning.benchmark"]
    frozen = subprocess.run(
        command
        + [
            "freeze",
            "--input",
            str(source),
            "--manifest",
            str(manifest),
            "--budget",
            "4",
            "--synthetic",
        ],
        capture_output=True,
        text=True,
    )
    assert frozen.returncode == 0, frozen.stderr
    run = subprocess.run(
        command
        + ["run", "--input", str(source), "--manifest", str(manifest), "--output", str(output)],
        capture_output=True,
        text=True,
    )
    assert run.returncode == 0, run.stderr
    assert json.loads(run.stdout)["dataset_kind"] == "synthetic"
    assert (output / "raw.csv").is_file()
