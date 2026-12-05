# PLAN.MD — KẾ HOẠCH ĐIỀU PHỐI DỰ ÁN M24 (3 AI AGENTS)

> **Tài liệu điều phối trung tâm (Single Source of Truth)** cho dự án **M24: Memory-Augmented Agentic AI for Self-Correcting Object Detection Annotation**.

> [!IMPORTANT]
> **YÊU CẦU BẮT BUỘC TRƯỚC KHI CODE (PRE-FLIGHT CHECKLIST CHO CẢ 3 AI AGENT)**
> Trước khi viết bất kỳ dòng code nào, **`agent-1`**, **`agent-2`** và **`agent-3`** **BẮT BUỘC phải đọc kỹ toàn bộ tài liệu gốc trong thư mục `docs/`** để bám sát 100% luồng nghiệp vụ, thực thể dữ liệu, rủi ro và tiêu chí nghiệm thu:
> 1. `docs/M24 - MVP.docx` — Bản đặc tả chi tiết MVP (luồng 6 bước, 7 thực thể DB, 4 cờ rủi ro Critic, vòng lặp CVAT COCO & Checklist bàn giao đội Test trên 1.000 ảnh BDD100K).
> 2. `docs/M24_MVP_2_ngay_BE_FE.xlsx` — Bảng phân rã 30 task, lịch D1–D2, 16 tiêu chí nghiệm thu (`AC01`–`AC16`) và 9 rủi ro (`R01`–`R09`).
> 3. `plan.md`, `AGENT_RULES.md` và `TASK_BOARD.md`.
>
> **Lưu ý:** Hai file `docs/M24 - MVP.docx` và `docs/M24_MVP_2_ngay_BE_FE.xlsx` là tài liệu chuẩn **CHỈ ĐỌC (READ-ONLY)** — tuyệt đối không chỉnh sửa, di chuyển hay xóa.

---

### Phân công vai trò chính thức cho 3 Agent

| Agent | Vai trò chính thức | Phạm vi cốt lõi | Integration Owner? | Nhánh / Worktree | Báo cáo ngày |
|---|---|---|---|---|---|
| **`agent-1`** *(AI Developer 1)* | **AI Engineer** | YOLO training & inference `v0`, AI Engine (Critic 4 cờ, SAHI/DINO, Merge/Diff), Evaluation metrics (`F1`/`new-FP`/`edit_rate`), QA/CVAT Fixtures & Auto-E2E / Batch 1.000 ảnh BDD100K | Không | `feature/agent-1-...` (`..\m24-agent-1`) | `report/YYYY-MM-DD/agent-1.md` |
| **`agent-2`** *(AI Developer 2)* | **Frontend Dev** | Toàn bộ Frontend Web App tối giản (**Vue.js 3 / TypeScript / Vite**), API client/mock, Upload/Job, Inspector Before/After `v0`/`v1`/`VERIFIED`, Review Queue & CVAT COCO UI, Trace/`MemoryStat`/Metrics Tables, Demo Script | Không | `feature/agent-2-...` (`..\m24-agent-2`) | `report/YYYY-MM-DD/agent-2.md` |
| **`agent-3`** *(AI Developer 3)* | **Backend Dev** | Toàn bộ Backend (FastAPI, SQLite 7 thực thể chuẩn, Upload BDD100K/ZIP-Safe, Async Job Worker, State Machine 6 bước, Orchestrator `max_actions`/`budget_ms` + Audit `LOW_RISK`, `MemoryStat`, `ReviewEvent`/Idempotency, CVAT COCO Export & `import-review`, Metrics API), Shared Contracts (`contracts/`) & Đóng gói bàn giao Test | **CÓ — Integration Owner** | `feature/agent-3-...` (`..\m24-agent-3`) | `report/YYYY-MM-DD/agent-3.md` + `daily-summary.md` |

- **Lộ trình thực thi hợp nhất (`.xlsx` + `.docx`):**
  - **D1 (`2026-12-05`) – D2 (`2026-12-06`):** Hoàn thiện toàn bộ 21 task lõi BE + AI + FE tối giản, chạy demo **end-to-end thật trên ≥30 ảnh BDD100K** (đạt đủ `AC01`–`AC16`).
  - **D3 (`2026-12-07` — Mốc bàn giao đội Test theo `docs/M24 - MVP.docx`):** Thực hiện 2 task chốt cuối (`A1-08`, `A3-08`) chạy batch thông suốt toàn luồng Backend + AI trên đủ **1.000 ảnh BDD100K**, kiểm chứng vòng lặp **Export COCO → CVAT → `import-review`**, khóa cố định weights/config/manifest và đạt đủ **5/5 Checklist bàn giao Test (`H1`–`H5`)**.
- **Repository:** `YOLO-pretrain-for-auto-labeling` (`https://github.com/Theduckyman124/YOLO-pretrain-for-auto-labeling.git`)
- **Nguyên tắc bất biến (Business Rules từ `docs/M24 - MVP.docx`):**
  1. Không tự coi nhãn AI sinh ra (`PROVISIONAL`) là nhãn chuẩn (`VERIFIED`).
  2. Không ghi đè nhãn gốc (`v0`) khi có bản đề xuất/chỉnh sửa mới (`v1`, `v2`, ...).
  3. Chỉ cập nhật `MemoryStat` khi có dữ liệu đã xác minh (`VERIFIED` với `complete=true` hoặc `import-review` từ CVAT, idempotent theo `review_id`, tuyệt đối không dùng tập `test`).
  4. Giới hạn chặt chẽ lượt/ngân sách (`max_actions`, `budget_ms`) và cô lập mọi ngoại lệ (ảnh hỏng, thiếu tool/OOM, lệch định dạng CVAT) để job không treo hay sập dây chuyền.
  5. **Ưu tiên API thật và luồng chạy thật**, giao diện Web tối giản/thực dụng; **không coi mock là tính năng hoàn tất**.

---

## 1. GIAI ĐOẠN 1: KHẢO SÁT VÀ PHÂN TÍCH HIỆN TRẠNG REPOSITORY

### 1.1. Kết quả khảo sát thực tế (đã kiểm chứng ngày `2026-12-05`)

| Hạng mục | Hiện trạng thực tế đo được | Ghi chú kỹ thuật |
|---|---|---|
| **Thư mục làm việc** | `E:\vinuni\YOLO-pretrain-for-auto-labeling` | Hệ điều hành Windows (PowerShell) |
| **Tài liệu hiện có trong repo** | Đã có `docs/M24 - MVP.docx`, `docs/M24_MVP_2_ngay_BE_FE.xlsx`, cùng bộ tài liệu điều phối `plan.md`, `AGENT_RULES.md`, `TASK_BOARD.md`, `report/` | **Chưa có source code ứng dụng**, chưa có `contracts/`, chưa có dataset 1.000 ảnh BDD100K hay model weights |
| **Trạng thái Git** | Branch `main`, **`No commits yet`**, remote `origin` đã gắn | `agent-3` (Integration Owner) phải tạo **initial commit M0** trên `main` trước khi tách branch/worktree |
| **Git toolchain** | `git version 2.54.0.windows.1` | Hỗ trợ đầy đủ **Git Worktree** |
| **Python runtime** | `Python 3.12.10` | Phù hợp FastAPI, Pydantic v2, Ultralytics/PyTorch |
| **Node.js / npm** | `Node v22.18.0`, `npm 10.9.3` | Phù hợp Vue.js 3 + TypeScript + Vite |
| **Phần cứng GPU cục bộ** | `NVIDIA GeForce MX150 (2048 MiB VRAM)` | **Cảnh báo rủi ro cao (`R01`, `R02`, `R10`):** 2 GB VRAM không đủ chạy Grounding DINO local ổn định và sẽ rất chậm/dễ OOM khi fine-tune YOLO hoặc inference liên tục 1.000 ảnh BDD100K |

### 1.2. Đặc tả nghiệp vụ lõi (Từ `docs/M24 - MVP.docx`)

**Bài toán:** Hỗ trợ tự động gán nhãn vật thể giao thông trên **1.000 ảnh BDD100K** (đặc thù nhiều vật thể nhỏ, bị che khuất, ở xa như người đi bộ, xe máy, xe đạp, ảnh tối/khó) theo luồng 6 bước khép kín:

```text
CREATED → VALIDATED → DETECTING → CRITIQUING → ROUTING → REPAIRING → PROVISIONAL / REVIEW_REQUIRED → VERIFIED
                                                                       (ngoại lệ: FAILED / CANCELLED)
```
- **Bước 1 (`CREATED → VALIDATED`):** Nhận 1.000 ảnh BDD100K + `class_map` chuẩn + tham số (`max_actions`, `budget_ms`, `audit_seed`); kiểm tra định dạng/kích thước, khử trùng lặp SHA-256, chống ZIP traversal; cô lập ảnh hỏng kèm lý do thay vì làm sập cả job.
- **Bước 2 (`DETECTING`):** `agent-1` (AI Engine) chạy YOLO với trọng số cố định sinh tập box ban đầu **`v0`** (`PROVISIONAL`, tuyệt đối bất biến).
- **Bước 3 (`CRITIQUING`):** Soi lỗi box (tọa độ hợp lệ, trùng lặp nặng, box nhỏ/mật độ cao, nghi ngờ thiếu vật thể hoặc ảnh trống/khó) và gán đúng 1 trong **4 cờ rủi ro chuẩn**:
  - `SMALL_DENSE` (box quá nhỏ / mật độ cao)
  - `MISSING_SUSPECTED` (nghi ngờ thiếu vật thể / ảnh trống / ảnh khó)
  - `AMBIGUOUS` (trùng lặp nặng / confidence thấp / nghi ngờ sai lớp / tọa độ bất thường)
  - `LOW_RISK` (ít rủi ro → giữ nguyên `v0`, hỗ trợ gắn cờ **audit mẫu ngẫu nhiên theo `seed`** để kiểm tra chéo)
- **Bước 4 (`ROUTING → REPAIRING`):** Ảnh có cờ rủi ro được `agent-3` (Orchestrator) điều phối gọi tool sửa bổ sung từ `agent-1` (`SAHI` / `DINO` / `REVIEW` / `STOP`) dựa trên luật & `MemoryStat` trong giới hạn **`max_actions`** và **`budget_ms`** → sinh phiên bản đề xuất `v1`, lưu kèm `diff` và `provenance` từng box.
- **Bước 5 (`PROVISIONAL / REVIEW_REQUIRED → VERIFIED`):**
  - **Luồng CVAT chuẩn (`.docx`):** Export file **COCO JSON** (tách rõ `provisional` vs `verified`) cho người duyệt/đội Test mở trên CVAT thêm/sửa/xóa box, sau đó nhập ngược vào Backend qua **`POST /datasets/{id}/import-review`** → đối chiếu `image_id`, `class_id`, tọa độ và tạo phiên bản `VERIFIED` tách riêng với `v0`/`v1`.
  - **Luồng Web Review (`.xlsx` `FE04`/`BE05`):** Cho phép duyệt/sửa trực tiếp trên Web UI của `agent-2` với xác nhận toàn ảnh `complete=true` tạo `VERIFIED`.
- **Bước 6 (Cập nhật `MemoryStat` & Báo cáo chỉ số):** Đối chiếu bản `VERIFIED` với các phiên bản trước để cập nhật `MemoryStat` (idempotent theo `review_id`, loại trừ tập `test`) và tổng hợp bảng chỉ số: số ảnh xử lý/lỗi, số box thêm/sửa/xóa (**`edit_rate`**), `latency_ms`, `Precision`, `Recall`, `F1`, `delta_f1`, `new_fp_rate`.

### 1.3. Kiến trúc hệ thống & Phân vùng thư mục theo 3 Agent

