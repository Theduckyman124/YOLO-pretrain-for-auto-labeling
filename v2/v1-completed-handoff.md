# BÁO CÁO TỔNG KẾT & BÀN GIAO HIỆN TRẠNG HỆ THỐNG v1 (M24 MVP BASELINE)

> **Mục đích tài liệu:** Cung cấp bức tranh **100% chính xác, đã kiểm chứng trực tiếp trên nhánh `main` (`d00ba8b`)** về toàn bộ những gì đội 3 AI Agent đã hoàn thành ở giai đoạn **v1 (M24 MVP)**, giúp các AI Agent (`agent-1`, `agent-2`, `agent-3`) nắm ngay kiến trúc hiện tại trước khi triển khai **v2 — Active Learning cho Critic** (`docs2/`).
>
> **Ngày tổng hợp:** `2026-12-09` | **Commit nền trên `main`:** `d00ba8b` (`Merge pull request #3 from Theduckyman124/feature/backend`)

---

## 1. TỔNG QUAN TRẠNG THÁI v1 (ĐÃ MERGE LÊN `main`)

Hệ thống **M24 MVP v1** đã chạy end-to-end đầy đủ giữa **PostgreSQL 16 ↔ FastAPI + AI Engine (`best-mvp.pt`) ↔ Vue.js 3 Web App** và đã được đóng gói chạy 1 lệnh qua Docker Compose (`.\scripts\run_docker.ps1 -Rebuild` hoặc `docker compose up -d --build`).

| Phân hệ | Chủ sở hữu | Stack thực tế trên `main` | Trạng thái v1 | Điểm chốt quan trọng cho v2 |
|---|---|---|---|---|
| **AI Engine & Training** | **`agent-1`** (AI Engineer) | Python 3.12, Ultralytics YOLO26n (`best-mvp.pt`), SAHI, Grounding DINO (CPU fallback `unavailable`), Pytest | **ĐÃ HOÀN THIỆN LÕI & ĐÃ NỐI VÀO BACKEND** | Giữ nguyên YOLO `v0`, SAHI/DINO, Merge/Diff; mở rộng thêm module Active Learning (trích features `v0`, chấm điểm heuristic, chọn top-risk + audit, gán nhãn lỗi `y`, học lại Logistic Regression + gate, benchmark `yield@B`/`recall@B`) |
| **Backend & Contracts** | **`agent-3`** (Backend Dev & Integration Owner) | FastAPI, SQLAlchemy 2.0, **PostgreSQL 16** (đã nâng cấp từ SQLite bản nháp v1), Alembic, Docker Compose | **ĐÃ HOÀN THIỆN 26 ROUTE OPENAPI + 10 BẢNG DB + DOCKER** | Tái dùng `datasets`, `images`, `annotation_versions` (`v0` đã có trigger bất biến), `boxes`, `review_events`, `memory_stats`; mở rộng qua Alembic migration `0002` + nhóm API `/al/*` |
| **Frontend Web App** | **`agent-2`** (Frontend Dev) | **Vue.js 3 (`<script setup lang="ts">`) + TypeScript + Vite 6 + Vue Router 4**, Vitest + `@vue/test-utils` | **ĐÃ HOÀN THIỆN 5 MÀN HÌNH + ĐẤU 26/26 ROUTE API THẬT (`VITE_USE_MOCK=false`)** | Giữ giao diện **Light-First Neutral Studio**, giữ nguyên Zoom/Pan SVG `1:1` sắc nét; bổ sung màn Active Learning (Queue vòng học, Review/Đối chiếu phiên bản & Kết quả các vòng) — **tuyệt đối chỉ dùng Vue 3, không React** |

---

## 2. CHI TIẾT CÔNG VIỆC ĐÃ HOÀN THÀNH THEO TỪNG AGENT (v1)

### 2.1. `agent-1` — AI Engineer (`ai_engine/`, `training/`, `tests/ai/`, `tests/fixtures/`)
- **Trọng số & lớp chuẩn đã chốt:**
  - File checkpoint local tại gốc repo: `best-mvp.pt` (`5,438,469` bytes, SHA-256 `d39aa60491eccca21bd45b5505fa9ee867fc724c25c8608fa062239fa312de4e`, kiến trúc `YOLO26n`, train trên Google Colab qua `train_yolo26_colab.ipynb`).
  - 10 lớp BDD100K chuẩn đồng bộ 100% trong `contracts/class_map.json`:
    `"0": "bike"`, `"1": "bus"`, `"2": "car"`, `"3": "motor"`, `"4": "person"`, `"5": "rider"`, `"6": "traffic light"`, `"7": "traffic sign"`, `"8": "train"`, `"9": "truck"`.
