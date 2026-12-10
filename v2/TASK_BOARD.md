# v2/TASK_BOARD.MD — BẢNG THEO DÕI TIẾN ĐỘ, NGHIỆM THU & BÀN GIAO v2 (ACTIVE LEARNING CHO CRITIC)

> **Đồng bộ 100% với:** `v2/plan.md`, `v2/AGENT_RULES.md`, `v2/v1-completed-handoff.md`, `docs/` (`M24 - MVP.docx`, `M24_MVP_2_ngay_BE_FE.xlsx`) và `docs2/` (`M24_Active_Learning_Dac_ta.docx`, `M24_Active_Learning_Phan_cong.xlsx`).
> **Bắt buộc trước khi code:** Cả 3 agent (`agent-1`, `agent-2`, `agent-3`) phải đọc kỹ `v2/v1-completed-handoff.md` và toàn bộ file trong `docs/` + `docs2/`. **Tuyệt đối không sửa `TASK_BOARD.md` của bản v1 ở thư mục gốc.**
> **Chủ quản cập nhật:** **`agent-3` (Backend Dev — Integration Owner)** *(chỉ cập nhật theo báo cáo thực tế tại `v2/report/YYYY-MM-DD/`; không tự suy đoán tiến độ)*.
> **Cập nhật lần cuối:** `2026-12-09` *(`agent-3` đã hoàn tất `T01`, `T05`, `T09`, `T06`, `T12` và chạy `12/12 PASSED` pytest Backend + E2E 35 ảnh trên PostgreSQL 16; `T16`/`T17` đang chờ `agent-1` và `agent-2` ghép nhánh để chốt `AL-IC4`)*.

---

## 0. TÓM TẮT NỀN TẢNG v1 ĐÃ HOÀN THÀNH (`main` `d00ba8b`)

> Xem chi tiết đầy đủ từng phân hệ, 10 bảng PostgreSQL 16, 26 OpenAPI route, 5 màn hình Vue 3 và 5 điểm cảnh báo kế thừa tại [`v2/v1-completed-handoff.md`](v1-completed-handoff.md).

| Phân hệ v1 | Chủ sở hữu | Hiện trạng thực tế trên `main` (`d00ba8b`) |
|---|---|---|
| **AI Engine & Training** | `agent-1` (AI Engineer) | Đã có `best-mvp.pt` (YOLO26n, 10 lớp BDD100K), `ai_engine/` (YOLO `v0`, Critic 4 cờ, SAHI/DINO, Merge/Diff, Evaluation), `training/`, `tests/fixtures/`, `tests/ai/` (`17 passed, 1 skipped` trong môi trường cũ; `best-mvp.pt` chạy thật trong Docker). |
| **Frontend Web App** | `agent-2` (Frontend Dev — Vue 3) | Đã hoàn tất 5 màn hình Vue 3 + TS (**Light-First Neutral Studio**), đấu **26/26 route API thật** (`VITE_USE_MOCK=false`), Zoom `100%–600%` + Pan khóa biên + lớp SVG `1:1` sắc nét; **24/24 Vitest pass**, `eslint`/`vue-tsc`/`vite build` `exit 0`. |
| **Backend & Docker** | `agent-3` (Backend Dev & IO) | Đã hoàn tất FastAPI + **PostgreSQL 16** (10 bảng + 2 trigger `v0` bất biến + 16 dòng `memory_stats` cold-prior) + Alembic `0001` + **26 OpenAPI routes** + SAHI/DINO CPU + `QualityStatus` + Docker Compose chạy 1 lệnh. *(Lưu ý: bỏ qua `source-tool/`, chưa có `tests/backend/` và `tests/e2e/` ở v1 — sẽ tạo bắt buộc ở v2).* |

---

## 1. TỔNG QUAN TIẾN ĐỘ GIAI ĐOẠN v2 (`T01`–`T17` — 166 GIỜ, `D1`–`D12`)

