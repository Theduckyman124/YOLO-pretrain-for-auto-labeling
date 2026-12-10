# plan-v2/PLAN.MD — KẾ HOẠCH ĐIỀU PHỐI CẬP NHẬT HỆ THỐNG M24 v2 (3 AI AGENTS — ACTIVE LEARNING CHO CRITIC)

> **Tài liệu điều phối trung tâm giai đoạn v2 (Single Source of Truth)** cho dự án **M24: Memory-Augmented Agentic AI for Self-Correcting Object Detection Annotation — Bản cập nhật v2: Active Learning cho Critic**.
> **Nguyên tắc tách bản v1 / v2:** Toàn bộ kế hoạch, quy tắc, bảng tiến độ và báo cáo của v2 nằm riêng trong thư mục `plan-v2/`. **Tuyệt đối không chỉnh sửa hoặc ghi đè** các tài liệu bản v1 trong thư mục `plan-v1/` (`plan-v1/plan.md`, `plan-v1/AGENT_RULES.md`, `plan-v1/TASK_BOARD.md`, `plan-v1/report/`).

> [!IMPORTANT]
> **YÊU CẦU BẮT BUỘC TRƯỚC KHI CODE (PRE-FLIGHT CHECKLIST CHO CẢ 3 AI AGENT)**
> Trước khi viết bất kỳ dòng code nào cho bản cập nhật v2, **`agent-1`**, **`agent-2`** và **`agent-3`** **BẮT BUỘC phải đọc kỹ toàn bộ 4 nhóm tài liệu sau** để bám sát 100% luồng nghiệp vụ và không phá vỡ hệ thống v1 đang chạy trên `main` (`d00ba8b`):
> 1. **Báo cáo bàn giao hiện trạng v1 (`plan-v2/v1-completed-handoff.md`):** Nắm chính xác toàn bộ những gì 3 agent đã hoàn thành ở v1 (10 bảng PostgreSQL 16 + 2 trigger khóa `v0`, 26 OpenAPI routes, 5 màn hình Vue.js 3, weights `best-mvp.pt`, bộ test hiện có và 5 cảnh báo kỹ thuật như cấm sửa `source-tool/`).
> 2. **Tài liệu đặc tả gốc v1 (`docs/` — CHỈ ĐỌC / READ-ONLY):**
>    - `docs/M24 - MVP.docx` — Luồng 6 bước v1, `v0` bất biến, 4 cờ Critic, vòng lặp CVAT COCO.
>    - `docs/M24_MVP_2_ngay_BE_FE.xlsx` — Đặc tả phân rã v1 & 16 tiêu chí `AC01`–`AC16`.
> 3. **Tài liệu đặc tả cập nhật v2 (`docs2/` — CHỈ ĐỌC / READ-ONLY — Nguồn chuẩn cho v2):**
>    - `docs2/M24_Active_Learning_Dac_ta.docx` — Đặc tả triển khai **Active Learning cho Critic (`v1.0`)**: công thức heuristic `0–100`, chọn `top-risk + audit` theo ngân sách `B` & `seed`, ghép box `1–1` tạo nhãn lỗi `y`, học lại Logistic Regression + gate `cal`, phiên bản/rollback và đánh giá `yield@B`/`recall@B`.
>    - `docs2/M24_Active_Learning_Phan_cong.xlsx` — Phân công **17 task `T01`–`T17` (166 giờ, `D1`–`D12`, tối đa 8h/agent/ngày)** và **10 tiêu chí nghiệm thu `N01`–`N10`**.
> 4. **Tài liệu điều phối v2 & Hợp đồng dùng chung:** `plan-v2/README.md`, `plan-v2/plan.md`, `plan-v2/AGENT_RULES.md`, `plan-v2/TASK_BOARD.md`, `contracts/api_contract.md`, `contracts/class_map.json`.
>
> **Lưu ý:** Toàn bộ file trong `docs/`, `docs2/` và bộ tài liệu lịch sử v1 trong `plan-v1/` (`plan-v1/plan.md`, `plan-v1/AGENT_RULES.md`, `plan-v1/TASK_BOARD.md`, `plan-v1/report/`) là **CHỈ ĐỌC (READ-ONLY)** — tuyệt đối không chỉnh sửa, di chuyển hay xóa.

---

### Phân công vai trò chính thức cho 3 Agent (Giữ nguyên y hệt cơ cấu v1)

| Agent | Vai trò chính thức | Phạm vi cốt lõi v2 (trên nền v1 đã hoàn tất) | Giờ công v2 | Integration Owner? | Nhánh / Worktree v2 | Báo cáo ngày v2 |
|---|---|---|---|---:|---|---|
| **`agent-1`** *(AI Developer 1)* | **AI Engineer** | Trích đặc trưng cấp ảnh từ `v0` (`T02`), chấm điểm heuristic `0–100` & lý do (`T03`), chọn `top-risk + audit` theo `B/seed` (`T04`), ghép box `1–1` (`IoU >= 0.5`) tạo nhãn lỗi `y` từ `VERIFIED` (`T10`), học lại Critic Logistic Regression + gate dữ liệu/`cal` (`T13`), benchmark offline `random (5 seed) / heuristic / Critic học lại` tính `yield@B` & `recall@B` (`T14`) | **56h** *(6 task)* | Không | `feature/agent-1-v2-...` (`..\m24-v2-agent-1`) | `plan-v2/report/YYYY-MM-DD/agent-1.md` |
| **`agent-2`** *(AI Developer 2)* | **Frontend Dev (Vue.js 3 / TS)** | Toàn bộ giao diện v2 trên **Vue.js 3 (`<script setup lang="ts">`) + TypeScript + Vite** (giữ phong cách **Light-First Neutral Studio** & Zoom/Pan SVG `1:1` sắc nét; **tuyệt đối không dùng React**): màn danh sách chọn ảnh vòng học với fixture (`T07`), màn review & đối chiếu phiên bản `v0`/candidate/`VERIFIED` (`T08`), nối 100% API `/al/*` thật + xử lý lỗi `409`/`422`/retry (`T11`), màn kết quả các vòng, phiên bản Critic & benchmark (`T15`) | **40h** *(4 task)* | Không | `feature/agent-2-v2-...` (`..\m24-v2-agent-2`) | `plan-v2/report/YYYY-MM-DD/agent-2.md` |
| **`agent-3`** *(AI Developer 3)* | **Backend Dev** | Chốt contract plan-v2/split/ngưỡng/fixture (`T01`), **PostgreSQL 16** migration `0002_active_learning.py` & khóa `v0`/review mở (`T05`), API vòng `/al/rounds` + worker chấm điểm/chọn ảnh có checkpoint/retry (`T06`), liên kết review Web/CVAT `409`/`422`/idempotency + sinh `VERIFIED` & feedback (`T09`), worker học lại + snapshot loại `test` + `CriticVersion`/rollback (`T12`), tích hợp E2E ≥30 ảnh 2 vòng & regression v1 (`T16`), đóng gói bàn giao & nghiệm thu `N01`–`N10` (`T17`) | **70h** *(7 task)* | **CÓ — Integration Owner** | `feature/agent-3-v2-...` (`..\m24-v2-agent-3`) | `plan-v2/report/YYYY-MM-DD/agent-3.md` + `daily-summary.md` |

- **Lộ trình thực thi v2 (`docs2/M24_Active_Learning_Phan_cong.xlsx` — 12 ngày làm việc tương đối `D1`–`D12`, 166 giờ, tối đa 8h/agent/ngày):**
  - **D1 (`AL-M0`):** `T01` — Chốt contract v2, JSON fixtures, manifest `train/cal/test` theo nhóm nguồn, `class_map` và cấu hình khởi tạo (`E/L/M/D/Q`, `B`, `seed`).
  - **D2–D4 (`AL-IC1`):** `T02`–`T05`, `T07`–`T09` — Hoàn thiện lõi features/heuristic/sampler AI, PostgreSQL migration `0002` + khóa `v0`/review mở, review Web/CVAT tạo `VERIFIED`, và giao diện Vue 3 danh sách/review (chạy fixture song song).
  - **D5–D8 (`AL-IC2`):** `T06`, `T10`–`T13` — Hoàn thiện API vòng + worker chọn ảnh, sinh nhãn lỗi `y` từ `VERIFIED`, tắt fixture nối 100% API thật trên Vue 3 (xử lý `409`/`422`), học lại Critic Logistic Regression có cổng dữ liệu/`cal`, versioning và rollback.
  - **D9–D10 (`AL-IC3`):** `T14`–`T15` — Benchmark offline trên `test` frozen (so `random 5 seed` vs `heuristic + audit` vs `Critic học lại + audit`) và màn kết quả các vòng trên Vue 3.
  - **D11–D12 (`AL-IC4`):** `T16`–`T17` — Tích hợp E2E thật ≥30 ảnh qua 2 vòng (Web & CVAT), kiểm thử hồi quy toàn bộ v1, hoàn thiện tài liệu bàn giao và nghiệm thu 10 tiêu chí `N01`–`N10`.
- **Repository:** `YOLO-pretrain-for-auto-labeling` (`https://github.com/Theduckyman124/YOLO-pretrain-for-auto-labeling.git`) — Nền v1 tại commit `main` `d00ba8b`.
- **Nguyên tắc bất biến (Business Rules hợp nhất v1 + `docs2/`):**
  1. **`v0` tuyệt đối bất biến:** Không ghi đè hay mutate `v0` (đã khóa bởi 2 trigger PostgreSQL ở v1). Điểm Critic MVP luôn gắn với **`v0`**, không thay đổi theo candidate `v1`.
  2. **Điểm heuristic không phải xác suất đã hiệu chỉnh:** Điểm $S \in [0, 100]$ (và output Logistic Regression MVP) là **điểm xếp hạng ưu tiên**, tuyệt đối không gọi là xác suất lỗi đã hiệu chuẩn.
  3. **Chỉ review toàn ảnh đã hoàn tất (`VERIFIED`) mới sinh nhãn lỗi `y`:** Review nháp (`complete=false`) hoặc CVAT import thiếu mapping/chưa xác nhận toàn ảnh không bao giờ tạo `VERIFIED` hay nhãn lỗi `y`.
  4. **Tuyệt đối không rò rỉ dữ liệu `test`:** Chia `train`/`cal`/`test` theo nhóm (`source_group`/`group_id`) chống trùng SHA-256; tập `test` không bao giờ đi vào huấn luyện, hiệu chuẩn, chọn ngưỡng hay tạo vòng chọn review.
  5. **Tách biệt luồng Active Learning khỏi Orchestrator `SAHI`/`DINO`:** Chọn ảnh đưa vào review **không** đồng nghĩa kích hoạt gọi `SAHI`/`DINO`; không chạy `SAHI`/`DINO` tràn lan để chấm điểm.
  6. **Trung thực kiểm thử & số liệu (Zero Fabrication):** Không tự khẳng định Critic thắng random trước khi có thực nghiệm thật; thiếu dữ liệu giữ Critic cũ + log lý do; mẫu số bằng `0` ghi `N/A`; thiếu GT ghi `Chưa kiểm tra`; **không coi fixture/mock là đạt nghiệm thu**.

---

## 1. GIAI ĐOẠN 1: HIỆN TRẠNG HỆ THỐNG v1 & ĐẶC TẢ NGHIỆP VỤ LÕI v2

### 1.1. Tóm tắt hiện trạng thực tế trên `main` (`d00ba8b`)

> Chi tiết đầy đủ theo từng module, 10 bảng DB, 26 OpenAPI route, 5 màn hình Vue 3 và bằng chứng test xem tại [`plan-v2/v1-completed-handoff.md`](v1-completed-handoff.md).

| Hạng mục | Hiện trạng thực tế trên `main` (`d00ba8b`) | Ý nghĩa / Lưu ý cho giai đoạn v2 |
|---|---|---|
| **Docker & Hạ tầng** | `docker-compose.yml`, `scripts/run_docker.ps1`, `README.md` chạy 1 lệnh (`m24_postgres` + `m24_backend` `8000` + `m24_frontend` `5173`) | Tiếp tục giữ chạy 1 lệnh; cập nhật chạy `alembic upgrade head` cho migration `0002` |
| **Database** | **PostgreSQL 16 + Alembic** (`0001_initial_schema.py`, `backend/db/schema.sql`), đã có **10 bảng** + **2 trigger khóa `v0`** + **16 dòng `memory_stats`** | **Đã nâng cấp từ SQLite lên PostgreSQL 16.** Migration `T05` viết `0002_active_learning.py` cho PostgreSQL 16 (`JSONB`, partial unique index, FK) |
| **Backend FastAPI (`agent-3`)** | **26 route OpenAPI** đã nối thật YOLO26n `best-mvp.pt`, Critic 4 cờ, Orchestrator SAHI/Grounding DINO CPU, CVAT COCO 1.0 Export/`import-review`, `QualityStatus` | **Cảnh báo:** repo có thư mục bản sao cũ `source-tool/backend/` từ PR #2 — **cấm đụng `source-tool/`**, chỉ làm việc trong `backend/` |
| **AI Engine (`agent-1`)** | `best-mvp.pt` (YOLO26n, 10 lớp BDD100K khớp `contracts/class_map.json`), `ai_engine/`, `training/`, `tests/fixtures/`, `tests/ai/` (17 unit test pass trên synthetic) | Giữ nguyên YOLO `v0`, SAHI/DINO, Merge/Diff; thêm package mới `ai_engine/active_learning/` cho `T02`, `T03`, `T04`, `T10`, `T13`, `T14` |
| **Frontend (`agent-2`)** | **Vue.js 3 (`<script setup lang="ts">`) + TypeScript + Vite 6**, phong cách **Light-First Neutral Studio**, 5 màn hình đấu **26/26 route API thật** (`VITE_USE_MOCK=false`), Zoom `100%–600%` + Pan khóa biên + SVG `1:1` sắc nét, **24/24 Vitest pass**, lint/type-check/build `exit 0` | Giữ nguyên Vue 3 (**cấm React**) & đồng bộ thêm trường `quality_status` (`a60d4a5`) cùng các màn Active Learning (`T07`, `T08`, `T11`, `T15`) |
| **Khoảng trống v1 cần bù ở v2** | Chưa có bộ test `tests/backend/` và `tests/e2e/`; chưa có bộ 1.000 ảnh BDD100K + GT thật trong checkout | `T05`/`T06`/`T09`/`T12`/`T16` bắt buộc tạo bộ test thật trong `tests/backend/` và `tests/e2e/`; nếu thiếu GT thật báo trung thực `Chưa kiểm tra`/`N/A` |

### 1.2. Đặc tả nghiệp vụ lõi v2: Active Learning cho Critic (Từ `docs2/M24_Active_Learning_Dac_ta.docx`)

**Bài toán nâng cấp:** Confidence cao của YOLO `v0` không bảo đảm ảnh đủ vật thể; ảnh rỗng cũng có thể sai. Thay vì review hoặc chạy `SAHI`/`DINO` tràn lan, giai đoạn v2 thêm vòng lặp **Active Learning cho Critic** (7 bước):

```text
1. Annotation v0 (bất biến) ──▶ 2. Trích đặc trưng & Chấm điểm Critic (0–100 + lý do) ──▶ 3. Chọn ngân sách B (top-risk + audit theo seed)
                                                                                                           │
                                                                                                           ▼
                                                                                              4. Review toàn ảnh (Web / CVAT COCO)
                                                                                                 [PROVISIONAL → REVIEW_REQUIRED → IN_REVIEW → VERIFIED]
                                                                                                           │
                                                                                                           ▼
7. Vòng sau (Critic active, pool mới) ◀── 6. Học lại Logistic Regression + Gate cal ◀── 5. Ghép box 1–1 (v0 vs VERIFIED) sinh nhãn lỗi y ∈ {0, 1}
   (test frozen tách độc lập đánh giá yield@B / recall@B)
```

*(Nhánh song song từ v1 vẫn giữ nguyên độc lập: Orchestrator dùng 4 cờ rủi ro + `MemoryStat` + `budget_ms` quyết định gọi `SAHI`/`DINO` sinh candidate `v1`. Chọn ảnh vào vòng review không tự gọi `SAHI`/`DINO`; điểm Critic MVP gắn với `v0`, không đổi khi có candidate `v1`.)*