- **Các module đã xây xong trong `ai_engine/`:**
  - `ai_engine/detection/yolo_detector.py`: `YOLODetector` tải `best-mvp.pt`, trả box `xyxy`, `class_id`, `class_name`, `confidence`, `model_version`, `latency_ms` sinh phiên bản `v0` (`PROVISIONAL`).
  - `ai_engine/critic/critic.py`: Critic 4 cờ rủi ro chuẩn (`SMALL_DENSE`, `MISSING_SUSPECTED`, `AMBIGUOUS`, `LOW_RISK`).
  - `ai_engine/repair/sahi_adapter.py` & `dino_adapter.py`: adapter SAHI & Grounding DINO (bắt OOM/thiếu model/dependency trả `status="unavailable"` an toàn, không giả lập).
  - `ai_engine/merge/merge_diff.py`: gộp box, tính diff (`added`/`modified`/`kept`/`removed`) & `provenance` mà không mutate `v0`.
  - `ai_engine/evaluation/matching.py`, `metrics.py`, `calibration.py`: IoU matching, Precision/Recall/F1, `delta_f1`, `new_fp_rate`, `edit_rate`, cold-prior & Bayesian/Laplace smoothing, chặn `split=test`.
- **Training & Fixtures đã xây xong:**
  - `training/`: `validate_dataset.py`, `prepare_dataset.py` (split theo nguồn chống leakage), `train_yolo.py`, `evaluate_checkpoint.py`, `configs/`.
  - `tests/fixtures/`: `class_map_bdd100k.json`, `critic_scenarios.json`, `cvat_coco_valid.json`, `cvat_coco_invalid_ids.json`.
  - `tests/ai/`: 6 file test (`17 passed, 1 skipped` trong môi trường local cũ khi Ultralytics là 8.0.0; trong Docker/venv mới `ultralytics>=8.4.0` chạy `best-mvp.pt` thành công).
  - `docs/ai_benchmark.md`: ghi nhận metadata checkpoint & hướng dẫn chạy benchmark khi có bộ 1.000 ảnh BDD100K + GT thật.

### 2.2. `agent-3` — Backend Dev & Integration Owner (`contracts/`, `backend/`, `scripts/`, `docker-compose.yml`)
- **Shared Contracts đã xuất bản (`contracts/`):**
  - `contracts/api_contract.md`: đặc tả chi tiết REST API, error envelope `{ error_code, message, details }`, enum chuẩn, `QualityStatus` (`PASS`/`NEEDS_REVIEW`/`FAIL`/`PENDING`), luồng CVAT COCO 1.0.
  - `contracts/class_map.json`: bảng 10 lớp BDD100K chuẩn khớp `best-mvp.pt`.
- **Cơ sở dữ liệu PostgreSQL 16 (`backend/db/schema.sql`, `backend/db/erd.md`, `backend/migrations/versions/0001_initial_schema.py`):**
  - Đã có **10 bảng chuẩn** (tái dùng mạnh cho v2):
    1. `datasets` (`id`, `name`, `split`, `class_map`, `total_files`, `valid_images`, `corrupt_files`, `duplicate_files`, `validation_report`)
    2. `images` (`id`, `dataset_id`, `external_image_id`, `filename`, `width`, `height`, `sha256`, `source_group`, `split`, `is_valid`, `status`, `risk_bucket`, `risk_reasons`, `audit_selected`)
    3. `jobs` (`id`, `dataset_id`, `status`, `max_actions`, `budget_ms`, `audit_seed`, `audit_ratio`, `model_version`, `total_count`, `processed_count`, `failed_count`, `elapsed_ms`)
    4. `job_items` (checkpoint từng ảnh trong Job: `state`, `actions_used`, `budget_used_ms`, `retry_count`, `error_message`)
    5. `annotation_versions` (có **2 trigger PostgreSQL khóa bất biến `v0` (`is_baseline=true`)** — không cho `UPDATE`/`DELETE`)
    6. `boxes` (tọa độ `xyxy`, `class_id`, `class_name`, `confidence`, `provenance`, `diff_status`, `source_box_id`)
    7. `action_events` (nhật ký Agent Trace: `step_index`, `state`, `risk_bucket`, `action`, `tool_status`, `utility_score`, `reason`, `latency_ms`)
    8. `review_events` (UNIQUE `review_id` chống trùng idempotent, `complete`, `added/modified/removed_boxes`, `edit_rate`, `delta_f1`, `new_fp_rate`, `memory_updated`, `memory_skip_reason`)
    9. `memory_stats` (seed sẵn **16 dòng `cold_prior`** theo `(risk_bucket, action)`)
    10. `benchmarks` (lưu kết quả benchmark GT độc lập)
