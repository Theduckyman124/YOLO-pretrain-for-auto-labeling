"""Offline comparison on a frozen test manifest; never use the live-pool filter.

CLI: python -m ai_engine.active_learning.benchmark {freeze,run} --help
"""

import argparse
import csv
import json
import random
import re
import statistics
import sys
from copy import deepcopy
from pathlib import Path

from .config import LABEL_RULE_VERSION, ALConfig, canonical_json, content_hash
from .error_labeler import compute_error_label
from .features import extract_v0_features
from .heuristic_scorer import score_heuristic
from .sampler import identifier, rank_and_audit, validate_budget_seed
from .trainer import load_model, score_with_model, selection_metrics, validate_model

# Explicit development defaults pending T01; recorded in every frozen manifest.
DEFAULT_RANDOM_SEEDS = (24, 42, 101, 202, 303)


class MissingGroundTruthError(ValueError):
    pass


def _prepare(records, config):
    rows, seen_ids, seen_hashes, seen_v0 = [], set(), set(), set()
    for original in records:
        row = deepcopy(original)
        if str(row.get("split", "")).lower() != "test":
            raise ValueError("offline benchmark requires the frozen test split")
        for key in ("image_id", "v0_id", "source_group"):
            row[key] = identifier(row.get(key))
        verified = row.get("verified")
        if (
            not isinstance(verified, dict)
            or verified.get("status") != "VERIFIED"
            or verified.get("complete") is not True
        ):
            raise MissingGroundTruthError(
                "Chưa kiểm tra (thiếu dữ liệu GT thật đã VERIFIED toàn ảnh)"
            )
        row["verified_version_id"] = identifier(row.get("verified_version_id"))
        v0 = row.get("v0")
        if not isinstance(v0, dict) or "boxes" not in v0 or "boxes" not in verified:
            raise ValueError("explicit v0 and VERIFIED box lists are required")
        for version, expected in ((v0, row["v0_id"]), (verified, row["verified_version_id"])):
            if identifier(version.get("id")) != expected:
                raise ValueError("annotation version ID mismatch")
            if (
                version.get("image_id") is not None
                and identifier(version["image_id"]) != row["image_id"]
            ):
                raise ValueError("annotation belongs to another image")
        if verified.get("v0_id") is not None and identifier(verified["v0_id"]) != row["v0_id"]:
            raise ValueError("VERIFIED v0 lineage mismatch")
        sha = row.get("sha256", "")
        if not isinstance(sha, str) or not re.fullmatch(r"[0-9a-fA-F]{64}", sha):
            raise ValueError("sha256 is required in test manifest")
        row["sha256"] = sha.lower()
        if row["image_id"] in seen_ids or row["sha256"] in seen_hashes or row["v0_id"] in seen_v0:
            raise ValueError("duplicate test image, content hash or v0 ID")
        seen_ids.add(row["image_id"])
        seen_hashes.add(row["sha256"])
        seen_v0.add(row["v0_id"])
        if not row.get("class_map"):
            raise ValueError("class_map is required for benchmark reproducibility")
        features = extract_v0_features(v0, class_map=row["class_map"], config=config)
        label = compute_error_label(
            v0["boxes"],
            verified["boxes"],
            verified_status="VERIFIED",
            complete=True,
            iou_threshold=config.match_iou_threshold,
            v0_id=row["v0_id"],
            verified_version_id=row["verified_version_id"],
        )
        # Verify reviewed boxes are in image bounds and the configured class map.
        gt_features = extract_v0_features(
            {
                "boxes": verified["boxes"],
                "width": v0.get("width", v0.get("image_width")),
                "height": v0.get("height", v0.get("image_height")),
            },
            class_map=row["class_map"],
            config=config,
        )
        if (
            gt_features["invalid_box_count"]
            or "image_dimensions" in gt_features["missing_signal_reasons"]
        ):
            raise ValueError("invalid VERIFIED bounds, dimensions or class map")
        if "y" in row and (type(row["y"]) is not int or row["y"] != label["y"]):
            raise ValueError("supplied y disagrees with v0/VERIFIED error label")
        rows.append(
            {
                "image_id": row["image_id"],
                "v0_id": row["v0_id"],
                "verified_version_id": row["verified_version_id"],
                "source_group": row["source_group"],
                "sha256": row["sha256"],
                "v0_hash": content_hash(v0),
                "verified_hash": content_hash(verified),
                "class_map_hash": content_hash(row["class_map"]),
                "features": features,
                "y": label["y"],
                "label_rule_version": LABEL_RULE_VERSION,
            }
        )
    return sorted(rows, key=lambda row: row["image_id"])


