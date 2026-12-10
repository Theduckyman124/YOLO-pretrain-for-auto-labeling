# TASK_BOARD.MD — BẢNG THEO DÕI TIẾN ĐỘ, NGHIỆM THU & BÀN GIAO TEST (M24)

> **Đồng bộ 100% với:** `plan.md`, `AGENT_RULES.md` và 2 tài liệu đặc tả gốc trong `docs/` (`docs/M24 - MVP.docx`, `docs/M24_MVP_2_ngay_BE_FE.xlsx`).
> **Bắt buộc trước khi code:** Cả 3 agent (`agent-1`, `agent-2`, `agent-3`) phải đọc kỹ toàn bộ file trong `docs/` để bám sát luồng nghiệp vụ.
> **Chủ quản cập nhật:** **`agent-3` (Backend Dev — Integration Owner)** (chỉ cập nhật theo báo cáo thực tế; không tự suy đoán tiến độ).
> **Cập nhật lần cuối:** `2026-12-05` (Đã chốt phân công `agent-1` AI Engineer, `agent-2` Frontend Dev, `agent-3` Backend Dev/IO — chưa bắt đầu code).

---

## 1. TỔNG QUAN TIẾN ĐỘ

| Chỉ số | `agent-1` (AI Engineer) | `agent-2` (Frontend Dev) | `agent-3` (Backend Dev & IO) | Tổng toàn dự án |
|---|---:|---:|---:|---:|
| **Tổng số task** | 8 (`A1-01`..`A1-08`) | 6 (`A2-01`..`A2-06`) | 9 (`A3-00`..`A3-08`) | **23** *(21 task D1–D2 ánh xạ 30 task `.xlsx` + 2 task D3 bàn giao Test `.docx`)* |
| **TODO** | 8 | 6 | 9 | **23** |
| **IN_PROGRESS** | 0 | 0 | 0 | **0** |
| **BLOCKED** | 0 | 0 | 0 | **0** |
| **REVIEW / TESTING** | 0 | 0 | 0 | **0** |
| **DONE** | 0 | 0 | 0 | **0** |
| **Giờ dự kiến (D1 / D2 / D3)** | 6.0h / 8.0h / 3.0h *(không tính GPU)* | 7.0h / 8.0h / *(hỗ trợ demo)* | 7.0h / 8.0h / 3.0h | **20.0h / 24.0h / 6.0h** |

---

## 2. BẢNG THEO DÕI MỐC TÍCH HỢP (INTEGRATION GATES)

| Mốc | Thời điểm | Mục tiêu Gate | Trạng thái | Bằng chứng / Ghi chú |
|---|---|---|---|---|
| **M0** | D1 (`2026-12-05`) 0h–2h | 3 agent đọc xong `docs/`; `agent-3` tạo initial commit trên `main`, khóa `contracts/` (BDD100K `class_map.json`, 7 thực thể DB, state machine 6 bước, 4 cờ Critic, `max_actions`/`budget_ms`, CVAT COCO); tạo 3 worktree | `TODO` | Chưa thực hiện |
| **IC1 (Gate D1)** | Cuối D1 (`2026-12-05`) | FastAPI/SQLite + Upload BDD100K/ZIP-safe + Job `202` + YOLO chạy thật sinh `v0` bất biến + QA/CVAT Fixtures + FE Upload/Inspector chạy được; nộp đủ báo cáo D1 | `TODO` | Chưa thực hiện |
| **IC2** | Trưa D2 (`2026-12-06`) | Critic 4 cờ + SAHI/DINO (hoặc fallback `REVIEW`) + Orchestrator (`budget_ms`, audit `LOW_RISK` theo `seed`) + CVAT Export/`import-review` & Web Review `VERIFIED` + `MemoryStat` idempotent + FE tắt Mock nối 100% API thật | `TODO` | Chưa thực hiện |
| **IC3 (Gate D2)** | Cuối D2 (`2026-12-06`) | Regression API/AI/UI pass; demo E2E thật **≥30 ảnh BDD100K** pass; đạt `AC01`–`AC16`; hoàn thiện README, `known_limitations.md`, `ai_benchmark.md`, `demo_script.md` | `TODO` | Chưa thực hiện |
| **IC4 (Gate D3)** | Cuối D3 (`2026-12-07`) | Chạy batch thông suốt đủ **1.000 ảnh BDD100K** (0 crash/kẹt trạng thái); xác minh vòng lặp **Export COCO → CVAT → `import-review`**; đạt 5/5 Checklist `H1`–`H5` bàn giao đội Test & Báo cáo Nghiệm thu Cuối | `TODO` | Chưa thực hiện |