#### A. Bảng công thức & luật toán học khóa cứng trong `docs2/`

1. **Chấm điểm Heuristic khởi tạo (`T02`, `T03`):**
   $$S = \min(100,\ 30E + 25L + 20M + 15D + 10Q), \quad E, L, M, D, Q \in \{0, 1\}$$
   - **`E` (+30):** Ảnh không có box (`num_boxes == 0`).
   - **`L` (+25):** Có ít nhất 1 box có `confidence < 0.45` *(ngưỡng đề xuất, chốt trên `train/cal` tại `T01` trước khi freeze `test`)*.
   - **`M` (+20):** Có ít nhất 1 box diện tích nhỏ hơn `1%` diện tích ảnh (`box_area / (W * H) < 0.01`).
   - **`D` (+15):** Mật độ cao: số box $\ge 15$.
   - **`Q` (+10):** Có box không hợp lệ (ngoài biên ảnh, `x2 <= x1` hoặc `y2 <= y1`, `NaN`/`Inf`, class ngoài `class_map`) HOẶC có cặp box cùng lớp trùng lắp `IoU >= 0.7`.
   - **Đặc trưng lưu kèm:** `num_boxes`, `conf_min`, `conf_mean`, `small_box_ratio`, `invalid_box_count`, `duplicate_pair_count`, `missing_signals` (cờ thiếu dữ liệu — tuyệt đối không suy diễn ảnh đúng khi thiếu tín hiệu), danh sách `reasons` ngắn gọn (VD: `L + M` → `S = 45`, lý do `"confidence thấp; box nhỏ"`), `feature_version`, `config_hash`.

2. **Chọn ảnh theo ngân sách `B` (`T04`, `T06`):**
   - **Pool hợp lệ:** ảnh có `v0` hợp lệ định danh, chưa `VERIFIED`, chưa có review mở (`PENDING`/`IN_REVIEW`), và **không thuộc `split = test`**.
   - Gọi $N$ = số ảnh hợp lệ trong pool; $K = \min(B, N)$. Nếu $B = 0$ hoặc $N = 0$ → trả danh sách rỗng.
   - Số lượng audit ngẫu nhiên:
     - Nếu $K \ge 2$: $A = \max(1, \lfloor 0.2 \times K \rfloor)$ → chọn $K - A$ ảnh có điểm `score` cao nhất (**hòa điểm sắp tăng dần theo `image_id`**), sau đó bốc ngẫu nhiên **không hoàn lại** $A$ ảnh từ phần còn lại bằng `seed` cố định (VD: $N = 50, B = 10 \Rightarrow 8\text{ top} + 2\text{ audit}$).
     - Nếu $K = 1$: chọn 1 ảnh ưu tiên cao nhất ($A = 0$).
   - Lưu đầy đủ `B`, `seed`, thứ tự `rank`, nguồn chọn `selection_source` (`top` | `audit`), `pool_manifest` và khóa review mở để chống chọn trùng giữa các vòng.

3. **Sinh nhãn lỗi nhị phân `y` từ `VERIFIED` (`T09`, `T10`):**
   - Chỉ nhận ảnh đã hoàn tất duyệt toàn ảnh **`VERIFIED`** (cùng 1 luật cho Web Review & CVAT COCO `import-review`).
   - Ghép `1–1` giữa box của **`v0`** và box của **`VERIFIED`**: điều kiện cùng `class_id` và `IoU >= 0.5`; ưu tiên ghép cặp có **`IoU` cao nhất trước** (hòa theo thứ tự ID).
   - **`y = 1` (v0 có lỗi):** tồn tại ít nhất 1 box trong `v0` hoặc trong `VERIFIED` không ghép được (thiếu vật thể, thừa FP, sai lớp hoặc lệch vị trí `IoU < 0.5`).
   - **`y = 0` (v0 đúng):** toàn bộ box đều khớp 1–1 (bao gồm cả trường hợp cả `v0` và `VERIFIED` đều rỗng 0 box).
   - Không dùng số lần sửa của reviewer làm nhãn; sửa nhỏ vẫn nằm trong ngưỡng `IoU >= 0.5` và đúng lớp không tính là lỗi theo định nghĩa MVP.

4. **Học lại Critic Logistic Regression, Cổng Kích Hoạt & Rollback (`T12`, `T13`):**
   - **Cổng dữ liệu tối thiểu (Data Gate):**
     - Tập `train` (chỉ `VERIFIED`, loại `test`): $\ge 100$ ảnh và mỗi lớp $y \in \{0, 1\}$ có $\ge 20$ ảnh.
     - Tập `cal` độc lập (chỉ `VERIFIED`, loại `test`): $\ge 30$ ảnh và mỗi lớp $y \in \{0, 1\}$ có $\ge 5$ ảnh.
   - **Mô hình MVP:** Logistic Regression huấn luyện trên vector đặc trưng cấp ảnh của `v0`; đầu ra chuẩn hóa thành **điểm xếp hạng** (không tuyên bố xác suất đã hiệu chuẩn).
   - **Cổng hiệu năng trên `cal` (Activation Gate):** chỉ kích hoạt phiên bản mới nếu trên cùng tập `cal`, cùng `B`, `seed` và định nghĩa nhãn `y`:
     - `PR-AUC(new, cal) >= PR-AUC(active, cal)` **VÀ**
     - `yield@B(new, cal) >= yield@B(active, cal)`.
   - Thiếu dữ liệu hoặc không vượt gate: **giữ nguyên Critic đang active**, lưu bản ghi lý do từ chối. Hỗ trợ lưu `artifact_path` + `artifact_hash` (`sha256`), `active` pointer duy nhất và **rollback** về phiên bản trước có log kiểm toán.

5. **Đánh giá khoa học Offline Benchmark (`T14`, `T15`):**
   - Đánh giá trên **tập `test` đóng băng** có nhãn tham chiếu đã xác minh đầy đủ, cố định cùng pool/`v0`, cùng ngân sách `B` và cùng định nghĩa `y`.
   - So sánh 3 phương pháp:
     1. **Random baseline:** 5 `seed` cố định → báo cáo `mean ± std`.
     2. **Heuristic + audit** (Critic v0).
     3. **Critic học lại + audit** (nếu đã đạt gate kích hoạt; nếu chưa đạt ghi rõ trạng thái).
   - Chỉ số bắt buộc:
     $$\text{yield@B} = \frac{\text{số ảnh có } y=1 \text{ trong tập được chọn}}{K}, \qquad \text{recall@B} = \frac{\text{số ảnh có } y=1 \text{ trong tập được chọn}}{\text{tổng số ảnh có } y=1 \text{ trong pool}}$$
     *(Mẫu số bằng `0` bắt buộc ghi `N/A`; báo cáo thêm thời gian review nếu đo thực tế được, tuyệt đối không bịa.)*

### 1.3. Kiến trúc hệ thống & Phân vùng thư mục v2 theo 3 Agent

```text
YOLO-pretrain-for-auto-labeling/
├── docs/                                    # [READ-ONLY] Đặc tả gốc v1
├── docs2/                                   # [READ-ONLY] Đặc tả gốc v2 (Active Learning)
├── plan-v1/                                 # [READ-ONLY] Toàn bộ kế hoạch & báo cáo lịch sử bản v1
├── source-tool/                             # [CẤM ĐỤNG] Bản sao cũ dư từ PR #2
├── plan-v2/                                      # THƯ MỤC ĐIỀU PHỐI RIÊNG GIAI ĐOẠN v2 [agent-3 IO quản lý]
│   ├── README.md                            # Hướng dẫn khởi động & thứ tự đọc v2
│   ├── v1-completed-handoff.md              # Báo cáo bàn giao hiện trạng v1 (d00ba8b)
│   ├── plan.md, AGENT_RULES.md, TASK_BOARD.md
│   └── report/
│       ├── README.md, templates/
│       └── YYYY-MM-DD/                      # agent-1.md, agent-2.md, agent-3.md, daily-summary.md
├── contracts/                               # HỢP ĐỒNG DÙNG CHUNG — CHỐT TẠI T01 [agent-3 IO]
│   ├── api_contract.md                      # Giữ nguyên 26 route v1 + bổ sung tài liệu liên kết
│   ├── class_map.json                       # 10 lớp BDD100K chuẩn (khớp best-mvp.pt)
│   ├── active_learning_contract.md          # [MỚI T01] Hợp đồng API /al/*, DB, mã 409/422, config/ngưỡng
│   ├── active_learning_interface.py         # [MỚI T01] Python Protocol/Dataclasses cho Critic v2
│   └── json_schemas/al_*.json               # [MỚI T01] JSON Schema + fixture mẫu cho FE/BE/AI
├── ai_engine/                               # PHÂN HỆ AI ENGINE [agent-1]
│   ├── requirements.txt                     # Thêm scikit-learn/numpy nếu cần cho T13
│   ├── detection/, critic/, repair/, merge/, evaluation/   # [GIỮ NGUYÊN v1]
│   └── active_learning/                     # [MỚI v2 — agent-1]
│       ├── __init__.py
│       ├── features.py                      # T02: Trích đặc trưng cấp ảnh từ v0 + cờ missing
│       ├── heuristic_scorer.py              # T03: Điểm S ∈ [0,100], cờ E/L/M/D/Q, reasons, config_hash
│       ├── sampler.py                       # T04: Chọn min(B,N) = top-risk + audit theo seed, tie-break image_id
│       ├── error_labeler.py                 # T10: Ghép box 1–1 (cùng class, IoU>=0.5) sinh nhãn y ∈ {0,1}
│       ├── trainer.py                       # T13: Logistic Regression + Data Gate + Cal Gate (PR-AUC, yield@B)
│       └── benchmark.py                     # T14: Benchmark offline random (5 seed) vs heuristic vs retrained
├── backend/                                 # PHÂN HỆ BACKEND — FastAPI + PostgreSQL 16 [agent-3]
│   ├── db/schema.sql                        # Cập nhật thêm 6 bảng Active Learning đồng bộ migration 0002
│   ├── migrations/versions/
│   │   ├── 0001_initial_schema.py           # [GIỮ NGUYÊN v1] 10 bảng + 2 trigger v0
│   │   └── 0002_active_learning.py          # [MỚI T05] critic_scores, learning_rounds, selections, feedbacks, critic_versions, logs
│   └── app/
│       ├── api/
│       │   ├── active_learning.py           # [MỚI T06, T12] /al/rounds, /queue, /train, /critic-versions, /rollback
│       │   └── reviews.py, coco.py          # [MỞ RỘNG T09] reviewed_version_id, 409/422, idempotency_key, CVAT confirm
│       ├── repositories/al_repository.py    # [MỚI T05, T06, T12] Truy vấn/khóa PostgreSQL cho Active Learning
│       └── services/
│           ├── al_round_service.py          # [MỚI T06] Worker chấm điểm/chọn ảnh có checkpoint & retry idempotent
│           ├── al_train_service.py          # [MỚI T12] Worker học lại, snapshot loại test, registry/active/rollback
│           └── review_service.py            # [MỞ RỘNG T09] Transaction VERIFIED + critic_feedback + vô hiệu bản cũ
├── frontend/                                # PHÂN HỆ WEB UI — Vue.js 3 + TypeScript + Vite [agent-2]
│   └── src/
│       ├── types/activeLearning.ts          # [MỚI T07] Type khớp contracts/active_learning_contract.md + quality_status
│       ├── api/activeLearning.ts            # [MỚI T07, T11] Client thật /al/* + fixture fallback có banner cảnh báo
│       ├── mocks/alFixtures.ts              # [MỚI T07] Fixture đồng bộ T01 cho phát triển song song D2–D5
│       ├── components/                      # [MỚI T07, T08, T15] ALRoundCreator, ALQueueTable, CriticVersionPanel, ALBenchmarkPanel
│       └── views/
│           ├── ActiveLearningQueueView.vue  # [MỚI T07, T11] Tạo vòng (B, seed), queue điểm/lý do/top-audit/trạng thái
│           ├── ActiveLearningResultsView.vue# [MỚI T15] Tổng hợp vòng, phiên bản Critic, gate, rollback, benchmark
│           └── ReviewQueueView.vue          # [MỞ RỘNG T08, T11] Đối chiếu v0/candidate/VERIFIED, xử lý 409/422, xác nhận toàn ảnh
└── tests/                                   # KIỂM THỬ PHÂN VÙNG RÕ THEO AGENT
    ├── fixtures/al_*.json                   # [agent-1 + agent-3 T01] Bộ fixture chấm điểm, chọn mẫu, nhãn lỗi, gate, CVAT
    ├── ai/test_al_*.py                      # [agent-1] Unit & benchmark tests T02, T03, T04, T10, T13, T14
    ├── backend/test_al_*.py                 # [agent-3] Migration, khóa v0/IN_REVIEW, API 409/422, retry, rollback T05, T06, T09, T12
    ├── frontend/ActiveLearning*.spec.ts     # [agent-2] Component, fixture & API error tests T07, T08, T11, T15
    └── e2e/test_al_e2e.py                   # [agent-3 + agent-1] T16: E2E >=30 ảnh, 2 vòng Web/CVAT, retry, rollback
```

### 1.4. Danh sách module chức năng v2 & Trạng thái hiện tại

| # | Module chức năng v2 | Hiện trạng | Phân hệ | Chủ sở hữu |
|---|---|---|---|---|
| 1 | Active Learning Contract, JSON Fixtures, Group Split Manifest (`train/cal/test`) & Config khởi tạo (`T01`) | Chưa triển khai (0%) | `contracts/`, `tests/fixtures/` | `agent-3` (Integration Owner) |
| 2 | PostgreSQL 16 Migration `0002_active_learning.py` (6 bảng mới + khóa `IN_REVIEW` + kiểm tra `v0` bất biến) (`T05`) | Chưa triển khai (0%) | `backend/` | `agent-3` |
| 3 | Trích đặc trưng `v0` + Chấm điểm Heuristic `0–100` (`E/L/M/D/Q`) + Lý do & cờ thiếu dữ liệu (`T02`, `T03`) | Chưa triển khai (0%) | `ai_engine/active_learning/` | `agent-1` |
| 4 | Bộ chọn mẫu theo ngân sách `B` (`top-risk + audit` theo `seed`, tie-break `image_id`, loại `test`/đã review) (`T04`) | Chưa triển khai (0%) | `ai_engine/active_learning/` | `agent-1` |
| 5 | API vòng `/al/rounds` (`202`, `/queue`, tiến độ) & Worker chấm điểm/chọn ảnh idempotent, tách rời `SAHI`/`DINO` (`T06`) | Chưa triển khai (0%) | `backend/` | `agent-3` |
| 6 | Liên kết Review Web/CVAT (`reviewed_version_id`, `409`/`422`, `idempotency_key`) tạo `VERIFIED` & feedback (`T09`) | Chưa triển khai (0%) | `backend/` | `agent-3` |
| 7 | Bộ ghép box `1–1` (`IoU >= 0.5`) tạo nhãn lỗi nhị phân `y ∈ {0, 1}` từ `v0` vs `VERIFIED` (`T10`) | Chưa triển khai (0%) | `ai_engine/active_learning/` | `agent-1` |
| 8 | Học lại Critic Logistic Regression + Data Gate + `cal` Gate (`PR-AUC`, `yield@B`) & Fallback (`T13`) | Chưa triển khai (0%) | `ai_engine/active_learning/` | `agent-1` |
| 9 | Worker học lại `/al/train`, Snapshot `train/cal` (loại `test`), `CriticVersion` Registry, Active Pointer & Rollback (`T12`) | Chưa triển khai (0%) | `backend/` | `agent-3` |
| 10 | Benchmark Offline `random (5 seed)` vs `heuristic + audit` vs `Critic học lại + audit` (`yield@B`, `recall@B`, CSV) (`T14`) | Chưa triển khai (0%) | `ai_engine/active_learning/` | `agent-1` |
| 11 | Frontend Vue 3: Queue vòng học, Review/Đối chiếu phiên bản, Nối API thật (`409`/`422`/retry) & Màn kết quả vòng/benchmark (`T07`, `T08`, `T11`, `T15`) | Chưa triển khai (0%) | `frontend/` | `agent-2` |
| 12 | Kiểm thử E2E ≥30 ảnh 2 vòng (Web/CVAT), Regression v1 & Đóng gói bàn giao nghiệm thu `N01`–`N10` (`T16`, `T17`) | Chưa triển khai (0%) | `tests/e2e/`, `plan-v2/report/`, `README.md` | `agent-3` (Integration Owner) |