| Chỉ số | `agent-1` (AI Engineer) | `agent-2` (Frontend Dev — Vue 3) | `agent-3` (Backend Dev & IO) | Tổng giai đoạn v2 |
|---|---:|---:|---:|---:|
| **Tổng số task v2** | 6 (`T02, T03, T04, T10, T13, T14`) | 4 (`T07, T08, T11, T15`) | 7 (`T01, T05, T06, T09, T12, T16, T17`) | **17** |
| **TODO** | 6 | 4 | 0 | **10** |
| **IN_PROGRESS** | 0 | 0 | 1 | **1** |
| **BLOCKED** | 0 | 0 | 0 | **0** |
| **REVIEW / TESTING** | 0 | 0 | 1 | **1** |
| **DONE** | 0 | 0 | 5 | **5** |
| **Tổng giờ dự kiến (tối đa 8h/ngày)** | **56.0h** (`D2`–`D10`) | **40.0h** (`D2`–`D10`) | **70.0h** (`D1`–`D12`) | **166.0h** |

---

## 2. BẢNG THEO DÕI MỐC TÍCH HỢP v2 (INTEGRATION GATES)

| Mốc | Thời điểm | Task | Mục tiêu Gate | Trạng thái | Bằng chứng / Ghi chú |
|---|---|---|---|---|---|
| **AL-M0** | **D1** | `T01` | 3 agent đọc xong `v2/v1-completed-handoff.md`, `docs/`, `docs2/`; `agent-3` khóa `contracts/active_learning_contract.md`, `active_learning_interface.py`, JSON fixtures, manifest `train/cal/test` theo `source_group`, `class_map`, ngưỡng khởi tạo (`E/L/M/D/Q`, `B`, `seed`); tách 3 worktree v2 | `DONE` | Đã khóa `contracts/active_learning_contract.md`, `contracts/active_learning_interface.py` (`DEFAULT_CONFIG_HASH=4d869c74...`), 5 JSON Schema + `al_fixtures.json` (`jsonschema` valid `exit 0`) |
| **AL-IC1** | **Cuối D4** | `T02`–`T05`, `T07`–`T09` | AI xong features + heuristic `0–100` + sampler `top/audit`; PostgreSQL chạy sạch migration `0002` + khóa `v0`/`IN_REVIEW`; Review Web/CVAT `409`/`422`/idempotency tạo `VERIFIED`; FE Vue 3 xong Queue & Review chạy fixture | `TODO` | Chưa thực hiện |
| **AL-IC2** | **Cuối D8** | `T06`, `T10`–`T13` | API `/al/rounds` + worker chọn ảnh retry không trùng, tách `SAHI`/`DINO`; ghép box `1–1` tạo nhãn `y` từ `VERIFIED`; FE tắt fixture nối 100% API thật (`409`/`422`); worker học lại + Logistic Regression + gate `train/cal` + `CriticVersion`/rollback chạy sạch | `TODO` | Chưa thực hiện |
| **AL-IC3** | **Cuối D10** | `T14`, `T15` | Benchmark offline trên `test` frozen xuất CSV + báo cáo (`random 5 seed mean ± std`, `heuristic + audit`, `Critic học lại + audit`, thiếu GT ghi `Chưa kiểm tra`/`N/A`); FE xong màn kết quả vòng, version Critic & benchmark | `TODO` | Chưa thực hiện |
| **AL-IC4** | **Cuối D12** | `T16`, `T17` | E2E thật **≥30 ảnh qua 2 vòng** (Web & CVAT), retry/rollback pass; 0 regression v1; hoàn thiện README, OpenAPI, migration, `docs/known_limitations.md`, đủ 10 tiêu chí **`N01`–`N10`** & Báo cáo Nghiệm thu Cuối v2 | `TODO` | Chưa thực hiện |

---

## 3. DANH SÁCH TASK CHI TIẾT v2 (17 TASK — NHÓM RÕ THEO 3 AGENT Y HỆT BẢN v1)

> Trạng thái hợp lệ: `TODO` | `IN_PROGRESS` | `BLOCKED` | `REVIEW` | `TESTING` | `DONE`
> Trạng thái kiểm thử: `CHƯA TEST` | `PASSED` | `FAILED`

