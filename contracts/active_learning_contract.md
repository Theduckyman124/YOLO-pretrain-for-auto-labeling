# M24 v2 — Active Learning for Critic Contract (`T01` / Gate `AL-M0`)

> **Owner:** `agent-3` (Backend Dev & Integration Owner)  
> **Consumers:** `agent-1` (AI Engine — `ai_engine/active_learning/`), `agent-2` (Frontend — Vue 3 + TypeScript), `agent-3` (Backend — FastAPI + PostgreSQL 16)  
> **Status:** Locked for v2 (`T01` — `AL-M0`)  
> **Reference Specs:** `docs2/M24_Active_Learning_Dac_ta.docx`, `docs2/M24_Active_Learning_Phan_cong.xlsx`, `v2/plan.md`, `v2/v1-completed-handoff.md`, `contracts/api_contract.md`, `contracts/class_map.json`.

---

## 1. Non-Negotiable v2 Invariants

1. **v0 Immutability:** Baseline `annotation_versions` (`version_number = 0`, `is_baseline = true`) and its `boxes` remain 100% immutable via PostgreSQL triggers `trg_prevent_baseline_version_mutation` and `trg_prevent_baseline_box_mutation`.
2. **Ranking Score (NOT Calibrated Probability):** Critic score is always in `[0, 100]` and always carries `"score_type": "ranking_score"`. Neither Backend nor UI may label it as calibrated error probability.
3. **Strict `VERIFIED` Full-Image Rule (Web + CVAT):**
   - Only `complete = true` (Web UI) or `confirm_full_image = true` (CVAT COCO import) creates a `VERIFIED` `AnnotationVersion`, updates `learning_round_selections.review_status = 'VERIFIED'`, appends an active `critic_feedbacks` row (`y ∈ {0, 1}`), and updates v1 `memory_stats` (if `split != 'test'`).
   - Partial reviews (`complete = false`) or unconfirmed CVAT imports (`confirm_full_image = false`) create a `PROVISIONAL` draft only, NEVER set `VERIFIED`, NEVER create `critic_feedbacks`, and NEVER update `memory_stats`.
4. **Anti-Leakage Split Discipline:**
   - Splits are assigned by `source_group` (scene/sequence) with SHA-256 deduplication (`images.sha256`).
   - `split == 'test'` images are strictly excluded from Active Learning selection pools, `critic_feedbacks` training/calibration snapshots, threshold tuning, and `memory_stats` updates.
   - `train` and `calibration` (`cal`) snapshots must have disjoint `source_group` values.
5. **Isolation from `SAHI` / `DINO` Routing:**
   - Active Learning scoring and round selection (`POST /al/rounds`) operate exclusively on `v0` snapshots and **NEVER** invoke `SAHI` or `DINO` (verified by automated spy test asserting `0` calls).
6. **Backward Compatibility with v1:**
   - All 26 existing v1 endpoints, 10 v1 tables, `QualityStatus` (`PASS`/`NEEDS_REVIEW`/`FAIL`/`PENDING`), `MemoryStat`, and MinIO `storage_service` remain fully operational.

---

## 2. Initial Configuration & Deterministic `config_hash`

Defined canonically in [`contracts/active_learning_interface.py`](active_learning_interface.py):

| Parameter | Default Value | Description |
|---|---:|---|
| `config_version` | `al_cfg_v1` | Configuration schema tag |
| `feature_version` | `al_feat_v1` | Image-level v0 feature schema version |
| `label_rule_version` | `iou_greedy_0.5_v1` | 1-to-1 greedy same-class `IoU >= 0.5` error label rule |
| `score_type` | `ranking_score` | Mandatory non-probability label |
| `low_conf_threshold` | `0.45` | Flag `L`: any box with `confidence < 0.45` |
| `small_box_area_ratio` | `0.01` | Flag `M`: any box with `area / (W * H) < 0.01` |
| `dense_box_count` | `15` | Flag `D`: `num_boxes >= 15` |
| `duplicate_iou_threshold` | `0.70` | Flag `Q`: invalid box OR same-class pair `IoU >= 0.70` |
| `heuristic_weights` | `E:30, L:25, M:20, D:15, Q:10` | `S = min(100, 30E + 25L + 20M + 15D + 10Q)` |
| `default_budget_b` | `10` | Default per-round review budget `B` |
| `default_seed` | `42` | Default deterministic RNG seed for audit sampling |
| `audit_ratio` | `0.20` | If `K = min(B, N) >= 2`: `A = max(1, floor(0.2 * K))`; if `K == 1`: `A = 0` |
| `match_iou_threshold` | `0.50` | Greedy 1-to-1 IoU threshold between `v0` and `VERIFIED` |
| `min_train_total / per_class` | `100 / 20` | Data Gate minimum `VERIFIED` train samples & per-class count (`y=0`, `y=1`) |
| `min_cal_total / per_class` | `30 / 5` | Data Gate minimum `VERIFIED` calibration samples & per-class count |
| `benchmark_seeds` | `[7, 13, 21, 42, 99]` | 5 fixed seeds for offline random baseline (`mean ± std`) |