```text
YOLO-pretrain-for-auto-labeling/
├── docs/                           # TÀI LIỆU ĐẶC TẢ & BÀN GIAO
│   ├── M24 - MVP.docx              # [READ-ONLY] Bắt buộc đọc trước khi code
│   ├── M24_MVP_2_ngay_BE_FE.xlsx   # [READ-ONLY] Bắt buộc đọc trước khi code
│   ├── ai_benchmark.md             # [agent-1] Metrics thật, weights/config, trạng thái tool
│   ├── demo_script.md              # [agent-2] Kịch bản demo UI & hướng dẫn thao tác CVAT COCO
│   └── known_limitations.md        # [agent-3] Giới hạn đã biết & hướng dẫn bàn giao đội Test
├── plan.md, AGENT_RULES.md, TASK_BOARD.md, README.md, .gitignore   # [agent-3 — Integration Owner]
├── contracts/                      # HỢP ĐỒNG DÙNG CHUNG — CHỐT TẠI M0 [agent-3 sở hữu]
│   ├── api_contract.md             # Đặc tả REST API, status code, error envelope, CVAT COCO spec
│   ├── class_map.json              # Bảng ánh xạ class_id <-> class_name chuẩn BDD100K
│   ├── ai_interface.py             # Python Protocol/Dataclasses cho Detection/Critic/Repair/Eval
│   └── json_schemas/               # JSON Schema cho 7 thực thể DB chuẩn
├── ai_engine/                      # PHÂN HỆ AI ENGINE — Pure Python Package [agent-1]
│   ├── requirements.txt
│   ├── detection/                  # YOLO detector sinh v0 (trọng số cố định pretrained / best.pt)
│   ├── critic/                     # Soi lỗi & gán 4 cờ SMALL_DENSE / MISSING_SUSPECTED / AMBIGUOUS / LOW_RISK
│   ├── repair/                     # SAHI adapter, Grounding DINO adapter (fallback unavailable khi OOM/lỗi)
│   ├── merge/                      # Box merge, diff, provenance (baseline v0 bất biến)
│   └── evaluation/                 # IoU matching, Precision/Recall/F1, new-FP, edit_rate, cold prior & calibration
├── training/                       # PIPELINE DỮ LIỆU BDD100K & FINE-TUNE YOLO [agent-1]
│   ├── validate_dataset.py, prepare_dataset.py, train_yolo.py, evaluate_checkpoint.py
│   └── configs/
├── frontend/                       # PHÂN HỆ WEB UI TỐI GIẢN — Vue.js 3 + TypeScript + Vite [agent-2]
│   ├── package.json, tsconfig.json, vite.config.ts, .env.example, README.md
│   └── src/
│       ├── main.ts, App.vue, router/, types/api.ts, api/, mocks/
│       ├── components/             # AppLayout.vue, Uploader, JobProgress, AnnotationCanvas, DiffToggle, BoxEditor, CocoImportExport, Tables
│       └── views/                  # DatasetsView.vue, JobsView.vue, InspectorView.vue, ReviewQueueView.vue, ObservabilityView.vue
├── backend/                        # PHÂN HỆ BACKEND — FastAPI + SQLite [agent-3]
│   ├── requirements.txt, README.md
│   └── app/
│       ├── main.py, config.py
│       ├── db/                     # SQLite DDL 7 thực thể chuẩn: Dataset, Job, AnnotationVersion, Box,
│       │                           # ActionEvent, ReviewEvent, MemoryStat (+ Image, JobItem, Benchmark)
│       ├── repositories/, schemas/
│       ├── api/                    # datasets, jobs, annotations, reviews, memory, coco (export & import-review), metrics
│       └── services/               # dataset_service, job_worker, pipeline_service, orchestrator,
│                                   # engine_adapters, versioning_service, memory_service, review_service, coco_service, metrics_service
├── tests/                          # KIỂM THỬ PHÂN VÙNG RÕ THEO AGENT
│   ├── fixtures/                   # Ảnh mẫu BDD100K (hợp lệ/hỏng/trùng/≥30 ảnh), ZIP traversal, CVAT COCO mẫu [agent-1]
│   ├── ai/                         # Unit & smoke tests YOLO/Critic/SAHI/DINO/Merge/Metrics [agent-1]
│   ├── e2e/                        # Kiểm thử tự động E2E ≥30 ảnh & batch 1.000 ảnh + resilience [agent-1]
│   ├── frontend/                   # Component & flow tests Vue 3 / TS (Vitest + @vue/test-utils) [agent-2]
│   └── backend/                    # Unit & API tests FastAPI/SQLite/Orchestrator/Memory/CVAT COCO [agent-3]
├── scripts/                        # run_local.ps1, run_batch_1000.ps1 [agent-3]
└── report/                         # BÁO CÁO HẰNG NGÀY BẮT BUỘC
    ├── README.md, templates/
    └── YYYY-MM-DD/                 # agent-1.md, agent-2.md, agent-3.md, daily-summary.md
```

### 1.4. Danh sách module chức năng & Trạng thái hiện tại

| # | Module chức năng | Hiện trạng | Phân hệ | Chủ sở hữu |
|---|---|---|---|---|
| 1 | Shared Contracts, `class_map.json` (BDD100K) & OpenAPI | Chưa triển khai (0%) | `contracts/` | `agent-3` (Integration Owner) |
| 2 | Backend Core & SQLite Schema (`Dataset`, `Job`, `AnnotationVersion`, `Box`, `ActionEvent`, `ReviewEvent`, `MemoryStat`) | Chưa triển khai (0%) | `backend/` | `agent-3` |
| 3 | Dataset Upload BDD100K, Validate, SHA-256 Hash, ZIP-Safe & Async Job Worker (`max_actions`, `budget_ms`) | Chưa triển khai (0%) | `backend/` | `agent-3` |
| 4 | State Machine 6 bước (`CREATED`→`VERIFIED`), Immutable `v0`/`v1`/`VERIFIED` & `ActionEvent` Log | Chưa triển khai (0%) | `backend/` | `agent-3` |
| 5 | Orchestrator (`SAHI`/`DINO`/`REVIEW`/`STOP`, Audit `LOW_RISK` theo `seed`, `max_actions`, `budget_ms`, Timeout/Retry/Cancel) | Chưa triển khai (0%) | `backend/` | `agent-3` |
| 6 | `MemoryStat` Store, `ReviewEvent` API (`VERIFIED`-only, idempotency `review_id`, chặn tập `test`) | Chưa triển khai (0%) | `backend/` | `agent-3` |
| 7 | CVAT COCO Export (`provisional`/`verified`) & `import-review` Round-Trip, Review Queue & Metrics/Benchmark API | Chưa triển khai (0%) | `backend/` | `agent-3` |
| 8 | Dataset Prep (1.000 ảnh BDD100K), Source-aware Split, `manifest.json` & YOLO Fine-tune | Chưa triển khai (0%) | `training/` | `agent-1` |
| 9 | YOLO Detection Engine (`v0`, `xyxy`, class, conf, `model_version`) | Chưa triển khai (0%) | `ai_engine/` | `agent-1` |
| 10 | Critic (4 cờ chuẩn), SAHI & DINO Adapters (Fallback `unavailable`), Merge/Diff | Chưa triển khai (0%) | `ai_engine/` | `agent-1` |
| 11 | Matching/Precision/Recall/F1/New-FP/`edit_rate`, Cold Prior/Calibration & E2E/1.000-Image Harness | Chưa triển khai (0%) | `ai_engine/`, `tests/e2e/` | `agent-1` |
| 12 | Frontend Web App tối giản (Upload/Job, Inspector Before/After, Review Queue + CVAT COCO Export/Import, Trace/Memory/Metrics) | Chưa triển khai (0%) | `frontend/` | `agent-2` |

### 1.5. Rủi ro phân chia & 4 điểm cần xác nhận trước khi vào M0

**Rủi ro xung đột chính & biện pháp triệt tiêu:**
1. **Lệch cấu trúc bảng, tên trạng thái, tên 4 cờ Critic & schema CVAT COCO (`R03`):** Khóa cứng tại mốc **M0 (2 giờ đầu D1)** trong `contracts/` theo đúng `docs/M24 - MVP.docx`.
2. **Xung đột dependency manifest:** Tách riêng `ai_engine/requirements.txt` (`agent-1`), `frontend/package.json` (`agent-2`), `backend/requirements.txt` (`agent-3`).
3. **`agent-3` (Backend + Integration Owner) quá tải (`R04`):** Đẩy toàn bộ thuật toán lõi AI + bộ fixtures & E2E runner cho `agent-1`; Backend dùng SQLite + async worker tối giản.
4. **Giới hạn GPU MX150 2GB VRAM (`R01`, `R02`, `R10`):** Dùng trọng số YOLO nhẹ cố định cho tích hợp; fine-tune chạy GPU rời/Colab nếu có; Grounding DINO bắt buộc bắt OOM/lỗi trả `status="unavailable"` → fallback `REVIEW_REQUIRED`, **tuyệt đối không giả lập kết quả**.

**4 điểm cần chủ dự án xác nhận trước M0:**
1. **Đường dẫn bộ 1.000 ảnh BDD100K & nhãn GT gốc** (kèm metadata nguồn/sequence để split chống leakage `R05`).
2. **Danh sách lớp BDD100K trong `class_map.json`** (dùng đủ 10 lớp chuẩn BDD100K hay subset rút gọn).
3. **Hạ tầng GPU** cho fine-tune YOLO (`A1-03`), Grounding DINO (`A1-04`) và batch 1.000 ảnh (`A1-08`): có GPU rời/Colab hay chạy local trên MX150 2GB VRAM.
4. **Lộ trình chốt cuối:** Xác nhận mô hình hợp nhất D1–D2 hoàn tất MVP lõi + demo ≥30 ảnh (`IC3`), D3 chạy batch 1.000 ảnh BDD100K + CVAT thật bàn giao đội Test (`IC4`).

---

## 2. TỔNG QUAN KẾ HOẠCH THỰC HIỆN (D1–D2 MVP LÕI & D3 BÀN GIAO TEST)

### 2.1. Các mốc quan trọng (Milestones & Gates)

| Mốc | Thời điểm | Tên mốc | Gate / Điều kiện vượt qua | Người chủ trì |
|---|---|---|---|---|
| **M0** | D1 (`2026-12-05`) 0h–2h | **Contract Freeze & Repo Baseline** | Cả 3 agent đã đọc xong `docs/`; `agent-3` tạo initial commit trên `main`, khóa `contracts/` (`api_contract.md`, `class_map.json` BDD100K, `ai_interface.py`, `json_schemas/`); tách xong 3 `git worktree` | `agent-3` (cùng `agent-1`, `agent-2` & BA) |
| **IC1 (Gate D1)** | Cuối D1 (`2026-12-05`) | **D1 Integration — Core API, YOLO `v0` & UI Inspector** | FastAPI + SQLite đủ 7 thực thể chuẩn; Upload BDD100K/ZIP-safe + Job `202` (`max_actions`, `budget_ms`); YOLO chạy thật sinh `v0` bất biến; có fixtures + manifest BDD100K; FE Upload/Inspector chạy được; nộp đủ 3 báo cáo D1 + `daily-summary.md` | `agent-3` (Integration Owner) |
| **IC2** | Trưa D2 (`2026-12-06`) | **D2 Midday — Full Pipeline & CVAT Wiring** | Critic 4 cờ + SAHI/DINO (hoặc fallback `REVIEW`) + Orchestrator (`budget_ms`, audit `LOW_RISK` theo `seed`) + CVAT Export/`import-review` & Web Review `VERIFIED` + `MemoryStat` idempotent; `agent-2` tắt Mock nối 100% API thật | `agent-3` (Integration Owner) |
| **IC3 (Gate D2)** | Cuối D2 (`2026-12-06`) | **MVP Regression & Demo ≥30 Ảnh BDD100K** | Toàn bộ unit/integration/E2E test pass trên **≥30 ảnh BDD100K** thật (API + AI + Web UI); resilience pass; đạt `AC01`–`AC16`; nộp đủ báo cáo D2 | Cả 3 agent (`agent-3` tổng hợp, `agent-1` chạy E2E, `agent-2` chạy UI demo) |
| **IC4 (Gate D3 — Bàn giao Test)** | Cuối D3 (`2026-12-07`) | **Full 1.000 Ảnh BDD100K & Checklist Bàn Giao Test** | Luồng Backend + AI chạy trọn vẹn **1.000 ảnh BDD100K** (0 sập/kẹt trạng thái); kiểm chứng vòng lặp thật **Export COCO → CVAT → `import-review`**; khóa weights/config/manifest; đạt 5/5 Checklist bàn giao Test (`H1`–`H5`) & Báo cáo Nghiệm thu Cuối | Cả 3 agent (`agent-3` đóng gói bàn giao, `agent-1` chốt batch 1.000 ảnh & benchmark, `agent-2` hỗ trợ UI xem nhanh) |

### 2.2. Tiêu chí nghiệm thu tổng thể (16 tiêu chí AC01–AC16 từ `.xlsx` + 5 Checklist `.docx`)

| AC ID | Nhóm | Tiêu chí nghiệm thu bắt buộc | Task liên quan |
|---|---|---|---|
| **AC01** | Dataset | Upload dataset BDD100K, kiểm tra định dạng/kích thước, lọc ảnh hỏng/trùng hash, lưu `class_map`, chặn ZIP path traversal | `A3-02`, `A1-03`, `A2-02` |
| **AC02** | Job | Tạo Job bất đồng bộ (`202`) kèm `max_actions`, `budget_ms`; trạng thái và progress cập nhật qua polling `GET /jobs/{id}` | `A3-02`, `A2-02` |
| **AC03** | Detection | YOLO trả box `xyxy`, class, confidence, `model_version` tạo phiên bản `v0` (`PROVISIONAL`) trên inference thật | `A3-03`, `A1-01`, `A2-03` |
| **AC04** | Critic | Soi lỗi box bất thường, ảnh trống/khó, box nhỏ/mật độ cao và gắn đúng 4 cờ (`SMALL_DENSE`, `MISSING_SUSPECTED`, `AMBIGUOUS`, `LOW_RISK`) | `A1-03`, `A1-04`, `A2-03` |
| **AC05** | Orchestrator | Chọn `SAHI`/`DINO`/`REVIEW`/`STOP` theo risk, `MemoryStat`, `max_actions`, `budget_ms`; hỗ trợ audit `LOW_RISK` theo `seed` | `A3-04`, `A2-05` |
| **AC06** | Repair | Sinh candidate `v1` với merge, diff, provenance từng box; **nhãn gốc `v0` bất biến** | `A3-03`, `A1-04`, `A2-03` |
| **AC07** | Memory | Cold start/fallback prior; lưu `MemoryStat` (`n`, `k`, `delta_f1`, `fp_rate`, `avg_cost_ms`) theo `(risk_bucket, action)` có smoothing | `A3-05`, `A1-05`, `A2-05` |
| **AC08** | Review | Chỉ review `complete=true` (Web) hoặc `import-review` từ CVAT tạo phiên bản `VERIFIED` tách riêng `PROVISIONAL` | `A3-05`, `A3-06`, `A2-04` |
| **AC09** | Feedback | `MemoryStat` chỉ cập nhật từ dữ liệu `VERIFIED`, **đúng một lần** (idempotent theo `review_id`); tuyệt đối không dùng tập `test` | `A3-05`, `A1-05`, `A1-07` |
| **AC10** | Export / CVAT | Xuất COCO (`provisional`/`verified`/`all`) đưa lên CVAT chỉnh sửa và nhập ngược qua `import-review` khớp `image_id`, `class_id`, tọa độ box | `A3-06`, `A2-04`, `A1-07`, `A3-08` |
| **AC11** | Resilience | Ảnh hỏng, timeout, OOM, tool unavailable, hết `max_actions`/`budget_ms` hoặc lệch định dạng import không làm treo/sập toàn Job | `A3-02`, `A3-04`, `A3-06`, `A1-04`, `A1-07` |
| **AC12** | End-to-end | Chạy thật trọn 6 bước trên **≥30 ảnh (D2)** và **1.000 ảnh BDD100K (D3)** kèm log bằng chứng | `A3-07`, `A1-07`, `A2-06`, `A3-08`, `A1-08` |
| **AC13** | Training | Có `manifest.json` 1.000 ảnh BDD100K, `data.yaml`, config/seed, weights cố định (`best.pt` hoặc ghi rõ pretrained) | `A1-02`, `A1-03`, `A1-06` |
| **AC14** | Documentation | Có `README.md` chạy local, API docs (OpenAPI), config cố định, quy ước chỉ số và `docs/known_limitations.md` cho đội Test | `A3-07`, `A3-08`, `A2-06` |
| **AC15** | Frontend | Giao diện Web tối giản chạy Upload/Job, Inspector overlay `v0`/`v1`/`VERIFIED`, Review Queue, CVAT Export/Import, Trace/Memory/Metrics với **API thật** | `A2-01`..`A2-06` |
| **AC16** | Benchmark | Bảng chỉ số (`Precision`, `Recall`, `F1`, `new_fp_rate`, `edit_rate`, `latency_ms`) trên GT độc lập; ghi rõ checkpoint & tool chưa chạy | `A3-06`, `A1-05`, `A1-06`, `A1-08`, `A2-05` |

