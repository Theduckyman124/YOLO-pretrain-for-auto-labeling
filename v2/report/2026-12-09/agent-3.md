# BÁO CÁO CÔNG VIỆC HẰNG NGÀY — `agent-3`

## A. Thông tin chung
- **Ngày báo cáo:** `2026-12-09` *(Ngày làm việc v2: `D1`–`D12` Backend Implementation Sprint)*
- **Tên Agent & Vai trò:** `agent-3` — Backend Dev & Integration Owner (FastAPI + PostgreSQL 16)
- **Đã đọc đầy đủ tài liệu bắt buộc trước khi code** (`docs/`, `docs2/M24_Active_Learning_Dac_ta.docx`, `docs2/M24_Active_Learning_Phan_cong.xlsx`, `v2/v1-completed-handoff.md`, `contracts/`, `v2/plan.md`, `v2/AGENT_RULES.md`, `v2/TASK_BOARD.md`): `[x] Đã đọc`
- **Branch / Worktree đang làm việc:** `feature/backend`
- **Task ID đang phụ trách hôm nay:** `[T01, T05, T09, T06, T12, T16, T17]`
- **Trạng thái công việc hiện tại:** `TESTING` *(5/7 task BE `DONE`: `T01, T05, T09, T06, T12`; `T16` BE+E2E `PASSED`, chờ ghép `agent-1` & `agent-2` để chốt `T17`/`AL-IC4`)*

---

## B. Những việc đã hoàn thành
- **Công việc đã thực hiện:**
  - **`T01` (DONE — Gate `AL-M0`):** Khóa hợp đồng Active Learning v2 (`contracts/active_learning_contract.md`), interface Python dùng chung không phụ thuộc ngoài (`contracts/active_learning_interface.py`, `DEFAULT_CONFIG_HASH=4d869c7455e067f712d7ae2245d0830f372125e5c595e37395c82f941bdaef7a`), 5 JSON Schema (`al_round.json`, `al_queue_item.json`, `al_review_request.json`, `al_critic_version.json`, `al_benchmark_report.json`) và `al_fixtures.json` (gắn nhãn rõ `"is_fixture": true`) phục vụ `agent-1` & `agent-2` làm song song.
  - **`T05` (DONE):** Viết Alembic migration `backend/migrations/versions/0002_active_learning.py` (có `upgrade()` idempotent và `downgrade()` sạch), đồng bộ `backend/db/schema.sql`, mở rộng `images.status` (+ `job_items`/`action_events`) hỗ trợ `'IN_REVIEW'`, thêm 6 bảng PostgreSQL 16 (`critic_versions`, `critic_scores`, `learning_rounds`, `learning_round_selections`, `critic_feedbacks`, `critic_activation_logs`), các khóa UNIQUE & partial unique index (`uq_al_open_review_per_image`, `uq_critic_feedbacks_active_v0_rule`, `uq_critic_versions_single_active`), seed `'heuristic_v0'` active, giữ nguyên 2 trigger bất biến `v0`. Thêm SQLAlchemy ORM models, Pydantic schemas `active_learning.py` và `al_repository.py`.
  - **`T09` (DONE):** Xây dựng `al_engine_adapters.py` (tự động nối `ai_engine.active_learning.*` khi `agent-1` merge, có fallback tuân thủ 100% công thức `docs2/`) và nâng cấp đồng nhất Web Review (`POST /images/{id}/reviews`) + CVAT COCO (`POST /datasets/{id}/import-review` với `confirm_full_image: bool = False`): khóa `reviewed_version_id` (`409` khi stale/sai lineage), validate box & `class_map` (`422`), `idempotency_key` + `payload_hash` (replay hoặc `409`), và single transaction tạo `VERIFIED` + cập nhật `learning_round_selections` + append-only `critic_feedbacks` (`is_active=false` bản cũ, `superseded_by_id`) + giữ nguyên `MemoryStat` v1.
  - **`T06` (DONE):** Triển khai router `backend/app/api/active_learning.py` (`/al/rounds`, `/al/rounds/{id}`, `/al/rounds/{id}/queue`, `/al/rounds/{id}/retry`, `/al/rounds/{id}/selections/{image_id}/claim`) và worker `al_round_service.py` (checkpoint theo ảnh, retry idempotent không nhân bản `CriticScore`/`Selection`, tách biệt hoàn toàn khỏi `SAHI`/`DINO`).
  - **`T12` (DONE):** Triển khai `al_train_service.py` + endpoints `POST /al/train`, `GET /al/critic-versions`, `POST /al/critic-versions/{version_id}/rollback`, `GET /al/benchmarks`. Cấm tuyệt đối `split == 'test'`, kiểm tra rời nhau `source_group` giữa `train`/`calibration`, Data Gate (`>=100` & `>=20/lớp`; `cal >=30` & `>=5/lớp`), `cal` Activation Gate (`PR-AUC` & `yield@B`), lưu artifact kèm SHA-256 `artifact_hash`, chuyển con trỏ `is_active` atomic và ghi log kiểm toán `critic_activation_logs`.
  - **`T16` (TESTING — Backend + PG16 PASSED):** Viết đủ 5 bộ test PostgreSQL 16 thật (`tests/backend/conftest.py`, `test_al_migration_locks.py`, `test_al_review_cvat.py`, `test_al_rounds_worker.py`, `test_al_train_versions.py`, `tests/e2e/test_al_e2e.py` 35 ảnh qua 2 vòng Web + CVAT + regression v1) — **12/12 PASSED**.
  - **`T17` (IN_PROGRESS):** Tạo `docs/known_limitations.md`, cập nhật `v2/TASK_BOARD.md` và báo cáo ngày `v2/report/2026-12-09/agent-3.md`.
