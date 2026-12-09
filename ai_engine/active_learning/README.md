# Active Learning AI — agent-1

Implements T02, T03, T04, T10, T13 and T14 as independent Python functions.
The algorithms use no database, repair model, network service or mutable global model.
The backend owns review reservations, lineage validation, transactions, feedback
supersession, the active-model pointer and rollback audit logs.

The shared T01 Active Learning contract is not present in this checkout. The
interfaces below are the concrete AI handoff based on `v2/plan.md` and `docs2/`;
they need mapping to the Integration Owner's eventual contract. Default thresholds
follow the specification; default B=10 and seeds are explicit development choices,
not a claim that AL-M0 was approved.

## Configuration and v0 features (T02–T03)

```python
from ai_engine.active_learning import ALConfig, extract_v0_features, score_heuristic

config = ALConfig()  # confidence .45, small area .01, density 15, duplicate IoU .7, match IoU .5
v0 = {
    'id': 'version-0', 'version_tag': 'v0', 'width': 100, 'height': 100,
    'boxes': [{'id': 'box-1', 'class_id': 0, 'xyxy': [0, 0, 5, 5], 'confidence': .4}],
}
features = extract_v0_features(v0, class_map={'0': 'car'}, config=config)
scored = score_heuristic(features, config=config)
assert scored['score'] == 45  # L + M
```

`extract_v0_features` accepts `xyxy` or `x1/y1/x2/y2` box coordinates and
`width/height` or `image_width/image_height`. Explicit dimension arguments override
metadata. A supplied version marker must identify baseline v0. It does not mutate
any input. Passing `None` or missing `boxes` produces missing-signal metadata;
passing `boxes=[]` is a confirmed empty detection (E=1).

The output contains `feature_version`, `config_hash`, the full `config`, five
binary `flags`, six required numeric features, `valid_box_count`, `small_box_count`,
`missing_signals` and `missing_signal_reasons`.

- `num_boxes` includes malformed input records; invalid boxes contribute to Q.
- `conf_min/mean` use all finite confidence values in [0,1], independently of
  geometry/class validity. Missing or invalid confidence is explicitly flagged.
- `small_box_ratio` is the count of geometrically valid small boxes divided by
  all input boxes. It is `None` when image dimensions or boxes are unavailable.
- Duplicate pairs require valid same-class boxes, with IoU >= configured threshold.
- Missing confidence statistics are `None`, including confirmed empty images.
  Empty images do not invent a missing-confidence warning.
- `score_heuristic` verifies feature/config versions and calculates
  `min(100,30E+25L+20M+15D+10Q)`. Missing signals add a visible reason; the numeric
  result is a partial ranking score, never evidence that an image is correct.

## Selecting review images (T04)

```python
from ai_engine.active_learning import select_round_images

result = select_round_images([
    {'image_id': 'image-1', 'v0_id': 'version-0', 'split': 'train',
     'status': 'PROVISIONAL', **scored},
], budget_b=10, seed=24)
selections, manifest = result['selections'], result['pool_manifest']
```

Rows require `image_id`, `v0_id`, `split`, and a finite `score` in [0,100].
Include the uploaded image `sha256` for a complete snapshot. UUID strings are the
recommended identifiers; integer IDs are converted to strings and tie ordering
is lexicographic. Supply `status`, `verified_version_id`/`verified`,
`review_status` or `has_open_review` to convey eligibility.