---

## 3. PHÂN CÔNG TRÁCH NHIỆM & QUYỀN CHỈNH SỬA FILE

### 3.1. Bảng phân quyền sở hữu file (Bắt buộc tuân thủ 100%)

| Agent | Vai trò & Module phụ trách | File / Thư mục ĐƯỢC PHÉP chỉnh sửa | File / Thư mục KHÔNG ĐƯỢC tự ý sửa |
|---|---|---|---|
| **`agent-1`**<br>*(AI Developer 1 — AI Engineer)* | **AI Engine (YOLO `v0`, Critic 4 cờ chuẩn, SAHI/DINO Adapters, Merge/Diff), BDD100K Dataset Prep & Fine-Tune, Evaluation Metrics (`Precision`/`Recall`/`F1`/`new-FP`/`edit_rate`), QA/CVAT Fixtures & Auto-E2E / 1.000-Image Batch Harness**<br>*(M24: `AI01`–`AI06`, `BA02` split/manifest, `QA01` & auto `QA03`–`QA05`, AI D1–D3 `.docx`)* | - `ai_engine/**`<br>- `training/**`<br>- `tests/ai/**`<br>- `tests/fixtures/**`<br>- `tests/e2e/**`<br>- `docs/ai_benchmark.md`<br>- `report/YYYY-MM-DD/agent-1.md` | - `docs/M24 - MVP.docx`, `docs/M24_MVP_2_ngay_BE_FE.xlsx` *(READ-ONLY)*<br>- `contracts/**` *(chỉ đọc; gửi Change Request cho `agent-3`)*<br>- `backend/**`, `tests/backend/**`, `scripts/**`<br>- `frontend/**`, `tests/frontend/**`, `docs/demo_script.md`<br>- `plan.md`, `AGENT_RULES.md`, `TASK_BOARD.md`, `README.md`, `.gitignore`, `docs/known_limitations.md`<br>- `report/YYYY-MM-DD/agent-2.md`, `agent-3.md`, `daily-summary.md` |
| **`agent-2`**<br>*(AI Developer 2 — Frontend Dev)* | **Frontend Web App tối giản (Vue.js 3 / TypeScript / Vite: Upload/Job, Annotation Inspector Before/After `v0`/`v1`/`VERIFIED`, Review Queue & Box Editor, CVAT COCO Export/`import-review` UI, Trace/`MemoryStat`/Metrics Tables) & Demo/CVAT Guide**<br>*(M24: `FE01`–`FE06`, `BA03`/`BA05`, UI `QA02`/`QA04`/`QA05`, FE `.docx`)* | - `frontend/**`<br>- `tests/frontend/**`<br>- `docs/demo_script.md`<br>- `report/YYYY-MM-DD/agent-2.md` | - `docs/M24 - MVP.docx`, `docs/M24_MVP_2_ngay_BE_FE.xlsx` *(READ-ONLY)*<br>- `contracts/**` *(chỉ đọc; đồng bộ sang `frontend/src/types/api.ts`)*<br>- `backend/**`, `tests/backend/**`, `scripts/**`<br>- `ai_engine/**`, `training/**`, `tests/ai/**`, `tests/fixtures/**`, `tests/e2e/**`, `docs/ai_benchmark.md`<br>- `plan.md`, `AGENT_RULES.md`, `TASK_BOARD.md`, `README.md`, `.gitignore`, `docs/known_limitations.md`<br>- `report/YYYY-MM-DD/agent-1.md`, `agent-3.md`, `daily-summary.md` |
| **`agent-3`**<br>*(AI Developer 3 — Backend Dev & **Integration Owner**)* | **Backend Core, SQLite 7 Thực Thể Chuẩn, State Machine 6 Bước, Orchestrator (`max_actions`, `budget_ms`, Audit `LOW_RISK`), `MemoryStat`, `ReviewEvent`/Idempotency, CVAT COCO Export & `import-review`, Metrics API, Shared Contracts & Đóng gói bàn giao Test**<br>*(M24: `BE01`–`BE07`, `BA01`/`BA04`/`BA06`, BE `QA02`–`QA04`, BE D1–D3 `.docx`)* | - `contracts/**`<br>- `backend/**`<br>- `tests/backend/**`<br>- `scripts/**`<br>- `README.md`, `.gitignore`<br>- `plan.md`, `AGENT_RULES.md`, `TASK_BOARD.md`<br>- `docs/known_limitations.md`<br>- `report/README.md`, `report/templates/**`<br>- `report/YYYY-MM-DD/agent-3.md`<br>- `report/YYYY-MM-DD/daily-summary.md` | - `docs/M24 - MVP.docx`, `docs/M24_MVP_2_ngay_BE_FE.xlsx` *(READ-ONLY)*<br>- `ai_engine/**`, `training/**`, `tests/ai/**`, `tests/fixtures/**`, `tests/e2e/**`, `docs/ai_benchmark.md`<br>- `frontend/**`, `tests/frontend/**`, `docs/demo_script.md`<br>- `report/YYYY-MM-DD/agent-1.md`, `agent-2.md` |

### 3.2. Nhiệm vụ của Integration Owner (`agent-3` — Backend Dev)
1. Quản lý và khóa hợp đồng dùng chung trong `contracts/` (OpenAPI, `class_map.json` BDD100K, `ai_interface.py`, `json_schemas/`, 4 cờ Critic & state machine 6 bước).
2. Tiếp nhận, đánh giá tác động và phê duyệt mọi **Change Request** liên quan đến contract/schema trước khi triển khai.
3. Điều phối tích hợp tại 5 mốc `M0`, `IC1`, `IC2`, `IC3`, `IC4`; phát hiện sớm lệch schema hoặc xung đột nhánh.
4. Review và xử lý conflict (6 bước trong `AGENT_RULES.md`) khi merge `feature/agent-*` về `develop`/`main`.
5. Chạy kiểm tra build/test tổng thể, cập nhật `TASK_BOARD.md`, tổng hợp `report/YYYY-MM-DD/daily-summary.md` cuối mỗi ngày và chốt gói bàn giao đội Test.

### 3.3. Lệnh khởi động nhanh (Quick Start) cho từng Agent
- **`agent-3` (Chạy đầu tiên ở M0):** Đọc `docs/M24 - MVP.docx`, `docs/M24_MVP_2_ngay_BE_FE.xlsx`, `plan.md`, `AGENT_RULES.md` → Thực hiện `A3-00` (tạo commit nền trên `main`, khóa `contracts/`, tách 3 `git worktree`) → Làm `A3-01` → `A3-02` → `A3-03`.
- **`agent-1` (Ngay sau M0):** Đọc toàn bộ `docs/` + `contracts/ai_interface.py` + `contracts/class_map.json` → Làm **`A1-01` (`YOLODetector` `v0`) trước** để mở khóa `A3-03` cho `agent-3`, sau đó làm `A1-02` (chuẩn bị 1.000 ảnh BDD100K) → `A1-03` (fine-tune YOLO + tạo `tests/fixtures/`).
- **`agent-2` (Ngay sau M0):** Đọc toàn bộ `docs/` + `contracts/api_contract.md` + `contracts/class_map.json` → Làm song song `A2-01` → `A2-02` → `A2-03` bằng mock mode ở D1 rồi nối API thật với `agent-3` tại `IC1` và tắt mock hoàn toàn tại `IC2`.

---

## 4. DANH SÁCH TASK CHI TIẾT (23 TASK — PHÂN CHIA RÕ CHO 3 AGENT)

> Quy ước mã Task khớp tuyệt đối với Agent: **`A1-xx`** (`agent-1` — AI Engineer), **`A2-xx`** (`agent-2` — Frontend Dev), **`A3-xx`** (`agent-3` — Backend Dev / Integration Owner).

### 4.1. Nhóm công việc `agent-1` — AI Engineer (`A1-01`..`A1-08`)

#### `A1-01` — Detection Engine Interface, YOLO Pretrained Inference (`v0`) & Smoke Test
- **Ánh xạ M24:** `AI02` + AI Ngày 2 (`.docx`, đẩy lên đầu D1 để mở khóa `A3-03`)
- **Agent chịu trách nhiệm:** `agent-1` (AI Engineer)
- **Ưu tiên:** P0 | **Thời gian dự kiến:** 2.0h (D1 — **làm đầu tiên ngay sau `A3-00`**) | **Phụ thuộc:** `A3-00`
- **Mô tả chi tiết:**
  - Cài đặt `YOLODetector` trong `ai_engine/detection/yolo_detector.py` tuân thủ tuyệt đối `DetectorProtocol` (`contracts/ai_interface.py`) với trọng số cố định (mặc định pretrained nhẹ `yolov8n.pt`/`yolo11n.pt`, hỗ trợ đổi sang `best.pt` qua config).
  - Tự nhận diện thiết bị (ưu tiên GPU nếu đủ VRAM, fallback CPU an toàn cho MX150 2GB); ánh xạ nhãn đầu ra về `contracts/class_map.json` (BDD100K); trả `boxes` (`xyxy` pixel), `class_id`, `class_name`, `confidence`, `model_version`, `latency_ms`, `provenance="yolo_baseline"`.
- **File được phép chỉnh sửa:** `ai_engine/requirements.txt`, `ai_engine/__init__.py`, `ai_engine/detection/__init__.py`, `ai_engine/detection/yolo_detector.py`, `tests/ai/test_yolo_detector.py`
- **Kết quả đầu ra:** `YOLODetector` chạy inference thật sinh `v0`, sẵn sàng cho `agent-3` nối vào `A3-03` ngay trong D1.
- **Tiêu chí nghiệm thu:** `AC03`, `R01`, `R03`.
- **Phương pháp kiểm thử:** Chạy `pytest tests/ai/test_yolo_detector.py`: inference thật trên ảnh giao thông, kiểm tra tọa độ `xyxy` trong biên ảnh, `confidence ∈ [0, 1]`, khớp `contracts/json_schemas/`.

#### `A1-02` — Kiểm Tra 1.000 Ảnh BDD100K/GT, Map Lớp, Split Theo Nguồn & Convert YOLO
- **Ánh xạ M24:** `AI01`, `BA02` (manifest & split), AI Ngày 1 (`.docx`)
- **Agent chịu trách nhiệm:** `agent-1` (AI Engineer)
- **Ưu tiên:** P0 | **Thời gian dự kiến:** 2.0h (D1) | **Phụ thuộc:** `A3-00`
- **Mô tả chi tiết:**
  - Kiểm tra chất lượng bộ **1.000 ảnh BDD100K** và nhãn GT gốc (`training/validate_dataset.py`): phát hiện ảnh hỏng, bbox ngoài biên `[0, W] x [0, H]`, nhãn ngoài `contracts/class_map.json`, ảnh trùng SHA-256.
  - Chia split **theo nguồn/sequence** (`training/prepare_dataset.py`) chống data leakage (`R05`); áp dụng tỷ lệ `800 / 100 / 100` nếu chỉ có 1.000 ảnh (hoặc tách tập calibration nhỏ nếu đủ dữ liệu).
  - Xuất cố định `manifest.json` (khóa danh sách 1.000 ảnh + `source_group` + `split` + `sha256`), nhãn YOLO `.txt` và `data.yaml`.
- **File được phép chỉnh sửa:** `training/validate_dataset.py`, `training/prepare_dataset.py`, `training/configs/dataset_config.yaml`, `tests/ai/test_dataset_prep.py`
- **Kết quả đầu ra:** `manifest.json`, `data.yaml`, nhãn YOLO hợp lệ và báo cáo kiểm tra dữ liệu BDD100K.
- **Tiêu chí nghiệm thu:** `AC13`, `AC16`, `R05`.
- **Phương pháp kiểm thử:** Chạy `pytest tests/ai/test_dataset_prep.py` (chứng minh không rò rỉ source giữa train/test, lọc box ngoài biên) và chạy thật trên 1.000 ảnh BDD100K khi nhận đường dẫn dataset.