- **Danh sách file đã tạo / chỉnh sửa** *(100% thuộc quyền sở hữu `agent-3`; không sửa `docs/M24*`, `docs2/**`, tài liệu gốc v1, `ai_engine/**`, `frontend/**`, `source-tool/**`)*:
  - `contracts/active_learning_contract.md`
  - `contracts/active_learning_interface.py`
  - `contracts/json_schemas/al_round.json`, `al_queue_item.json`, `al_review_request.json`, `al_critic_version.json`, `al_benchmark_report.json`, `al_fixtures.json`
  - `backend/migrations/versions/0002_active_learning.py`, `backend/migrations/env.py`, `backend/db/schema.sql`
  - `backend/app/db/models.py`, `backend/app/schemas/common.py`, `backend/app/schemas/active_learning.py`
  - `backend/app/repositories/al_repository.py`, `dataset_repo.py`, `event_repo.py`
  - `backend/app/services/al_engine_adapters.py`, `al_round_service.py`, `al_train_service.py`, `review_service.py`, `coco_service.py`
  - `backend/app/api/active_learning.py`, `reviews.py`, `coco.py`, `backend/app/main.py`
  - `tests/backend/conftest.py`, `test_al_migration_locks.py`, `test_al_review_cvat.py`, `test_al_rounds_worker.py`, `test_al_train_versions.py`
  - `tests/e2e/conftest.py`, `tests/e2e/test_al_e2e.py`
  - `docs/known_limitations.md`, `v2/TASK_BOARD.md`, `v2/report/2026-12-09/agent-3.md`
- **Kết quả thực tế đạt được:**
  - OpenAPI tăng sạch từ 22 lên **31 path** (giữ nguyên toàn bộ route v1 + 9 route `/al/*`).
  - `ruff check --config backend/pyproject.toml backend contracts/active_learning_interface.py` → `All checks passed!` (`exit 0`).
  - `pytest tests/backend tests/e2e -v` trên PostgreSQL 16 thật (`m24_postgres` / `m24_test_al`) → **`12 passed in 21.79s`**.

