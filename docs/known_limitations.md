# M24 — Known Limitations & Operational Boundaries (v1 + v2 Active Learning)

> **Owner:** `agent-3` (Backend Dev & Integration Owner)  
> **Last Updated:** `2026-12-09`

## 1. Active Learning Critic (v2) Limitations
1. **Ranking Score, NOT Calibrated Probability:**
   - Both `heuristic_v0` (`S = min(100, 30E + 25L + 20M + 15D + 10Q)`) and the retrained Logistic Regression Critic produce `score_type = "ranking_score"` in `[0, 100]` for review prioritization only. No probability calibration (Platt scaling / isotonic regression) is claimed in MVP.
2. **Data Gate Minimums & Real-Data Scarcity (`R13`):**
   - Retraining requires `>= 100` verified `train` images (`>= 20` per class `y ∈ {0, 1}`) and `>= 30` verified `calibration` images (`>= 5` per class) with disjoint `source_group` and `0` `test` images.
   - When real human-verified feedbacks are below threshold, `POST /al/train` intentionally returns `FALLBACK_KEPT_ACTIVE`, keeps `heuristic_v0` active, and records `REJECT_GATE` in `critic_activation_logs`. Activation Gate & rollback tests in `tests/backend/test_al_train_versions.py` use labeled synthetic fixtures (explicitly documented as fixture tests, not real BDD100K benchmark proof).
3. **Offline Benchmark Requires Frozen Verified Test GT (`R20`):**
   - `GET /al/benchmarks` honestly returns `NOT_TESTED_MISSING_GT` until `agent-1` (`T14`) executes offline benchmarks against a frozen verified `test` split. Any metric with denominator `0` is reported as `N/A`.
4. **Backend Fallback Adapter Pending `agent-1` AI Engine Merge:**
   - `backend/app/services/al_engine_adapters.py` dynamically imports `ai_engine.active_learning.{features,heuristic_scorer,sampler,error_labeler,trainer}` when available and falls back to a contract-compliant pure-Python/NumPy implementation until `agent-1` lands `T02`–`T04`, `T10`, `T13`.
5. **CVAT Integration Scope (MVP):**
   - CVAT integration uses COCO 1.0 JSON export/import with explicit image/version mapping (`m24_image_uuid`, `m24_v0_version_id`, `m24_version_id`) and mandatory `confirm_full_image=true` confirmation. Full CVAT REST API task automation is deferred to post-MVP.
6. **Out-of-Scope Post-MVP Features:**
   - Diversity / rare-class active sampling, YOLO fine-tuning loop, automatic routing/MemoryStat optimization, and multi-tenant RBAC authentication are outside v2 MVP scope.

## 2. Infrastructure & v1 Inherited Limitations
1. **CPU Grounding DINO Latency:** Grounding DINO tiny runs on CPU (`DINO_DEVICE=cpu`) to prevent 2GB VRAM OOM; timeout isolation (`TOOL_TIMEOUT_SEC=45.0`) protects pipeline availability.
2. **Legacy `source-tool/` Folder:** Contains an obsolete SQLite prototype from PR #2; ignored by Docker, Alembic, and all active Backend code (`backend/` + PostgreSQL 16 is the sole source of truth).
3. **MinIO Storage Dependency:** Default `STORAGE_BACKEND=minio` requires the `m24_minio` container (`docker compose up -d`). Set `STORAGE_BACKEND=local` for local-disk-only development/testing.