#### `A1-03` — Khởi Chạy Fine-Tune YOLO & Bộ QA Fixtures / CVAT COCO Mẫu
- **Ánh xạ M24:** `AI03`, `QA01` + chuẩn bị bộ mẫu kiểm thử cho đội Test (`.docx`)
- **Agent chịu trách nhiệm:** `agent-1` (AI Engineer)
- **Ưu tiên:** P0 | **Thời gian dự kiến:** 2.0h (D1, không tính giờ GPU chạy nền) | **Phụ thuộc:** `A1-01`, `A1-02`
- **Mô tả chi tiết:**
  - Xây `training/train_yolo.py` + `training/configs/train_yolo.yaml` lưu đầy đủ config, `seed`, checkpoint (`best.pt`/`last.pt`), metrics log; khởi chạy fine-tune nền (trên GPU rời/Colab nếu có, hoặc cấu hình nhẹ nếu local; ghi rõ trạng thái theo `R01`).
  - Xây bộ fixtures tại `tests/fixtures/` phục vụ cả nhóm & QA:
    - Tập mẫu **≥30 ảnh BDD100K** dùng cho demo D2 + ảnh corrupt + ảnh trùng SHA-256 + ZIP chứa path traversal (`../escape.txt`).
    - 4 bộ fixture tình huống cho Critic (`AC04`): `SMALL_DENSE`, `MISSING_SUSPECTED`, `AMBIGUOUS`, `LOW_RISK`.
    - File COCO JSON mẫu mô phỏng xuất ra & nhập ngược từ **CVAT** (gồm cả bản hợp lệ lẫn bản cố ý sai `image_id`/`class_id` để test ngoại lệ).
- **File được phép chỉnh sửa:** `training/train_yolo.py`, `training/configs/train_yolo.yaml`, `tests/fixtures/**`, `tests/ai/test_contract_fixtures.py`
- **Kết quả đầu ra:** Pipeline fine-tune có config/seed/log rõ ràng + thư mục `tests/fixtures/` đầy đủ cho `QA01`–`QA05` và demo.
- **Tiêu chí nghiệm thu:** `AC01`, `AC04`, `AC13`, `R01`.
- **Phương pháp kiểm thử:** Chạy `pytest tests/ai/test_contract_fixtures.py` xác nhận toàn bộ fixture hợp lệ đúng contract + smoke 1-step `train_yolo.py`.

#### `A1-04` — Critic (4 Cờ Rủi Ro Chuẩn), SAHI & Grounding DINO Adapters, Merge/Diff Engine
- **Ánh xạ M24:** `AI04`, hỗ trợ `QA03`, AI Ngày 2 & Bước 3–4 (`.docx`)
- **Agent chịu trách nhiệm:** `agent-1` (AI Engineer)
- **Ưu tiên:** P0 | **Thời gian dự kiến:** 3.0h (D2 — ưu tiên đầu sáng D2 để mở khóa `A3-04`) | **Phụ thuộc:** `A1-01`, `A3-00`
- **Mô tả chi tiết:**
  - **Critic (`ai_engine/critic/`):** Kiểm tra tọa độ hợp lệ, trùng lặp nặng, mật độ/box quá nhỏ, ảnh trống/độ sáng thấp/nghi ngờ thiếu vật thể giao thông nhỏ → gắn đúng 1 trong 4 cờ chuẩn theo `docs/M24 - MVP.docx`: **`SMALL_DENSE`**, **`MISSING_SUSPECTED`**, **`AMBIGUOUS`**, **`LOW_RISK`**, kèm lý do chi tiết.
  - **SAHI Adapter (`ai_engine/repair/sahi_adapter.py`):** Sliced inference cho `SMALL_DENSE` dùng cùng YOLO weights; bắt lỗi/OOM/timeout → trả `status="unavailable"`.
  - **Grounding DINO Adapter (`ai_engine/repair/dino_adapter.py`):** Chạy tuần tự theo prompt lớp BDD100K (cắt ROI tiết kiệm VRAM); nếu MX150 2GB VRAM không đủ, OOM hoặc chưa có weights/dependency → trả `status="unavailable"` kèm `error_reason` để `agent-3` fallback `REVIEW_REQUIRED` (**tuyệt đối không giả lập kết quả thật**, `R02`).
  - **Merge/Diff Engine (`ai_engine/merge/merge_diff.py`):** Hợp nhất `v0` với box sửa bổ sung thành candidate `v1` (IoU NMS/WBF), gắn `provenance` từng box và xuất `diff` (`added`, `modified`, `kept`, `removed`), bảo đảm **không đột biến `v0`**.
- **File được phép chỉnh sửa:** `ai_engine/critic/**`, `ai_engine/repair/**`, `ai_engine/merge/**`, `tests/ai/test_critic_repair_merge.py`
- **Kết quả đầu ra:** Bộ Critic 4 cờ chuẩn + SAHI/DINO adapters + Merge/Diff chạy thật qua `contracts/ai_interface.py`.
- **Tiêu chí nghiệm thu:** `AC04`, `AC06`, `AC11`, `R02`, `R03`.
- **Phương pháp kiểm thử:** Chạy `pytest tests/ai/test_critic_repair_merge.py`: test Critic trên 4 fixture chuẩn; smoke test SAHI thật; kiểm chứng DINO chạy thật hoặc trả đúng `unavailable`; kiểm chứng `v0` bất biến sau Merge/Diff.

#### `A1-05` — Hàm Matching / Precision / Recall / F1 / New-FP / `edit_rate` & Cold Prior / Calibration
- **Ánh xạ M24:** `AI05`, hỗ trợ `QA04`, Bước 6 (`.docx`)
- **Agent chịu trách nhiệm:** `agent-1` (AI Engineer)
- **Ưu tiên:** P0 | **Thời gian dự kiến:** 2.0h (D2) | **Phụ thuộc:** `A1-04`
- **Mô tả chi tiết:**
  - Cài đặt thuật toán IoU matching (`iou_threshold=0.5`, cùng class) tính đầy đủ: `TP`, `FP`, `FN`, `Precision`, `Recall`, `F1`, `delta_f1`, `new_fp_count`, `new_fp_rate`, và **`edit_rate`** (số box thêm/sửa/xóa giữa phiên bản đề xuất và bản `VERIFIED` theo Bước 6 `.docx`).
  - Xây `calibration.py`: bảng **cold-start prior** theo 4 cờ rủi ro chuẩn có ghi nguồn (`cold_prior` vs `val_calibration`) và công thức smoothing cho `MemoryStat`; cài guard cấm tuyệt đối dùng split `test` (`R09`).
- **File được phép chỉnh sửa:** `ai_engine/evaluation/__init__.py`, `ai_engine/evaluation/matching.py`, `ai_engine/evaluation/metrics.py`, `ai_engine/evaluation/calibration.py`, `tests/ai/test_metrics_calibration.py`
- **Kết quả đầu ra:** Thư viện evaluation chuẩn xác & cold prior/calibration cho `A3-05` & `A3-06`.
- **Tiêu chí nghiệm thu:** `AC07`, `AC09`, `AC16`, `R09`.
- **Phương pháp kiểm thử:** Chạy `pytest tests/ai/test_metrics_calibration.py` đối chiếu trên các cặp box tính tay (F1, `new_fp_rate`, `edit_rate`) và test guard từ chối `split="test"`.

#### `A1-06` — Đánh Giá Checkpoint, Khóa Weights/Config & Benchmark Smoke
- **Ánh xạ M24:** `AI06`
- **Agent chịu trách nhiệm:** `agent-1` (AI Engineer)
- **Ưu tiên:** P0 | **Thời gian dự kiến:** 1.5h (D2) | **Phụ thuộc:** `A1-03`, `A1-05`
- **Mô tả chi tiết:**
  - Chạy `training/evaluate_checkpoint.py` đánh giá checkpoint tốt nhất hiện có (`best.pt` nếu fine-tune xong hoặc ghi rõ pretrained checkpoint theo `R01`) trên tập val/test độc lập của BDD100K.
  - Xuất báo cáo số liệu thật vào `docs/ai_benchmark.md` và file JSON chuẩn benchmark (ghi rõ `model_version`, `checkpoint_path`, `split`, số ảnh, Precision/Recall/F1/mAP, tool nào `unavailable`/chưa chạy) để `A3-06` lưu vào bảng `Benchmark`.
- **File được phép chỉnh sửa:** `training/evaluate_checkpoint.py`, `docs/ai_benchmark.md`, `tests/ai/test_benchmark_eval.py`
- **Kết quả đầu ra:** Checkpoint/config khóa cố định + `docs/ai_benchmark.md` số liệu thật cho `A3-06`.
- **Tiêu chí nghiệm thu:** `AC13`, `AC16`, `R01`.
- **Phương pháp kiểm thử:** Chạy `pytest tests/ai/test_benchmark_eval.py` và chạy thật `training/evaluate_checkpoint.py`, đối chiếu log đầu ra.

#### `A1-07` — Bộ Kiểm Thử Tự Động E2E ≥30 Ảnh BDD100K & Resilience Regression Suite
- **Ánh xạ M24:** Tự động hóa `QA03`, `QA04`, `QA05`
- **Agent chịu trách nhiệm:** `agent-1` (AI Engineer)
- **Ưu tiên:** P0 | **Thời gian dự kiến:** 1.5h (D2) | **Phụ thuộc:** `A3-04`, `A3-06`, `A1-06`
- **Mô tả chi tiết:**
  - Xây và chạy bộ test E2E tự động (`tests/e2e/test_e2e_pipeline.py`, `tests/e2e/test_resilience_edge_cases.py`) trực tiếp vào FastAPI thật của `agent-3` (không mock):
    1. Upload tập **≥30 ảnh BDD100K** + ảnh hỏng + ảnh trùng + chặn ZIP traversal.
    2. Chạy Job `202` với `max_actions` & `budget_ms` → polling tới hoàn tất; xác minh state machine, `v0` bất biến, audit `LOW_RISK` theo `seed`, `ActionEvent` log.
    3. Test review `complete=false` (không đổi Memory) → `complete=true` (`VERIFIED` + Memory tăng 1) → replay cùng `review_id` (idempotent).
    4. Test vòng lặp **Export COCO → chỉnh sửa mô phỏng CVAT → `POST /datasets/{id}/import-review`** khớp `image_id`/`class_id`/tọa độ và tính đúng `edit_rate`.
    5. Test resilience: DINO/SAHI unavailable/OOM/timeout, hết `budget_ms`, cancel job, file COCO import lỗi định dạng không crash job.
- **File được phép chỉnh sửa:** `tests/e2e/test_e2e_pipeline.py`, `tests/e2e/test_resilience_edge_cases.py`
- **Kết quả đầu ra:** Bộ test E2E ≥30 ảnh & resilience pass với API thật, kèm log bằng chứng bàn giao cho `A3-07` & `AC12`.
- **Tiêu chí nghiệm thu:** `AC09`, `AC10`, `AC11`, `AC12`.
- **Phương pháp kiểm thử:** Chạy `pytest tests/e2e/ -v -s` đối với server FastAPI thật; lưu log vào `report/2026-12-06/agent-1.md`.

#### `A1-08` — Chạy Thử Nghiệm & Benchmark Toàn Bộ 1.000 Ảnh BDD100K, Xử Lý Ca OOM (D3)
- **Ánh xạ M24:** AI Ngày 3 (`docs/M24 - MVP.docx`, Mục II.4)
- **Agent chịu trách nhiệm:** `agent-1` (AI Engineer)
- **Ưu tiên:** P0 | **Thời gian dự kiến:** 3.0h (D3) | **Phụ thuộc:** `A1-07`, `A3-07`
- **Mô tả chi tiết:**
  - Chạy thử nghiệm toàn luồng AI Engine qua Backend trên đủ **1.000 ảnh BDD100K**, theo dõi phân bố 4 cờ rủi ro (`SMALL_DENSE`, `MISSING_SUSPECTED`, `AMBIGUOUS`, `LOW_RISK`), tỷ lệ gọi tool sửa, `latency_ms` và xử lý triệt để các ca OOM (giải phóng bộ nhớ CUDA định kỳ / fallback CPU/unavailable an toàn).
  - Khóa cố định bản cuối của weights/config (`training/configs/`), cập nhật bảng số liệu thực nghiệm 1.000 ảnh vào `docs/ai_benchmark.md` (so sánh `v0` YOLO thuần vs `v1` Critic+Repair vs `VERIFIED`/GT) và bổ sung `tests/e2e/test_batch_1000_smoke.py`.
- **File được phép chỉnh sửa:** `ai_engine/**` (tối ưu OOM nếu cần), `training/configs/**`, `docs/ai_benchmark.md`, `tests/e2e/test_batch_1000_smoke.py`, `report/2026-12-07/agent-1.md`
- **Kết quả đầu ra:** Báo cáo benchmark thật trên 1.000 ảnh BDD100K, weights/config khóa cố định cho `A3-08` bàn giao đội Test.
- **Tiêu chí nghiệm thu:** `AC11`, `AC12` (1.000 ảnh), `AC13`, `AC16`.
- **Phương pháp kiểm thử:** Chạy thật trên 1.000 ảnh BDD100K, kiểm tra 0 crash OOM chưa bắt, đối chiếu bảng metrics cuối trong `docs/ai_benchmark.md`.

---

### 4.2. Nhóm công việc `agent-2` — Frontend Dev (`A2-01`..`A2-06`)

> **Nguyên tắc thiết kế UI (hợp nhất `.xlsx` & `.docx`):**
> - **Framework thống nhất:** Toàn bộ Frontend sử dụng **Vue.js 3 (Composition API `<script setup lang="ts">`) + TypeScript + Vite** (đồng bộ với `FE01` trong `docs/M24_MVP_2_ngay_BE_FE.xlsx`, giữ nguyên 100% phạm vi chức năng, API contract và tiêu chí `AC15`).
> - Giao diện **tối giản, nhẹ, không dàn trải màu mè**; tập trung 100% vào quan sát trực quan API thật, so sánh `v0`/`v1`/`VERIFIED`, duyệt/sửa nhãn, xuất/nhập COCO với CVAT và xem bảng Trace/`MemoryStat`/Metrics phục vụ nghiệm thu & bàn giao đội Test.