- **`config_hash`:** `sha256(json.dumps(config, sort_keys=True, separators=(",", ":"), ensure_ascii=True))` (64 hex chars).
- **`class_map`:** Strictly synced with [`contracts/class_map.json`](class_map.json) (`0: bike`..`9: truck`, 10 BDD100K classes).

---

## 3. Group Split & Manifest Convention (`train` / `calibration` / `test`)

- Every dataset image has `images.source_group` (e.g., BDD100K video/scene prefix or folder group), `images.sha256`, and `images.split ∈ {'train', 'val', 'calibration', 'test', 'unassigned'}`.
- **Note on `cal` alias:** The existing v1 PostgreSQL enum uses `'calibration'` in `images.split`. API/manifest payloads accept `'calibration'` (canonical DB value) and treat `'cal'` as an alias when computing snapshots.
- **Disjoint Group Rule:** A `source_group` value may belong to only ONE split across `train`, `calibration`, and `test`.
- **Manifest Format (`pool_manifest`, `train_manifest`, `cal_manifest`):**
  ```json
  {
    "manifest_hash": "<sha256>",
    "split_filter": ["train", "calibration", "val", "unassigned"],
    "excluded_splits": ["test"],
    "count": 30,
    "source_groups": ["scene_01", "scene_02"],
    "entries": [
      {"image_id": "<uuid>", "v0_id": "<uuid>", "sha256": "<64-hex>", "split": "train", "source_group": "scene_01"}
    ]
  }
  ```

---

## 4. PostgreSQL 16 Schema Extensions (`0002_active_learning.py`)

Additive migration on top of `0001_initial_schema.py`:

1. **`images.status` (+ `job_items.state`, `action_events.state`):** Adds `'IN_REVIEW'` to CHECK constraint.
   - Lifecycle: `PROVISIONAL` → `REVIEW_REQUIRED` → `IN_REVIEW` → `VERIFIED`.
2. **`review_events` additive columns:**
   - `reviewed_version_id UUID REFERENCES annotation_versions(id) ON DELETE SET NULL` (synced with `base_version_id` for v1 backward compatibility)
   - `idempotency_key VARCHAR(128)` + `UNIQUE (idempotency_key)` (when not NULL)
   - `payload_hash CHAR(64)` (SHA-256 of canonical review payload for conflict detection: same key + same hash = replay; same key + different hash = `409 Conflict`)
3. **6 New Tables:**
   - `critic_versions` — version registry (`version_id` PK, `model_type`, `artifact_path`, `artifact_hash`, `feature_version`, `config_hash`, `train_manifest`, `cal_manifest`, `cal_metrics`, `gate_passed`, `gate_reason`, `parent_version_id`, `is_active`, `created_at`). Partial unique index `uq_critic_versions_single_active ON critic_versions (is_active) WHERE is_active = TRUE`. Seeded with active `'heuristic_v0'`.
   - `critic_scores` — per-v0 score snapshots (`id`, `image_id`, `v0_id`, `critic_version`, `feature_version`, `config_hash`, `features`, `score`, `score_type`, `risk_flags`, `reasons`, `missing_signals`, `created_at`). `UNIQUE (v0_id, critic_version, config_hash)`.
   - `learning_rounds` — round lifecycle & metrics (`id`, `dataset_id`, `round_index`, `budget_b`, `seed`, `critic_version`, `config_hash`, `status`, `pool_size`, `selected_count`, `verified_count`, `error_count`, `pool_manifest`, `metrics_summary`, `error_message`, `started_at`, `finished_at`, `created_at`, `updated_at`).
   - `learning_round_selections` — selected queue items (`id`, `round_id`, `image_id`, `v0_id`, `critic_score_id`, `rank`, `selection_source`, `score`, `reasons`, `review_status`, `verified_version_id`, `created_at`, `updated_at`).
     - `UNIQUE (round_id, image_id)`
     - Partial unique index `uq_al_open_review_per_image ON learning_round_selections (image_id) WHERE review_status IN ('PENDING', 'IN_REVIEW')` — locks open reviews across concurrent rounds.
   - `critic_feedbacks` — append-only ground-truth error labels `y` (`id`, `dataset_id`, `image_id`, `v0_id`, `verified_version_id`, `review_event_id`, `round_id`, `label_rule_version`, `y`, `matched_count`, `unmatched_v0_count`, `unmatched_verified_count`, `error_types`, `split`, `source_group`, `is_active`, `superseded_by_id`, `details`, `created_at`).
     - Partial unique index `uq_critic_feedbacks_active_v0_rule ON critic_feedbacks (v0_id, label_rule_version) WHERE is_active = TRUE`.
   - `critic_activation_logs` — audit log of `ACTIVATE`, `REJECT_GATE`, `ROLLBACK` transitions (`id`, `action`, `from_version_id`, `to_version_id`, `actor`, `reason`, `metrics_snapshot`, `created_at`).

---

## 5. REST API Endpoints (`/al/*` + Extended Review/CVAT)