---

## C. Những việc chưa hoàn thành
- **Task chưa hoàn thành:**
  - `T16` (~85%): Đã pass toàn bộ E2E Backend + PostgreSQL 16 (35 ảnh, 2 vòng Web & CVAT), còn bước tích hợp cuối với module `ai_engine/active_learning/` thật của `agent-1` và giao diện Vue 3 của `agent-2`.
  - `T17` (~70%): Chưa lập `final-acceptance.md` và chưa chốt Gate `AL-IC4` do chưa có kết quả từ `agent-1` (`T02`–`T04`, `T10`, `T13`, `T14`) và `agent-2` (`T07`, `T08`, `T11`, `T15`).
- **Đang vướng ở đâu:** Không có blocker kỹ thuật phía Backend; đang chờ `agent-1` và `agent-2` hoàn thành nhánh v2.
- **Nguyên nhân chưa hoàn thành:** Phụ thuộc liên phòng ban (`T13`, `T14` của `agent-1` và `T11`, `T15` của `agent-2`) theo đồ thị phụ thuộc trong `v2/plan.md`.
- **Có phụ thuộc vào agent khác hay không:** Có — chờ `agent-1` (`T02`–`T04`, `T10`, `T13`, `T14`) và `agent-2` (`T07`, `T08`, `T11`, `T15`) tiêu thụ contract `T01` và API `/al/*`.

---

## D. Kế hoạch tiếp theo
- **Công việc cần thực hiện ngày tiếp theo:**
  1. Chạy `alembic upgrade head` trên DB runtime (`m24_db` / local `auto_label_db`) và rebuild container `m24_backend` khi mở kiểm thử chung với `agent-2`.
  2. Chạy kiểm thử tích hợp nối trực tiếp `ai_engine.active_learning.*` ngay khi `agent-1` mở PR `T02`–`T04`, `T10`, `T13`.
  3. Hỗ trợ `agent-2` đấu API thật `T11`/`T15` và chốt `final-acceptance.md` (`AL-IC4`).
- **Task ưu tiên hàng đầu:** `T16` (tích hợp full 3 agent) → `T17` (nghiệm thu cuối).
- **Cần agent khác hỗ trợ những gì:**
  - `agent-1`: Triển khai `ai_engine/active_learning/` theo đúng Protocol trong `contracts/active_learning_interface.py`.
  - `agent-2`: Dùng `contracts/json_schemas/al_fixtures.json` cho `T07`/`T08` và nối `/al/*` cho `T11`/`T15`.
- **Nguy cơ ảnh hưởng tiến độ:** `R13` (thiếu đủ 100 train + 30 cal ảnh `VERIFIED` thật) và `R20` (thiếu GT frozen trên `test`) — đã có cơ chế fallback an toàn và trạng thái minh bạch `NOT_TESTED_MISSING_GT`.

---

## E. Báo cáo kiểm thử (Bắt buộc — Không tự tạo kết quả)