#### `A2-01` — Khởi Tạo Vue.js 3 / TypeScript (Vite), Layout Tối Giản, Typed API Client & Mock Fixture
- **Ánh xạ M24:** `FE01` *(dùng Vue.js 3 + TypeScript)*
- **Agent chịu trách nhiệm:** `agent-2` (Frontend Dev)
- **Ưu tiên:** P0 | **Thời gian dự kiến:** 2.0h (D1) | **Phụ thuộc:** `A3-00`
- **Mô tả chi tiết:**
  - Khởi tạo **Vue.js 3 (`<script setup lang="ts">`) + TypeScript + Vite** (kèm `vue-router` nếu cần) trong `frontend/`, cấu hình ESLint (`eslint-plugin-vue`), `vue-tsc --noEmit`, Vitest + `@vue/test-utils`.
  - Xây layout tối giản 4 tab: **Datasets & Jobs**, **Inspector**, **Review Queue & CVAT**, **Trace / Memory / Metrics**.
  - Xây `frontend/src/types/api.ts` và `frontend/src/api/client.ts` khớp 100% `contracts/api_contract.md` (gồm `max_actions`, `budget_ms`, 4 cờ rủi ro chuẩn và `import-review`), kèm toggle `VITE_USE_MOCK` (hiển thị banner đỏ `"MOCK MODE — KHÔNG DÙNG NGHIỆM THU"` khi bật mock ở D1).
- **File được phép chỉnh sửa:** `frontend/package.json`, `frontend/tsconfig.json`, `frontend/vite.config.ts`, `frontend/index.html`, `frontend/src/main.ts`, `frontend/src/App.vue`, `frontend/src/router/**`, `frontend/src/types/api.ts`, `frontend/src/api/**`, `frontend/src/mocks/**`, `frontend/src/components/AppLayout.vue`
- **Kết quả đầu ra:** Web app Vue 3 chạy local (`npm run dev`), build/lint/type-check pass, contract client khớp `contracts/`.
- **Tiêu chí nghiệm thu:** `AC15` (nền tảng UI).
- **Phương pháp kiểm thử:** Chạy `npm run lint`, `npx vue-tsc --noEmit`, `npm run build` đều thoát mã `0`.

#### `A2-02` — Màn Hình Dataset Upload BDD100K, Tạo Job (`max_actions`, `budget_ms`) & Polling Progress
- **Ánh xạ M24:** `FE02`, hỗ trợ `QA02`
- **Agent chịu trách nhiệm:** `agent-2` (Frontend Dev)
- **Ưu tiên:** P0 | **Thời gian dự kiến:** 2.0h (D1) | **Phụ thuộc:** `A2-01` (nối API thật với `A3-02` tại `IC1`)
- **Mô tả chi tiết:**
  - Xây `DatasetsView.vue`: upload ZIP/nhiều ảnh (hoặc chọn dataset BDD100K đã đăng ký), hiển thị báo cáo ảnh hợp lệ / hỏng / trùng SHA-256 và `class_map`.
  - Xây `JobsView.vue`: cấu hình `max_actions`, `budget_ms`, `audit_seed`, tạo Job (`POST /jobs`), polling tiến độ tự động (`GET /jobs/{id}` có cleanup timer trong `onUnmounted`), hiển thị progress bar, số ảnh thành công/lỗi, nút Cancel/Retry.
- **File được phép chỉnh sửa:** `frontend/src/views/DatasetsView.vue`, `frontend/src/views/JobsView.vue`, `frontend/src/components/DatasetUploader.vue`, `frontend/src/components/JobProgressPanel.vue`, `tests/frontend/DatasetsJobs.spec.ts`
- **Kết quả đầu ra:** Luồng upload dataset, tạo job và theo dõi progress/lỗi chạy ổn định qua mock (giữa D1) và API thật (cuối D1).
- **Tiêu chí nghiệm thu:** `AC01`, `AC02`, `AC15`.
- **Phương pháp kiểm thử:** Chạy `npm test` (`tests/frontend/DatasetsJobs.spec.ts`); test kết nối thật với `A3-02` tại `IC1`.

#### `A2-03` — Annotation Inspector: Overlay Box, Class, Confidence, Provenance & Before/After (`v0`/`v1`/`VERIFIED`)
- **Ánh xạ M24:** `FE03` + UI quan sát overlay (`.docx`)
- **Agent chịu trách nhiệm:** `agent-2` (Frontend Dev)
- **Ưu tiên:** P0 | **Thời gian dự kiến:** 3.0h (D1) | **Phụ thuộc:** `A2-01`, đối chiếu schema `A1-01` (nối API thật với `A3-03`)
- **Mô tả chi tiết:**
  - Xây `AnnotationCanvas.vue` vẽ ảnh BDD100K + overlay bbox `xyxy` đúng tỷ lệ scale thực tế; hiển thị `class_name`, `confidence`, `provenance` (`yolo_baseline`, `sahi`, `dino`, `cvat_import`, `human`) và 4 cờ rủi ro chuẩn (`SMALL_DENSE`, `MISSING_SUSPECTED`, `AMBIGUOUS`, `LOW_RISK`).
  - Xây `VersionDiffToggle.vue`: chuyển đổi / so sánh Before/After giữa `v0 (PROVISIONAL baseline)`, `v1 (PROVISIONAL candidate)` và `VERIFIED`, highlight rõ box `added`/`modified`/`removed`.
- **File được phép chỉnh sửa:** `frontend/src/views/InspectorView.vue`, `frontend/src/components/AnnotationCanvas.vue`, `frontend/src/components/VersionDiffToggle.vue`, `frontend/src/components/BoxListPanel.vue`, `tests/frontend/AnnotationCanvas.spec.ts`
- **Kết quả đầu ra:** Inspector hiển thị tọa độ chính xác, phân tách trực quan `PROVISIONAL` vs `VERIFIED`.
- **Tiêu chí nghiệm thu:** `AC03`, `AC04`, `AC06`, `AC15`.
- **Phương pháp kiểm thử:** Chạy `npm test` (`tests/frontend/AnnotationCanvas.spec.ts`) kiểm tra phép scale tọa độ & toggle version; xác minh trên trình duyệt với API thật `A3-03`.

#### `A2-04` — Review Queue, Thêm/Sửa/Xóa Box, Xác Nhận Toàn Ảnh & CVAT COCO Export/`import-review`
- **Ánh xạ M24:** `FE04`, `BA05`, hỗ trợ `QA04`, Bước 5 (`.docx`)
- **Agent chịu trách nhiệm:** `agent-2` (Frontend Dev)
- **Ưu tiên:** P0 | **Thời gian dự kiến:** 3.0h (D2) | **Phụ thuộc:** `A2-03`, nối API thật với `A3-05` & `A3-06`
- **Mô tả chi tiết:**
  - Xây `ReviewQueueView.vue`: lọc ảnh theo trạng thái (`PROVISIONAL`/`REVIEW_REQUIRED`/`VERIFIED`), 4 cờ rủi ro và cờ `audit_selected`.
  - Xây công cụ sửa box trực tiếp (vẽ box mới, chỉnh tọa độ/class, xóa box) + thanh xác nhận `ReviewSubmitBar.vue`: tạo `review_id` UUID chống bấm đúp, tách biệt nút **"Lưu nháp (`complete=false`)"** và **"Xác nhận toàn ảnh (`complete=true`)"** — **không** tự gắn trạng thái `VERIFIED` ở client.
  - Xây `CocoImportExport.vue`: nút **Export COCO cho CVAT** (`provisional`/`verified`/`all`) tải file `.json` và nút **Import Review từ CVAT** gọi `POST /datasets/{id}/import-review` hiển thị báo cáo thành công/lỗi định dạng.
- **File được phép chỉnh sửa:** `frontend/src/views/ReviewQueueView.vue`, `frontend/src/components/BoxEditorToolbar.vue`, `frontend/src/components/ReviewSubmitBar.vue`, `frontend/src/components/CocoImportExport.vue`, `tests/frontend/ReviewFlow.spec.ts`
- **Kết quả đầu ra:** Hỗ trợ cả duyệt nhanh trên Web lẫn vòng lặp Xuất/Nhập COCO sang CVAT.
- **Tiêu chí nghiệm thu:** `AC08`, `AC10`, `AC15`, `R07`.
- **Phương pháp kiểm thử:** Chạy `npm test` (`tests/frontend/ReviewFlow.spec.ts`) kiểm tra payload `review_id`/`complete`, không tự gắn `VERIFIED`; test tải & nạp file COCO CVAT thật tại `IC2`.

#### `A2-05` — Agent Trace, `MemoryStat` & Metrics (`edit_rate`) Dạng Bảng + Kết Nối 100% API Thật
- **Ánh xạ M24:** `FE05`
- **Agent chịu trách nhiệm:** `agent-2` (Frontend Dev)
- **Ưu tiên:** P0 | **Thời gian dự kiến:** 2.0h (D2) | **Phụ thuộc:** `A2-02`, `A3-04`, `A3-06`
- **Mô tả chi tiết:**
  - Xây `ObservabilityView.vue` với 3 bảng dữ liệu rõ ràng:
    1. **Agent Trace (`ActionEvent`):** state, risk bucket, action, utility, reason, `budget_ms` đã dùng, latency, cờ fallback/`unavailable`.
    2. **`MemoryStat` Table:** `(n, k, delta_f1, fp_rate, avg_cost_ms)` theo `(risk_bucket, action)` kèm nguồn `cold_prior` vs `observed`.
    3. **Metrics & Benchmark Table:** số ảnh xử lý/lỗi, `Precision`, `Recall`, `F1`, `new_fp_rate`, **`edit_rate`**, `latency_ms`, checkpoint đã dùng; gắn nhãn rõ `"Chưa có GT"` / `"Tool chưa chạy / Unavailable"` khi thiếu dữ liệu.
  - Đổi mặc định `frontend/.env.example` sang `VITE_USE_MOCK=false`, kết nối 100% API thật của `agent-3`.
- **File được phép chỉnh sửa:** `frontend/src/views/ObservabilityView.vue`, `frontend/src/components/AgentTraceTable.vue`, `frontend/src/components/MemoryStatsTable.vue`, `frontend/src/components/MetricsBenchmarkTable.vue`, `frontend/.env.example`, `tests/frontend/Observability.spec.ts`
- **Kết quả đầu ra:** Hiển thị đầy đủ trace, `MemoryStat` và metrics thật từ Backend.
- **Tiêu chí nghiệm thu:** `AC05`, `AC07`, `AC15`, `AC16`.
- **Phương pháp kiểm thử:** Chạy `npm test` (`tests/frontend/Observability.spec.ts`) test đủ trạng thái có số liệu & thiếu GT/unavailable; xác minh trực tiếp với FastAPI tại `IC2`.

#### `A2-06` — Tích Hợp UI/API Thật, Sửa Lỗi UI P0, Kịch Bản Demo & Hướng Dẫn Thao Tác CVAT
- **Ánh xạ M24:** `FE06`, `BA03`, hỗ trợ `QA05` + FE Ngày 3 (`.docx`)
- **Agent chịu trách nhiệm:** `agent-2` (Frontend Dev)
- **Ưu tiên:** P0 | **Thời gian dự kiến:** 3.0h (D2, hỗ trợ trình diễn D3) | **Phụ thuộc:** `A2-04`, `A2-05`, `A3-07`
- **Mô tả chi tiết:**
  - Chạy regression toàn luồng Web với Backend (`agent-3`) + AI (`agent-1`) thật trên tập **≥30 ảnh BDD100K** (và hỗ trợ xem kết quả tập 1.000 ảnh ở D3).
  - Xử lý triệt để loading/empty/network error/4xx/5xx và sửa toàn bộ lỗi UI P0.
  - Hoàn thiện `frontend/README.md` và `docs/demo_script.md` (từng bước demo Web + quy trình mẫu mở file COCO trên **CVAT**, sửa nhãn và gọi `import-review` cho đội Test).
- **File được phép chỉnh sửa:** `frontend/src/**` (bugfix P0), `frontend/README.md`, `docs/demo_script.md`, `tests/frontend/**`
- **Kết quả đầu ra:** Luồng Web Vue 3 chạy thật ổn định, build production sạch, có kịch bản demo & hướng dẫn CVAT.
- **Tiêu chí nghiệm thu:** `AC12`, `AC14`, `AC15`.
- **Phương pháp kiểm thử:** Chạy `npm run lint`, `npx vue-tsc --noEmit`, `npm test`, `npm run build` pass; chạy dry-run theo `docs/demo_script.md` trên ≥30 ảnh và ghi bằng chứng vào báo cáo ngày.

---

### 4.3. Nhóm công việc `agent-3` — Backend Dev & Integration Owner (`A3-00`..`A3-08`)