### 3.1. Nhóm công việc `agent-1` — AI Engineer (`6 task` — `56.0h`)

| Task ID | Owner | Lịch (Ngày:giờ) | Ưu tiên | Giờ dự kiến | Tên công việc & Đầu ra chính | Phụ thuộc | Tiêu chí `N` | Trạng thái | % Xong | Kết quả Test | Blocker / Bằng chứng |
|---|---|---|---|---:|---|---|---|---|---:|---|---|
| **T02** | `agent-1` (AI) | `D2:6` | P0 | 6.0h | Trích đặc trưng cấp ảnh từ `v0` (`features.py` + test ảnh rỗng, box lỗi/nhỏ/trùng, cờ `missing_signals`) | `T01` | `N01` | `TODO` | 0% | `CHƯA TEST` | Chờ chốt `T01` |
| **T03** | `agent-1` (AI) | `D3:6` | P0 | 6.0h | Chấm điểm heuristic `0–100` và lý do (`heuristic_scorer.py`, `S = min(100, 30E+25L+20M+15D+10Q)`, `config_hash`) | `T02` | `N01` | `TODO` | 0% | `CHƯA TEST` | Không gọi là xác suất |
| **T04** | `agent-1` (AI) | `D4:6` | P0 | 6.0h | Chọn `top-risk` và `audit` ngẫu nhiên (`sampler.py`, `min(B,N)`, `seed`, hòa theo `image_id`, loại `test`/đã review) | `T03` | `N02` | `TODO` | 0% | `CHƯA TEST` | Mở khóa `T06` cho `agent-3` |
| **T10** | `agent-1` (AI) | `D5:6; D6:4` | P0 | 10.0h | Tạo nhãn lỗi `y` từ review `VERIFIED` (`error_labeler.py`, ghép box `1–1` cùng lớp `IoU >= 0.5`) | `T02`, `T09` | `N05, N06` | `TODO` | 0% | `CHƯA TEST` | Chỉ nhận `VERIFIED`; mở khóa `T12`/`T13` |
| **T13** | `agent-1` (AI) | `D7:8; D8:6` | P0 | 14.0h | Học lại Critic Logistic Regression & cổng `train`/`cal` (`trainer.py`, `≥100/20`, `≥30/5`, `PR-AUC` & `yield@B`, fallback) | `T10` | `N06, N08` | `TODO` | 0% | `CHƯA TEST` | Cấm `test`; không đạt giữ bản cũ |
| **T14** | `agent-1` (AI) | `D9:8; D10:6` | P0 | 14.0h | Benchmark offline `random (5 seed) / heuristic / Critic học lại` (`benchmark.py`, manifest, raw CSV, `docs/ai_benchmark.md`) | `T04`, `T12`, `T13` | `N09` | `TODO` | 0% | `CHƯA TEST` | Mẫu số 0 ghi `N/A`; thiếu GT không bịa |

### 3.2. Nhóm công việc `agent-2` — Frontend Dev Vue.js 3 (`4 task` — `40.0h`)