---

## 3. DANH SÁCH TASK CHI TIẾT (23 TASK — PHÂN CHIA THEO 3 AGENT)

> Trạng thái hợp lệ: `TODO` | `IN_PROGRESS` | `BLOCKED` | `REVIEW` | `TESTING` | `DONE`
> Trạng thái kiểm thử: `CHƯA TEST` | `PASSED` | `FAILED`

| Task ID | Mã M24 gốc | Owner | Hạn | Ưu tiên | Giờ dự kiến | Tên công việc | Phụ thuộc | Tiêu chí AC | Trạng thái | % Xong | Kết quả Test | Blocker / Bằng chứng |
|---|---|---|---|---|---:|---|---|---|---|---:|---|---|
| **A1-01** | `AI02`, `.docx` AI D2 | `agent-1` (AI) | D1 | P0 | 2.0h | Detection Engine Interface, YOLO Pretrained Inference (`v0`) & Smoke Test | `A3-00` | AC03 | `TODO` | 0% | `CHƯA TEST` | Ưu tiên làm đầu sau M0 để mở khóa `A3-03` |
| **A1-02** | `AI01`, `BA02`, `.docx` AI D1 | `agent-1` (AI) | D1 | P0 | 2.0h | Kiểm Tra 1.000 Ảnh BDD100K/GT, Map Lớp, Split Theo Nguồn & Convert YOLO | `A3-00` | AC13, AC16 | `TODO` | 0% | `CHƯA TEST` | Chờ đường dẫn 1.000 ảnh BDD100K |
| **A1-03** | `AI03`, `QA01`, `.docx` Test Prep | `agent-1` (AI) | D1 | P0 | 2.0h | Khởi Chạy Fine-Tune YOLO & Bộ QA Fixtures / CVAT COCO Mẫu | `A1-01`, `A1-02` | AC01, AC04, AC13 | `TODO` | 0% | `CHƯA TEST` | Lưu ý MX150 2GB VRAM (`R10`) |
| **A1-04** | `AI04`, `QA03`, `.docx` B3–B4 | `agent-1` (AI) | D2 | P0 | 3.0h | Critic (4 Cờ Chuẩn), SAHI & Grounding DINO Adapters, Merge/Diff Engine | `A1-01`, `A3-00` | AC04, AC06, AC11 | `TODO` | 0% | `CHƯA TEST` | Bắt buộc fallback `unavailable` (`R02`) |
| **A1-05** | `AI05`, `QA04`, `.docx` B6 | `agent-1` (AI) | D2 | P0 | 2.0h | Hàm Matching/Precision/Recall/F1/New-FP/`edit_rate` & Cold Prior/Calibration | `A1-04` | AC07, AC09, AC16 | `TODO` | 0% | `CHƯA TEST` | Cấm dùng tập `test` (`R09`) |
| **A1-06** | `AI06` | `agent-1` (AI) | D2 | P0 | 1.5h | Đánh Giá Checkpoint, Khóa Weights/Config & Benchmark Smoke | `A1-03`, `A1-05` | AC13, AC16 | `TODO` | 0% | `CHƯA TEST` | — |
| **A1-07** | `QA03–05` (Auto-E2E) | `agent-1` (AI) | D2 | P0 | 1.5h | Bộ Kiểm Thử Tự Động E2E ≥30 Ảnh BDD100K & Resilience Regression Suite | `A3-04`, `A3-06`, `A1-06` | AC09, AC10, AC11, AC12 | `TODO` | 0% | `CHƯA TEST` | — |
| **A1-08** | `.docx` AI D3 | `agent-1` (AI) | D3 | P0 | 3.0h | Chạy Thử Nghiệm & Benchmark Toàn Bộ 1.000 Ảnh BDD100K, Xử Lý Ca OOM | `A1-07`, `A3-07` | AC11, AC12, AC13, AC16 | `TODO` | 0% | `CHƯA TEST` | Gate D3 theo `.docx` |
| **A2-01** | `FE01` *(Vue 3)* | `agent-2` (FE) | D1 | P0 | 2.0h | Khởi Tạo Vue.js 3 / TypeScript (Vite), Layout Tối Giản, API Client & Mock Fixture | `A3-00` | AC15 | `TODO` | 0% | `CHƯA TEST` | UI tối giản dùng Vue.js 3, ưu tiên API thật |
| **A2-02** | `FE02`, `QA02` | `agent-2` (FE) | D1 | P0 | 2.0h | Dataset Upload BDD100K, Tạo Job (`max_actions`, `budget_ms`) & Polling Progress | `A2-01` *(nối `A3-02`)* | AC01, AC02, AC15 | `TODO` | 0% | `CHƯA TEST` | — |
| **A2-03** | `FE03`, `.docx` FE | `agent-2` (FE) | D1 | P0 | 3.0h | Annotation Inspector: Overlay Box, Class, Confidence, Nguồn, Before/After (`v0`/`v1`/`VERIFIED`) | `A2-01` *(khớp `A1-01`, nối `A3-03`)* | AC03, AC04, AC06, AC15 | `TODO` | 0% | `CHƯA TEST` | — |
| **A2-04** | `FE04`, `BA05`, `QA04`, `.docx` B5 | `agent-2` (FE) | D2 | P0 | 3.0h | Review Queue, Thêm/Sửa/Xóa Box, Xác Nhận Toàn Ảnh & CVAT COCO Export/`import-review` | `A2-03` *(nối `A3-05`, `A3-06`)* | AC08, AC10, AC15 | `TODO` | 0% | `CHƯA TEST` | Không tự gắn `VERIFIED` ở client |
| **A2-05** | `FE05` | `agent-2` (FE) | D2 | P0 | 2.0h | Agent Trace, `MemoryStat` & Metrics (`edit_rate`) Dạng Bảng + 100% API Thật | `A2-02`, `A3-04`, `A3-06` | AC05, AC07, AC15, AC16 | `TODO` | 0% | `CHƯA TEST` | Tắt mock (`VITE_USE_MOCK=false`) |
| **A2-06** | `FE06`, `BA03`, `QA05`, `.docx` FE D3 | `agent-2` (FE) | D2 | P0 | 3.0h | Tích Hợp UI/API Thật, Sửa Lỗi UI P0, Kịch Bản Demo & Hướng Dẫn Thao Tác CVAT | `A2-04`, `A2-05`, `A3-07` | AC12, AC14, AC15 | `TODO` | 0% | `CHƯA TEST` | Hỗ trợ xem kết quả 1.000 ảnh ở D3 |
| **A3-00** | `BA01` + `.docx` D1 | `agent-3` (BE/IO) | D1 | P0 | 0.5h | Khởi Tạo Repo Baseline & Chốt Shared Contracts (M0 — BDD100K) | — | BA01, R03 | `TODO` | 0% | `CHƯA TEST` | Chờ xác nhận BDD100K & `class_map` |
| **A3-01** | `BE01`, `.docx` BE D1 | `agent-3` (BE) | D1 | P0 | 2.0h | Khung FastAPI, SQLite Schema (7 Thực Thể Chuẩn), Repositories, Health & OpenAPI | `A3-00` | AC02, AC14 | `TODO` | 0% | `CHƯA TEST` | — |
| **A3-02** | `BE02`, `QA02`, `.docx` B1 | `agent-3` (BE) | D1 | P0 | 2.0h | Dataset Upload BDD100K (Validate/Hash/ZIP-Safe) & Async Job API + Worker (`max_actions`, `budget_ms`) | `A3-01` | AC01, AC02, AC11 | `TODO` | 0% | `CHƯA TEST` | — |
| **A3-03** | `BE03`, `.docx` BE D2 | `agent-3` (BE) | D1 | P0 | 2.5h | State Machine 6 Bước (`CREATED`→`VERIFIED`), Adapters, Immutable `v0` & `ActionEvent` Log | `A3-02`, `A1-01` | AC03, AC06, AC11 | `TODO` | 0% | `CHƯA TEST` | — |
| **A3-04** | `BE04`, `QA03`, `.docx` B4 | `agent-3` (BE) | D2 | P0 | 2.0h | Orchestrator Routing (`max_actions`, `budget_ms`), Audit `LOW_RISK` theo `seed`, Timeout/Retry/Cancel | `A3-03`, `A1-04` | AC05, AC11 | `TODO` | 0% | `CHƯA TEST` | — |
| **A3-05** | `BE05`, `QA04`, `.docx` B6 | `agent-3` (BE) | D2 | P0 | 2.0h | `MemoryStat` Store, `ReviewEvent` API, `VERIFIED` Version & Idempotency | `A3-03`, `A1-05` | AC07, AC08, AC09 | `TODO` | 0% | `CHƯA TEST` | — |
| **A3-06** | `BE06`, `QA04`, `.docx` B5–B6 | `agent-3` (BE) | D2 | P0 | 2.0h | CVAT COCO Export & `import-review` Round-Trip, Review Queue & Metrics/Benchmark API | `A3-05`, `A1-05`, `A1-06` | AC08, AC10, AC11, AC16 | `TODO` | 0% | `CHƯA TEST` | — |
| **A3-07** | `BE07`, `BA04`, `BA06` | `agent-3` (BE/IO) | D2 | P0 | 2.0h | Tích Hợp Hệ Thống D2 (IC2–IC3), Sửa Lỗi P0, README & Kịch Bản Chạy Local | `A3-04`, `A3-06`, `A1-07`, `A2-05` | AC12, AC14, AC15 | `TODO` | 0% | `CHƯA TEST` | — |
| **A3-08** | `.docx` Bàn giao Test D3 | `agent-3` (BE/IO) | D3 | P0 | 3.0h | Đóng Gói Batch 1.000 Ảnh BDD100K, Xác Minh CVAT Thật & Bàn Giao Đội Test | `A3-07`, `A1-08`, `A2-06` | AC10, AC12, AC14, H1–H5 | `TODO` | 0% | `CHƯA TEST` | Gate D3 theo `.docx` |