#### `A3-00` — Khởi Tạo Repo Baseline & Chốt Shared Contracts (M0 — BDD100K)
- **Ánh xạ M24:** `BA01` + Setup repo + Đặc tả `.docx` Ngày 1
- **Agent chịu trách nhiệm:** `agent-3` (Backend Dev — **Integration Owner**), thống nhất cùng `agent-1`, `agent-2` & BA
- **Ưu tiên:** P0 | **Thời gian dự kiến:** 0.5h (D1, 0h–2h cùng nhóm) | **Phụ thuộc:** Không có
- **Mô tả chi tiết:**
  - Tạo initial commit trên `main` cho các tài liệu kế hoạch, `docs/` và `.gitignore` (bỏ qua `.venv/`, `node_modules/`, `__pycache__/`, `*.pt`, `data/raw/`, `*.db`).
  - Khóa bộ hợp đồng dùng chung trong `contracts/`:
    - `contracts/class_map.json`: bảng ánh xạ `class_id ↔ class_name` chuẩn BDD100K.
    - `contracts/api_contract.md`: đặc tả REST endpoints (`GET /health`, `POST /datasets`, `GET /datasets/{id}/images`, `POST /jobs`, `GET /jobs/{id}`, `POST /jobs/{id}/cancel`, `POST /jobs/{id}/retry`, `GET /images/{id}/annotations`, `GET /images/{id}/trace`, `POST /images/{id}/reviews`, `GET /datasets/{id}/review-queue`, `GET /memory`, `GET /datasets/{id}/export/coco`, `POST /datasets/{id}/import-review`, `GET /datasets/{id}/metrics`, `POST /benchmarks`), status codes, error envelope và quy chuẩn COCO JSON tương thích CVAT.
    - `contracts/ai_interface.py`: Protocol/Dataclasses cho `BoxXYXY`, `DetectionResult`, `CriticReport` (enum 4 cờ chuẩn `SMALL_DENSE`, `MISSING_SUSPECTED`, `AMBIGUOUS`, `LOW_RISK`), `RepairResult`, `MergeDiffResult`, `EvalMetrics` (bao gồm `edit_rate`).
    - `contracts/json_schemas/*.json`: JSON schema cho 7 thực thể DB chuẩn (`Dataset`, `Job`, `AnnotationVersion`, `Box`, `ActionEvent`, `ReviewEvent`, `MemoryStat`).
- **File được phép chỉnh sửa:** `.gitignore`, `contracts/**`
- **Kết quả đầu ra:** Commit nền M0 trên `main` + thư mục `contracts/` khóa cứng để tách 3 `git worktree`.
- **Tiêu chí nghiệm thu:** `agent-1` import `contracts/ai_interface.py` không lỗi; `agent-2` ánh xạ đủ toàn bộ API/types; thống nhất 100% state machine, 4 risk bucket, `max_actions`, `budget_ms` và format COCO CVAT.
- **Phương pháp kiểm thử:** Chạy `python -m py_compile contracts/ai_interface.py`, parse JSON hợp lệ cho `contracts/class_map.json` và `contracts/json_schemas/*.json`, kiểm tra `git log -1`.

#### `A3-01` — Khung FastAPI, SQLite Schema (7 Thực Thể Chuẩn), Repositories, Health & OpenAPI
- **Ánh xạ M24:** `BE01` + Backend Ngày 1 (`.docx`)
- **Agent chịu trách nhiệm:** `agent-3` (Backend Dev)
- **Ưu tiên:** P0 | **Thời gian dự kiến:** 2.0h (D1) | **Phụ thuộc:** `A3-00`
- **Mô tả chi tiết:**
  - Khởi tạo FastAPI app (`backend/app/main.py`) có CORS cho `agent-2`, structured logging, error envelope thống nhất.
  - Khởi tạo SQLite (`WAL mode`, `PRAGMA foreign_keys = ON`) với đủ bảng dữ liệu chuẩn: `Dataset`, `Image`, `Job`, `JobItem`, `AnnotationVersion`, `Box`, `ActionEvent`, `ReviewEvent`, `MemoryStat`, `Benchmark`.
  - Xây tầng repositories tách biệt, `GET /health` kiểm tra DB và `/openapi.json` khớp `contracts/api_contract.md`.
- **File được phép chỉnh sửa:** `backend/requirements.txt`, `backend/app/__init__.py`, `backend/app/main.py`, `backend/app/config.py`, `backend/app/db/**`, `backend/app/repositories/**`, `backend/app/schemas/**`, `tests/backend/test_health_db.py`
- **Kết quả đầu ra:** FastAPI chạy local cổng `8000`, SQLite tự tạo đủ bảng chuẩn, `/health` trả `200 OK`, `/docs` hợp lệ.
- **Tiêu chí nghiệm thu:** `AC02` (nền tảng), `AC14` (OpenAPI).
- **Phương pháp kiểm thử:** Chạy `pytest tests/backend/test_health_db.py` (test schema, khóa ngoại, repository CRUD, `/health`, `/openapi.json`).

#### `A3-02` — Dataset Upload BDD100K (Validate/Hash/ZIP-Safe) & Async Job API + Worker
- **Ánh xạ M24:** `BE02`, hỗ trợ `QA02`, Bước 1 (`.docx`)
- **Agent chịu trách nhiệm:** `agent-3` (Backend Dev)
- **Ưu tiên:** P0 | **Thời gian dự kiến:** 2.0h (D1) | **Phụ thuộc:** `A3-01`
- **Mô tả chi tiết:**
  - Xây `POST /datasets` (nhận ZIP, nhiều file ảnh hoặc đăng ký thư mục local 1.000 ảnh BDD100K + `class_map` + `split`).
  - Chặn **ZIP path traversal / symlink**, kiểm tra ảnh bằng Pillow, khử trùng lặp SHA-256; ghi nhận ảnh hỏng/trùng kèm lý do thay vì làm hỏng toàn dataset.
  - Xây `POST /jobs` (nhận `dataset_id`, `max_actions`, `budget_ms`, `audit_seed`, `audit_ratio`) trả HTTP `202 Accepted` + `job_id`, và `GET /jobs/{id}` trả trạng thái + progress (`processed_count`, `failed_count`, `total_count`, `progress_pct`, `elapsed_ms`).
  - Xây background worker xử lý từng ảnh có checkpoint DB (`JobItem`) chống treo khi chạy 1.000 ảnh (`R08`); lỗi ở 1 ảnh chỉ đánh dấu ảnh đó `FAILED` và tiếp tục job.
- **File được phép chỉnh sửa:** `backend/app/api/datasets.py`, `backend/app/api/jobs.py`, `backend/app/services/dataset_service.py`, `backend/app/services/job_worker.py`, `tests/backend/test_datasets_jobs.py`
- **Kết quả đầu ra:** API tạo dataset + lọc ảnh hỏng/trùng/ZIP traversal; Job `202` + worker có checkpoint và progress thật.
- **Tiêu chí nghiệm thu:** `AC01`, `AC02`, `AC11`.
- **Phương pháp kiểm thử:** Chạy `pytest tests/backend/test_datasets_jobs.py`: test ảnh hợp lệ + corrupt + trùng SHA-256; test ZIP chứa `../../evil.txt` trả `400`; test `POST /jobs` trả `202` và polling `GET /jobs/{id}`.

#### `A3-03` — State Machine 6 Bước, Engine Adapters, Immutable `v0`/`v1` & `ActionEvent` Log
- **Ánh xạ M24:** `BE03` + Backend Ngày 2 (`.docx`)
- **Agent chịu trách nhiệm:** `agent-3` (Backend Dev)
- **Ưu tiên:** P0 | **Thời gian dự kiến:** 2.5h (D1) | **Phụ thuộc:** `A3-02`, `A1-01`
- **Mô tả chi tiết:**
  - Xây state machine 6 bước chuẩn: `CREATED → VALIDATED → DETECTING → CRITIQUING → ROUTING → REPAIRING → PROVISIONAL / REVIEW_REQUIRED → VERIFIED` (kèm `FAILED` / `CANCELLED`).
  - Xây `engine_adapters.py` gọi trực tiếp `ai_engine` của `agent-1` qua `contracts/ai_interface.py` (ở D1 nối thật `YOLODetector` từ `A1-01` sinh `v0`).
  - Xây `versioning_service.py` bảo đảm nguyên tắc bất biến: tạo `AnnotationVersion` + `Box` cho `v0` (`PROVISIONAL`, **cấm UPDATE/DELETE bản `v0`**); `v1`, `v2`, `VERIFIED` là bản ghi mới gắn `parent_version_id`, `provenance`, `diff_summary`.
  - Ghi log `ActionEvent`; cung cấp `GET /datasets/{id}/images`, `GET /images/{id}/file`, `GET /images/{id}/annotations`, `GET /images/{id}/trace`.
- **File được phép chỉnh sửa:** `backend/app/services/pipeline_service.py`, `backend/app/services/engine_adapters.py`, `backend/app/services/versioning_service.py`, `backend/app/api/annotations.py`, `tests/backend/test_pipeline_versioning.py`
- **Kết quả đầu ra:** Pipeline gọi thật YOLO sinh `v0` bất biến, lưu `Box` và `ActionEvent`, phục vụ đầy đủ API cho `agent-2`.
- **Tiêu chí nghiệm thu:** `AC03`, `AC06` (baseline `v0` bất biến), `AC11`.
- **Phương pháp kiểm thử:** Chạy `pytest tests/backend/test_pipeline_versioning.py`: chạy YOLO thật trên ảnh mẫu, xác nhận `v0` bất biến sau khi tạo `v1`, kiểm tra `ActionEvent` đúng thứ tự.

#### `A3-04` — Orchestrator Routing (`max_actions`, `budget_ms`), Audit `LOW_RISK`, Timeout, Retry & Cancel
- **Ánh xạ M24:** `BE04`, hỗ trợ `QA03`, Bước 4 (`.docx`)
- **Agent chịu trách nhiệm:** `agent-3` (Backend Dev)
- **Ưu tiên:** P0 | **Thời gian dự kiến:** 2.0h (D2) | **Phụ thuộc:** `A3-03`, `A1-04`
- **Mô tả chi tiết:**
  - Xây `orchestrator.py` nhận `CriticReport` (`SMALL_DENSE` / `MISSING_SUSPECTED` / `AMBIGUOUS` / `LOW_RISK`) từ `agent-1` và `MemoryStat`:
    - Ảnh `LOW_RISK`: giữ nguyên `v0` (`STOP`) + hỗ trợ gắn cờ **audit mẫu ngẫu nhiên xác định theo `audit_seed` & `audit_ratio`** đưa vào review queue.
    - Ảnh có cờ rủi ro: tính utility score chọn `SAHI` / `DINO` / `REVIEW` / `STOP` trong giới hạn **`max_actions`** và **`budget_ms`**.
  - Áp đặt per-tool timeout, retry giới hạn, `POST /jobs/{id}/cancel` và `POST /jobs/{id}/retry`.
  - Khi tool trả `status="unavailable"` hoặc lỗi/OOM/timeout/hết `budget_ms`: ghi rõ `ActionEvent`, fallback `REVIEW_REQUIRED`, không sập job và không giả lập box.
- **File được phép chỉnh sửa:** `backend/app/services/orchestrator.py`, `backend/app/api/jobs.py`, `tests/backend/test_orchestrator.py`
- **Kết quả đầu ra:** Orchestrator điều phối đầy đủ `SAHI`/`DINO`/`REVIEW`/`STOP` + audit `LOW_RISK` theo `seed`, chịu lỗi an toàn.
- **Tiêu chí nghiệm thu:** `AC05`, `AC11`, `R02`.
- **Phương pháp kiểm thử:** Chạy `pytest tests/backend/test_orchestrator.py`: test 4 risk bucket, audit deterministic theo `seed`, dừng khi chạm `max_actions`/`budget_ms`, DINO unavailable fallback `REVIEW`, cancel job.

#### `A3-05` — `MemoryStat` Store, `ReviewEvent` API, `VERIFIED` Version & Idempotency
- **Ánh xạ M24:** `BE05`, hỗ trợ `QA04`, Bước 6 (`.docx`)
- **Agent chịu trách nhiệm:** `agent-3` (Backend Dev)
- **Ưu tiên:** P0 | **Thời gian dự kiến:** 2.0h (D2) | **Phụ thuộc:** `A3-03`, `A1-05`
- **Mô tả chi tiết:**
  - Xây `POST /images/{id}/reviews` lưu `ReviewEvent` (`review_id` UUID, `base_version_id`, `boxes`, `complete: bool`, `source: "web_ui"|"cvat_import"`, `reviewer`).
  - **Áp đặt cứng Business Rules (`AC08`, `AC09`, `R07`):**
    - `complete=false`: chỉ lưu bản nháp `PROVISIONAL`, **không** tạo `VERIFIED`, **không** đổi `MemoryStat`.
    - `complete=true`: tạo phiên bản `VERIFIED` tách riêng với `v0`/`v1`, gọi `ai_engine.evaluation` của `agent-1` tính `delta_f1`, `new_fp_rate`, `edit_rate` và cập nhật `MemoryStat` (có smoothing với cold prior) **chỉ khi `dataset.split != "test"`**.
    - **Idempotency theo `review_id`:** `UNIQUE(review_id)` trong SQLite; gửi trùng `review_id` trả `idempotent_replay=true` và **không cộng dồn `MemoryStat` lần 2**.
  - Xây `GET /memory` trả bảng `MemoryStat` kèm cờ `cold_prior` vs `observed`.
- **File được phép chỉnh sửa:** `backend/app/services/memory_service.py`, `backend/app/services/review_service.py`, `backend/app/api/reviews.py`, `backend/app/api/memory.py`, `tests/backend/test_review_memory.py`
- **Kết quả đầu ra:** API Review & `MemoryStat` bảo vệ tuyệt đối quy tắc `VERIFIED`-only, idempotency và chặn tập `test`.
- **Tiêu chí nghiệm thu:** `AC07`, `AC08`, `AC09`, `R07`, `R09`.
- **Phương pháp kiểm thử:** Chạy `pytest tests/backend/test_review_memory.py`: test `complete=false`, `complete=true`, replay `review_id`, và ảnh thuộc split `test`.