### 1.5. 4 Điểm bắt buộc chốt tại mốc `AL-M0` (`T01` — Ngày `D1`)
1. **Chốt hợp đồng API & DB chính thức:** Xác nhận endpoint tái dùng từ v1 (`POST /images/{id}/reviews`, `POST /datasets/{id}/import-review`) và endpoint mới `/al/rounds`, `/al/rounds/{id}`, `/al/rounds/{id}/queue`, `/al/train`, `/al/critic-versions`, `/al/critic-versions/{id}/rollback`.
2. **Chốt cấu hình khởi tạo Critic v0:** Ngưỡng `conf < 0.45`, `small_area_ratio < 0.01`, `dense_count >= 15`, `dup_iou >= 0.7`, `match_iou >= 0.5`, ngân sách mẫu `B`, danh sách `seed` chuẩn (gồm 5 `seed` cho random benchmark) và `config_hash`.
3. **Chốt phân tách `train` / `cal` / `test` theo nhóm nguồn (`source_group`):** Khóa cố định `manifest` chống trùng SHA-256 trước khi chạy bất kỳ thực nghiệm nào trên `test`.
4. **Chốt nguồn dữ liệu demo & fallback:** Xác nhận bộ ảnh demo thực tế $\ge 30$ ảnh để chạy 2 vòng ở `T16` và kịch bản demo fallback + fixture test gate nếu chưa đủ $\ge 100\text{ train} / \ge 30\text{ cal}$ ảnh `VERIFIED` thật.

---

## 2. TỔNG QUAN KẾ HOẠCH THỰC HIỆN v2 (`D1`–`D12` — 166 GIỜ)

### 2.1. Các mốc quan trọng (Milestones & Integration Gates)

| Mốc | Thời điểm | Task trọng tâm | Gate / Điều kiện vượt qua | Người chủ trì |
|---|---|---|---|---|
| **AL-M0** | **D1** | `T01` | Cả 3 agent xác nhận đã đọc `plan-v2/v1-completed-handoff.md`, `docs/`, `docs2/`; `agent-3` khóa `contracts/active_learning_contract.md`, `active_learning_interface.py`, JSON fixtures, `class_map`, manifest `train/cal/test` theo `source_group`, ngưỡng khởi tạo (`E/L/M/D/Q`, `B`, `seed`); tách 3 `git worktree` v2 | `agent-3` (cùng `agent-1`, `agent-2`) |
| **AL-IC1** | **Cuối D4** | `T02`–`T05`, `T07`–`T09` | AI có features + heuristic `0–100` + sampler `top/audit` pass unit test; PostgreSQL chạy sạch migration `0002` + khóa `v0`/`IN_REVIEW`; API Review Web/CVAT kiểm version (`409`/`422`) & idempotency tạo `VERIFIED`; FE Vue 3 xong màn Queue & màn Review chạy fixture | `agent-3` (Integration Owner) |
| **AL-IC2** | **Cuối D8** | `T06`, `T10`–`T13` | API `/al/rounds` + worker chọn ảnh chạy thật, retry không trùng, tách khỏi `SAHI`/`DINO`; bộ ghép box `1–1` tạo nhãn `y` từ `VERIFIED`; FE tắt fixture nối 100% API thật xử lý `409`/`422`/retry; worker học lại + Logistic Regression + cổng dữ liệu/`cal` + `CriticVersion`/rollback chạy sạch (thiếu dữ liệu giữ bản cũ) | `agent-3` (Integration Owner) |
| **AL-IC3** | **Cuối D10** | `T14`, `T15` | Script benchmark offline chạy trên cùng `test` frozen & `B` xuất CSV + báo cáo (`random 5 seed mean ± std`, `heuristic + audit`, `Critic học lại + audit`, thiếu GT ghi `Chưa kiểm tra`/`N/A`); FE xong màn Kết quả các vòng, version Critic & benchmark | `agent-1` + `agent-2` (`agent-3` kiểm soát) |
| **AL-IC4** | **Cuối D12** | `T16`, `T17` | E2E thật trên **≥30 ảnh qua 2 vòng** (Web & CVAT), kiểm chứng retry worker & rollback Critic; không regression v1 (26 route + 24/24 FE test + `tests/ai`); hoàn thiện `README`, OpenAPI, migration, `docs/known_limitations.md`, bằng chứng đủ 10 tiêu chí **`N01`–`N10`** & Báo cáo Nghiệm thu Cuối v2 | `agent-3` (chốt cùng `agent-1`, `agent-2`) |

### 2.2. Tiêu chí nghiệm thu tổng thể v2 (10 tiêu chí `N01`–`N10` từ `docs2/M24_Active_Learning_Phan_cong.xlsx`)

| Mã | Nhóm | Tiêu chí nghiệm thu bắt buộc | Cách kiểm tra chuẩn | Phụ trách | Task liên quan |
|---|---|---|---|---|---|
| **N01** | Chấm điểm | Điểm heuristic `0–100`, có lý do ngắn và cờ thiếu tín hiệu; **không gọi là xác suất đã hiệu chuẩn** | Fixture ảnh rỗng, conf thấp, box nhỏ, trùng, sai biên; kiểm giá trị, cờ và nhãn hiển thị | `agent-1` | `T01`, `T02`, `T03` |
| **N02** | Chọn ảnh | Chọn đúng `min(B, N)` ảnh, không trùng lặp, có mẫu audit ngẫu nhiên theo `seed`; loại `test` và ảnh đã review/đang mở | Test `N=50, B=10` (8 top + 2 audit), lặp `seed`, `B=0`, `B=1`, `N<B`; xác minh loại `test`/đã review | `agent-1` | `T01`, `T04`, `T06` |
| **N03** | Toàn vẹn dữ liệu | `v0` bất biến; thao tác review kiểm tra `reviewed_version_id` (`409` khi cũ), gửi lặp không ghi nhận trùng | So hash `v0` trước/sau; gửi lại cùng `idempotency_key`; sai version trả `409`; kiểm số record DB | `agent-3` | `T05`, `T06`, `T09`, `T16` |
| **N04** | Giao diện Web | UI Vue 3 hiển thị điểm ưu tiên, lý do, nguồn chọn (`top`/`audit`), phiên bản nhãn, trạng thái duyệt và kết quả vòng | Mở màn danh sách, ảnh chi tiết và kết quả vòng; kiểm loading/lỗi `409`/`422`, trạng thái rỗng/thiếu số liệu | `agent-2` | `T07`, `T08`, `T11`, `T15` |
| **N05** | Nhãn lỗi học | Chỉ review toàn ảnh đã hoàn tất (`VERIFIED`) mới tạo nhãn lỗi `y`; Web và CVAT dùng cùng quy tắc | Thử thêm/xóa/sửa lớp/tọa độ (`y=1`); ảnh đúng (`y=0`); review dở hoặc CVAT import thiếu mapping bị loại | `agent-3` | `T08`, `T09`, `T10`, `T11`, `T16` |
| **N06** | Chống rò rỉ dữ liệu | Chia `train`/`cal`/`test` theo nhóm nguồn; ảnh `test` không bao giờ vào huấn luyện, hiệu chuẩn hay chọn ngưỡng | Đối chiếu manifest/hash; chạy gate thiếu dữ liệu và đủ dữ liệu fixture; assert 0 ảnh `test` trong snapshot | `agent-1` | `T01`, `T05`, `T10`, `T12`, `T13` |
| **N07** | Chạy nền & Tách luồng | Worker retry không nhân bản dữ liệu; luồng chọn ảnh review tách biệt hoàn toàn khỏi routing `SAHI`/`DINO` | Giả lập timeout/retry, score lỗi; kiểm fallback và log; assert không gọi `SAHI`/`DINO` vì được chọn review | `agent-3` | `T06`, `T11`, `T16` |
| **N08** | Học lại an toàn | Model mới lưu theo version + hash; chỉ kích hoạt khi đạt cổng dữ liệu và cải thiện trên `cal` (`PR-AUC`, `yield@B`); fallback & rollback | Dùng fixture thiếu/đủ nhãn, `cal` kém/tốt; kiểm active pointer, giữ model cũ và rollback cho vòng mới | `agent-1` | `T12`, `T13`, `T16` |
| **N09** | Đánh giá khoa học | Benchmark trên cùng `test` frozen, `v0`, `B`, quy tắc `y`; so random 5 `seed` (`mean ± std`), heuristic + audit, retrained + audit (`yield@B`, `recall@B`, mẫu số 0 ghi `N/A`) | Chạy script trên cùng pool/`B`; kiểm raw CSV & báo cáo; thiếu GT ghi `Chưa kiểm tra`, không bịa | `agent-1` | `T14`, `T15` |
| **N10** | Thực tế & Bàn giao | Demo E2E ≥30 ảnh, đủ 2 vòng duyệt qua Web và CVAT; bàn giao tái lập và ghi rõ hạn chế đã biết | Chạy 2 vòng trên pool demo ≥30 ảnh; kiểm đủ log, README, OpenAPI, migration và danh sách hạn chế | `agent-3` | `T16`, `T17` |

---

## 3. PHÂN CÔNG TRÁCH NHIỆM & QUYỀN CHỈNH SỬA FILE

### 3.1. Bảng phân quyền sở hữu file (Bắt buộc tuân thủ 100%)

| Agent | Vai trò & Module phụ trách v2 | File / Thư mục ĐƯỢC PHÉP chỉnh sửa | File / Thư mục TUYỆT ĐỐI KHÔNG tự ý sửa |
|---|---|---|---|
| **`agent-1`**<br>*(AI Developer 1 — AI Engineer)* | **Active Learning AI Core & Offline Benchmark (`T02`, `T03`, `T04`, `T10`, `T13`, `T14` — 56h):**<br>Trích đặc trưng `v0`, chấm điểm heuristic `0–100` & lý do, chọn mẫu `top-risk + audit`, ghép box `1–1` tạo nhãn `y`, học lại Logistic Regression + gate `train/cal`, benchmark `random (5 seed) / heuristic / Critic học lại` | - `ai_engine/**` *(trọng tâm `ai_engine/active_learning/**`)*<br>- `training/**`<br>- `tests/ai/**`<br>- `tests/fixtures/**`<br>- `tests/e2e/**` *(phối hợp kịch bản AI)*<br>- `docs/ai_benchmark.md`<br>- `plan-v2/report/YYYY-MM-DD/agent-1.md` | - `docs/**`, `docs2/**` *(READ-ONLY)*<br>- Thư mục lịch sử bản v1: `plan-v1/**` *(READ-ONLY)*<br>- `source-tool/**` *(bản sao cũ, cấm đụng)*<br>- `contracts/**` *(chỉ đọc; gửi Change Request cho `agent-3`)*<br>- `backend/**`, `tests/backend/**`, `scripts/**`<br>- `frontend/**`, `tests/frontend/**`, `docs/demo_script.md`<br>- `plan-v2/README.md`, `plan-v2/plan.md`, `plan-v2/AGENT_RULES.md`, `plan-v2/TASK_BOARD.md`, `plan-v2/v1-completed-handoff.md`, `README.md`, `docker-compose.yml`, `docs/known_limitations.md`<br>- `plan-v2/report/YYYY-MM-DD/agent-2.md`, `agent-3.md`, `daily-summary.md` |
| **`agent-2`**<br>*(AI Developer 2 — Frontend Dev)* | **Frontend Web App Vue.js 3 / TypeScript (`T07`, `T08`, `T11`, `T15` — 40h):**<br>Màn danh sách chọn ảnh vòng học (fixture), màn review & đối chiếu `v0`/candidate/`VERIFIED`, nối 100% API `/al/*` thật + xử lý `409`/`422`/retry, màn kết quả các vòng, version Critic & benchmark *(chỉ Vue 3, cấm React, không tự tính điểm ở client)* | - `frontend/**`<br>- `tests/frontend/**`<br>- `docs/demo_script.md`<br>- `plan-v2/report/YYYY-MM-DD/agent-2.md` | - `docs/**`, `docs2/**` *(READ-ONLY)*<br>- Thư mục lịch sử bản v1: `plan-v1/**` *(READ-ONLY)*<br>- `source-tool/**` *(bản sao cũ, cấm đụng)*<br>- `contracts/**` *(chỉ đọc; đồng bộ sang `frontend/src/types/activeLearning.ts`)*<br>- `backend/**`, `tests/backend/**`, `scripts/**`<br>- `ai_engine/**`, `training/**`, `tests/ai/**`, `tests/fixtures/**`, `tests/e2e/**`, `docs/ai_benchmark.md`<br>- `plan-v2/README.md`, `plan-v2/plan.md`, `plan-v2/AGENT_RULES.md`, `plan-v2/TASK_BOARD.md`, `plan-v2/v1-completed-handoff.md`, `README.md`, `docker-compose.yml`, `docs/known_limitations.md`<br>- `plan-v2/report/YYYY-MM-DD/agent-1.md`, `agent-3.md`, `daily-summary.md` |
| **`agent-3`**<br>*(AI Developer 3 — Backend Dev & **Integration Owner**)* | **Backend FastAPI + PostgreSQL 16 + Alembic, Contracts & Integration Owner (`T01`, `T05`, `T06`, `T09`, `T12`, `T16`, `T17` — 70h):**<br>Chốt contract/split/fixture (`T01`), PostgreSQL migration `0002` & khóa `v0`/`IN_REVIEW`, API `/al/rounds` + worker chọn ảnh, Review Web/CVAT `409`/`422`/idempotency, Worker học lại + snapshot loại `test` + `CriticVersion`/rollback, E2E ≥30 ảnh 2 vòng & bàn giao nghiệm thu `N01`–`N10` | - `contracts/**`<br>- `backend/**` *(gồm `backend/migrations/**`, `backend/db/schema.sql`)*<br>- `tests/backend/**`, `tests/e2e/**`<br>- `scripts/**`, `docker-compose.yml`, `README.md`, `.gitignore`, `docs/known_limitations.md`<br>- `plan-v2/README.md`, `plan-v2/plan.md`, `plan-v2/AGENT_RULES.md`, `plan-v2/TASK_BOARD.md`, `plan-v2/v1-completed-handoff.md`<br>- `plan-v2/report/README.md`, `plan-v2/report/templates/**`<br>- `plan-v2/report/YYYY-MM-DD/agent-3.md`, `daily-summary.md` | - `docs/**`, `docs2/**` *(READ-ONLY)*<br>- Thư mục lịch sử bản v1: `plan-v1/**` *(READ-ONLY)*<br>- `source-tool/**` *(bản sao cũ, cấm đụng)*<br>- `ai_engine/**`, `training/**`, `tests/ai/**`, `tests/fixtures/**`, `docs/ai_benchmark.md`<br>- `frontend/**`, `tests/frontend/**`, `docs/demo_script.md`<br>- `plan-v2/report/YYYY-MM-DD/agent-1.md`, `agent-2.md` |

### 3.2. Nhiệm vụ của Integration Owner (`agent-3` — Backend Dev)
1. Khóa bộ hợp đồng v2 trong `contracts/` (`active_learning_contract.md`, `active_learning_interface.py`, `json_schemas/al_*.json`) tại `T01` trên nền `contracts/api_contract.md` và `contracts/class_map.json` hiện có.
2. Tiếp nhận, đánh giá tác động và phê duyệt mọi **Change Request** đụng tới `contracts/` hoặc schema PostgreSQL 16 trước khi triển khai.
3. Điều phối tích hợp qua 5 cổng `AL-M0`, `AL-IC1`, `AL-IC2`, `AL-IC3`, `AL-IC4`; bảo vệ tuyệt đối không gây hồi quy v1 (26 route API, 2 trigger `v0`, 24/24 FE test).
4. Review PR, xử lý conflict theo quy trình 6 bước trong `plan-v2/AGENT_RULES.md`, cập nhật `plan-v2/TASK_BOARD.md`, tổng hợp `plan-v2/report/YYYY-MM-DD/daily-summary.md` cuối mỗi ngày và lập Báo cáo Nghiệm thu Cuối v2 (`N01`–`N10`).