def freeze_benchmark(
    records,
    *,
    budget_b=10,
    seed=24,
    random_seeds=DEFAULT_RANDOM_SEEDS,
    config=None,
    model=None,
    dataset_kind="real",
):
    """Freeze data, label rule, configuration, model and sampling settings before evaluation."""
    config = config or ALConfig()
    validate_budget_seed(budget_b, seed)
    if (
        len(random_seeds) != 5
        or any(type(s) is not int for s in random_seeds)
        or len(set(random_seeds)) != 5
    ):
        raise ValueError("random benchmark requires exactly five distinct integer seeds")
    if dataset_kind not in {"real", "synthetic"}:
        raise ValueError("dataset_kind must be real or synthetic")
    if model is not None and validate_model(model).config_hash != config.config_hash:
        raise ValueError("benchmark model/config mismatch")
    rows = _prepare(records, config)
    if model is not None:
        # Held-out test must not overlap either snapshot used to choose this model.
        learned = model["train_manifest"]["rows"] + model["cal_manifest"]["rows"]
        for key in ("image_id", "v0_id", "sha256", "source_group"):
            if {row[key] for row in rows} & {row[key] for row in learned}:
                raise ValueError(f"test leakage: overlaps learned {key}")
    manifest = {
        "format": "m24-al-benchmark-v1",
        "dataset_kind": dataset_kind,
        "budget_b": budget_b,
        "seed": seed,
        "random_seeds": list(random_seeds),
        "config": config.to_dict(),
        "config_hash": config.config_hash,
        "model_hash": content_hash(model) if model is not None else None,
        "label_rule_version": LABEL_RULE_VERSION,
        "images": rows,
    }
    manifest["manifest_hash"] = content_hash(manifest)
    return manifest