#### `A3-06` — CVAT COCO Export & `import-review` Round-Trip, Review Queue & Metrics/Benchmark API
- **Ánh xạ M24:** `BE06`, hỗ trợ `QA04`, Bước 5 & 6 (`.docx`)
- **Agent chịu trách nhiệm:** `agent-3` (Backend Dev)
- **Ưu tiên:** P0 | **Thời gian dự kiến:** 2.0h (D2) | **Phụ thuộc:** `A3-05`, `A1-05`, `A1-06`
- **Mô tả chi tiết:**
  - Xây `GET /datasets/{id}/review-queue` (lọc theo `status`, `risk_bucket`, `audit_selected`).
  - Xây `GET /datasets/{id}/export/coco?scope=provisional|verified|all`: xuất đúng chuẩn **COCO JSON mở trực tiếp trên CVAT** (`images`, `categories`, `annotations` với `bbox: [x, y, w, h]`, `area`, `iscrowd: 0`, metadata `version_id`/`status`).
  - Xây **`POST /datasets/{id}/import-review`**: nhập ngược file COCO từ CVAT; bắt lỗi lệch schema/thiếu `image_id`/sai `class_id` không làm hỏng dữ liệu cũ (`AC11`); chuyển `[x, y, w, h] → [x1, y1, x2, y2]`, tạo phiên bản `VERIFIED` và gọi cập nhật `MemoryStat` idempotent.
  - Xây `GET /datasets/{id}/metrics` & `POST /benchmarks`: tổng hợp số ảnh xử lý/lỗi, `edit_rate`, `latency_ms`, `Precision`/`Recall`/`F1`/`new_fp_rate` (từ GT độc lập / `A1-06`; trả `"no_ground_truth"` nếu thiếu GT).
- **File được phép chỉnh sửa:** `backend/app/services/coco_service.py`, `backend/app/services/metrics_service.py`, `backend/app/api/coco.py`, `backend/app/api/metrics.py`, `tests/backend/test_coco_metrics.py`
- **Kết quả đầu ra:** Vòng lặp xuất/nhập CVAT COCO chuẩn xác, review queue và metrics/benchmark API thật.
- **Tiêu chí nghiệm thu:** `AC08`, `AC10`, `AC11`, `AC16`, `R06`.
- **Phương pháp kiểm thử:** Chạy `pytest tests/backend/test_coco_metrics.py`: test round-trip Export → sửa mô phỏng CVAT → `import-review` (sai số `< 1e-4`, tạo `VERIFIED`, cập nhật `MemoryStat`, tính đúng `edit_rate`); test file COCO lỗi bị bắt an toàn.

#### `A3-07` — Tích Hợp Hệ Thống D2 (IC2–IC3), Sửa Lỗi P0, README & Kịch Bản Chạy Local
- **Ánh xạ M24:** `BE07`, `BA04`, `BA06`
- **Agent chịu trách nhiệm:** `agent-3` (Backend Dev — **Integration Owner**)
- **Ưu tiên:** P0 | **Thời gian dự kiến:** 2.0h (D2) | **Phụ thuộc:** `A3-04`, `A3-06`, `A1-07`, `A2-05`
- **Mô tả chi tiết:**
  - Điều phối merge nhánh D2 của cả 3 agent về `develop`, xác minh CORS và tương thích toàn hệ thống.
  - Chạy demo & regression thật trên **≥30 ảnh BDD100K** (BE + AI + Web UI); triage và sửa dứt điểm lỗi P0 phía Backend.
  - Hoàn thiện `README.md`, `backend/README.md`, `scripts/run_local.ps1`, `docs/known_limitations.md` và cập nhật `report/2026-12-06/daily-summary.md`.
- **File được phép chỉnh sửa:** `README.md`, `backend/README.md`, `backend/app/**` (bugfix P0), `scripts/run_local.ps1`, `docs/known_limitations.md`, `TASK_BOARD.md`, `report/YYYY-MM-DD/daily-summary.md`
- **Kết quả đầu ra:** Hệ thống chạy end-to-end thật ≥30 ảnh ổn định qua API & Web UI, kèm tài liệu chạy local.
- **Tiêu chí nghiệm thu:** `AC12`, `AC14`, `AC15`.
- **Phương pháp kiểm thử:** Chạy `pytest tests/backend tests/ai tests/e2e` và kiểm thử lại hướng dẫn `README.md` trên terminal sạch.

#### `A3-08` — Đóng Gói Batch 1.000 Ảnh BDD100K, Xác Minh CVAT Thật & Bàn Giao Đội Test (D3)
- **Ánh xạ M24:** Mốc bàn giao đội Test Ngày 3 (`docs/M24 - MVP.docx`, Mục II.4)
- **Agent chịu trách nhiệm:** `agent-3` (Backend Dev — **Integration Owner**)
- **Ưu tiên:** P0 | **Thời gian dự kiến:** 3.0h (D3) | **Phụ thuộc:** `A3-07`, `A1-08`, `A2-06`
- **Mô tả chi tiết:**
  - Xây `scripts/run_batch_1000.ps1` chạy thông suốt Backend + AI trên đủ **1.000 ảnh BDD100K** (resume được từ checkpoint DB, giám sát RAM/latency, 0 crash/kẹt trạng thái).
  - Xác nhận thực tế vòng lặp **Export COCO từ job 1.000 ảnh → sửa mẫu trên CVAT → gọi `POST /datasets/{id}/import-review`** và đối chiếu `MemoryStat` + bảng chỉ số tổng hợp.
  - Rà soát đủ 5/5 Checklist bàn giao đội Test (`H1`–`H5`) trong `TASK_BOARD.md`, hoàn thiện gói bàn giao và lập **Báo cáo Nghiệm thu Cuối cùng**.
- **File được phép chỉnh sửa:** `scripts/run_batch_1000.ps1`, `README.md`, `docs/known_limitations.md`, `TASK_BOARD.md`, `report/2026-12-07/agent-3.md`, `report/2026-12-07/daily-summary.md`
- **Kết quả đầu ra:** Gói MVP chạy thông suốt trên 1.000 ảnh BDD100K + biên bản nghiệm thu & bàn giao đội Test.
- **Tiêu chí nghiệm thu:** `AC10`, `AC12` (1.000 ảnh), `AC14`, đủ 5/5 Checklist bàn giao Test (`H1`–`H5`).
- **Phương pháp kiểm thử:** Chạy thật `scripts/run_batch_1000.ps1`, đối chiếu log 1.000 `JobItem` (0 item kẹt trạng thái), kiểm chứng CVAT COCO round-trip và xuất bảng chỉ số thật.

---

## 5. DEPENDENCY, THỨ TỰ THỰC HIỆN & LUỒNG SONG SONG

### 5.1. Sơ đồ phụ thuộc (Acyclic DAG)

```mermaid
flowchart TD
    DOCS["BẮT BUỘC: Cả 3 Agent đọc docs/M24 - MVP.docx & docs/M24_MVP_2_ngay_BE_FE.xlsx"]
    M0["A3-00 [M0] (agent-3 IO): Repo Baseline & Shared Contracts (BDD100K)"]

    subgraph D1["NGÀY 1 (2026-12-05) — Gate IC1: Core API, YOLO v0 & UI Inspector"]
        A3_01["A3-01 (agent-3 BE): FastAPI + SQLite (7 bảng chuẩn)"]
        A3_02["A3-02 (agent-3 BE): Upload/ZIP-safe + Job 202 (max_actions/budget_ms)"]
        A3_03["A3-03 (agent-3 BE): State Machine 6 bước + Adapters + v0 bất biến"]

        A1_01["A1-01 (agent-1 AI): YOLO Detector v0 + Smoke Test"]
        A1_02["A1-02 (agent-1 AI): BDD100K 1.000 ảnh Prep + Split + Manifest"]
        A1_03["A1-03 (agent-1 AI): Fine-tune YOLO + QA/CVAT Fixtures"]

        A2_01["A2-01 (agent-2 FE): Vue.js 3/TS tối giản + API Client + Mock"]
        A2_02["A2-02 (agent-2 FE): Upload/Job Polling UI"]
        A2_03["A2-03 (agent-2 FE): Inspector Overlay v0/v1/VERIFIED"]
    end

    IC1{"IC1: Tích hợp cuối D1"}

    subgraph D2["NGÀY 2 (2026-12-06) — Gate IC2 & IC3: Full Pipeline & Demo >=30 ảnh"]
        A1_04["A1-04 (agent-1 AI): Critic (4 cờ) + SAHI/DINO + Merge/Diff"]
        A1_05["A1-05 (agent-1 AI): Matching/F1/FP/edit_rate + Calibration"]
        A1_06["A1-06 (agent-1 AI): Eval Checkpoint + Benchmark"]
        A3_04["A3-04 (agent-3 BE): Orchestrator (budget_ms/audit seed/cancel)"]
        A3_05["A3-05 (agent-3 BE): MemoryStat + Review VERIFIED/Idempotent"]
        A3_06["A3-06 (agent-3 BE): CVAT COCO Export/import-review + Metrics API"]
        A2_04["A2-04 (agent-2 FE): Review Queue + Box Editor + CVAT COCO UI"]
        A2_05["A2-05 (agent-2 FE): Trace/Memory/Metrics UI + 100% Real API"]
        A1_07["A1-07 (agent-1 AI): Auto-E2E >=30 ảnh + Resilience Suite"]
        A3_07["A3-07 (agent-3 BE): System Integration + Bugfix + README"]
        A2_06["A2-06 (agent-2 FE): UI Regression + Bugfix + Demo/CVAT Script"]
    end

    IC2{"IC2: Tích hợp trưa D2"}
    IC3{"IC3: Gate D2 — Demo >=30 ảnh & AC01–AC16"}

    subgraph D3["NGÀY 3 (2026-12-07) — Gate IC4: Batch 1.000 ảnh BDD100K & Bàn giao Test"]
        A1_08["A1-08 (agent-1 AI): Run/Benchmark 1.000 ảnh BDD100K + OOM Check"]
        A3_08["A3-08 (agent-3 BE): Batch 1.000 ảnh + CVAT thật + Bàn giao Test"]
    end

    IC4{"IC4: Bàn giao Đội Test (5/5 Checklist H1–H5)"}

    DOCS --> M0
    M0 --> A3_01 & A1_01 & A1_02 & A2_01
    A3_01 --> A3_02
    A3_02 --> A3_03
    A1_01 --> A3_03
    A1_01 & A1_02 --> A1_03
    A2_01 --> A2_02 & A2_03
    A3_02 -. "nối API thật IC1" .-> A2_02
    A1_01 -. "khớp schema box" .-> A2_03

    A3_03 & A1_03 & A2_02 & A2_03 --> IC1

    IC1 --> A1_04 & A2_04
    A1_04 --> A3_04 & A1_05
    A1_05 --> A3_05 & A1_06
    A1_03 --> A1_06
    A3_03 --> A3_04 & A3_05
    A3_05 & A1_05 & A1_06 --> A3_06
    A3_04 & A3_06 & A2_02 --> A2_05
    A3_05 & A3_06 & A2_03 --> A2_04

    A3_04 & A3_05 & A3_06 & A1_06 & A2_04 & A2_05 --> IC2
    IC2 --> A1_07
    A1_07 --> A3_07
    A3_07 --> A2_06
    A3_07 & A1_07 & A2_06 --> IC3

    IC3 --> A1_08
    A1_08 & A2_06 --> A3_08
    A3_08 --> IC4
```

### 5.2. Ma trận thực hiện song song & Điểm chờ bàn giao

| Khung giờ | `agent-1` (AI Engineer) | `agent-2` (Frontend Dev) | `agent-3` (Backend Dev / IO) | Điểm đồng bộ bắt buộc |
|---|---|---|---|---|
| **D1 — Giờ 0–2 (M0)** | Đọc `docs/`; góp ý `ai_interface.py` & `class_map.json` BDD100K | Đọc `docs/`; góp ý `api_contract.md` & schema CVAT COCO | Đọc `docs/`; chạy `A3-00` (initial commit, khóa `contracts/`) | **Khóa M0:** 3 agent xác nhận `contracts/`, tách 3 worktree |
| **D1 — Giờ 2–4** | `A1-01` *(ưu tiên đầu để mở khóa `A3-03`!)* | `A2-01` (Vue.js 3/TS tối giản + API Client + Mock) | `A3-01` (FastAPI + SQLite 7 bảng chuẩn) | `agent-1` bàn giao `YOLODetector` `v0` sớm |
| **D1 — Giờ 4–6** | `A1-02` (Validate 1.000 ảnh BDD100K + split + manifest) | `A2-02` (Upload + Job Polling UI với mock) | `A3-02` (Upload BDD100K/ZIP-safe + Job 202 + Worker) | `agent-3` mở API Upload/Job cho `agent-2` nối thử |
| **D1 — Giờ 6–8 (IC1)** | `A1-03` (Khởi chạy Fine-tune YOLO + tạo `tests/fixtures/` & CVAT mẫu) | `A2-03` (Inspector overlay + Before/After `v0`/`v1`/`VERIFIED`) | `A3-03` (State machine 6 bước + gọi thật `A1-01` + `v0` bất biến) | **IC1:** Merge `develop`, smoke test liên kết & nộp báo cáo D1 |
| **D2 — Giờ 0–3** | `A1-04` *(ưu tiên sáng D2: Critic 4 cờ + SAHI/DINO + Merge)* | `A2-04` (Review Queue + Box Editor + CVAT COCO UI) | Khung `A3-04` (`budget_ms`/audit seed/cancel) + khung `A3-05` | `agent-1` bàn giao `A1-04` mở khóa hoàn toàn `A3-04` |
| **D2 — Giờ 3–5 (IC2)** | `A1-05` (Matching/F1/FP/`edit_rate`) → `A1-06` (Eval checkpoint) | `A2-05` (Trace/`MemoryStat`/Metrics UI + tắt Mock) | Hoàn tất `A3-04` + `A3-05` (`MemoryStat`/Review idempotent) | **IC2:** Nối `A1-05`/`A1-06`, `agent-2` chuyển 100% API thật |
| **D2 — Giờ 5–6.5** | Hoàn tất `A1-06` (`ai_benchmark.md`) → chuẩn bị `A1-07` | Sửa lỗi nối API thật cho `A2-04` & `A2-05` | `A3-06` (CVAT COCO export/`import-review` + Metrics API) | Chốt code freeze tính năng MVP |
| **D2 — Giờ 6.5–8 (IC3)** | `A1-07` (chạy E2E ≥30 ảnh BDD100K + resilience test) | `A2-06` (UI Regression ≥30 ảnh, sửa P0, `demo_script.md`) | `A3-07` (Tích hợp D2, sửa P0, `README.md`, `known_limitations.md`) | **IC3:** Demo thật ≥30 ảnh, kiểm tra `AC01`–`AC16`, nộp báo cáo D2 |
| **D3 (`2026-12-07`) — Gate IC4** | `A1-08` (Đánh giá & tối ưu OOM 1.000 ảnh BDD100K + khóa weights/config) | Hỗ trợ xem kết quả 1.000 ảnh trên UI & cập nhật `demo_script.md` nếu cần | `A3-08` (Batch 1.000 ảnh BDD100K + CVAT thật + bàn giao Test) | **IC4:** Đạt 5/5 Checklist `H1`–`H5`, merge `main` & Báo cáo Nghiệm thu Cuối |