The live filter excludes test, VERIFIED and open PENDING/IN_REVIEW reviews,
missing/invalid v0 IDs, and invalid scores. Unknown splits are rejected.
Identical repeated image rows are deduplicated; conflicting repeats fail.
It chooses K=min(max(B,0),N); K=1 uses top priority, otherwise audit count is
max(1,K//5). Top and audit both have stable input order; audit uses a local seeded
RNG. The return contains ranked selections and a hashed manifest with exclusion
counts. Calling this function never reserves rows in PostgreSQL: the worker must
reserve/recheck selected IDs atomically to handle concurrent rounds.

`rank_and_audit` is an internal ranking primitive used for already validated
calibration/offline test pools. Live workers must use `select_round_images`.

## Labels from whole-image review (T10)

```python
from ai_engine.active_learning import compute_error_label

label = compute_error_label(
    v0['boxes'], [], verified_status='VERIFIED', complete=True,
    v0_id='version-0', verified_version_id='verified-1',
    iou_threshold=config.match_iou_threshold,
)
assert label['y'] == 1
```

Both lists must be explicit; empty lists are valid. Only exact status VERIFIED
and boolean `complete=True` are accepted. Matching is greedy by decreasing IoU,
then ascending `(v0_box_id, verified_box_id)`, same class only. Missing box IDs
use a deterministic input-index fallback; stable database IDs are recommended.
Duplicate IDs fail. Malformed v0 boxes remain unmatched; malformed VERIFIED boxes
are rejected. The backend must also validate image bounds, class map and that
reviewed versions belong to the same image/v0 lineage before calling this function.

Any unmatched box yields y=1; both lists empty yields y=0. Changes within the IoU
threshold remain y=0. Output includes matched pairs, unmatched IDs, missed/extra
counts, diagnostic class/location mismatch pairs, label rule version and matching
threshold. Diagnostic pairs are candidates, not mutually exclusive error counts.
Web review and CVAT import must call the same function after whole-image confirmation.

## Training, inference, artifacts (T13)

Each feedback row supplies:

```python
feedback = {
    'image_id': 'image-1', 'v0_id': 'version-0',
    'verified_version_id': 'verified-1',
    'source_group': 'scene-1', 'sha256': 'a' * 64,  # actual upload hash in production
    'split': 'train',  # cal or calibration for calibration rows
    'status': 'VERIFIED', 'complete': True, 'is_active': True,
    'y': label['y'], 'label_rule_version': label['label_rule_version'],
    'match_iou_threshold': label['match_iou_threshold'], 'features': features,
}
```

```python
from ai_engine.active_learning import train_critic, load_model, score_with_model

result = train_critic(train_rows, cal_rows, budget_b=10, seed=24,
                      config=config, active_model=None, output_dir='artifacts/critic')
if result['gate_passed']:
    candidate = load_model(result['artifact_path'], expected_hash=result['artifact_hash'])
    ranking = score_with_model(features, candidate)
```

Reject test/incorrect splits, inactive/incomplete reviews, incompatible feature
or label configuration, duplicate image/v0/hash identities, and overlapping
source groups before fitting. Data gates require train >=100 with >=20 per y
class; cal >=30 with >=5 per class. Insufficient data returns a rejection without
writing a model. Numeric nulls use zero plus explicit missing indicators.
`StandardScaler` and class-balanced Logistic Regression fit only train.

PR-AUC means the trapezoidal area from `precision_recall_curve`, not average
precision. Both candidate and active model use the same cal, B, seed and audit
policy. Both PR-AUC and yield@B must be >= the active model; undefined metrics,
nonconvergence or a failed metric gate cannot activate a candidate. The default
active scorer is heuristic_v0. A learned active model must have matching config.

Artifacts contain coefficients, scaler values, feature order, configuration,
snapshots, parent version, cal metrics and gate decision in JSON. Writes are
atomic. `artifact_hash` is SHA-256 of exact file bytes; loading requires that hash
and rejects a failed-gate artifact. Inference reproduces the sklearn ranking on
0–100 and includes signed standardized feature contributions as reasons.

`active_version` in the result always names the previous model. Even after a
passed gate, this module does not activate anything. The T12 worker must persist
its registry/audit transaction and update the pointer. On rollback it selects a
previous gate-passed artifact and loads it with the registry hash. Test-pool
isolation must be maintained across all model generations by the backend.

## Frozen offline benchmark (T14)

A test record contains `image_id`, `v0_id`, `verified_version_id`, `source_group`,
actual `sha256`, `split='test'`, `class_map`, a full `v0` mapping (including ID,
size and boxes), and a `verified` mapping (including ID, status, complete and
boxes). Benchmark recomputes y from these annotations; optional supplied y must
match. Missing whole-image GT is an error, never a zero-quality measurement.

Freeze before evaluation. The manifest locks annotations/features, IDs/hashes,
configuration, model hash, B, seed and five random seeds. Changing any of them
causes evaluation to fail. For learned models, overlap with train/cal identities,
hashes or source groups is rejected. Default random seeds are
`[24,42,101,202,303]`; agent-3 can supply the final T01 seeds at freeze time.

```bash
python -m ai_engine.active_learning.benchmark freeze \
  --input tests/fixtures/al_benchmark_synthetic.json \
  --manifest /tmp/m24-al-frozen.json --budget 6 --seed 24 --synthetic
python -m ai_engine.active_learning.benchmark run \
  --input tests/fixtures/al_benchmark_synthetic.json \
  --manifest /tmp/m24-al-frozen.json --output /tmp/m24-al-benchmark
```

Supply `--model path --model-hash sha256` to both commands for learned scoring.
A custom ALConfig JSON can be passed to freeze with `--config`. Python callers use
`freeze_benchmark(records, ...)` and `run_benchmark(records, manifest=..., ...)`.
Evaluation settings come from the frozen manifest.

Outputs: `manifest.json`, `summary.json` and `raw.csv` (every image/method/seed,
including unselected images). Summary includes five random runs and mean/std
(population, ddof=0), heuristic+audit and learned+audit when a gate-passed model
is provided. Zero denominators produce `N/A`. No review-time measurement is
fabricated. The checked-in fixture has synthetic annotations and synthetic image
hashes; it demonstrates software behavior and provides no BDD100K accuracy claim.

## Checks

```bash
python -m pytest tests/ai -q
python -m compileall -q ai_engine/active_learning
ruff check ai_engine/active_learning tests/ai/test_al*.py tests/ai/conftest.py \
  tests/ai/test_active_learning_features.py --select E,F,I,B,UP \
  --line-length 100 --target-version py312
```

Install runtime dependencies from `ai_engine/requirements.txt`; tests additionally
use pytest. The package imports without loading Ultralytics or scikit-learn;
scikit-learn is imported only for training/calibration metrics.