def run_benchmark(records, *, manifest, model=None, output_dir=None):
    """Evaluate only after verifying the supplied frozen manifest matches every input."""
    actual = freeze_benchmark(
        records,
        budget_b=manifest["budget_b"],
        seed=manifest["seed"],
        random_seeds=manifest["random_seeds"],
        config=ALConfig(**manifest["config"]),
        model=model,
        dataset_kind=manifest["dataset_kind"],
    )
    if actual != manifest:
        raise ValueError("frozen manifest mismatch; data/config/model changed")
    rows = actual["images"]
    budget, seed = actual["budget_b"], actual["seed"]
    labels = {row["image_id"]: row["y"] for row in rows}
    raw_rows, results = [], []

    def record(method, run_seed, selections, scores):
        selected = {row["image_id"]: row for row in selections}
        metrics = selection_metrics(list(selected), labels)
        results.append({"method": method, "seed": run_seed, **metrics})
        for row in rows:
            selection = selected.get(row["image_id"], {})
            raw_rows.append(
                {
                    "method": method,
                    "seed": run_seed,
                    "image_id": row["image_id"],
                    "v0_id": row["v0_id"],
                    "verified_version_id": row["verified_version_id"],
                    "y": row["y"],
                    "score": scores.get(row["image_id"], ""),
                    "selected": int(bool(selection)),
                    "rank": selection.get("rank", ""),
                    "selection_source": selection.get("selection_source", ""),
                }
            )

    for run_seed in actual["random_seeds"]:
        sample = random.Random(run_seed).sample(rows, min(max(budget, 0), len(rows)))
        record(
            "random",
            run_seed,
            [
                {**row, "rank": index, "selection_source": "random"}
                for index, row in enumerate(sample, 1)
            ],
            {},
        )
    heuristic_scores = {row["image_id"]: score_heuristic(row["features"])["score"] for row in rows}
    pool = [{"image_id": image_id, "score": score} for image_id, score in heuristic_scores.items()]
    record("heuristic_audit", seed, rank_and_audit(pool, budget, seed), heuristic_scores)
    if model is not None:
        learned_scores = {
            row["image_id"]: score_with_model(row["features"], model)["score"] for row in rows
        }
        pool = [
            {"image_id": image_id, "score": score} for image_id, score in learned_scores.items()
        ]
        record("learned_audit", seed, rank_and_audit(pool, budget, seed), learned_scores)
    aggregate = {}
    for key in ("yield@B", "recall@B"):
        values = [r[key] for r in results if r["method"] == "random"]
        aggregate[key] = (
            {"mean": statistics.mean(values), "std": statistics.pstdev(values)}
            if all(v != "N/A" for v in values)
            else {"mean": "N/A", "std": "N/A"}
        )
    summary = {
        "dataset_kind": actual["dataset_kind"],
        "manifest_hash": actual["manifest_hash"],
        "budget_b": budget,
        "pool_count": len(rows),
        "results": results,
        "random_summary": aggregate,
        "std_definition": "population (ddof=0)",
        "learned_status": "evaluated"
        if model is not None
        else "Chưa kích hoạt model mới — giữ Heuristic v0",
        "review_time_ms": "N/A",
    }
    if output_dir is not None:
        output = Path(output_dir)
        output.mkdir(parents=True, exist_ok=True)
        (output / "manifest.json").write_text(canonical_json(actual) + "\n", encoding="utf-8")
        (output / "summary.json").write_text(
            json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        columns = [
            "method",
            "seed",
            "image_id",
            "v0_id",
            "verified_version_id",
            "y",
            "score",
            "selected",
            "rank",
            "selection_source",
        ]
        with (output / "raw.csv").open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=columns)
            writer.writeheader()
            writer.writerows(raw_rows)
    return {"summary": summary, "raw_rows": raw_rows, "manifest": actual}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    freeze = commands.add_parser("freeze", help="Freeze data and evaluation settings")
    run = commands.add_parser("run", help="Evaluate using only the frozen settings")
    for command in (freeze, run):
        command.add_argument(
            "--input", required=True, help="JSON list of frozen test v0/VERIFIED records"
        )
        command.add_argument(
            "--manifest", required=True, help="Manifest output (freeze) or input (run)"
        )
        command.add_argument("--model", help="Gate-passed Critic JSON artifact")
        command.add_argument("--model-hash", help="SHA-256 from the model registry")
    run.add_argument("--output", required=True, help="Directory for manifest, raw CSV and summary")
    freeze.add_argument("--budget", type=int, default=10)
    freeze.add_argument("--seed", type=int, default=24)
    freeze.add_argument("--random-seeds", type=int, nargs=5, default=DEFAULT_RANDOM_SEEDS)
    freeze.add_argument("--config", help="Frozen ALConfig JSON")
    freeze.add_argument(
        "--synthetic", action="store_true", help="Label fixture outputs as synthetic"
    )
    args = parser.parse_args()
    try:
        records = json.loads(Path(args.input).read_text(encoding="utf-8"))
        if bool(args.model) != bool(args.model_hash):
            raise ValueError("--model and --model-hash must be supplied together")
        model = load_model(args.model, expected_hash=args.model_hash) if args.model else None
        if args.command == "freeze":
            config = (
                ALConfig(**json.loads(Path(args.config).read_text())) if args.config else ALConfig()
            )
            manifest = freeze_benchmark(
                records,
                budget_b=args.budget,
                seed=args.seed,
                random_seeds=args.random_seeds,
                config=config,
                model=model,
                dataset_kind="synthetic" if args.synthetic else "real",
            )
            Path(args.manifest).write_text(canonical_json(manifest) + "\n", encoding="utf-8")
            print(
                json.dumps(
                    {"manifest_hash": manifest["manifest_hash"], "images": len(manifest["images"])}
                )
            )
        else:
            manifest = json.loads(Path(args.manifest).read_text(encoding="utf-8"))
            result = run_benchmark(records, manifest=manifest, model=model, output_dir=args.output)
            print(json.dumps(result["summary"], ensure_ascii=False, indent=2))
    except (ValueError, OSError, KeyError, TypeError) as exc:
        print(f"Benchmark unavailable: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