| Task ID | Owner | Lịch (Ngày:giờ) | Ưu tiên | Giờ dự kiến | Tên công việc & Đầu ra chính | Phụ thuộc | Tiêu chí `N` | Trạng thái | % Xong | Kết quả Test | Blocker / Bằng chứng |
|---|---|---|---|---:|---|---|---|---|---:|---|---|
| **T07** | `agent-2` (FE) | `D2:6; D3:4` | P0 | 10.0h | Màn danh sách chọn ảnh vòng học (fixture) (`ActiveLearningQueueView.vue`, điểm/lý do/`top`-`audit`/trạng thái/`quality_status`) | `T01` | `N04` | `TODO` | 0% | `CHƯA TEST` | Chỉ Vue 3 (cấm React); không tự tính điểm |
| **T08** | `agent-2` (FE) | `D4:6; D5:6` | P0 | 12.0h | Màn review & đối chiếu phiên bản (`ReviewQueueView.vue` nâng cấp overlay `v0`/candidate/`VERIFIED`, SVG `1:1`, xác nhận toàn ảnh) | `T07` | `N04, N05` | `TODO` | 0% | `CHƯA TEST` | Giữ nguyên Zoom/Pan SVG `1:1` của v1 |
| **T11** | `agent-2` (FE) | `D7:8` | P0 | 8.0h | Nối UI Vue 3 với 100% API thật & xử lý lỗi (`409` stale version reload, `422` lỗi box/CVAT, loading & retry an toàn) | `T06`, `T08`, `T09` | `N04, N05, N07` | `TODO` | 0% | `CHƯA TEST` | Tắt fixture (`VITE_USE_MOCK=false`) |
| **T15** | `agent-2` (FE) | `D9:6; D10:4` | P0 | 10.0h | Màn kết quả các vòng, version Critic & benchmark (`ActiveLearningResultsView.vue`, nút retrain/rollback, `docs/demo_script.md`) | `T11`, `T12` | `N04, N09` | `TODO` | 0% | `CHƯA TEST` | Thiếu GT ghi minh bạch `Chưa kiểm tra` |

### 3.3. Nhóm công việc `agent-3` — Backend Dev & Integration Owner (`7 task` — `70.0h`)

| Task ID | Owner | Lịch (Ngày:giờ) | Ưu tiên | Giờ dự kiến | Tên công việc & Đầu ra chính | Phụ thuộc | Tiêu chí `N` | Trạng thái | % Xong | Kết quả Test | Blocker / Bằng chứng |
|---|---|---|---|---:|---|---|---|---|---:|---|---|
| **T01** | `agent-3` (BE/IO) | `D1:6` | P0 | 6.0h | Chốt contract v2, group split manifest, cấu hình khởi tạo & JSON fixtures (`contracts/active_learning_*`) | — | `N01, N02, N06` | `DONE` | 100% | `PASSED` | `contracts/active_learning_contract.md`, `active_learning_interface.py`, 5 schema + `al_fixtures.json` (`jsonschema` valid) |
| **T05** | `agent-3` (BE) | `D2:8` | P0 | 8.0h | PostgreSQL 16 migration `0002_active_learning.py` & khóa toàn vẹn dữ liệu (FK, UNIQUE, khóa `IN_REVIEW`, test `v0` bất biến) | `T01` | `N03, N06` | `DONE` | 100% | `PASSED` | `tests/backend/test_al_migration_locks.py` (`5/5 PASSED` trên PostgreSQL 16, gồm downgrade/re-upgrade & 2 trigger `v0`) |
| **T09** | `agent-3` (BE) | `D3:8; D4:8` | P0 | 16.0h | Liên kết review Web/CVAT tạo `VERIFIED` (`reviewed_version_id`, `409`/`422`, `idempotency_key`, transaction + append-only feedback) | `T05` | `N03, N05` | `DONE` | 100% | `PASSED` | `tests/backend/test_al_review_cvat.py` (`2/2 PASSED` trên PostgreSQL 16 — Web & CVAT dùng chung service + `confirm_full_image`) |
| **T06** | `agent-3` (BE) | `D5:8; D6:4` | P0 | 12.0h | API vòng `/al/rounds` (`202`, `/queue`) & worker chấm điểm/chọn ảnh (checkpoint, retry idempotent, tách rời `SAHI`/`DINO`) | `T05`, `T04` | `N02, N03, N07` | `DONE` | 100% | `PASSED` | `tests/backend/test_al_rounds_worker.py` (`2/2 PASSED`; spy assert `0` lượt gọi `SAHI`/`DINO`; tự nối `ai_engine.active_learning` khi `agent-1` merge) |
| **T12** | `agent-3` (BE) | `D7:8; D8:6` | P0 | 14.0h | Worker học lại `/al/train`, snapshot `train`/`cal` loại `test`, `CriticVersion` registry, active pointer & rollback có log | `T06`, `T10` | `N06, N08` | `DONE` | 100% | `PASSED` | `tests/backend/test_al_train_versions.py` (`2/2 PASSED`; anti-leakage `test`/group, Data Gate fallback, `cal` Gate, SHA-256 `artifact_hash`, rollback) |
| **T16** | `agent-3` (BE/IO) | `D11:8` | P0 | 8.0h | Tích hợp E2E ≥30 ảnh 2 vòng (Web & CVAT), retry worker, rollback Critic & kiểm thử hồi quy toàn bộ v1 (`tests/e2e/test_al_e2e.py`) | `T12`, `T13`, `T14`, `T15` | `N03, N05, N07, N08, N10` | `TESTING` | 85% | `PASSED` | Backend E2E 35 ảnh 2 vòng Web+CVAT `1/1 PASSED` (`12/12` tổng pytest); chờ `agent-1` & `agent-2` chốt tích hợp UI/AI |
| **T17** | `agent-3` (BE/IO) | `D12:6` | P0 | 6.0h | Đóng gói bàn giao tái lập (README, OpenAPI, migration, config/manifest, `known_limitations.md`) & Báo cáo Nghiệm thu `N01`–`N10` | `T16` | `N10` | `IN_PROGRESS` | 70% | `CHƯA TEST` | Đã tạo `docs/known_limitations.md` & báo cáo ngày `agent-3.md`; chờ `agent-1` & `agent-2` để chốt `final-acceptance.md` |