### 3.3. Lệnh khởi động nhanh (Quick Start) cho từng Agent
- **`agent-3` (Chạy đầu tiên ở `D1` — `AL-M0`):** Đọc `plan-v2/v1-completed-handoff.md`, `docs/`, `docs2/`, `plan-v2/plan.md`, `plan-v2/AGENT_RULES.md` → Thực hiện **`T01`** (chốt contract v2, JSON fixture, manifest `train/cal/test` theo `source_group`, ngưỡng khởi tạo, tách 3 `git worktree` v2) → Làm **`T05`** (`D2`, migration `0002_active_learning.py`) → **`T09`** (`D3–D4`, Review Web/CVAT `409`/`422`/idempotency) → **`T06`** (`D5–D6`, API vòng & worker chọn ảnh) → **`T12`** (`D7–D8`, worker học lại & versioning/rollback) → **`T16`** (`D11`) → **`T17`** (`D12`).
- **`agent-1` (Ngay sau `T01` — bắt đầu `D2`):** Đọc `plan-v2/v1-completed-handoff.md`, `docs/`, `docs2/`, `contracts/active_learning_interface.py`, `contracts/class_map.json` → Làm tuần tự **`T02`** (`D2`, features `v0`) → **`T03`** (`D3`, heuristic `0–100` & lý do) → **`T04`** (`D4`, sampler `top-risk + audit` mở khóa `T06` cho `agent-3`) → **`T10`** (`D5–D6`, ghép box `1–1` tạo nhãn lỗi `y` mở khóa `T12` & `T13`) → **`T13`** (`D7–D8`, Logistic Regression + gate `train/cal`) → **`T14`** (`D9–D10`, benchmark `random 5 seed / heuristic / Critic học lại`).
- **`agent-2` (Ngay sau `T01` — bắt đầu `D2`):** Đọc `plan-v2/v1-completed-handoff.md`, `docs/`, `docs2/`, `contracts/active_learning_contract.md`, `contracts/api_contract.md` → Làm song song bằng fixture từ `T01`: **`T07`** (`D2–D3`, màn danh sách chọn ảnh vòng học) → **`T08`** (`D4–D5`, màn review & đối chiếu `v0`/candidate/`VERIFIED` trên nền SVG `1:1` sắc nét) → **`T11`** (`D7`, tắt fixture, nối 100% API `/al/*` thật + xử lý `409`/`422`/retry) → **`T15`** (`D9–D10`, màn kết quả các vòng, version Critic & benchmark).

---

## 4. DANH SÁCH TASK CHI TIẾT (17 TASK `T01`–`T17`, 166 GIỜ — PHÂN CHIA RÕ CHO 3 AGENT)

> Mã Task giữ nguyên `T01`–`T17` khớp 100% với `docs2/M24_Active_Learning_Phan_cong.xlsx` và được nhóm rõ theo từng Agent y hệt bản v1 (`4.1 agent-1`, `4.2 agent-2`, `4.3 agent-3`) để mỗi agent chỉ cần đọc đúng mục của mình là triển khai được ngay.

### 4.1. Nhóm công việc `agent-1` — AI Engineer (`T02`, `T03`, `T04`, `T10`, `T13`, `T14` — 6 task, 56 giờ)

#### `T02` — Trích Đặc Trưng Cấp Ảnh Từ `v0`
- **Ánh xạ `docs2/`:** `T02` (Excel) + Mục 02 Bước 2 & Mục 03 Heuristic (`.docx`)
- **Agent chịu trách nhiệm:** `agent-1` (AI Engineer)
- **Ưu tiên:** P0 | **Thời gian dự kiến:** `6.0h` (`D2:6`) | **Phụ thuộc:** `T01`
- **Mô tả chi tiết:**
  - Cài đặt module `ai_engine/active_learning/features.py` tuân thủ `contracts/active_learning_interface.py`, nhận đầu vào là ảnh (`width`, `height`, metadata) + danh sách box của phiên bản **`v0`** + `class_map` + ngưỡng khởi tạo từ config.
  - Tính đầy đủ 5 cờ nhị phân `0/1` (`E`: `num_boxes == 0`; `L`: tồn tại box `confidence < conf_low_threshold` [mặc định `0.45`]; `M`: tồn tại box có `area / (W * H) < small_area_ratio` [mặc định `0.01`]; `D`: `num_boxes >= dense_count_threshold` [mặc định `15`]; `Q`: có box không hợp lệ [ngoài biên `[0, W] x [0, H]`, `x2 <= x1` hoặc `y2 <= y1`, `NaN`/`Inf`, `class_id` ngoài `class_map`] HOẶC có cặp box cùng lớp có `IoU >= dup_iou_threshold` [mặc định `0.7`]).
  - Trích xuất & lưu đầy đủ vector đặc trưng số: `num_boxes`, `conf_min`, `conf_mean`, `small_box_ratio`, `invalid_box_count`, `duplicate_pair_count`, kèm cờ **`missing_signals`** (và danh sách trường thiếu) khi thiếu kích thước ảnh, thiếu `confidence` hoặc thiếu `v0` — **tuyệt đối không suy diễn ảnh đúng khi thiếu dữ liệu**.
  - Gắn `feature_version` cố định để đồng bộ lưu vào `critic_scores` và phục vụ huấn luyện `T13`.
- **File được phép chỉnh sửa:** `ai_engine/active_learning/__init__.py`, `ai_engine/active_learning/features.py`, `tests/ai/test_al_features.py`
- **Kết quả đầu ra:** Hàm `extract_v0_features(...)` ổn định, bất biến đầu vào `v0`, có `feature_version` và cờ thiếu dữ liệu.
- **Tiêu chí nghiệm thu:** `N01`.
- **Phương pháp kiểm thử:** Chạy `pytest tests/ai/test_al_features.py` trên đủ bộ fixture: ảnh rỗng (`E=1`), confidence thấp (`L=1`), box nhỏ `<1%` (`M=1`), mật độ `>=15` box (`D=1`), box ngoài biên/`NaN`/trùng IoU `>=0.7` (`Q=1`), và ảnh thiếu metadata kích thước/conf (bật cờ `missing_signals`).

#### `T03` — Chấm Điểm Heuristic `0–100` và Lý Do Giải Thích
- **Ánh xạ `docs2/`:** `T03` (Excel) + Mục 03 Heuristic khởi tạo (`.docx`)
- **Agent chịu trách nhiệm:** `agent-1` (AI Engineer)
- **Ưu tiên:** P0 | **Thời gian dự kiến:** `6.0h` (`D3:6`) | **Phụ thuộc:** `T02`
- **Mô tả chi tiết:**
  - Cài đặt `ai_engine/active_learning/heuristic_scorer.py` tính điểm xếp hạng ưu tiên từ output của `T02`:
    $$S = \min(100,\ 30E + 25L + 20M + 15D + 10Q)$$
  - Bảo đảm điểm luôn nằm trong `[0, 100]`, trả kèm `risk_flags` (`["E", "L", ...]`), danh sách `reasons` tiếng Việt/ngắn gọn dễ hiểu (VD: `L + M` → `score = 45`, `reasons = ["confidence thấp", "box nhỏ"]`), cờ `has_missing_signals`, `critic_version = "heuristic_v0"`, `config_hash` (`sha256` của cấu hình ngưỡng) và trường metadata khẳng định rõ **`score_type = "ranking_score"`** (không phải xác suất đã hiệu chuẩn).
  - Xử lý trường hợp thiếu tín hiệu: không hạ điểm về `0` một cách ngầm định; trả rõ lý do `"thiếu tín hiệu đầu vào"` kèm cờ cảnh báo.
- **File được phép chỉnh sửa:** `ai_engine/active_learning/heuristic_scorer.py`, `tests/ai/test_al_heuristic_scorer.py`
- **Kết quả đầu ra:** Hàm `score_heuristic(...)` trả điểm `0–100`, `risk_flags`, `reasons`, `config_hash`, không gọi là xác suất.
- **Tiêu chí nghiệm thu:** `N01`.
- **Phương pháp kiểm thử:** Chạy `pytest tests/ai/test_al_heuristic_scorer.py` kiểm chứng công thức tổ hợp 32 trường hợp `E/L/M/D/Q`, ví dụ `L + M => 45`, kẹp biên `[0, 100]`, kiểm `reasons` & cờ thiếu dữ liệu, và xác nhận không gắn nhãn xác suất.

#### `T04` — Chọn Ảnh `top-risk` và `audit` Ngẫu Nhiên Theo Ngân Sách `B` & `seed`
- **Ánh xạ `docs2/`:** `T04` (Excel) + Mục 03 Chọn ảnh theo ngân sách (`.docx`)
- **Agent chịu trách nhiệm:** `agent-1` (AI Engineer)
- **Ưu tiên:** P0 | **Thời gian dự kiến:** `6.0h` (`D4:6` — **bàn giao cuối D4 để mở khóa `T06` cho `agent-3`!**) | **Phụ thuộc:** `T03`
- **Mô tả chi tiết:**
  - Cài đặt `ai_engine/active_learning/sampler.py` lọc pool hợp lệ: ảnh có `v0` hợp lệ định danh, chưa `VERIFIED`, chưa có review mở (`PENDING`/`IN_REVIEW`), và **tuyệt đối loại trừ `split == "test"`**.
  - Áp dụng chính xác luật chọn ngân sách:
    - $N$ = số ảnh hợp lệ; $K = \min(B, N)$. Nếu $B \le 0$ hoặc $N == 0$ → trả rỗng.
    - Nếu $K \ge 2$: $A = \max(1, \lfloor 0.2 \times K \rfloor)$ → chọn $K - A$ ảnh điểm cao nhất (hòa điểm sắp tăng dần theo `image_id`, đảm bảo 100% deterministic) gắn `selection_source = "top"`; từ $N - (K - A)$ ảnh còn lại bốc ngẫu nhiên **không hoàn lại** đúng $A$ ảnh theo `random.Random(seed)` gắn `selection_source = "audit"`.
    - Nếu $K == 1$: chọn đúng 1 ảnh điểm cao nhất (`selection_source = "top"`, $A = 0$).
  - Xuất danh sách đã gắn `rank` (`1..K`), `selection_source` (`top` | `audit`), cùng `pool_manifest` (tổng $N$, danh sách ID/hash pool hợp lệ, `B`, `seed`, `excluded_counts` theo lý do: `test`, `verified`, `open_review`, `invalid_v0`).
- **File được phép chỉnh sửa:** `ai_engine/active_learning/sampler.py`, `tests/ai/test_al_sampler.py`
- **Kết quả đầu ra:** Bộ chọn mẫu `select_round_images(...)` hoàn toàn xác định theo `seed`, không lặp ID, sẵn sàng cho `agent-3` nối vào `T06`.
- **Tiêu chí nghiệm thu:** `N02`.
- **Phương pháp kiểm thử:** Chạy `pytest tests/ai/test_al_sampler.py` test đủ biên: `B=0`, `N=0`, `B=1`, `N<B`, `N=50 & B=10` (chứng minh đúng `8 top + 2 audit`), chạy lại cùng `seed` cho kết quả giống hệt 100%, khác `seed` đổi phần `audit`, hòa điểm break theo `image_id`, và loại 100% ảnh `test`/đã review/review mở.

#### `T10` — Tạo Nhãn Lỗi Nhị Phân `y` Từ Review `VERIFIED` (Ghép Box `1–1`)
- **Ánh xạ `docs2/`:** `T10` (Excel) + Mục 02 Bước 5 & Mục 03 Nhãn lỗi và học lại (`.docx`)
- **Agent chịu trách nhiệm:** `agent-1` (AI Engineer)
- **Ưu tiên:** P0 | **Thời gian dự kiến:** `10.0h` (`D5:6; D6:4` — **bàn giao cuối D6 để mở khóa `T12` cho `agent-3` và `T13`!**) | **Phụ thuộc:** `T02`, `T09`
- **Mô tả chi tiết:**
  - Cài đặt `ai_engine/active_learning/error_labeler.py` nhận cặp phiên bản **`v0`** và **`VERIFIED`** (kiểm tra chặt `verified_version.status == "VERIFIED"` và `complete == True`; từ chối ngay bản `PROVISIONAL` hoặc review dở).
  - Cài đặt thuật toán ghép `1–1` giữa box `v0` và box `VERIFIED`:
    - Chỉ xét các cặp **cùng `class_id`** và có **`IoU >= 0.5`** (tái dùng hàm IoU chuẩn hóa từ `ai_engine/evaluation/matching.py`).
    - Ghép greedy theo **`IoU` giảm dần**; nếu hòa `IoU`, phá hòa xác định theo cặp `(v0_box_id, verified_box_id)` tăng dần.
  - Gán nhãn lỗi:
    - **`y = 1`:** tồn tại bất kỳ box nào của `v0` hoặc `VERIFIED` chưa được ghép (tức có lỗi: thiếu vật thể FN, thừa FP, sai lớp hoặc lệch vị trí `IoU < 0.5`).
    - **`y = 0`:** tất cả box đều ghép `1–1` thành công — kể cả trường hợp cả `v0` và `VERIFIED` đều có `0` box.
  - Không dùng số lần chỉnh sửa của reviewer làm nhãn; trả kèm `error_details` (`missed_count`, `extra_fp_count`, `class_mismatch_candidates`, `loc_mismatch_candidates`, `matched_count`, `label_rule_version`).
- **File được phép chỉnh sửa:** `ai_engine/active_learning/error_labeler.py`, `tests/ai/test_al_error_labeler.py`
- **Kết quả đầu ra:** Hàm `compute_error_label(v0_boxes, verified_boxes, ...)` chuẩn xác 100%, dùng chung cho cả luồng Web Review và CVAT COCO `import-review`.
- **Tiêu chí nghiệm thu:** `N05`, `N06`.
- **Phương pháp kiểm thử:** Chạy `pytest tests/ai/test_al_error_labeler.py` với đầy đủ fixture: thiếu box (`y=1`), thừa box (`y=1`), sai lớp (`y=1`), lệch vị trí `IoU=0.49` (`y=1`), chỉnh nhỏ `IoU=0.51` cùng lớp (`y=0`), cả hai rỗng (`y=0`), nhiều box chồng lấn kiểm tra thứ tự phá hòa ID, và assert từ chối input không phải `VERIFIED`.

#### `T13` — Học Lại Critic (Logistic Regression) & Cổng Kiểm Tra Ngưỡng Dữ Liệu / `cal`
- **Ánh xạ `docs2/`:** `T13` (Excel) + Mục 03 Nhãn lỗi và học lại (`.docx`)
- **Agent chịu trách nhiệm:** `agent-1` (AI Engineer)
- **Ưu tiên:** P0 | **Thời gian dự kiến:** `14.0h` (`D7:8; D8:6`) | **Phụ thuộc:** `T10`
- **Mô tả chi tiết:**
  - Cài đặt `ai_engine/active_learning/trainer.py` huấn luyện Critic thế hệ mới dùng **`scikit-learn` Logistic Regression** (kèm chuẩn hóa `StandardScaler` fit **chỉ trên `train`** trong `Pipeline`) trên vector đặc trưng `v0` từ `T02`.
  - **Cổng bảo vệ chống rò rỉ (`N06`):** Assert cứng 0 ảnh có `split == "test"` trong cả `train` và `cal`, và giao tập `source_group` giữa `train` và `cal` là rỗng; nếu vi phạm thì raise exception dừng ngay.
  - **Cổng dữ liệu tối thiểu (Data Gate):** Kiểm tra `len(train) >= 100`, `count(train, y=0) >= 20`, `count(train, y=1) >= 20` VÀ `len(cal) >= 30`, `count(cal, y=0) >= 5`, `count(cal, y=1) >= 5`. Nếu không đạt → trả `gate_passed = False`, `gate_reason = "insufficient_data"` và **giữ nguyên Critic đang active**.
  - **Cổng hiệu năng trên `cal` (Activation Gate):** Chấm điểm cả model mới lẫn Critic đang active trên cùng tập `cal`, tính **`PR-AUC`** và **`yield@B`** (cùng `B`, `seed`, quy tắc `y`). Chỉ đặt `gate_passed = True` khi `PR-AUC(new) >= PR-AUC(active)` **VÀ** `yield@B(new) >= yield@B(active)`.
  - Đóng gói artifact (`joblib`/JSON weights + scaler + `feature_version` + `config_hash`) kèm **`artifact_hash` (SHA-256)**; hàm inference `score_with_model(...)` quy đổi điểm về thang xếp hạng `0–100` (ghi rõ `score_type = "ranking_score"`, không tuyên bố xác suất đã hiệu chuẩn) và sinh `reasons` dựa trên top đặc trưng đóng góp.
