# M24 AI Benchmark

## Checkpoint received

| Field | Value |
|---|---|
| File | `best-mvp.pt` (local workspace artifact; do not commit the binary) |
| SHA-256 | `d39aa60491eccca21bd45b5505fa9ee867fc724c25c8608fa062239fa312de4e` |
| Size | 5,438,469 bytes |
| Model family/config in checkpoint metadata | YOLO26n (`yolo26n.yaml`) |
| Class names in checkpoint metadata | bike, bus, car, motor, person, rider, traffic light, traffic sign, train, truck |
| Validation split / image count | Not available in this checkout |
| Precision / Recall / F1 / mAP | Not measured here |

The checkpoint metadata was inspected from the PyTorch archive without loading
its pickle payload. Its inference smoke test could not run in this environment:
the installed Ultralytics package is 8.0.0 and rejects the checkpoint while
loading it under the installed PyTorch serialization defaults. The runtime
requirement for the AI package was raised to Ultralytics 8.4 or newer; a real
inference result still needs to be recorded after installing a compatible
runtime. Ultralytics' current documentation lists YOLO26 as a supported model
family ([YOLO26 model documentation](https://docs.ultralytics.com/models/yolo26/)).

## Dataset and evaluation status

The 1,000-image BDD100K dataset, GT annotations, source/sequence metadata, and
frozen shared `contracts/` are not present in this checkout. Therefore there
is no valid dataset manifest, trained split report, benchmark, or CVAT/Backend
E2E result to report yet. Do not treat the synthetic unit fixtures as BDD100K
or benchmark evidence.

Run dataset validation and source-aware conversion once data and class map are
available:

```bash
python -m training.validate_dataset --images <images-dir> --annotations <coco.json> --class-map <class_map.json> --output dataset_validation.json
python -m training.prepare_dataset --images <images-dir> --annotations <coco.json> --class-map <class_map.json> --output <prepared-dir> --expected-images 1000 --seed 24
```

The converter requires source/video/sequence metadata and fails if it is
missing; it excludes duplicate images and refuses corrupt or invalid inputs.
After confirming a compatible Ultralytics runtime and valid labels, run:

```bash
python training/evaluate_checkpoint.py --checkpoint best-mvp.pt --data <prepared-dir>/data.yaml --split val --output docs/benchmark-val.json
```

Keep `split=test` held out from calibration and Memory updates. Record actual
validation output here only after the command succeeds against real GT.

## v2 Active Learning — 2026-12-09

The six agent-1 modules (T02/T03/T04/T10/T13/T14) are implemented in
`ai_engine/active_learning/`. See its `README.md` for Python interfaces and the
backend handoff. The v1 dataset paragraph above records the earlier assessment;
v1 contracts now exist, but the shared **v2 T01** Active Learning contract is
still absent from this checkout.

**Real frozen-test benchmark: Chưa kiểm tra (thiếu dữ liệu GT thật).** There is
no claim of improved BDD100K accuracy, active production-model activation, or
measured reviewer time. A backend CriticVersion registry and approved T01
configuration are still needed for integrated acceptance.

### Synthetic execution evidence

Executed a deliberately simple synthetic demonstration with Python **3.13.5**,
scikit-learn **1.7.2**, NumPy **2.3.1**. Generated 100 train and 30 cal records
with distinct image hashes/source groups, recomputed y from v0/VERIFIED pairs,
trained with B=6/seed=24, saved JSON weights and loaded them by SHA-256 for the
benchmark CLI. These synthetic hashes are identifiers, not hashes of real images.
The project targets Python 3.12; that interpreter was not exercised here.

Both candidate and heuristic scored cal PR-AUC=1.0 and yield@6=1.0; the candidate
passed the gate on this synthetic input. PR-AUC is trapezoidal precision-recall
area, not average precision. The training function left `active_version` at
`heuristic_v0`; activation remains a backend operation.

The frozen test fixture is `tests/fixtures/al_benchmark_synthetic.json`: 12
synthetic records, six error images, B=6. Results below are software execution
evidence only, not real-dataset performance:

| Method | Seed | Errors selected / K | yield@6 | recall@6 |
|---|---:|---:|---:|---:|
| Random | 24 | 4 / 6 | 0.666667 | 0.666667 |
| Random | 42 | 3 / 6 | 0.500000 | 0.500000 |
| Random | 101 | 4 / 6 | 0.666667 | 0.666667 |
| Random | 202 | 4 / 6 | 0.666667 | 0.666667 |
| Random | 303 | 3 / 6 | 0.500000 | 0.500000 |
| Random mean ± population std | — | — | 0.600000 ± 0.081650 | 0.600000 ± 0.081650 |
| Heuristic + audit | 24 | 5 / 6 | 0.833333 | 0.833333 |
| Learned + audit | 24 | 5 / 6 | 0.833333 | 0.833333 |

Review time: **N/A**. Seeds `(24,42,101,202,303)` are recorded development defaults
pending T01 approval. Heuristic and learned selection each used five top images
and one audit image, with the same pool, labels, B and seed.

Execution artifacts (temporary workspace evidence):

- Driver and generated train/cal inputs: `/tmp/m24-al-checks-20261209/run_synthetic.py`, `feedback.json`.
- Training result: `/tmp/m24-al-checks-20261209/training-result.json`.
- Model: `/tmp/m24-al-checks-20261209/models/logistic_62b9418fe587df51.json`.
- Artifact SHA-256: `d8fd448c20baf4bb0e7d24aa5d02b37395f29f9b027694f9d5e6c3f624cbc796`.
- Benchmark: `/tmp/m24-al-checks-20261209/benchmark/{manifest.json,summary.json,raw.csv}`.
- Frozen manifest SHA-256: `95de8ddd4980402ba52f3b518d965ae1f84de2ede9a61675b7a9c0a777d8acad`.

The actual execution command was:

```bash
PYTHONPATH=. python /tmp/m24-al-checks-20261209/run_synthetic.py
```

The driver called `train_critic(...)` and then the following CLI operations;
these can also be run directly while the temporary model is present:

```bash
python -m ai_engine.active_learning.benchmark freeze \
  --input tests/fixtures/al_benchmark_synthetic.json \
  --manifest /tmp/m24-al-checks-20261209/frozen.json \
  --budget 6 --seed 24 --synthetic \
  --model /tmp/m24-al-checks-20261209/models/logistic_62b9418fe587df51.json \
  --model-hash d8fd448c20baf4bb0e7d24aa5d02b37395f29f9b027694f9d5e6c3f624cbc796
python -m ai_engine.active_learning.benchmark run \
  --input tests/fixtures/al_benchmark_synthetic.json \
  --manifest /tmp/m24-al-checks-20261209/frozen.json \
  --output /tmp/m24-al-checks-20261209/benchmark \
  --model /tmp/m24-al-checks-20261209/models/logistic_62b9418fe587df51.json \
  --model-hash d8fd448c20baf4bb0e7d24aa5d02b37395f29f9b027694f9d5e6c3f624cbc796
```

The checked-in fixture and package README also support running the random and
heuristic comparison without a model. A production run must use real immutable
annotations, real upload hashes, approved split/group metadata and the registry's
active gate-passed model. `freeze` locks all settings; `run` accepts no budget,
seed or configuration overrides and rejects any data/config/model change.