1. **Đã kiểm tra code (self-review `git diff`) chưa?** `ĐÃ KIỂM TRA` — Toàn bộ file tạo/sửa nằm đúng phân quyền `agent-3`, không chạm `docs/M24*`, `docs2/**`, `source-tool/**`, `ai_engine/**`, `frontend/**`.
2. **Đã chạy unit test chưa?** `PASSED` — `jsonschema` kiểm định 5 JSON schema + `al_fixtures.json` (`exit 0`); 11 test `tests/backend/` (`PASSED` trên PostgreSQL 16).
3. **Đã chạy integration test chưa?** `PASSED` — `pytest tests/backend tests/e2e -v` trên PostgreSQL 16 thật (`m24_postgres` / `m24_test_al`): `12 passed in 21.79s`.
4. **Đã chạy build chưa?** `CHƯA TEST` — Chưa rebuild image Docker `m24_backend` (chỉ xác minh import FastAPI app + 31 OpenAPI paths).
5. **Đã chạy lint và type-check chưa?** `PASSED` (lint) — `ruff check --config backend/pyproject.toml backend contracts/active_learning_interface.py` (`All checks passed!`, `exit 0`); chưa chạy `mypy`.
6. **Kết quả chi tiết từng bài test:**
   | Loại test | Lệnh thực thi | Kết quả (`CHƯA TEST`/`PASSED`/`FAILED`) | Bằng chứng / Output tóm tắt |
   |---|---|---|---|
   | Contract & JSON Schema | `.\.venv\Scripts\python.exe -c "... jsonschema.validate ..."` | `PASSED` | `DEFAULT_CONFIG_HASH=4d869c74...`; 5/5 schema (`al_round`, `al_queue_item`, `al_review_request`, `al_critic_version`, `al_benchmark_report`) `VALID` |
   | Backend DB & API Tests (PostgreSQL 16) | `.\.venv\Scripts\pytest.exe tests/backend -v` | `PASSED` | `11 passed` (`test_al_migration_locks` 5/5, `test_al_review_cvat` 2/2, `test_al_rounds_worker` 2/2, `test_al_train_versions` 2/2) |
   | E2E 35 ảnh + Regression v1 (PostgreSQL 16) | `.\.venv\Scripts\pytest.exe tests/e2e -v` | `PASSED` | `1 passed` (`test_e2e_35_images_two_rounds_web_cvat_and_v1_regression`; tổng `12 passed in 21.79s`) |
   | Lint (Ruff) | `.\.venv\Scripts\ruff.exe check --config backend/pyproject.toml backend contracts/active_learning_interface.py` | `PASSED` | `All checks passed!` (`exit 0`) |
   | Docker rebuild & Live MinIO | — | `CHƯA TEST` | Chưa chạy `docker compose up -d --build` sau code v2 |
7. **Có lỗi nào phát sinh không?**
   - Trong quá trình test đã phát hiện và sửa 3 lỗi thực tế: (1) `backend/migrations/env.py` ghi đè cứng `settings.database_url` bỏ qua URL truyền từ test → đã sửa ưu tiên `config.attributes["sqlalchemy.url"]` / `DATABASE_URL`; (2) tên hàm spy `SAHI`/`DINO` trong test ban đầu không khớp tên thật `run_repair_tool` / `SAHIAdapter.predict` / `GroundingDINOAdapter.predict` → đã cập nhật chính xác; (3) đường dẫn v1 memory là `/memory` (không phải `/memory/stats`) và `/health` dùng `app.db.session.engine` → đã sửa và pass `12/12`.
8. **Những phần nào chưa được kiểm thử?**
   - Kiểm thử tích hợp trực tiếp với module `ai_engine/active_learning/` của `agent-1` (chưa tồn tại) và UI Vue 3 của `agent-2` (chưa kết nối).
   - Rebuild Docker container `m24_backend` với code v2 và kiểm thử trực tiếp MinIO container `m24_minio`.
   - Offline benchmark trên tập `test` có GT thật (`N09` — thuộc `agent-1` `T14`).
9. **Có đảm bảo code không ảnh hưởng đến chức năng cũ (regression) không?**
   - `ĐÃ KIỂM CHỨNG PHÍA BACKEND`: 10 bảng v1 + 2 trigger khóa `v0` vượt qua bài test `UPDATE`/`DELETE` sau migration `0002` (kể cả sau chu trình `downgrade 0001` → `upgrade head`), và 5 endpoint cốt lõi v1 (`/health`, `/datasets`, `/datasets/{id}/images`, `/datasets/{id}/metrics`, `/memory`) cùng toàn bộ 31 OpenAPI path đều hoạt động bình thường. Phần regression UI Vue 3 (`H-v2-2`) thuộc `agent-2` và chưa kiểm chứng ở lượt này.