---

## 4. BẢNG THEO DÕI 10 TIÊU CHÍ NGHIỆM THU v2 (`N01`–`N10`)

> **Cảnh báo (Zero Fabrication):** Chỉ cập nhật cột `Kết quả` và `Bằng chứng thực tế` sau khi chạy kiểm tra thật. **Cột gợi ý bằng chứng không phải là kết quả đã đạt; không coi fixture/mock là đạt nghiệm thu thực tế.**

| Mã | Nhóm | Tiêu chí nghiệm thu (theo `docs2/M24_Active_Learning_Phan_cong.xlsx`) | Cách kiểm tra | Phụ trách | Task liên quan | Kết quả | Bằng chứng thực tế |
|---|---|---|---|---|---|---|---|
| **N01** | Chấm điểm | Điểm heuristic `0–100`, có lý do ngắn và cờ thiếu dữ liệu; không gọi là xác suất đã hiệu chuẩn | Fixture ảnh rỗng, conf thấp, box nhỏ, trùng, sai biên; kiểm giá trị và nhãn | `agent-1` | `T01, T02, T03` | `Chưa kiểm tra` | — |
| **N02** | Chọn ảnh | Chọn đúng `min(B, N)`, không trùng lặp, có audit theo `seed`; loại `test` và ảnh đã review/mở | `N=50, B=10` (8 top + 2 audit), seed lặp, `B=0/1`, `N<B`; loại `test`/đã review | `agent-1` | `T01, T04, T06` | `Chưa kiểm tra` | — |
| **N03** | Toàn vẹn dữ liệu | `v0` bất biến; phản hồi đúng phiên bản (`409` khi cũ), gửi lặp không ghi nhận trùng | So hash `v0` trước/sau; gửi lại cùng key; sai version trả `409`; kiểm số record DB | `agent-3` | `T05, T06, T09, T16` | `PASSED (Backend PG16)` | `test_al_migration_locks.py` (5/5), `test_al_review_cvat.py` (2/2), `test_al_e2e.py` (hash `v0` 35 ảnh bất biến trước/sau) |
| **N04** | Giao diện Web | UI Vue 3 hiển thị điểm, lý do, nguồn chọn (`top`/`audit`), phiên bản, trạng thái và kết quả vòng | Mở danh sách, ảnh chi tiết và kết quả vòng; kiểm loading/lỗi `409`/`422`, thiếu số liệu | `agent-2` | `T07, T08, T11, T15` | `Chưa kiểm tra` | — |
| **N05** | Nhãn lỗi học | Chỉ review toàn ảnh (`VERIFIED`) mới tạo nhãn lỗi `y`; Web và CVAT cùng quy tắc | Thêm/xóa/sửa lớp/tọa độ (`y=1`); ảnh đúng (`y=0`); review dở & CVAT thiếu mapping bị loại | `agent-3` | `T08, T09, T10, T11, T16` | `PASSED (Backend PG16)` | `test_al_review_cvat.py` (2/2) + `test_al_e2e.py` (`complete=false` & `confirm_full_image=false` tạo `0` feedback; `true` tạo `y` đồng nhất) |
| **N06** | Chống rò rỉ dữ liệu | Chia `train`/`cal`/`test` theo nhóm nguồn; `test` không bao giờ vào học hay điều chỉnh | Đối chiếu manifest/hash; chạy gate thiếu & đủ dữ liệu fixture; assert 0 ảnh `test` | `agent-1` | `T01, T05, T10, T12, T13` | `Chưa kiểm tra (chờ agent-1)` | Backend `T12` đã pass anti-leakage (`test_al_train_versions.py`: `0` ảnh `test`, chặn trùng `source_group`) |
| **N07** | Chạy nền & Tách luồng | Worker retry không nhân bản; tách lựa chọn review khỏi routing `SAHI`/`DINO` | Giả lập timeout/retry, score lỗi; kiểm fallback và log; assert 0 lượt gọi `SAHI`/`DINO` | `agent-3` | `T06, T11, T16` | `PASSED (Backend PG16)` | `test_al_rounds_worker.py` (2/2) + `test_al_e2e.py` (spy assert `0` lần gọi `run_repair_tool`/`SAHIAdapter`/`GroundingDINOAdapter`/`choose_next_action`, retry 0 trùng) |
| **N08** | Học lại an toàn | Model mới có version + hash, chỉ kích hoạt khi đạt gate `cal`; fallback/rollback | Fixture thiếu/đủ nhãn, `cal` kém/tốt; kiểm active pointer, giữ bản cũ & rollback vòng mới | `agent-1` | `T12, T13, T16` | `Chưa kiểm tra (chờ agent-1)` | Backend `T12` đã pass fixture gate + SHA-256 `artifact_hash` + `ACTIVATE`/`REJECT_GATE`/`ROLLBACK` (`test_al_train_versions.py`) |
| **N09** | Đánh giá khoa học | Benchmark cùng `test` frozen, `v0`, `B`, quy tắc `y`; random 5 `seed`, `yield@B`, `recall@B` | Chạy script trên cùng pool/`B`; kiểm raw CSV & báo cáo; mẫu số 0 ghi `N/A`, không bịa | `agent-1` | `T14, T15` | `Chưa kiểm tra` | — |
| **N10** | Thực tế & Bàn giao | Demo E2E ≥30 ảnh, 2 vòng Web/CVAT, bàn giao tái lập và ghi rõ hạn chế đã biết | Chạy 2 vòng trên pool demo; kiểm log, README, OpenAPI, migration; fallback nếu thiếu dữ liệu | `agent-3` | `T16, T17` | `Chưa kiểm tra` | — |