---

## 6. QUY TRÌNH GIT, WORKTREE VÀ QUẢN LÝ CODE

### 6.1. Cấu trúc nhánh
- `main`: Nhánh ổn định, chỉ chứa commit đã qua Gate (`M0`, `IC1`, `IC2`, `IC3`, `IC4`). Không commit trực tiếp lên `main` (trừ Integration Owner `agent-3` tạo M0 và merge sau Gate).
- `develop`: Nhánh tích hợp trung gian.
- Nhánh riêng của từng Agent:
  - `agent-1` (AI): `feature/agent-1-<task-id>-<short-slug>` (ví dụ `feature/agent-1-a1-01-yolo-detector`)
  - `agent-2` (FE): `feature/agent-2-<task-id>-<short-slug>` (ví dụ `feature/agent-2-a2-01-frontend-setup`)
  - `agent-3` (BE/IO): `feature/agent-3-<task-id>-<short-slug>` (ví dụ `feature/agent-3-a3-01-fastapi-sqlite`)

### 6.2. Thiết lập Git Worktree trên Windows (Ưu tiên bắt buộc)
Chạy một lần sau khi `agent-3` tạo commit M0 trên `main`:
```powershell
git branch develop main
git worktree add ..\m24-agent-1 -b feature/agent-1-d1 develop
git worktree add ..\m24-agent-2 -b feature/agent-2-d1 develop
git worktree add ..\m24-agent-3 -b feature/agent-3-d1 develop
git worktree list
```

### 6.3. Quy ước Commit, PR và Merge
- **Định dạng Commit:** `<type>(<scope>): [<TaskID>] <mô tả ngắn gọn>` (`feat`, `fix`, `test`, `docs`, `chore`, `refactor`), ví dụ:
  - `feat(ai): [A1-04] implement 4-bucket critic and merge diff`
  - `feat(fe): [A2-03] build annotation inspector before-after toggle`
  - `feat(be): [A3-06] add cvat coco export and import-review endpoint`
- **Kiểm tra phạm vi trước khi commit:** Bắt buộc chạy `git diff --name-only --cached` xác nhận 100% file thuộc quyền chỉnh sửa của mình; tuyệt đối không commit weights nặng (`*.pt`), ảnh BDD100K raw hay file SQLite `.db` chạy thử.
- **Quy trình merge về `develop`:** Rebase/merge mới nhất từ `develop` → chạy đủ test/lint/build → gửi PR kèm bằng chứng test → **Integration Owner (`agent-3`)** kiểm tra phạm vi file & contract rồi mới merge. Cấm `git push --force` trên `main`/`develop`.

---

## 7. QUY TRÌNH ĐỒNG BỘ VÀ TÍCH HỢP TRUNG GIAN

1. **M0 (D1, giờ 2):** Cả 3 agent xác nhận đã đọc `docs/`; `agent-3` khóa cứng `contracts/` (7 thực thể DB, state machine 6 bước, 4 cờ Critic, `max_actions`/`budget_ms`, CVAT COCO schema).
2. **IC1 (Cuối D1):** Merge nhánh D1 → kiểm chứng `agent-3` gọi thật `YOLODetector` (`agent-1`) sinh `v0` bất biến; `agent-2` gọi thử Upload/Job/Inspector thật không lỗi CORS/schema.
3. **IC2 (Trưa D2):** Merge nhánh lõi D2 → `agent-2` tắt `VITE_USE_MOCK`, kiểm chứng toàn luồng Critic → Orchestrator → Repair/Fallback → CVAT COCO Export/`import-review` & Web Review `complete=true` → `MemoryStat` → Metrics thật.
4. **IC3 (Cuối D2):** Regression toàn bộ test tự động & demo UI thật trên **≥30 ảnh BDD100K** (đạt `AC01`–`AC16`).
5. **IC4 (Cuối D3):** Chạy batch trọn vẹn **1.000 ảnh BDD100K**, xác minh vòng lặp **CVAT thật**, chốt đủ 5/5 Checklist `H1`–`H5` bàn giao đội Test và merge `develop` → `main`.

---

## 8. QUY ĐỊNH BẮT BUỘC VỀ KIỂM THỬ & BÁO CÁO HẰNG NGÀY

Chi tiết vận hành đồng bộ trong `AGENT_RULES.md` và `report/README.md`:
- **6 trạng thái task duy nhất:** `TODO` | `IN_PROGRESS` | `BLOCKED` | `REVIEW` | `TESTING` | `DONE`.
- **9 điều kiện DoD bắt buộc trước khi đánh dấu `DONE`:** hoàn thành chức năng, rà soát logic, đã chạy test thực tế, xử lý hết lỗi phát sinh, đánh giá ảnh hưởng module liên quan, kiểm tra không gây lỗi cũ (regression), chạy build/lint/type-check, self-review `git diff`, và ghi bằng chứng thật vào báo cáo ngày.
- **Zero Fabrication Rule:** Chưa test ghi **`CHƯA TEST`**; lỗi ghi **`FAILED`** + log lỗi; không báo PASS khi chưa chạy thật; không coi mock là tính năng hoàn tất.
- **Báo cáo hằng ngày bắt buộc tại `report/YYYY-MM-DD/`:** Mỗi ngày làm việc (D1 `2026-12-05`, D2 `2026-12-06`, D3 `2026-12-07`) từng agent nộp file của mình (`agent-1.md`, `agent-2.md`, `agent-3.md` đủ mục A–E & 9 câu hỏi kiểm thử); **`agent-3` (Integration Owner)** tổng hợp `daily-summary.md` (agent nào chưa nộp ghi nguyên văn `"Chưa nhận được báo cáo"`). Không ghi đè lịch sử ngày cũ.

---

## 9. QUẢN LÝ RỦI RO & PHƯƠNG ÁN XỬ LÝ (R01–R12)

| ID | Rủi ro / Phụ thuộc | Mức độ | Dấu hiệu cảnh báo | Phương án xử lý thực tế | Owner |
|---|---|---|---|---|---|
| **R01** | YOLO fine-tune 1.000 ảnh BDD100K chưa xong trước D2/D3 | High | GPU chậm, lỗi nhãn, epoch kéo dài | Dùng pretrained weights cố định để chạy pipeline & tích hợp; thay `best.pt` khi xong; ghi rõ checkpoint đã dùng trong `docs/ai_benchmark.md` | `agent-1` |
| **R02** | Grounding DINO thiếu VRAM (MX150 2GB) hoặc lỗi dependency | High | CUDA OOM, latency lớn, lỗi biên dịch | Chạy ROI nhỏ/tuần tự nếu khả dụng; nếu OOM/lỗi trả `status="unavailable"` và fallback `REVIEW_REQUIRED`; **không giả lập kết quả** | `agent-1` + `agent-3` |
| **R03** | Lệch schema giữa BE / AI / FE / CVAT COCO | High | Lỗi 422, sai `xyxy`↔`xywh`, lệch `image_id`/`class_id` khi import CVAT | Khóa cứng `contracts/` tại M0; có fixture CVAT COCO test ở D1 và round-trip test ở D2 | `agent-3` + `agent-1` + `agent-2` |
| **R04** | `agent-3` (Backend Dev + IO) quá tải | High | Trễ `A3-02`/`A3-03` hoặc chậm review PR | Giữ SQLite + async worker tối giản; `agent-1` gánh toàn bộ thuật toán AI & E2E harness; `agent-2` tối giản UI chạy mock ở D1 | `agent-3` |
| **R05** | Data leakage frame video trùng giữa train/test BDD100K | High | Frame cùng sequence lọt vào cả train và test | Group-aware split theo nguồn/sequence trong `A1-02`; khóa cố định `manifest.json`; unit test kiểm chứng giao rỗng | `agent-1` |
| **R06** | Không đủ thời gian tích hợp trực tiếp CVAT API | Medium | Phát sinh lỗi auth/task/export CVAT API | Dùng xuất/nhập file **COCO JSON** chuẩn CVAT qua `export/coco` & `import-review` (khớp 100% `.docx`) | `agent-3` + `agent-2` |
| **R07** | `MemoryStat` bị ô nhiễm từ nhãn `PROVISIONAL` hoặc gửi trùng | High | Review `complete=false` hoặc import lặp làm tăng `n` | Chỉ cập nhật từ bản `VERIFIED` (`complete=true` hoặc `import-review`) & `split != test`; khóa UNIQUE `review_id` | `agent-3` |
| **R08** | Xử lý 1.000 ảnh BDD100K đồng bộ gây timeout/treo server | High | Request >30s, RAM tăng vọt, treo tiến trình | Async Job `202` + worker batch/checkpoint từng ảnh (`JobItem`); demo ≥30 ảnh D2, chạy full 1.000 ảnh D3 | `agent-3` |
| **R09** | Thiếu tập calibration độc lập khi chỉ có 1.000 ảnh | High | Không đủ dữ liệu ngoài train/val/test | Dùng cold-start prior có nguồn rõ ràng; chỉ calibrate ngoài `test`; cấm dùng `test` cập nhật `MemoryStat` | `agent-1` + `agent-3` |
| **R10** | GPU cục bộ MX150 chỉ có 2GB VRAM | High | Fine-tune/DINO/batch 1.000 ảnh báo OOM | Xác nhận GPU rời/Colab; nếu chạy máy local, dùng `yolov8n` giải phóng cache CUDA định kỳ / fallback CPU & đặt DINO `unavailable` | `agent-1` |
| **R11** | Repo hiện chưa có initial commit trên `main` | Medium | Không tạo được nhánh/worktree | `agent-3` tạo initial commit M0 trên `main` trước khi tách 3 worktree | `agent-3` |
| **R12** | Conflict file hoặc sửa chéo ngoài phạm vi | Medium | `git status` báo file agent khác bị sửa | Cấm sửa chéo; gửi Change Request; Integration Owner (`agent-3`) xử lý 6 bước theo `AGENT_RULES.md` | `agent-3` (IO) |

---

## 10. KẾ HOẠCH NGHIỆM THU CUỐI CÙNG & CHECKLIST BÀN GIAO ĐỘI TEST

Tại mốc `IC3` (cuối D2 — demo ≥30 ảnh) và `IC4` (cuối D3 — bàn giao đội Test trên 1.000 ảnh BDD100K):
1. Xác minh đủ **16 tiêu chí `AC01`–`AC16`** trên API và dữ liệu thật.
2. Xác minh đủ **5/5 mục Checklist bàn giao sang đội Test** (từ `docs/M24 - MVP.docx`):
   - `[ ]` **H1:** Luồng Backend chạy trọn vẹn từ đầu tới cuối trên **1.000 ảnh BDD100K**, không bị sập tiến trình hay kẹt trạng thái.
   - `[ ]` **H2:** Nhãn `v0` (YOLO gốc), nhãn đề xuất (`PROVISIONAL`) và nhãn đã duyệt (`VERIFIED`) được lưu tách biệt, tuyệt đối không ghi đè lẫn nhau.
   - `[ ]` **H3:** Xuất file COCO từ hệ thống đưa lên CVAT chỉnh sửa và nhập ngược qua `import-review` khớp `image_id`, `class_id` và tọa độ box.
   - `[ ]` **H4:** `MemoryStat` chỉ cập nhật từ dữ liệu `VERIFIED` (idempotent theo `review_id`); các ca lỗi ảnh/thiếu tool/hết `max_actions`/`budget_ms` dừng đúng quy định và có log rõ ràng.
   - `[ ]` **H5:** Có sẵn hướng dẫn chạy local (`README.md`), danh sách endpoint/schema (`contracts/` & OpenAPI), file cấu hình cố định và bộ dữ liệu 1.000 ảnh + `manifest.json` để đội Test kiểm thử ngay.
3. **`agent-3` (Integration Owner)** hoàn thiện **Báo cáo Nghiệm thu Cuối cùng** theo `report/templates/final-acceptance-template.md` (đủ 8 mục bắt buộc). Không tuyên bố hoàn thành 100% nếu còn bất kỳ lỗi P0, tiêu chí AC hoặc mục bàn giao Test nào chưa đạt.