- **File được phép chỉnh sửa:** `ai_engine/requirements.txt`, `ai_engine/active_learning/trainer.py`, `tests/ai/test_al_trainer_gate.py`
- **Kết quả đầu ra:** Pipeline huấn luyện, đánh giá `cal`, cổng kích hoạt/fallback an toàn và đóng gói artifact có hash để `agent-3` gọi từ worker `T12`.
- **Tiêu chí nghiệm thu:** `N06`, `N08`.
- **Phương pháp kiểm thử:** Chạy `pytest tests/ai/test_al_trainer_gate.py` trên 4 kịch bản fixture: (1) thiếu mẫu → bị chặn & giữ model cũ, (2) có ảnh `test` lẫn vào → raise lỗi chống leakage, (3) đủ mẫu nhưng `cal` kém hơn bản hiện tại → `gate_passed=False` giữ bản cũ, (4) đủ mẫu & vượt cổng `cal` → tạo artifact + hash hợp lệ & inference khớp.

#### `T14` — Benchmark Offline: `Random (5 seed)` vs `Heuristic + Audit` vs `Critic Học Lại + Audit`
- **Ánh xạ `docs2/`:** `T14` (Excel) + Mục 05 Nghiệm thu và triển khai (`.docx`)
- **Agent chịu trách nhiệm:** `agent-1` (AI Engineer)
- **Ưu tiên:** P0 | **Thời gian dự kiến:** `14.0h` (`D9:8; D10:6`) | **Phụ thuộc:** `T04`, `T12`, `T13`
- **Mô tả chi tiết:**
  - Cài đặt `ai_engine/active_learning/benchmark.py` (cả hàm Python lẫn CLI script) chạy đánh giá offline trên **tập `test` đóng băng** có nhãn tham chiếu đã xác minh đầy đủ, dùng chung 1 bộ `pool`, `v0`, ngân sách `B` và quy tắc gán nhãn `y` từ `T10`.
  - So sánh công bằng 3 phương pháp trên cùng ngân sách `B`:
    1. **Random baseline:** chạy trên **5 `seed` cố định** (khóa từ `T01`) → báo cáo từng seed và tổng hợp **`mean ± std`**.
    2. **Heuristic + audit** (Critic v0 từ `T03` + `T04`).
    3. **Critic học lại + audit** (model active từ `T12`/`T13` nếu đã đạt gate; nếu chưa đạt gate ghi rõ `"Chưa kích hoạt model mới — giữ Heuristic v0"`).
  - Tính chính xác `yield@B = error_selected / K` và `recall@B = error_selected / total_errors_in_pool` (nếu mẫu số bằng `0` bắt buộc ghi **`"N/A"`**); ghi thêm thời gian review nếu có số liệu đo thật.
  - Xuất đầy đủ: `manifest` tập test đóng băng (hash), **raw CSV** từng ảnh/seed/phương pháp, **JSON tóm tắt** (cho Backend/FE `T15` đọc hiển thị) và báo cáo Markdown vào `docs/ai_benchmark.md`. **Nếu thiếu GT thật trên `test`, ghi rõ `Chưa kiểm tra (thiếu dữ liệu GT thật)` — tuyệt đối không bịa kết quả.**
- **File được phép chỉnh sửa:** `ai_engine/active_learning/benchmark.py`, `docs/ai_benchmark.md`, `tests/ai/test_al_benchmark.py`
- **Kết quả đầu ra:** Script benchmark tái lập 100%, xuất manifest + raw CSV + JSON báo cáo trung thực cho `T15` và `T16`.
- **Tiêu chí nghiệm thu:** `N09`.
- **Phương pháp kiểm thử:** Chạy `pytest tests/ai/test_al_benchmark.py` test tính đúng `yield@B`/`recall@B`, xử lý mẫu số `0 -> "N/A"`, random 5 seed tính đúng `mean ± std`, kiểm tra không sửa tập `test`, và chạy thử CLI xuất CSV/JSON trên bộ fixture + dữ liệu thật hiện có.

---

### 4.2. Nhóm công việc `agent-2` — Frontend Dev (`T07`, `T08`, `T11`, `T15` — 4 task, 40 giờ)

> **Nguyên tắc thiết kế & kỹ thuật UI bắt buộc cho v2 (kế thừa từ v1):**
> - **Framework duy nhất:** **Vue.js 3 (`<script setup lang="ts">`) + TypeScript strict + Vite 6 + Vue Router 4**, Vitest + `@vue/test-utils`. **Tuyệt đối không dùng React.**
> - **Ngôn ngữ thiết kế:** Giữ đồng nhất phong cách **Light-First Neutral Studio** đã hoàn thiện ở v1 (gọn, sắc nét, tương phản rõ cả Light/Dark mode, không hiệu ứng AI thừa), giữ nguyên trình **Zoom `100%–600%` + Pan khóa biên + lớp `<svg>` tách riêng `1:1` sắc nét**.
> - **Nguyên tắc tách nghiệp vụ:** Vue **chỉ gọi Backend**, tuyệt đối **không tự tính điểm Critic, không tự xếp hạng hay tự gán `VERIFIED` ở client**. Khi đang bật chế độ fixture (`D2–D5`), phải hiển thị rõ nhãn cảnh báo `"FIXTURE MODE — KHÔNG DÙNG NGHIỆM THU"`.

#### `T07` — Màn Danh Sách Chọn Ảnh Vòng Học Active Learning (Chạy Fixture Song Song)
- **Ánh xạ `docs2/`:** `T07` (Excel) + Mục 02 Bước 3 & Mục 04 Giao diện (`.docx`)
- **Agent chịu trách nhiệm:** `agent-2` (Frontend Dev — Vue.js 3 / TS)
- **Ưu tiên:** P0 | **Thời gian dự kiến:** `10.0h` (`D2:6; D3:4`) | **Phụ thuộc:** `T01`
- **Mô tả chi tiết:**
  - Tạo file types `frontend/src/types/activeLearning.ts`, adapter `frontend/src/api/activeLearning.ts` (hỗ trợ fixture từ `T01` trong `frontend/src/mocks/alFixtures.ts`) và bổ sung route điều hướng cho **Active Learning** trong `frontend/src/router/` & `AppLayout.vue`.
  - Đồng bộ thêm trường `quality_status` (`PASS`/`NEEDS_REVIEW`/`FAIL`/`PENDING`) từ `contracts/api_contract.md` mới nhất (`a60d4a5`) vào types/badge hiện có.
  - Xây màn `ActiveLearningQueueView.vue` + component `ALRoundCreator.vue` & `ALQueueTable.vue`:
    - Form tạo vòng học mới: chọn `dataset`, nhập ngân sách **`B`** và **`seed`** (validate `B >= 0`).
    - Thanh tiến độ vòng (`QUEUED` / `RUNNING` / `READY` / `COMPLETED` / `FAILED`, số lượng đã chọn / đã `VERIFIED` / đã phát hiện lỗi, phiên bản Critic đang dùng).
    - Bảng danh sách ảnh trong vòng hiển thị rõ: thứ tự `rank`, `image_id`/tên ảnh, **điểm ưu tiên `0–100`** *(có chú thích rõ "Điểm ưu tiên xếp hạng — không phải xác suất")*, **danh sách lý do ngắn** + badge cảnh báo nếu thiếu tín hiệu, **nguồn chọn (`top` | `audit`)**, phiên bản nhãn, `quality_status` và **trạng thái duyệt** (`PROVISIONAL` / `REVIEW_REQUIRED` / `IN_REVIEW` / `VERIFIED`).
    - Bộ lọc theo nguồn chọn (`Tất cả` / `Ưu tiên (top)` / `Kiểm tra ngẫu nhiên (audit)`) và trạng thái duyệt; xử lý đầy đủ trạng thái rỗng (`B=0` hoặc pool `N=0`), loading và nút mở thẳng ảnh sang màn Review `T08`.
- **File được phép chỉnh sửa:** `frontend/src/types/activeLearning.ts`, `frontend/src/api/activeLearning.ts`, `frontend/src/mocks/alFixtures.ts`, `frontend/src/router/**`, `frontend/src/components/ALRoundCreator.vue`, `frontend/src/components/ALQueueTable.vue`, `frontend/src/views/ActiveLearningQueueView.vue`, `tests/frontend/ActiveLearningQueue.spec.ts`
- **Kết quả đầu ra:** Màn danh sách chọn ảnh vòng học chạy mượt với fixture khớp 100% contract `T01`, đủ trạng thái rỗng & lọc `top`/`audit`.
- **Tiêu chí nghiệm thu:** `N04`.
- **Phương pháp kiểm thử:** Chạy `npm run lint`, `npx vue-tsc --noEmit`, `npm test` (`tests/frontend/ActiveLearningQueue.spec.ts` kiểm tra hiển thị điểm, lý do, badge `top`/`audit`, chú thích không phải xác suất, lọc và trạng thái rỗng).

#### `T08` — Màn Review Toàn Ảnh & Đối Chiếu Phiên Bản (`v0` / Candidate / `VERIFIED`)
- **Ánh xạ `docs2/`:** `T08` (Excel) + Mục 02 Bước 4 (`.docx`)
- **Agent chịu trách nhiệm:** `agent-2` (Frontend Dev — Vue.js 3 / TS)
- **Ưu tiên:** P0 | **Thời gian dự kiến:** `12.0h` (`D4:6; D5:6`) | **Phụ thuộc:** `T07`
- **Mô tả chi tiết:**
  - Nâng cấp luồng review trong `ReviewQueueView.vue` (tái dùng trình `AnnotationCanvas.vue` có **Zoom `100%–600%` + Pan khóa biên + lớp SVG `1:1` sắc nét** của v1) để liên kết trực tiếp với ảnh chọn từ vòng Active Learning:
    - Hiển thị thông tin ngữ cảnh Active Learning ngay bên cạnh canvas: `round_id`, `score`, `reasons`, nguồn chọn `top`/`audit`, `v0_id` (đánh dấu **bất biến**) và phiên bản đang review (`reviewed_version_id` — cho phép đối chiếu/overlay giữa `v0`, candidate `v1` nếu có và `VERIFIED`).
    - Cho phép thêm / sửa tọa độ / đổi lớp / xóa box trên SVG `1:1`; luôn giữ nguyên dữ liệu `v0` bất biến để đối chiếu trước/sau.
    - Bắt buộc người review chọn rõ **Lưu nháp (`complete=false`)** hay **Xác nhận đã kiểm toàn ảnh (`complete=true`)** kèm checkbox xác nhận rõ ràng (nhấn mạnh: chỉ xác nhận toàn ảnh mới tạo `VERIFIED` và sinh nhãn lỗi `y` cho Critic).
    - Nâng cấp khối **CVAT COCO Export / `import-review`** hiển thị rõ quy ước mapping `image_id`/`reviewed_version_id` và nhắc người dùng xác nhận toàn ảnh sau import, không tự đánh `VERIFIED` ở client.
    - Tự sinh `idempotency_key` (UUID v4) ổn định cho mỗi lần gửi để tránh tạo bản ghi trùng khi bấm lại/retry.
- **File được phép chỉnh sửa:** `frontend/src/views/ReviewQueueView.vue`, `frontend/src/components/BoxEditorToolbar.vue`, `frontend/src/components/ReviewSubmitBar.vue`, `frontend/src/components/CocoImportExport.vue`, `tests/frontend/ActiveLearningReview.spec.ts`
- **Kết quả đầu ra:** Màn review toàn ảnh đối chiếu `v0`/candidate/`VERIFIED` chính xác tọa độ, gắn đủ `reviewed_version_id` + `idempotency_key` + cờ `complete`.
- **Tiêu chí nghiệm thu:** `N04`, `N05`.
- **Phương pháp kiểm thử:** Chạy `npm run lint`, `npx vue-tsc --noEmit`, `npm test` (`tests/frontend/ActiveLearningReview.spec.ts` + regression `tests/frontend/AnnotationCanvas.spec.ts` & `ReviewFlow.spec.ts`).

#### `T11` — Nối 100% Giao Diện Với API Thật & Xử Lý Lỗi (`409` / `422` / Retry)
- **Ánh xạ `docs2/`:** `T11` (Excel) + Mục 04 Tích hợp API & lỗi phiên bản (`.docx`)
- **Agent chịu trách nhiệm:** `agent-2` (Frontend Dev — Vue.js 3 / TS)
- **Ưu tiên:** P0 | **Thời gian dự kiến:** `8.0h` (`D7:8`) | **Phụ thuộc:** `T06`, `T08`, `T09`
- **Mô tả chi tiết:**
  - Tắt hoàn toàn fixture mode (`VITE_USE_MOCK=false`) cho toàn bộ luồng Active Learning; nối `frontend/src/api/activeLearning.ts` trực tiếp vào FastAPI thật (`POST /al/rounds`, `GET /al/rounds`, `GET /al/rounds/{id}`, `GET /al/rounds/{id}/queue`, `POST /images/{id}/reviews`, `POST /datasets/{id}/import-review`).
  - Xử lý chuẩn xác và rõ ràng từng mã lỗi nghiệp vụ từ Backend:
    - **`409 Conflict` (Stale `reviewed_version_id` hoặc `idempotency_key` khác payload):** Hiển thị hộp thoại cảnh báo rõ ràng phiên bản ảnh đã bị cập nhật bởi phiên khác + nút **"Tải lại phiên bản mới nhất"** để không ghi đè dữ liệu lẫn nhau.
    - **`422 Unprocessable Entity` (Box sai tọa độ / thiếu mapping CVAT / lớp không hợp lệ):** Highlight lỗi chi tiết từ `error_code`/`details` để người dùng sửa ngay mà không mất dữ liệu đang nhập.
    - **Lỗi mạng / timeout / worker đang `RUNNING`:** Hiển thị trạng thái polling, cho phép retry an toàn (giữ nguyên `idempotency_key` cho đúng lần gửi đó, khóa nút chống double-submit).
  - Cập nhật lại danh sách queue & tiến độ vòng ngay sau khi review thành công (`VERIFIED`).
- **File được phép chỉnh sửa:** `frontend/src/api/activeLearning.ts`, `frontend/src/views/ActiveLearningQueueView.vue`, `frontend/src/views/ReviewQueueView.vue`, `tests/frontend/ActiveLearningRealApi.spec.ts`
- **Kết quả đầu ra:** Luồng tạo vòng, xem queue, review Web/CVAT chạy 100% với FastAPI + PostgreSQL thật, xử lý sạch `409`/`422`/retry.
- **Tiêu chí nghiệm thu:** `N04`, `N05`, `N07`.
- **Phương pháp kiểm thử:** Chạy `npm run lint`, `npx vue-tsc --noEmit`, `npm test` (`tests/frontend/ActiveLearningRealApi.spec.ts` kiểm tra đủ `202`, `200`, `409`, `422`, retry idempotent), và test thủ công trực tiếp trên Backend chạy thật tại `http://localhost:8000`.