---

## 5. CHECKLIST TÍCH HỢP & KHÔNG PHÁ VỠ HỒI QUY v1 (`H-v2-1`..`H-v2-5`)

| ID | Hạng mục xác minh bắt buộc trước Gate `AL-IC4` | Owner | Trạng thái | Bằng chứng |
|---|---|---|---|---|
| **H-v2-1** | 26 endpoint v1, 10 bảng PostgreSQL v1 và 2 trigger khóa `v0` hoạt động bình thường sau `alembic upgrade head` (`0002_active_learning.py`) | `agent-3` | `PASSED` | `test_al_migration_locks.py` (`5/5`) + `test_al_e2e.py` (`/health`, `/datasets`, `/images`, `/metrics`, `/memory`, 31 OpenAPI paths) |
| **H-v2-2** | 5 màn hình Vue 3 v1 (gồm Zoom/Pan SVG `1:1` sắc nét), `24/24` Vitest v1 + bộ test Active Learning v2 + `eslint`/`vue-tsc`/`vite build` đều `PASSED` | `agent-2` | `Chưa kiểm tra` | — |
| **H-v2-3** | E2E thật chạy trọn ≥30 ảnh qua 2 vòng (Web UI & CVAT COCO), kiểm chứng `409`/`422`, retry không trùng, tách `SAHI`/`DINO` và `v0` bất biến 100% | `agent-3` + `agent-1` | `Chưa kiểm tra` | — |
| **H-v2-4** | Học lại Critic kiểm chứng chống rò rỉ `test`, cổng dữ liệu/`cal`, fallback giữ bản cũ, lưu `artifact_hash` và rollback có log kiểm toán | `agent-1` + `agent-3` | `Chưa kiểm tra` | — |
| **H-v2-5** | Đủ tài liệu bàn giao tái lập (`README.md`, Docker 1 lệnh, OpenAPI, migration `0002`, manifest/config, `known_limitations.md`) & giữ nguyên 100% `docs/`, `docs2/`, `source-tool/` và bộ tài liệu gốc bản v1 | `agent-3` | `Chưa kiểm tra` | — |

