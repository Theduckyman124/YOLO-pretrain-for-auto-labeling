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