#### `T15` — Màn Kết Quả Các Vòng, Phiên Bản Critic & So Sánh Benchmark
- **Ánh xạ `docs2/`:** `T15` (Excel) + Mục 02 Bước 6–7 & Mục 05 Nghiệm thu (`.docx`)
- **Agent chịu trách nhiệm:** `agent-2` (Frontend Dev — Vue.js 3 / TS)
- **Ưu tiên:** P0 | **Thời gian dự kiến:** `10.0h` (`D9:6; D10:4`) | **Phụ thuộc:** `T11`, `T12`
- **Mô tả chi tiết:**
  - Xây màn `ActiveLearningResultsView.vue` + component `CriticVersionPanel.vue` & `ALBenchmarkPanel.vue` nối API thật (`/al/rounds`, `POST /al/train`, `GET /al/critic-versions`, `POST /al/critic-versions/{id}/rollback`, endpoint đọc kết quả benchmark):
    - **Bảng tổng hợp các vòng học:** `round_id`, `B`, `seed`, `critic_version`, số ảnh đã chọn (`top` / `audit`), số ảnh đã `VERIFIED`, số ảnh có lỗi (`y=1`), tỷ lệ phát hiện lỗi thực tế của vòng (mẫu số 0 hiển thị `N/A`).
    - **Quản lý phiên bản Critic & Học lại:** Nút kích hoạt học lại (`POST /al/train` → `202` + polling trạng thái), bảng các phiên bản Critic (`version_id`, `artifact_hash`, `active`, kết quả cổng dữ liệu & `cal` [`PR-AUC`, `yield@B`], lý do giữ bản cũ nếu không đạt gate) và nút **Rollback** có hộp thoại xác nhận cho quản trị.
    - **Bảng so sánh Benchmark offline:** Hiển thị kết quả `yield@B` & `recall@B` giữa `Random (5 seed: mean ± std)`, `Heuristic + audit` và `Critic học lại + audit`; khi chưa có dữ liệu benchmark/GT hiển thị minh bạch `"Chưa kiểm tra / Chưa có dữ liệu GT"` (tuyệt đối không để số giả).
  - Cập nhật `docs/demo_script.md` bổ sung kịch bản demo 2 vòng Active Learning (Web + CVAT + Retrain/Fallback + Rollback).
- **File được phép chỉnh sửa:** `frontend/src/views/ActiveLearningResultsView.vue`, `frontend/src/components/CriticVersionPanel.vue`, `frontend/src/components/ALBenchmarkPanel.vue`, `frontend/src/api/activeLearning.ts`, `frontend/src/router/**`, `docs/demo_script.md`, `tests/frontend/ActiveLearningResults.spec.ts`
- **Kết quả đầu ra:** Màn kết quả các vòng, quản lý Critic version/rollback và bảng benchmark trung thực chạy 100% API thật, kèm `docs/demo_script.md` cập nhật.
- **Tiêu chí nghiệm thu:** `N04`, `N09`.
- **Phương pháp kiểm thử:** Chạy `npm run lint`, `npx vue-tsc --noEmit`, `npm test` (toàn bộ 24 test v1 + toàn bộ test Active Learning v2), `npm run build` đạt `exit 0`.

---

### 4.3. Nhóm công việc `agent-3` — Backend Dev & Integration Owner (`T01`, `T05`, `T06`, `T09`, `T12`, `T16`, `T17` — 7 task, 70 giờ)

#### `T01` — Chốt Contract v2, Group Split Manifest, Cấu Hình Khởi Tạo & Bộ Fixture Dùng Chung (`AL-M0`)
- **Ánh xạ `docs2/`:** `T01` (Excel) + Mục 04 Dữ liệu & điểm tích hợp (`.docx`)
- **Agent chịu trách nhiệm:** `agent-3` (Backend Dev — **Integration Owner**), thống nhất cùng `agent-1` & `agent-2`
- **Ưu tiên:** P0 | **Thời gian dự kiến:** `6.0h` (`D1:6` — **làm đầu tiên để mở khóa toàn bộ `D2` cho 3 agent!**) | **Phụ thuộc:** Không có
- **Mô tả chi tiết:**
  - Kiểm tra thực tế 10 bảng PostgreSQL 16 & 26 route FastAPI hiện có trong `backend/`, từ đó khóa cứng bộ hợp đồng v2 trong `contracts/`:
    - `contracts/active_learning_contract.md`: đặc tả đầy đủ 6 bảng mới + mở rộng `images`, toàn bộ endpoint `/al/*` và mở rộng `POST /images/{id}/reviews`, `POST /datasets/{id}/import-review`, mã lỗi chuẩn (`409` stale version / `idempotency_key` khác payload, `422` lỗi box/mapping), cấu hình khởi tạo (`conf < 0.45`, `small < 1%`, `dense >= 15`, `dup_iou >= 0.7`, `match_iou >= 0.5`, `B`, 5 `seed` benchmark) và `config_hash`.
    - `contracts/active_learning_interface.py`: Python Protocol/Dataclasses giữa Backend (`agent-3`) và AI Engine (`agent-1`) cho `FeatureVector`, `CriticScoreResult`, `SelectionResult`, `ErrorLabelResult`, `TrainGateResult`, `BenchmarkResult`.
    - `contracts/json_schemas/al_*.json` & JSON fixtures mẫu (`round`, `queue`, `review_409`, `critic_versions`, `benchmark`) để `agent-2` phát triển song song ngay `D2`.
  - Chốt quy ước chia `train`/`cal`/`test` theo `source_group` + SHA-256 manifest chống leakage; chuẩn bị 3 `git worktree` v2 trên nhánh `develop`.
- **File được phép chỉnh sửa:** `contracts/active_learning_contract.md`, `contracts/active_learning_interface.py`, `contracts/json_schemas/**`, `plan-v2/TASK_BOARD.md`
- **Kết quả đầu ra:** Bộ contract v2 + JSON fixtures + quy ước split/config khóa cứng tại mốc `AL-M0`.
- **Tiêu chí nghiệm thu:** `N01`, `N02`, `N06`; `agent-1` import `contracts/active_learning_interface.py` sạch và `agent-2` ánh xạ đủ types.
- **Phương pháp kiểm thử:** Chạy `python -m py_compile contracts/active_learning_interface.py`, kiểm tra JSON hợp lệ cho toàn bộ `contracts/json_schemas/al_*.json`, xác nhận ký duyệt mốc `AL-M0` từ cả 3 agent.

#### `T05` — PostgreSQL 16 Migration (`0002_active_learning.py`) & Khóa Toàn Vẹn Dữ Liệu
- **Ánh xạ `docs2/`:** `T05` (Excel) + Mục 04 Dữ liệu đề xuất (`.docx`)
- **Agent chịu trách nhiệm:** `agent-3` (Backend Dev)
- **Ưu tiên:** P0 | **Thời gian dự kiến:** `8.0h` (`D2:8`) | **Phụ thuộc:** `T01`
- **Mô tả chi tiết:**
  - Tạo Alembic migration **`backend/migrations/versions/0002_active_learning.py`** (và đồng bộ `backend/db/schema.sql`, ORM models trong `backend/app/db/` + `al_repository.py`) trên **PostgreSQL 16** (tuyệt đối không viết SQLite, không sửa `source-tool/`):
    1. Mở rộng `images`: bổ sung trạng thái `IN_REVIEW` hợp lệ; tận dụng `source_group`, `split`, `sha256` đã có từ v1.
    2. `critic_scores`: `id`, `image_id` (FK), `v0_id` (FK `annotation_versions`), `critic_version`, `feature_version`, `features` (`JSONB`), `score`, `reasons` (`JSONB`), `has_missing_signals`, `config_hash`, `created_at`; **UNIQUE `(v0_id, critic_version, config_hash)`**.
    3. `learning_rounds`: `id`, `dataset_id` (FK), `budget_b`, `seed`, `pool_manifest` (`JSONB`), `critic_version`, `status` (`QUEUED`/`RUNNING`/`READY`/`COMPLETED`/`FAILED`), `selected_count`, `verified_count`, `error_count`, `error_message`, `created_at`, `updated_at`.
    4. `learning_round_selections`: `id`, `round_id` (FK), `image_id` (FK), `v0_id` (FK), `rank`, `score`, `reasons` (`JSONB`), `selection_source` (`top`|`audit`), `review_status` (`PENDING`|`IN_REVIEW`|`VERIFIED`|`SKIPPED`), `created_at`; **UNIQUE `(round_id, image_id)`** + **Partial Unique Index** khóa review mở trên `(image_id) WHERE review_status IN ('PENDING', 'IN_REVIEW')`.
    5. `critic_feedbacks`: `id`, `review_id` (FK `review_events`), `image_id` (FK), `reviewed_version_id` (FK), `v0_id` (FK), `verified_version_id` (FK), `y` (`0`/`1`), `error_details` (`JSONB`), `split`, `label_rule_version`, `is_active` (`BOOLEAN`, append-only), `created_at`; **Partial Unique Index** `(v0_id, label_rule_version) WHERE is_active = true`.
    6. `critic_versions` & `critic_activation_logs`: `version_id`, `artifact_path`, `artifact_hash`, `feature_version`, `config_hash`, `train_manifest` (`JSONB`), `cal_manifest` (`JSONB`), `cal_metrics` (`JSONB`), `parent_version_id`, `is_active` (**Partial Unique Index** chỉ duy nhất 1 bản active), `gate_passed`, `gate_reason`, `created_at`; seed mặc định `heuristic_v0` đang active; bảng log ghi `ACTIVATE` / `REJECT_GATE` / `ROLLBACK`.
  - Xác minh 2 trigger khóa bất biến `v0` từ `0001_initial_schema.py` vẫn hoạt động nguyên vẹn sau `alembic upgrade head` & `downgrade`.
- **File được phép chỉnh sửa:** `backend/migrations/versions/0002_active_learning.py`, `backend/db/schema.sql`, `backend/app/db/**`, `backend/app/repositories/al_repository.py`, `tests/backend/test_al_migration_locks.py`
- **Kết quả đầu ra:** Schema PostgreSQL 16 v2 hoàn chỉnh, có khóa chống trùng vòng/review mở/active version và test chứng minh `v0` bất biến.
- **Tiêu chí nghiệm thu:** `N03`, `N06`.
- **Phương pháp kiểm thử:** Chạy `alembic upgrade head` trên DB PostgreSQL thử nghiệm + `pytest tests/backend/test_al_migration_locks.py` (test FK, UNIQUE, partial unique index khóa review mở, thử `UPDATE`/`DELETE` bản `v0` bị PostgreSQL trigger từ chối).

#### `T09` — Liên Kết Review Web / CVAT, Kiểm Tra Phiên Bản (`409`/`422`), Idempotency & Tạo `VERIFIED`
- **Ánh xạ `docs2/`:** `T09` (Excel) + Mục 02 Bước 4–5 & Mục 04 ReviewEvent/Feedback (`.docx`)
- **Agent chịu trách nhiệm:** `agent-3` (Backend Dev)
- **Ưu tiên:** P0 | **Thời gian dự kiến:** `16.0h` (`D3:8; D4:8` — **bàn giao cuối D4 để mở khóa `T10` cho `agent-1`!**) | **Phụ thuộc:** `T05`
- **Mô tả chi tiết:**
  - Mở rộng `POST /images/{id}/reviews` và `POST /datasets/{id}/import-review` (tái dùng đường dẫn v1 và thêm alias nếu cần theo `T01`) để cả **Web UI** lẫn **CVAT COCO** đi qua **cùng một bộ quy tắc nghiệp vụ**:
    - Bắt buộc gửi `reviewed_version_id` thuộc đúng `image_id` và đúng nhánh `v0` lineage; nếu phiên bản đã cũ/không khớp bản hiện hành → trả **`409 Conflict`**.
    - Validate tọa độ box (`0 <= x1 < x2 <= W`, `0 <= y1 < y2 <= H`), `class_id` thuộc `class_map`, và mapping CVAT hợp lệ → nếu lỗi trả **`422 Unprocessable Entity`** mà không làm hỏng dữ liệu cũ.
    - **Idempotency theo `idempotency_key` (gắn với `review_id`):** gửi lại cùng `idempotency_key` + cùng payload hash → trả nguyên kết quả cũ không tạo bản ghi mới; cùng key nhưng khác payload → trả **`409 Conflict`**.
    - **Luật `VERIFIED` nghiêm ngặt (`N05`):**
      - `complete=false` (Web) hoặc CVAT import chưa có cờ xác nhận toàn ảnh (`confirm_full_image=false`): chỉ lưu bản nháp `PROVISIONAL`, giữ trạng thái `IN_REVIEW`, **tuyệt đối không tạo `VERIFIED`, không tạo `critic_feedback`, không đổi `MemoryStat`**.
      - `complete=true` (Web) hoặc CVAT import có xác nhận toàn ảnh hợp lệ: trong **1 transaction PostgreSQL duy nhất** (hoặc outbox idempotent), tạo `AnnotationVersion(status="VERIFIED")`, cập nhật `learning_round_selections.review_status = 'VERIFIED'`, gọi hàm gán nhãn lỗi `y` (`T10` khi nối, trước đó qua interface) lưu `critic_feedbacks` (nếu ảnh đã từng có review `VERIFIED` trước đó, **append-only**: đánh dấu `is_active = false` ở feedback cũ và ghi bản mới, không xóa lịch sử), và giữ nguyên luật cập nhật `MemoryStat` v1 (`split != test`).
- **File được phép chỉnh sửa:** `backend/app/api/reviews.py`, `backend/app/api/coco.py`, `backend/app/services/review_service.py`, `backend/app/services/coco_service.py`, `backend/app/schemas/**`, `tests/backend/test_al_review_cvat.py`
- **Kết quả đầu ra:** Luồng review Web & CVAT thống nhất 1 quy tắc tạo `VERIFIED`, kiểm version `409`, validate `422`, idempotent tuyệt đối.
- **Tiêu chí nghiệm thu:** `N03`, `N05`.
- **Phương pháp kiểm thử:** Chạy `pytest tests/backend/test_al_review_cvat.py`: test `complete=false`, `complete=true`, CVAT round-trip hợp lệ/thiếu mapping (`422`), stale version (`409`), replay cùng `idempotency_key` (cùng payload vs khác payload `409`), và sửa lại review cũ (append-only vô hiệu feedback cũ).

#### `T06` — API Vòng Active Learning (`/al/rounds`) & Worker Chấm Điểm / Chọn Ảnh
- **Ánh xạ `docs2/`:** `T06` (Excel) + Mục 02 Bước 2–3 & Mục 04 API đề xuất (`.docx`)
- **Agent chịu trách nhiệm:** `agent-3` (Backend Dev)
- **Ưu tiên:** P0 | **Thời gian dự kiến:** `12.0h` (`D5:8; D6:4`) | **Phụ thuộc:** `T05`, `T04`
- **Mô tả chi tiết:**
  - Xây router `backend/app/api/active_learning.py` và service/worker `backend/app/services/al_round_service.py`:
    - `POST /al/rounds` (`202 Accepted`): nhận `dataset_id`, `budget_b`, `seed`, tạo `learning_rounds(status='QUEUED')` và chạy worker nền gọi `ai_engine.active_learning` (`T02`, `T03`, `T04` hoặc Critic active hiện hành).
    - `GET /al/rounds` & `GET /al/rounds/{round_id}`: trả tiến độ, cấu hình (`B`, `seed`, `critic_version`), `selected_count`, `verified_count`, `error_count`, `status`.
    - `GET /al/rounds/{round_id}/queue`: trả danh sách ảnh trong vòng theo `rank` kèm `v0_id`, `score`, `reasons`, `has_missing_signals`, `selection_source` (`top`|`audit`), `review_status`, `quality_status`, danh sách phiên bản nhãn.
  - **Bất biến chạy nền & tách luồng (`N07`):**
    - Worker có checkpoint từng ảnh/vòng và hỗ trợ retry an toàn: nhờ UNIQUE `(v0_id, critic_version, config_hash)` và UNIQUE `(round_id, image_id)`, chạy lại worker **không bao giờ tạo trùng `critic_scores` hay `learning_round_selections`**.
    - Nếu chấm điểm lỗi ở 1 ảnh: ghi log lỗi rõ ràng, không làm sập cả vòng, không tự gắn `VERIFIED`.
    - **Tách tuyệt đối khỏi Orchestrator v1:** chọn ảnh đưa vào vòng review **tuyệt đối không gọi `SAHI` hay `Grounding DINO`**; không ghi `ActionEvent` chạy tool sửa chỉ vì ảnh được chọn review.