---

## 6. BẢNG THEO DÕI RỦI RO ĐANG MỞ v2 (`R13`–`R20`)

| ID | Rủi ro v2 | Mức độ | Owner | Trạng thái | Hành động giảm thiểu hiện tại |
|---|---|---|---|---|---|
| **R13** | Không đủ `≥100 train` / `≥30 cal` ảnh `VERIFIED` thật trong 12 ngày | High | `agent-1` + `agent-3` | `Open` | Demo thực tế cơ chế fallback giữ `heuristic_v0` + log lý do; test gate & rollback bằng fixture có ghi nhãn minh bạch |
| **R14** | Rò rỉ ảnh cùng chuỗi/nguồn (`source_group`) giữa `train`/`cal`/`test` | High | `agent-1` + `agent-3` | `Open` | Split theo `source_group` + lọc trùng SHA-256 ở `T01`; assert 0 ảnh `test` trong snapshot `T12` và trainer `T13` |
| **R15** | Hai người review song song hoặc gửi lặp làm hỏng phiên bản / trùng feedback | High | `agent-3` | `Open` | Partial unique index khóa review mở ở `T05`; bắt buộc kiểm `reviewed_version_id` (`409`) & `idempotency_key` ở `T09` |
| **R16** | Lệch quy tắc tạo nhãn lỗi `y` giữa Web Review và CVAT COCO `import-review` | High | `agent-3` + `agent-1` | `Open` | Dùng chung service `T09` + hàm ghép box `1–1` (`T10`); kiểm chứng round-trip bắt buộc ở `T09` & `T16` |
| **R17** | Nhầm lẫn luồng Active Learning với Orchestrator gọi `SAHI`/`DINO` của v1 | Medium | `agent-3` | `Open` | Tách biệt hoàn toàn `al_round_service.py` khỏi `orchestrator.py`; test ở `T06` assert `0` lượt gọi `SAHI`/`DINO` |
| **R18** | Phá vỡ 26 API, 2 trigger `v0` hoặc 5 màn hình Vue 3 của bản v1 | High | Cả 3 agent | `Open` | Chỉ mở rộng additive qua migration `0002` & prefix `/al/*`; chạy regression v1 bắt buộc tại `AL-IC2` và `T16` |
| **R19** | Sửa nhầm `source-tool/backend/` hoặc ghi đè tài liệu bản v1 ở thư mục gốc | Medium | Cả 3 agent | `Open` | Khóa cấm đụng `source-tool/**` và tài liệu v1 gốc trong `v2/AGENT_RULES.md`; kiểm `git diff --name-only --cached` |
| **R20** | Thiếu nhãn GT thật trên tập `test` đóng băng để tính `yield@B`/`recall@B` | Medium | `agent-1` + `agent-2` | `Open` | Benchmark fixture có ghi chú rõ; với dữ liệu thật ghi minh bạch `Chưa kiểm tra (thiếu GT)` và `N/A` khi mẫu số 0 |