### 5.1 Active Learning Rounds
| Method & Path | Status | Purpose |
|---|---:|---|
| `POST /al/rounds` | `202` | Create an AL round (`dataset_id`, `budget_b`, `seed`, optional `critic_version`, `run_sync` for tests) and dispatch idempotent background worker. |
| `GET /al/rounds` | `200` | List rounds (filter by `dataset_id`, `status`, `limit`, `offset`). |
| `GET /al/rounds/{round_id}` | `200` | Get round status, progress, `selected_count`, `verified_count`, `error_count`, `yield_rate`, `critic_version`, `pool_manifest`. |
| `GET /al/rounds/{round_id}/queue` | `200` | Get ordered selection queue with `image_id`, `external_image_id`, `filename`, `v0_id`, `latest_version_id`, `score`, `score_type="ranking_score"`, `risk_flags`, `reasons`, `selection_source` (`top_risk`/`audit`), `rank`, `review_status`, `image_status`, `quality_status`, `critic_version`. |
| `POST /al/rounds/{round_id}/retry` | `202` | Idempotently retry a `FAILED`/`COMPLETED_WITH_ERRORS` round without duplicating `critic_scores` or `learning_round_selections`. |
| `POST /al/rounds/{round_id}/selections/{image_id}/claim` | `200` | Mark a `PENDING` selection as `IN_REVIEW` (and `images.status = 'IN_REVIEW'`). |

### 5.2 Unified Web & CVAT Review (`T09`)
| Method & Path | Status | v2 Extensions |
|---|---:|---|
| `POST /images/{image_id}/reviews` | `201` / `409` / `422` | Accepts `reviewed_version_id` (or legacy `base_version_id`) and `idempotency_key` (defaults to `str(review_id)`). Checks `reviewed_version_id` belongs to `image_id`, descends from `v0` lineage, and matches the latest version (`409 Conflict` if stale/mismatched). Validates boxes within `[0, W] × [0, H]` and `class_id` in `dataset.class_map` (`422`). Same `idempotency_key` + same `payload_hash` → idempotent replay (`idempotent_replay=true`); same key + different payload → `409 Conflict`. Single transaction on `complete=true`: creates `VERIFIED`, marks active selection `VERIFIED`, computes binary `y` (`v0` vs `VERIFIED`), supersedes old `critic_feedbacks` (`is_active=false`) and appends new active `critic_feedbacks`. |
| `POST /datasets/{dataset_id}/import-review` | `200` / `409` / `422` | Accepts `confirm_full_image: bool = Form(default=False)` and optional `strict_validation: bool = Form(default=True)`. When `confirm_full_image=false`, saves `PROVISIONAL` drafts only (`verified_created=0`, no `critic_feedbacks`, no `memory_stats` update). When `confirm_full_image=true`, validates image/version/category/bbox mapping (`422` on invalid mapping/out-of-bounds, `409` on stale `version_id` in COCO attributes) and invokes the exact same `process_review_submission` transaction as Web UI. |

### 5.3 Critic Retrain, Versions, Rollback & Benchmarks (`T12`)
| Method & Path | Status | Purpose |
|---|---:|---|
| `POST /al/train` | `202` | Trigger Logistic Regression Critic retrain job on verified `train`/`calibration` feedbacks (`dataset_id` optional, `cal_budget_b`, `cal_seed`, `actor`, `run_sync`). Strictly excludes `split == 'test'`, checks Data Gate & `cal` Activation Gate (`PR-AUC` & `yield@B`), registers `CriticVersion` with SHA-256 `artifact_hash`, activates only if both gates pass, otherwise keeps active Critic and logs `REJECT_GATE`. |
| `GET /al/critic-versions` | `200` | List all `CriticVersion` records (`is_active`, `artifact_hash`, `cal_metrics`, `gate_passed`, `gate_reason`, `train_manifest`, `cal_manifest`) plus recent `critic_activation_logs`. |
| `POST /al/critic-versions/{version_id}/rollback` | `200` | Atomically switch `is_active` back to `version_id` (e.g., `heuristic_v0` or a previous verified model) and append a `ROLLBACK` entry in `critic_activation_logs`. Requires `actor` and `reason` (admin guard via optional `X-Admin-Actor` / request body). |
| `GET /al/benchmarks` | `200` | Return stored Active Learning offline benchmark reports (from `benchmarks` table where `method LIKE 'al_%'` plus any JSON report artifacts), explicitly marking missing GT / zero-denominator metrics as `N/A` / `Chưa kiểm tra`. |

---

## 6. JSON Schemas & Fixtures for Parallel FE Development (`agent-2`)

All schemas live under `contracts/json_schemas/`:
- [`al_round.json`](json_schemas/al_round.json)
- [`al_queue_item.json`](json_schemas/al_queue_item.json)
- [`al_review_request.json`](json_schemas/al_review_request.json)
- [`al_critic_version.json`](json_schemas/al_critic_version.json)
- [`al_benchmark_report.json`](json_schemas/al_benchmark_report.json)
- [`al_fixtures.json`](json_schemas/al_fixtures.json) *(synthetic fixtures explicitly tagged `"is_fixture": true` for `T07`/`T08` UI work prior to `T11`)*