- **26 FastAPI Endpoints đã chạy thật (`backend/app/api/*.py` & `backend/app/services/*.py`):**
  - Health & Config: `GET /health`, `GET /class-map/default`
  - Datasets: `POST /datasets`, `POST /datasets/{id}/upload` (Pillow validate, SHA-256 dedup, chống ZIP path traversal), `GET /datasets`, `GET /datasets/{id}`, `GET /datasets/{id}/images` (hỗ trợ `?quality_status=`)
  - Jobs & Worker: `POST /jobs` (`202` tự chạy nền `best-mvp.pt` → Critic → Orchestrator SAHI/DINO), `GET /jobs`, `GET /jobs/{id}`, `GET /jobs/{id}/items`, `POST /jobs/{id}/cancel`, `POST /jobs/{id}/retry`
  - Annotations & Trace: `GET /images/{id}`, `GET /images/{id}/file`, `GET /images/{id}/annotations`, `POST /images/{id}/annotations`, `GET /images/{id}/trace`
  - Reviews & CVAT COCO: `GET /datasets/{id}/review-queue`, `POST /images/{id}/reviews`, `GET /datasets/{id}/export/coco` (`?scope=&quality_status=&download=true`), `POST /datasets/{id}/import-review`
  - Memory & Metrics: `GET /memory`, `GET /datasets/{id}/metrics` (kèm `quality_summary`), `GET /benchmarks`, `POST /benchmarks`
- **Nâng cấp bổ sung trong PR #2 (`a60d4a5`) & PR #3 (`6a09e23`):**
  - Nối thật **SAHI** & **Grounding DINO (chạy CPU tránh OOM MX150 2GB)** vào `backend/app/services/engine_adapters.py` và `orchestrator.py`; nâng `budget_ms` mặc định lên `30000`.
  - Bổ sung `QualityStatus` (`PASS`, `NEEDS_REVIEW`, `FAIL`, `PENDING`) vào API ảnh/review-queue/export/metrics.
  - Hoàn thiện Docker trọn gói (`docker-compose.yml`, `backend/Dockerfile`, `scripts/docker/Dockerfile.frontend`, `scripts/docker/nginx.conf`, `scripts/run_docker.ps1`, `README.md`).

### 2.3. `agent-2` — Frontend Dev (`frontend/`, `tests/frontend/`)
- **Kiến trúc & Giao diện:** Vue.js 3 (`<script setup lang="ts">`) + TypeScript strict + Vite 6 + Vue Router 4, phong cách **Light-First Neutral Studio** (có Dark Mode Zinc phẳng, không có React, không hiệu ứng AI thừa).
- **5 Màn hình chính đã hoàn thiện & đấu 26/26 route API thật (`VITE_USE_MOCK=false`):**
  1. `UploadLabelView.vue` (`/upload`, trang mặc định `/`): tải 1/nhiều ảnh, cả thư mục hoặc `.zip`, xem thumbnail cục bộ, tạo dataset + tự chạy Job `202` + polling tiến độ + mở thẳng ảnh sang Inspector.
  2. `JobsView.vue` (`/jobs`) & `JobProgressPanel.vue`: khởi chạy Job, xem chi tiết batch (`GET /datasets/{id}`), stepper 6 bước, polling `GET /jobs/{id}`, bảng checkpoint từng ảnh (`GET /jobs/{id}/items`), Hủy/Retry.
  3. `InspectorView.vue` (`/inspector`) & `AnnotationCanvas.vue`: soi `v0`/`v1`/`VERIFIED` với 4 chế độ (Đơn phiên bản / Diff Overlay / Song song / Thanh kéo Split), **Zoom `100%–600%` + Fit + Pan khóa biên + Fullscreen (`Esc`) với lớp `<svg>` tách riêng độ phân giải `1:1` sắc nét**, bảng `BoxListPanel.vue` và bảng Agent Trace riêng của ảnh (`GET /images/{id}/trace`).
  4. `ReviewQueueView.vue` (`/review-queue`), `BoxEditorToolbar.vue`, `ReviewSubmitBar.vue`, `CocoImportExport.vue`: hàng đợi lọc trạng thái & 4 Risk Bucket, vẽ/chỉnh/xóa box trên SVG `1:1` có Zoom/Pan, gửi `complete=false`/`complete=true` với `review_id` UUID v4 idempotent, xuất/nhập ngược CVAT COCO 1.0.
  5. `ObservabilityView.vue` (`/observability`), `MetricsBenchmarkTable.vue`, `BenchmarkHistoryPanel.vue`, `MemoryStatsTable.vue`, `AgentTraceTable.vue`: hiển thị Time Saved, Precision/Recall/F1 (minh bạch `"Chưa có GT"` khi thiếu GT), Correction Rate, lịch sử & form ghi nhận `POST /benchmarks`, bảng `MemoryStat` và `ActionEvent` Trace.