---

## 4. BẢNG THEO DÕI NGHIỆM THU MVP (AC01–AC16)

> **Cảnh báo:** Chỉ cập nhật bằng chứng thực tế sau khi chạy kiểm thử thật. **Không coi mock là đạt tiêu chí.**

| AC ID | Nhóm | Tiêu chí nghiệm thu | Cách kiểm tra | Owner kiểm chứng | Kết quả | Bằng chứng / Link |
|---|---|---|---|---|---|---|
| **AC01** | Dataset | Upload dataset BDD100K, kiểm tra định dạng, file hỏng/trùng, `class_map`, chống ZIP traversal | Upload bộ ảnh mẫu có file hợp lệ, lỗi, trùng và ZIP traversal | `agent-3` + `agent-1` *(QA)* | `Not Tested` | — |
| **AC02** | Job | Tạo Job bất đồng bộ (`202`) với `max_actions`, `budget_ms`; trạng thái và progress cập nhật | `POST /jobs`, polling `GET /jobs/{id}` | `agent-3` + `agent-2` *(QA)* | `Not Tested` | — |
| **AC03** | Detection | YOLO trả box `xyxy`, class, confidence, `model_version` tạo `v0` (`PROVISIONAL`) | Chạy inference thật trên ảnh BDD100K có nhãn | `agent-1` | `Not Tested` | — |
| **AC04** | Critic | Gắn đúng 4 cờ (`SMALL_DENSE`, `MISSING_SUSPECTED`, `AMBIGUOUS`, `LOW_RISK`) | Dùng 4 bộ fixtures từng tình huống tại `tests/fixtures/` | `agent-1` *(QA)* | `Not Tested` | — |
| **AC05** | Orchestrator | Chọn `SAHI`/`DINO`/`REVIEW`/`STOP` theo risk, `max_actions`, `budget_ms`; audit `LOW_RISK` theo `seed` | Kiểm tra `reason`, `utility`, `max_actions`, `budget_ms`, `audit_seed` | `agent-3` *(QA)* | `Not Tested` | — |
| **AC06** | Repair | Candidate boxes `v1`, merge, diff, provenance; **nhãn gốc `v0` bất biến** | So sánh `AnnotationVersion` `v0` trước/sau repair | `agent-1` + `agent-3` | `Not Tested` | — |
| **AC07** | Memory | Cold start/fallback prior; lưu `MemoryStat` theo risk/action | Kiểm tra `n/k/delta_f1/fp_rate/cost_ms` và smoothing | `agent-3` | `Not Tested` | — |
| **AC08** | Review | Chỉ review `complete=true` hoặc `import-review` từ CVAT tạo `VERIFIED` tách riêng `PROVISIONAL` | Thử review nháp `complete=false`, review hợp lệ `complete=true` và `import-review` | `agent-3` + `agent-2` *(QA)* | `Not Tested` | — |
| **AC09** | Feedback | `MemoryStat` chỉ cập nhật từ `VERIFIED` đúng một lần (idempotent `review_id`) & chặn tập `test` | Gửi lại cùng `review_id` & kiểm tra loại trừ split `test` | `agent-3` | `Not Tested` | — |
| **AC10** | Export / CVAT | Xuất COCO (`provisional`/`verified`/`all`) đưa lên CVAT và nhập ngược qua `import-review` | Round-trip CVAT COCO, đối chiếu `image_id`/`class_id`/box | `agent-3` + `agent-2` *(QA)* | `Not Tested` | — |
| **AC11** | Resilience | Ảnh lỗi/Timeout/OOM/tool unavailable/hết `budget_ms`/lệch file import không crash toàn Job | Giả lập ảnh hỏng, tool lỗi, hết ngân sách, COCO sai schema | `agent-3` + `agent-1` *(QA)* | `Not Tested` | — |
| **AC12** | End-to-end | Chạy trọn 6 bước thật trên **≥30 ảnh (D2)** và **1.000 ảnh BDD100K (D3)** | Chạy E2E tự động, batch 1.000 ảnh và demo theo `docs/demo_script.md` | Cả 3 agent | `Not Tested` | — |
| **AC13** | Training | Có `manifest.json` 1.000 ảnh BDD100K, config/seed, weights cố định hoặc ghi rõ trạng thái training | Kiểm tra log train, `best.pt`, metrics, split | `agent-1` | `Not Tested` | — |
| **AC14** | Documentation | Có `README.md` chạy local, API docs (OpenAPI), config cố định, quy ước chỉ số và `known_limitations.md` | Thành viên khác / đội Test chạy theo `README.md` | `agent-3` *(BA)* | `Not Tested` | — |
| **AC15** | Frontend | Upload/job, inspector overlay `v0`/`v1`/`VERIFIED`, review, CVAT export/import và bảng metrics qua Web | Chạy UI tối giản kết nối **API thật** (`VITE_USE_MOCK=false`) | `agent-2` *(QA)* | `Not Tested` | — |
| **AC16** | Benchmark | Metrics (`Precision`/`Recall`/`F1`/`new_fp_rate`/`edit_rate`/`latency_ms`) trên GT độc lập; ghi rõ phần chưa chạy | Kiểm tra split không leakage và `docs/ai_benchmark.md` | `agent-1` | `Not Tested` | — |