- **File được phép chỉnh sửa:** `backend/app/api/active_learning.py`, `backend/app/services/al_round_service.py`, `backend/app/main.py`, `backend/app/schemas/**`, `tests/backend/test_al_rounds_worker.py`
- **Kết quả đầu ra:** API vòng `/al/rounds` + worker chấm điểm/chọn ảnh thật, idempotent khi retry và tách hoàn toàn khỏi `SAHI`/`DINO`.
- **Tiêu chí nghiệm thu:** `N02`, `N03`, `N07`.
- **Phương pháp kiểm thử:** Chạy `pytest tests/backend/test_al_rounds_worker.py`: test `POST /al/rounds` trả `202`, đọc `/queue` đúng `top`/`audit` & `min(B, N)`, giả lập worker timeout/retry không nhân bản selection, khóa chống chọn trùng giữa 2 vòng mở song song, và assert mock/spy `SAHI`/`DINO` có số lần gọi `== 0`.

#### `T12` — Worker Học Lại Critic, Snapshot `train`/`cal` (Loại `test`) & Quản Lý Phiên Bản / Rollback
- **Ánh xạ `docs2/`:** `T12` (Excel) + Mục 02 Bước 6 & Mục 04 CriticVersion (`.docx`)
- **Agent chịu trách nhiệm:** `agent-3` (Backend Dev)
- **Ưu tiên:** P0 | **Thời gian dự kiến:** `14.0h` (`D7:8; D8:6`) | **Phụ thuộc:** `T06`, `T10`
- **Mô tả chi tiết:**
  - Xây `backend/app/services/al_train_service.py` và mở rộng `backend/app/api/active_learning.py`:
    - `POST /al/train` (`202 Accepted`): khởi chạy worker nền gom **snapshot cố định** các bản ghi `critic_feedbacks(is_active=true)` thuộc `VERIFIED`, phân chia theo `split` (`train` và `cal`), **lọc bỏ cứng 100% ảnh `split == "test"`** và lưu `train_manifest` + `cal_manifest` (kèm hash) bất biến.
    - Gọi `ai_engine.active_learning.trainer` (`T13`) để kiểm tra Data Gate, huấn luyện Logistic Regression và chạy `cal` Activation Gate (`PR-AUC`, `yield@B`).
    - Nếu vượt gate: lưu file artifact kèm `artifact_hash` (`sha256`), tạo bản ghi `critic_versions`, chuyển con trỏ `is_active = true` sang bản mới trong 1 transaction và ghi `critic_activation_logs(action='ACTIVATE')`.
    - Nếu thiếu dữ liệu hoặc không đạt gate: giữ nguyên bản đang active, vẫn ghi log `critic_activation_logs(action='REJECT_GATE', reason=...)` đầy đủ để UI (`T15`) hiển thị minh bạch.
    - `GET /al/critic-versions`: liệt kê mọi phiên bản, `active` pointer, `cal_metrics`, `gate_passed`, `gate_reason` và lịch sử log.
    - `POST /al/critic-versions/{version_id}/rollback`: kiểm tra tồn tại artifact + đối chiếu `artifact_hash`, chuyển `is_active` về phiên bản chỉ định và ghi log `ROLLBACK`; vòng mới tiếp theo dùng ngay phiên bản sau rollback.
    - Thêm endpoint `GET /al/benchmarks` (đọc kết quả benchmark JSON của `T14`) phục vụ `T15`.
- **File được phép chỉnh sửa:** `backend/app/services/al_train_service.py`, `backend/app/api/active_learning.py`, `backend/app/repositories/al_repository.py`, `tests/backend/test_al_train_versions.py`
- **Kết quả đầu ra:** Pipeline học lại nền an toàn có snapshot chống rò rỉ `test`, registry phiên bản kèm SHA-256 và rollback có log.
- **Tiêu chí nghiệm thu:** `N06`, `N08`.
- **Phương pháp kiểm thử:** Chạy `pytest tests/backend/test_al_train_versions.py`: test snapshot assert `0` ảnh `test`, test thiếu dữ liệu giữ `heuristic_v0` + log `REJECT_GATE`, test đạt gate chuyển `is_active`, test `rollback` trả về bản cũ + xác minh vòng mới dùng bản đã rollback.

#### `T16` — Tích Hợp E2E Toàn Hệ Thống (≥30 Ảnh, 2 Vòng Web & CVAT) & Kiểm Thử Hồi Quy v1
- **Ánh xạ `docs2/`:** `T16` (Excel) + Mục 05 Nghiệm thu & triển khai (`.docx`)
- **Agent chịu trách nhiệm:** `agent-3` (Backend Dev — **Integration Owner**), phối hợp `agent-1` & `agent-2`
- **Ưu tiên:** P0 | **Thời gian dự kiến:** `8.0h` (`D11:8`) | **Phụ thuộc:** `T12`, `T13`, `T14`, `T15`
- **Mô tả chi tiết:**
  - Điều phối merge toàn bộ nhánh `feature/agent-*-v2-*` về `develop`, chạy `alembic upgrade head` trên PostgreSQL 16 sạch.
  - Xây và chạy bộ kiểm thử E2E tự động **`tests/e2e/test_al_e2e.py`** trực tiếp trên stack thật (**PostgreSQL 16 + FastAPI + AI Engine `best-mvp.pt`** + kiểm thử trình duyệt/UI Vue 3):
    1. Nạp tối thiểu **≥30 ảnh thật** (có chia `train`/`cal`/`test` theo `source_group`), chạy inference tạo `v0` bất biến.
    2. **Vòng 1:** `POST /al/rounds` → kiểm tra queue `top` + `audit` theo `seed` → duyệt toàn ảnh qua **Web UI** (thử cả `complete=false`, stale `409`, replay key, rồi `complete=true`) → kiểm tra tạo `VERIFIED` + `critic_feedbacks` (`y`).
    3. **Vòng 2:** `POST /al/rounds` (xác minh không chọn trùng ảnh đã duyệt hoặc `test`) → xuất COCO đưa qua quy trình **CVAT** (`import-review`, thử lỗi `422` rồi bản hợp lệ xác nhận toàn ảnh) → kiểm tra `VERIFIED` + `y`.
    4. Kích hoạt `POST /al/train`: chạy thực tế (nếu chưa đủ `100/30` ảnh thật xác minh fallback giữ `heuristic_v0` + ghi log rõ; đồng thời chạy test gate đạt & `rollback` trên fixture có ghi nhãn rõ) → xác minh `v0` còn nguyên vẹn 100% hash.
    5. **Kiểm thử hồi quy v1 (Regression):** Xác nhận 26 endpoint v1, `MemoryStat`, `Orchestrator`, `tests/ai`, và `24/24` test Vue 3 v1 + `build` không bị vỡ.
- **File được phép chỉnh sửa:** `tests/e2e/test_al_e2e.py`, `backend/app/**` (bugfix P0 tích hợp), `plan-v2/report/YYYY-MM-DD/agent-3.md`, `plan-v2/report/YYYY-MM-DD/daily-summary.md`
- **Kết quả đầu ra:** Log chạy E2E thật ≥30 ảnh qua 2 vòng (Web & CVAT), log retry/rollback, log regression v1 sạch và danh sách blocker (nếu có).
- **Tiêu chí nghiệm thu:** `N03`, `N05`, `N07`, `N08`, `N10`.
- **Phương pháp kiểm thử:** Chạy trọn bộ `pytest tests/ai tests/backend tests/e2e -v` và `cd frontend; npm run lint; npx vue-tsc --noEmit; npm test; npm run build`; đính kèm log thật vào báo cáo ngày.

#### `T17` — Đóng Gói Bàn Giao, Tài Liệu Tái Lập & Báo Cáo Nghiệm Thu Chung (`N01`–`N10`)
- **Ánh xạ `docs2/`:** `T17` (Excel) + Mục 05 Bàn giao (`.docx`)
- **Agent chịu trách nhiệm:** `agent-3` (Backend Dev — **Integration Owner**), xác nhận cùng `agent-1` & `agent-2`
- **Ưu tiên:** P0 | **Thời gian dự kiến:** `6.0h` (`D12:6`) | **Phụ thuộc:** `T16`
- **Mô tả chi tiết:**
  - Hoàn thiện tài liệu chạy lại từ đầu (`README.md`, `scripts/run_docker.ps1`, xuất snapshot OpenAPI mới nhất có `/al/*`, xác minh `alembic upgrade head`, cấu hình cố định và manifest).
  - Cập nhật trung thực **`docs/known_limitations.md`** ghi rõ các hạng mục ngoài phạm vi MVP v2 (đa dạng mẫu/lớp hiếm, hiệu chỉnh xác suất, fine-tune YOLO, CVAT REST tự động) và các giới hạn dữ liệu thực tế (VD: trường hợp chưa đủ `100/30` mẫu `VERIFIED` thật nên dùng fallback + test gate trên fixture).
  - Cập nhật 100% trạng thái thực tế vào `plan-v2/TASK_BOARD.md` và lập **Báo cáo Nghiệm thu Cuối v2** theo `plan-v2/report/templates/final-acceptance-template.md` đối chiếu đủ **10 tiêu chí `N01`–`N10`** kèm bằng chứng thực tế (hoặc lý do trung thực nếu hạng mục nào chưa đạt), merge `develop` → `main` sau khi vượt Gate `AL-IC4`.
- **File được phép chỉnh sửa:** `README.md`, `scripts/**`, `docs/known_limitations.md`, `plan-v2/TASK_BOARD.md`, `plan-v2/report/YYYY-MM-DD/agent-3.md`, `plan-v2/report/YYYY-MM-DD/daily-summary.md`, `plan-v2/report/YYYY-MM-DD/final-acceptance.md`
- **Kết quả đầu ra:** Gói bàn giao v2 tái lập được 100% (code, migration, OpenAPI, config/manifest, logs) + Báo cáo Nghiệm thu Cuối v2 (`N01`–`N10`).
- **Tiêu chí nghiệm thu:** `N10` (và tổng hợp xác nhận `N01`–`N10`).
- **Phương pháp kiểm thử:** Thực hiện clean run trên môi trường sạch theo đúng `README.md` (Docker 1 lệnh + `alembic upgrade head` + kiểm tra `/docs` OpenAPI + smoke test giao diện Vue 3).

---

## 5. DEPENDENCY, THỨ TỰ THỰC HIỆN & LUỒNG SONG SONG (`D1`–`D12`)

### 5.1. Sơ đồ phụ thuộc (Acyclic DAG — Đủ 17 Task `T01`–`T17`)

```mermaid
flowchart TD
    DOCS["BẮT BUỘC: Cả 3 Agent đọc plan-v2/v1-completed-handoff.md, docs/ và docs2/"]
    T01["T01 [AL-M0 D1] (agent-3 IO): Chốt contract v2, split, config & fixture (6h)"]

    subgraph G1["D2–D4 — Gate AL-IC1: AI Core, PostgreSQL Migration, Review Web/CVAT & UI Fixture"]
        T02["T02 (agent-1 AI): Trích đặc trưng v0 (D2:6h)"]
        T03["T03 (agent-1 AI): Chấm điểm heuristic 0–100 & lý do (D3:6h)"]
        T04["T04 (agent-1 AI): Chọn top-risk + audit theo seed (D4:6h)"]
        T05["T05 (agent-3 BE): Migration 0002 PostgreSQL & khóa dữ liệu (D2:8h)"]
        T09["T09 (agent-3 BE): Review Web/CVAT 409/422 & tạo VERIFIED (D3–D4:16h)"]
        T07["T07 (agent-2 FE): Màn danh sách chọn ảnh fixture (D2–D3:10h)"]
        T08["T08 (agent-2 FE): Màn review & đối chiếu v0/candidate (D4–D5:12h)"]
    end

    IC1{"AL-IC1: Tích hợp cuối D4"}

    subgraph G2["D5–D8 — Gate AL-IC2: Worker Vòng, Nhãn Lỗi y, UI API Thật & Học Lại Có Gate"]
        T06["T06 (agent-3 BE): API /al/rounds & worker chọn ảnh (D5–D6:12h)"]
        T10["T10 (agent-1 AI): Ghép box 1–1 tạo nhãn lỗi y từ VERIFIED (D5–D6:10h)"]
        T11["T11 (agent-2 FE): Nối UI Vue 3 với API thật & lỗi 409/422 (D7:8h)"]
        T12["T12 (agent-3 BE): Worker học lại, snapshot loại test & rollback (D7–D8:14h)"]
        T13["T13 (agent-1 AI): Logistic Regression & cổng train/cal (D7–D8:14h)"]
    end

    IC2{"AL-IC2: Tích hợp cuối D8"}

    subgraph G3["D9–D10 — Gate AL-IC3: Benchmark Offline & Màn Kết Quả Vòng"]
        T14["T14 (agent-1 AI): Benchmark random 5 seed / heuristic / retrained (D9–D10:14h)"]
        T15["T15 (agent-2 FE): Màn kết quả vòng, version Critic & benchmark (D9–D10:10h)"]
    end

    IC3{"AL-IC3: Chốt kết quả & UI cuối D10"}

    subgraph G4["D11–D12 — Gate AL-IC4: E2E ≥30 Ảnh 2 Vòng & Bàn Giao Nghiệm Thu N01–N10"]
        T16["T16 (agent-3 IO): E2E ≥30 ảnh 2 vòng Web/CVAT & regression v1 (D11:8h)"]
        T17["T17 (agent-3 IO): Đóng gói bàn giao & nghiệm thu N01–N10 (D12:6h)"]
    end

    IC4{"AL-IC4: Nghiệm thu cuối v2 (N01–N10 + 0 regression v1)"}

    DOCS --> T01
    T01 --> T02 & T05 & T07
    T02 --> T03
    T03 --> T04
    T05 --> T09
    T07 --> T08
    T04 & T05 & T09 & T07 --> IC1

    T05 & T04 --> T06
    T02 & T09 --> T10
    T06 & T08 & T09 --> T11
    T06 & T10 --> T12
    T10 --> T13
    T06 & T10 & T11 & T12 & T13 --> IC2

    T04 & T12 & T13 --> T14
    T11 & T12 --> T15
    T14 & T15 --> IC3

    T12 & T13 & T14 & T15 --> T16
    T16 --> T17
    T17 --> IC4
```

### 5.2. Ma trận thực hiện song song theo từng ngày `D1`–`D12` (Khớp 100% Excel — Tối đa 8h/agent/ngày)