- **Bằng chứng kiểm thử thực tế (commit `8d4fabe`):**
  - `eslint src` & `eslint tests/frontend`: `PASSED` (0 error, 0 warning)
  - `npx vue-tsc --noEmit`: `PASSED`
  - `npm test` (`vitest run`): `PASSED` — **5/5 test files, 24/24 test cases** (`DatasetsJobs.spec.ts`, `AnnotationCanvas.spec.ts`, `ReviewFlow.spec.ts`, `Observability.spec.ts`, `RealApiAdapter.spec.ts`)
  - `npm run build` (`vite build`): `PASSED` (`85 modules`)

---

## 3. LƯU Ý KỸ THUẬT & CÁC ĐIỂM CẦN CẨN TRỌNG KHI VÀO v2 (CHO CẢ 3 AGENT)

> [!WARNING]
> **5 điểm sống còn mọi AI Agent PHẢI biết trước khi viết code v2:**
> 1. **Tuyệt đối không sửa thư mục `source-tool/`:** Commit `bf69f79` vô tình commit một bản sao cũ `source-tool/backend/` vào repo. Mã nguồn Backend chính thức nằm tại **`backend/`** (thư mục gốc). Mọi migration, router và service v2 chỉ làm trong `backend/`.
> 2. **Đã nâng cấp lên PostgreSQL 16 + Alembic (không còn SQLite):** Toàn bộ migration v2 (`T05`) bắt buộc viết cho **PostgreSQL 16** (tạo `backend/migrations/versions/0002_active_learning.py` và cập nhật `backend/db/schema.sql`), dùng JSONB, partial unique index, foreign key và trigger tương thích PostgreSQL.
> 3. **Đồng bộ `quality_status` (từ `a60d4a5`) cho FE khi làm `T07`/`T11`:** Backend v1 ở `a60d4a5` đã bổ sung `quality_status` (`PASS`/`NEEDS_REVIEW`/`FAIL`/`PENDING`) và `quality_summary` trong `contracts/api_contract.md`; `agent-2` cần tích hợp hiển thị gọn gàng cùng các trường Active Learning mới (`score`, `reasons`, `selection_source` `top`/`audit`).
> 4. **Các khoảng trống kiểm thử v1 chưa được tuyên bố xong (Zero Fabrication):**
>    - Chưa có bộ test tự động trong `tests/backend/` và `tests/e2e/` trên repo `main` — giai đoạn v2 (`T05`, `T06`, `T09`, `T12`, `T16`) phải bổ sung kiểm thử thật đầy đủ vào `tests/backend/` và `tests/e2e/`.
>    - Chưa có bộ 1.000 ảnh BDD100K + nhãn GT độc lập thực tế trong checkout — chưa có benchmark GT thật cho `best-mvp.pt`. Ở v2, nếu chưa đủ phản hồi thật (`≥100 train / ≥30 cal`), bắt buộc demo fallback + kiểm thử gate bằng fixture có ghi chú rõ, tuyệt đối không bịa chỉ số `yield@B`/`recall@B`.
> 5. **Tách bạch rõ 2 cơ chế đã có (v1) vs mới thêm (v2):**
>    - **v1 Orchestrator + `MemoryStat`:** quyết định gọi công cụ `SAHI`/`DINO`/`REVIEW`/`STOP` theo 4 cờ rủi ro & ngân sách tool (`budget_ms`).
>    - **v2 Active Learning cho Critic:** chấm điểm nguy cơ cấp ảnh trên **`v0`** (`S ∈ [0, 100]`), chọn **ngân sách `B` ảnh** (`top-risk + audit` theo `seed`) đưa vào hàng đợi review toàn ảnh → tạo nhãn lỗi nhị phân `y ∈ {0, 1}` từ `v0` vs `VERIFIED` → học lại Critic (Logistic Regression) có gate `cal` & versioning/rollback. **Chọn ảnh review KHÔNG được tự kích hoạt SAHI/DINO, và điểm Critic MVP gắn với `v0`, không đổi theo candidate `v1`.**