---

## 5. CHECKLIST BÀN GIAO SANG ĐỘI TEST CUỐI NGÀY 3 (`docs/M24 - MVP.docx`)

| ID | Hạng mục bàn giao bắt buộc cho đội Test | Owner | Trạng thái | Bằng chứng |
|---|---|---|---|---|
| **H1** | Luồng Backend chạy trọn vẹn từ đầu tới cuối trên **1.000 ảnh BDD100K**, không bị sập tiến trình hay kẹt trạng thái | `agent-3` + `agent-1` | `Not Tested` | — |
| **H2** | Nhãn `v0` (YOLO gốc), nhãn đề xuất (`PROVISIONAL`) và nhãn đã duyệt (`VERIFIED`) được lưu tách biệt, không ghi đè lẫn nhau | `agent-3` | `Not Tested` | — |
| **H3** | Xuất file COCO từ hệ thống đưa lên CVAT chỉnh sửa và nhập ngược lại qua `import-review` khớp `image_id`, `class_id` và tọa độ box | `agent-3` + `agent-2` | `Not Tested` | — |
| **H4** | `MemoryStat` chỉ cập nhật từ dữ liệu đã xác minh (`VERIFIED`); các ca lỗi/hết `max_actions`/`budget_ms` dừng đúng quy định và có log rõ ràng | `agent-3` + `agent-1` | `Not Tested` | — |
| **H5** | Có sẵn hướng dẫn chạy local, danh sách endpoint/schema, file cấu hình cố định và bộ dữ liệu 1.000 ảnh + `manifest.json` để đội Test kiểm thử ngay | `agent-3` + `agent-1` | `Not Tested` | — |