| Ngày | `agent-1` (AI Engineer — 56h) | `agent-2` (Frontend Vue 3 — 40h) | `agent-3` (Backend / IO — 70h) | Giờ cao nhất | Điểm đồng bộ bắt buộc |
|---|---|---|---|---:|---|
| **D1** | Đọc tài liệu & góp ý `T01` *(0h)* | Đọc tài liệu & góp ý `T01` *(0h)* | **`T01`** (6h): Chốt contract, split, ngưỡng, fixture | 6h | **Gate `AL-M0`:** Khóa `contracts/`, tách 3 worktree v2 |
| **D2** | **`T02`** (6h): Trích đặc trưng `v0` | **`T07`** (6h/10h): Màn danh sách chọn ảnh (fixture) | **`T05`** (8h): Migration `0002` PostgreSQL & khóa `v0`/`IN_REVIEW` | 8h | Chốt schema PostgreSQL & `FeatureVector` |
| **D3** | **`T03`** (6h): Chấm điểm heuristic `0–100` & lý do | **`T07`** (4h/10h — xong): Hoàn tất màn danh sách fixture | **`T09`** (8h/16h): Khung Review Web/CVAT `409`/`422`/idempotency | 8h | `agent-2` bàn giao xong màn Queue fixture |
| **D4** | **`T04`** (6h): Chọn `top-risk + audit` theo `B/seed` | **`T08`** (6h/12h): Màn review & đối chiếu `v0`/candidate | **`T09`** (8h/16h — xong): Hoàn tất Review Web/CVAT tạo `VERIFIED` | 8h | **Gate `AL-IC1`:** `T04` mở khóa `T06`; `T09` mở khóa `T10` |
| **D5** | **`T10`** (6h/10h): Ghép box `1–1` tạo nhãn lỗi `y` | **`T08`** (6h/12h — xong): Hoàn tất màn review fixture | **`T06`** (8h/12h): API `/al/rounds` & worker chọn ảnh | 8h | `agent-2` chốt xong toàn bộ UI fixture |
| **D6** | **`T10`** (4h/10h — xong): Hoàn tất nhãn lỗi `y` | Nghỉ / rà soát chờ API *(0h)* | **`T06`** (4h/12h — xong): Hoàn tất worker chọn ảnh idempotent | 4h | `T06` & `T10` xong → mở khóa `T11`, `T12`, `T13` |
| **D7** | **`T13`** (8h/14h): Logistic Regression + cổng `train/cal` | **`T11`** (8h — xong): Tắt fixture, nối 100% API thật (`409`/`422`) | **`T12`** (8h/14h): Worker học lại, snapshot loại `test` | 8h | Smoke test liên kết FE ↔ BE thật trên `/al/rounds` & review |
| **D8** | **`T13`** (6h/14h — xong): Hoàn tất gate & artifact hash | Nghỉ / kiểm thử tay *(0h)* | **`T12`** (6h/14h — xong): Hoàn tất `CriticVersion` & rollback | 6h | **Gate `AL-IC2`:** Merge `develop`, xong toàn bộ lõi học lại |
| **D9** | **`T14`** (8h/14h): Benchmark `random 5 seed / heuristic / retrained` | **`T15`** (6h/10h): Màn kết quả các vòng & version Critic | Nghỉ / hỗ trợ review PR *(0h)* | 8h | Chốt JSON output benchmark nối `T14` → `T15` |
| **D10** | **`T14`** (6h/14h — xong): Xuất manifest, raw CSV & báo cáo | **`T15`** (4h/10h — xong): Hoàn tất màn benchmark & `demo_script.md` | Nghỉ / chuẩn bị kịch bản E2E *(0h)* | 6h | **Gate `AL-IC3`:** Code freeze tính năng v2 |
| **D11** | Hỗ trợ xử lý lỗi AI nếu phát sinh *(0h)* | Hỗ trợ xử lý lỗi UI nếu phát sinh *(0h)* | **`T16`** (8h): Tích hợp E2E ≥30 ảnh 2 vòng Web/CVAT & regression v1 | 8h | Chốt pass toàn bộ E2E & 0 regression v1 |
| **D12** | Xác nhận nghiệm thu `N01, N02, N06, N08, N09` *(0h)* | Xác nhận nghiệm thu `N04` *(0h)* | **`T17`** (6h): Bàn giao, README/OpenAPI & Báo cáo Nghiệm thu `N01`–`N10` | 6h | **Gate `AL-IC4`:** Merge `develop` → `main` & đóng gói v2 |

---

## 6. QUY TRÌNH GIT, WORKTREE VÀ QUẢN LÝ CODE (GIAI ĐOẠN v2)

### 6.1. Cấu trúc nhánh
- `main`: Nhánh ổn định đang giữ v1 (`d00ba8b`), chỉ merge v2 từ `develop` sau khi vượt Gate `AL-IC4` (hoặc commit khởi tạo `plan-v2/` & `AL-M0` bởi Integration Owner `agent-3`).
- `develop`: Nhánh tích hợp trung gian giai đoạn v2.
- Nhánh riêng của từng Agent:
  - `agent-1` (AI): `feature/agent-1-v2-<task-id>-<short-slug>` *(VD: `feature/agent-1-v2-t02-v0-features`)*
  - `agent-2` (FE): `feature/agent-2-v2-<task-id>-<short-slug>` *(VD: `feature/agent-2-v2-t07-al-queue-ui`)*
  - `agent-3` (BE/IO): `feature/agent-3-v2-<task-id>-<short-slug>` *(VD: `feature/agent-3-v2-t05-pg-migration`)*

### 6.2. Thiết lập Git Worktree trên Windows (Khuyến nghị bắt buộc sau `T01`)
Chạy một lần sau khi `agent-3` chốt commit `AL-M0` (`T01`) trên `develop`:
```powershell
git branch -f develop main
git worktree add ..\m24-v2-agent-1 -b feature/agent-1-v2-d2 develop
git worktree add ..\m24-v2-agent-2 -b feature/agent-2-v2-d2 develop
git worktree add ..\m24-v2-agent-3 -b feature/agent-3-v2-d2 develop
git worktree list
```

### 6.3. Quy ước Commit, PR và Merge
- **Định dạng Commit:** `<type>(<scope>): [<TaskID>] <mô tả ngắn gọn>` (`feat`, `fix`, `test`, `docs`, `chore`, `refactor`), ví dụ:
  - `feat(ai): [T03] implement 0-100 heuristic critic scorer and reasons`
  - `feat(fe): [T11] wire active learning queue and 409/422 error handling`
  - `feat(be): [T05] add postgresql migration 0002 for active learning`
- **Kiểm tra phạm vi trước khi commit:** Bắt buộc chạy `git diff --name-only --cached` xác nhận 100% file thuộc quyền chỉnh sửa trong `plan-v2/AGENT_RULES.md`; tuyệt đối không sửa `docs/`, `docs2/`, thư mục lịch sử bản v1 (`plan-v1/**`), không đụng `source-tool/`, và không commit weights nặng hay ảnh raw.
- **Quy trình merge về `develop`:** Rebase/merge mới nhất từ `develop` → chạy đủ test/lint/type-check/build → nộp báo cáo ngày tại `plan-v2/report/YYYY-MM-DD/agent-X.md` → **Integration Owner (`agent-3`)** rà soát phạm vi & contract rồi mới merge. Cấm `git push --force` trên `main`/`develop`.

---

## 7. QUY TRÌNH ĐỒNG BỘ VÀ TÍCH HỢP TRUNG GIAN

1. **`AL-M0` (Cuối `D1`):** Cả 3 agent xác nhận đã đọc `plan-v2/v1-completed-handoff.md`, `docs/`, `docs2/`; `agent-3` khóa cứng `contracts/active_learning_contract.md`, `active_learning_interface.py`, JSON fixtures, manifest `train/cal/test` và ngưỡng khởi tạo (`T01`).
2. **`AL-IC1` (Cuối `D4`):** Merge `T02`–`T05`, `T07`–`T09` → kiểm chứng AI tính đúng features/heuristic/sampler, PostgreSQL chạy sạch `0002`, API review Web/CVAT bắt đúng `409`/`422` & tạo `VERIFIED`, FE chạy trọn vẹn luồng fixture.
3. **`AL-IC2` (Cuối `D8`):** Merge `T06`, `T10`–`T13` → kiểm chứng FE tắt fixture nối 100% API thật, worker chọn ảnh retry không trùng & tách khỏi `SAHI`/`DINO`, tạo nhãn lỗi `y` từ `VERIFIED`, worker học lại có cổng dữ liệu/`cal`, versioning & rollback.
4. **`AL-IC3` (Cuối `D10`):** Merge `T14`, `T15` → kiểm chứng benchmark offline trên `test` frozen (CSV + JSON + `docs/ai_benchmark.md`) và màn kết quả vòng/version/benchmark trên Vue 3.
5. **`AL-IC4` (Cuối `D12`):** Chạy trọn bộ E2E ≥30 ảnh qua 2 vòng (Web & CVAT), xác nhận 0 regression v1, chốt đủ `N01`–`N10` trong `plan-v2/TASK_BOARD.md`, lập Báo cáo Nghiệm thu Cuối v2 và merge `develop` → `main`.

---

## 8. QUY ĐỊNH BẮT BUỘC VỀ KIỂM THỬ & BÁO CÁO HẰNG NGÀY

Chi tiết vận hành đồng bộ trong `plan-v2/AGENT_RULES.md` và `plan-v2/report/README.md`:
- **6 trạng thái task duy nhất:** `TODO` | `IN_PROGRESS` | `BLOCKED` | `REVIEW` | `TESTING` | `DONE`.
- **9 điều kiện DoD bắt buộc trước khi đánh dấu `DONE`:** hoàn thành chức năng, rà soát đủ edge case (`B=0/1`, `N<B`, ảnh rỗng, `409`/`422`, retry, thiếu dữ liệu, rollback), đã chạy test thực tế, xử lý hết lỗi phát sinh, đánh giá ảnh hưởng module liên quan, **xác nhận 0 regression cho v1**, chạy lint/type-check/build đạt `exit 0`, self-review `git diff`, và ghi bằng chứng thật vào báo cáo ngày.
- **Zero Fabrication Rule:** Chưa test ghi **`CHƯA TEST`** / **`Chưa kiểm tra`**; lỗi ghi **`FAILED`** + log lỗi; mẫu số 0 ghi **`N/A`**; thiếu GT không tự bịa số; không coi fixture/mock là đạt nghiệm thu.
- **Báo cáo hằng ngày bắt buộc tại `plan-v2/report/YYYY-MM-DD/`** *(không chạm vào `plan-v1/report/` lịch sử của v1)*:
  - Mỗi ngày làm việc từng agent nộp file của mình (`agent-1.md`, `agent-2.md`, `agent-3.md` đủ mục A–E & 9 câu kiểm thử theo `plan-v2/report/templates/agent-report-template.md`).
  - **`agent-3` (Integration Owner)** tổng hợp `plan-v2/report/YYYY-MM-DD/daily-summary.md` (agent nào chưa nộp ghi nguyên văn `"Chưa nhận được báo cáo"`). Không ghi đè lịch sử ngày cũ.

---

## 9. QUẢN LÝ RỦI RO & PHƯƠNG ÁN XỬ LÝ (`R13`–`R20`)

| ID | Rủi ro / Phụ thuộc v2 | Mức độ | Dấu hiệu cảnh báo | Phương án xử lý thực tế | Owner |
|---|---|---|---|---|---|
| **R13** | Không đủ `≥100 train` / `≥30 cal` ảnh `VERIFIED` thật trong 12 ngày (không tính công reviewer ngoài nhóm) | High | Số bản ghi `critic_feedbacks` dưới ngưỡng cổng dữ liệu | Demo thực tế cơ chế **fallback giữ `heuristic_v0` + log lý do rõ ràng**; kiểm chứng đầy đủ cổng kích hoạt & rollback bằng bộ fixture có ghi nhãn minh bạch trong báo cáo | `agent-1` + `agent-3` |
| **R14** | Rò rỉ ảnh cùng chuỗi/nguồn (`source_group`) giữa `train`/`cal`/`test` | High | Frame cùng video/camera xuất hiện ở 2 split | Group-based split theo `source_group` + lọc trùng SHA-256 ở `T01`; assert cứng `0` ảnh `test` trong snapshot `T12` và trainer `T13` | `agent-1` + `agent-3` |
| **R15** | Hai người review đồng thời hoặc gửi lặp làm hỏng phiên bản / nhân bản nhãn lỗi `y` | High | Race condition trên cùng `image_id`, tạo trùng feedback | Partial unique index khóa review mở ở `T05`; bắt buộc kiểm `reviewed_version_id` (`409`) và `idempotency_key` (`T09`); append-only vô hiệu feedback cũ | `agent-3` |
| **R16** | Lệch quy tắc tạo nhãn `y` giữa Web Review và CVAT COCO `import-review` | High | Cùng 1 ảnh sửa giống nhau nhưng ra nhãn `y` khác nhau | Gom cả Web Review & CVAT `import-review` qua cùng service `T09` + cùng hàm `compute_error_label` (`T10`); test round-trip bắt buộc ở `T09` & `T16` | `agent-3` + `agent-1` |
| **R17** | Nhầm lẫn luồng Active Learning với Orchestrator gọi `SAHI`/`DINO` của v1 | Medium | Chọn ảnh vào vòng review tự kích hoạt chạy `SAHI`/`DINO` làm tăng latency/OOM | Tách biệt hoàn toàn `al_round_service.py` khỏi `orchestrator.py`; test tích hợp ở `T06` assert `0` lượt gọi `SAHI`/`DINO` | `agent-3` |
| **R18** | Phá vỡ 26 API, 2 trigger `v0` hoặc 5 màn hình Vue 3 của bản v1 | High | Lỗi `422`/`500` ở màn v1 hoặc rớt 24/24 Vitest v1 | Chỉ mở rộng additive qua migration `0002` và prefix `/al/*`; chạy bắt buộc regression suite v1 tại `AL-IC2` và `T16` | Cả 3 agent (`agent-3` chốt) |
| **R19** | Sửa nhầm code trong thư mục bản sao cũ `source-tool/backend/` hoặc ghi đè tài liệu bản v1 ở gốc repo | Medium | `git status` báo file trong `source-tool/`, `docs/`, `docs2/`, `plan-v1/plan.md` bị sửa | Khóa cấm đụng `source-tool/**` và bộ thư mục `plan-v1/` trong `plan-v2/AGENT_RULES.md`; kiểm `git diff --name-only --cached` trước mọi commit | Cả 3 agent |
| **R20** | Không có nhãn GT thật trên tập `test` đóng băng để tính `yield@B`/`recall@B` | Medium | Tập `test` không có file nhãn GT xác minh đầy đủ | Benchmark trên fixture có ghi chú rõ; với bộ dữ liệu thật ghi minh bạch **`Chưa kiểm tra (thiếu GT thật)`** và **`N/A`** khi mẫu số bằng `0`, cấm bịa số | `agent-1` + `agent-2` |

---

## 10. KẾ HOẠCH NGHIỆM THU CUỐI CÙNG v2 & CHECKLIST HỒI QUY v1

Tại mốc **`AL-IC4` (Cuối `D12` — `T16`, `T17`)**:
1. Xác minh đủ **10 tiêu chí nghiệm thu v2 (`N01`–`N10`)** trong `plan-v2/TASK_BOARD.md` trên hệ thống thật (**PostgreSQL 16 + FastAPI + AI Engine + Vue.js 3**).
2. Xác minh đủ **5/5 Checklist tích hợp & không phá vỡ hồi quy v1 (`H-v2-1`..`H-v2-5`)**:
   - `[ ]` **`H-v2-1`:** Toàn bộ **26 endpoint v1**, 10 bảng PostgreSQL v1 và **2 trigger khóa bất biến `v0`** chạy bình thường sau `alembic upgrade head` (`0002_active_learning.py`).
   - `[ ]` **`H-v2-2`:** Toàn bộ 5 màn hình Vue 3 v1 (gồm Zoom/Pan SVG `1:1` sắc nét) + **24/24 Vitest v1** + toàn bộ test Active Learning v2 + `eslint`/`vue-tsc`/`vite build` đạt `PASSED`.
   - `[ ]` **`H-v2-3`:** E2E thật chạy trọn **≥30 ảnh qua 2 vòng** (vòng 1 Web UI, vòng 2 CVAT COCO `import-review`), kiểm chứng `409`/`422`, retry worker không trùng, tách rời `SAHI`/`DINO` và `v0` bất biến 100%.
   - `[ ]` **`H-v2-4`:** Cơ chế học lại Critic kiểm chứng rõ chống rò rỉ `test`, cổng dữ liệu/`cal`, fallback giữ bản cũ, lưu `artifact_hash` và **rollback** có log kiểm toán.
   - `[ ]` **`H-v2-5`:** Đủ tài liệu bàn giao tái lập (`README.md`, Docker 1 lệnh, OpenAPI, migration `0002`, manifest/config, `docs/known_limitations.md`, `docs/ai_benchmark.md`, `docs/demo_script.md`) và không chỉnh sửa file nào trong `docs/`, `docs2/`, `source-tool/` hay thư mục `plan-v1/` của bản v1.
3. **`agent-3` (Integration Owner)** hoàn thiện **Báo cáo Nghiệm thu Cuối v2** theo `plan-v2/report/templates/final-acceptance-template.md`. Không tuyên bố hoàn thành 100% nếu còn lỗi P0, còn tiêu chí `N01`–`N10` nào chưa đạt hoặc còn hồi quy v1.