---

## 6. BẢNG THEO DÕI RỦI RO ĐANG MỞ (R01–R12)

| ID | Rủi ro | Mức độ | Owner | Trạng thái | Hành động giảm thiểu hiện tại |
|---|---|---|---|---|---|
| **R01** | YOLO fine-tune 1.000 ảnh BDD100K chưa xong trước D2/D3 | High | `agent-1` | `Open` | Dùng pretrained weights cố định để chạy pipeline; báo rõ checkpoint đã dùng |
| **R02** | Grounding DINO thiếu VRAM / lỗi dependency | High | `agent-1` + `agent-3` | `Open` | Bắt OOM/lỗi → trả `unavailable` & fallback `REVIEW_REQUIRED`; không giả lập |
| **R03** | Lệch schema giữa BE / AI / FE / CVAT COCO | High | `agent-3` (IO) | `Open` | Chốt cứng `contracts/` ở M0 theo đúng đặc tả `docs/` |
| **R04** | `agent-3` (Backend + IO) quá tải | High | `agent-3` | `Open` | SQLite/worker tối giản; `agent-1` gánh toàn bộ thuật toán AI & E2E harness |
| **R05** | Data leakage frame trùng giữa train/test BDD100K | High | `agent-1` | `Open` | Split theo nguồn/sequence + khóa `manifest.json` trong `A1-02` |
| **R06** | Không đủ thời gian tích hợp CVAT API trực tiếp | Medium | `agent-3` + `agent-2` | `Open` | Dùng COCO JSON export & `import-review` chuẩn CVAT (khớp `.docx`) |
| **R07** | `MemoryStat` bị cập nhật từ nhãn chưa verified / trùng | High | `agent-3` | `Open` | Khóa `VERIFIED`-only (`complete=true`/`import-review`) + UNIQUE `review_id` + chặn `split=test` |
| **R08** | Xử lý 1.000 ảnh BDD100K đồng bộ làm treo server | High | `agent-3` | `Open` | Async Job `202` + batch/checkpoint từng ảnh; demo ≥30 ảnh D2, full 1.000 ảnh D3 |
| **R09** | Thiếu tập calibration ngoài train/val/test | High | `agent-1` + `agent-3` | `Open` | Dùng cold-start prior có nguồn; tuyệt đối không dùng `test` |
| **R10** | Máy cục bộ chỉ có GPU MX150 2GB VRAM | High | `agent-1` | `Open` | Chờ xác nhận GPU rời/Colab; fallback pretrained/CPU & DINO unavailable |
| **R11** | Repo chưa có initial commit | Medium | `agent-3` | `Open` | `agent-3` tạo commit nền M0 trước khi tách 3 worktree |
| **R12** | Conflict file khi 3 agent làm song song | Medium | `agent-3` (IO) | `Open` | Áp dụng ma trận quyền file chặt chẽ & quy trình Change Request |
