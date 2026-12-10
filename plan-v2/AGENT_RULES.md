# plan-v2/AGENT_RULES.MD — QUY ĐỊNH BẮT BUỘC CHO 3 AI AGENT (GIAI ĐOẠN v2 ACTIVE LEARNING)

> Áp dụng cho toàn bộ thành viên và AI Agent tham gia **Giai đoạn v2 (Update Active Learning cho Critic)** của dự án **M24: Memory-Augmented Agentic AI for Self-Correcting Object Detection Annotation** trên nền **Giai đoạn v1 (MVP Baseline — đã hoàn tất)**.
> Tài liệu này đặt tách biệt trong thư mục `plan-v2/` (giữ nguyên toàn bộ tài liệu bản v1 trong `plan-v1/`) và thống nhất tuyệt đối với `plan-v2/plan.md`, `plan-v2/TASK_BOARD.md` và `plan-v2/v1-completed-handoff.md`.

> [!IMPORTANT]
> **QUY ĐỊNH #0 — BẮT BUỘC ĐỌC ĐẦY ĐỦ `docs/`, `docs2/` & BÁO CÁO BÀN GIAO v1 TRƯỚC KHI CODE**
> Trước khi viết bất kỳ dòng code nào cho bản cập nhật v2, cả 3 agent (`agent-1`, `agent-2`, `agent-3`) **BẮT BUỘC** phải đọc kỹ toàn bộ các tài liệu sau để bám sát 100% luồng nghiệp vụ và không làm vỡ hệ thống v1 đang chạy:
> 1. **Thư mục `docs/` *(CHỈ ĐỌC — READ-ONLY)*:**
>    - `docs/M24 - MVP.docx` — Đặc tả luồng v1 (6 bước, `v0` bất biến, 4 cờ Critic, CVAT COCO).
>    - `docs/M24_MVP_2_ngay_BE_FE.xlsx` — Phân rã v1 & 16 tiêu chí `AC01`–`AC16`.
> 2. **Thư mục `docs2/` *(CHỈ ĐỌC — READ-ONLY — Nguồn chuẩn cho bản cập nhật v2)*:**
>    - `docs2/M24_Active_Learning_Dac_ta.docx` — Đặc tả triển khai **Active Learning cho Critic** (công thức điểm heuristic `0–100`, chọn `top-risk + audit` theo ngân sách `B` & `seed`, ghép box `v0` vs `VERIFIED` tạo nhãn `y`, học lại Logistic Regression có gate `cal`, quản lý phiên bản/rollback, benchmark `yield@B`/`recall@B`).
>    - `docs2/M24_Active_Learning_Phan_cong.xlsx` — Bảng 17 task `T01`–`T17` (166 giờ, lịch `D1`–`D12`, tối đa 8h/agent/ngày) và 10 tiêu chí nghiệm thu `N01`–`N10`.
> 3. **Báo cáo bàn giao hiện trạng v1 & Tài liệu điều phối v2:**
>    - `plan-v2/v1-completed-handoff.md` — Danh sách đầy đủ những gì 3 agent đã hoàn thành ở v1, cấu trúc 10 bảng PostgreSQL 16, 26 endpoint OpenAPI và các lưu ý chống xung đột.
>    - `contracts/api_contract.md`, `contracts/class_map.json`, `plan-v2/README.md`, `plan-v2/plan.md`, `plan-v2/AGENT_RULES.md`, `plan-v2/TASK_BOARD.md`.
>
> **Cấm tuyệt đối** việc sửa, ghi đè, di chuyển hoặc xóa các file đặc tả nguồn trong `docs/`, `docs2/` và bộ tài liệu lịch sử của bản v1 trong `plan-v1/` (`plan-v1/plan.md`, `plan-v1/AGENT_RULES.md`, `plan-v1/TASK_BOARD.md`, `plan-v1/report/`).

---

## 1. PHẠM VI TRÁCH NHIỆM, STACK CHUẨN & INTEGRATION OWNER

**Stack chính thức đã chốt cho toàn dự án (ưu tiên yêu cầu mới nhất):**
- **AI Engine (`agent-1`):** Python 3.12, Ultralytics YOLO26n (`best-mvp.pt`), scikit-learn (Logistic Regression), SAHI / Grounding DINO (CPU fallback `unavailable`), Pytest.
- **Frontend (`agent-2`):** **Vue.js 3 (`<script setup lang="ts">`) + TypeScript + Vite 6 + Vue Router 4**, Vitest + `@vue/test-utils`. **Tuyệt đối không dùng React; Vue chỉ gọi Backend, không tự tính điểm Critic ở client.**
- **Backend (`agent-3`):** **FastAPI + SQLAlchemy 2.0 + PostgreSQL 16 + Alembic** + Docker Compose.

| Agent | Vai trò chính thức | Phạm vi chức năng chính (v1 bảo trì + v2 Active Learning) | Integration Owner? |
|---|---|---|---|
| **`agent-1`** *(AI Developer 1)* | **AI Engineer** | Bảo trì `ai_engine/` v1 (YOLO `v0`, Critic 4 cờ, SAHI/DINO, Merge/Diff, Eval) **+ triển khai lõi Active Learning (`T02`, `T03`, `T04`, `T10`, `T13`, `T14` — 56h):** trích đặc trưng `v0`, chấm điểm heuristic `0–100` & lý do, chọn `top-risk + audit` theo `B/seed`, ghép box `v0` vs `VERIFIED` tạo nhãn lỗi `y`, học lại Critic Logistic Regression + gate `train/cal`, benchmark `random (5 seed) / heuristic / Critic học lại` (`yield@B`, `recall@B`) | Không |
| **`agent-2`** *(AI Developer 2)* | **Frontend Dev** | Bảo trì `frontend/` v1 (**Vue.js 3 / TypeScript**, 5 màn hình, 26/26 API thật, Zoom/Pan `1:1`) **+ triển khai giao diện Active Learning (`T07`, `T08`, `T11`, `T15` — 40h):** màn danh sách chọn ảnh vòng học (điểm, lý do, nguồn `top`/`audit`, trạng thái), màn review & đối chiếu `v0`/candidate/VERIFIED, nối API thật + xử lý `409`/`422`/retry, màn kết quả các vòng & benchmark | Không |
| **`agent-3`** *(AI Developer 3)* | **Backend Dev** | Bảo trì `backend/` v1 (FastAPI, PostgreSQL 16, 26 API, Docker) **+ triển khai hạ tầng & tích hợp Active Learning (`T01`, `T05`, `T06`, `T09`, `T12`, `T16`, `T17` — 70h):** chốt contract/split/fixture v2 (`T01`), Alembic migration PostgreSQL + khóa `v0` & khóa review mở (`T05`), API vòng `/al/rounds` & worker chấm điểm/chọn ảnh (`T06`), liên kết review Web/CVAT `409`/`422`/idempotency + transaction `VERIFIED`/feedback (`T09`), worker học lại + snapshot loại `test` + `CriticVersion` registry/rollback (`T12`), E2E ≥30 ảnh 2 vòng & nghiệm thu chung `N01`–`N10` (`T16`, `T17`) | **CÓ — Integration Owner** |

**Vai trò đặc biệt của Integration Owner (`agent-3` — Backend Dev):**
- Sở hữu và bảo vệ tính nhất quán của `contracts/` (`api_contract.md`, `class_map.json`, `active_learning_contract.md`, `ai_interface.py`, `json_schemas/`).
- Duyệt mọi **Change Request** liên quan tới contract/schema hoặc file dùng chung.
- Kiểm tra tính tương thích, chạy regression/E2E tổng thể và điều phối merge tại các mốc `AL-M0`, `AL-IC1`, `AL-IC2`, `AL-IC3`, `AL-IC4`.
- Điều phối xử lý mọi xung đột code và tổng hợp `plan-v2/report/YYYY-MM-DD/daily-summary.md` cuối mỗi ngày.

---

## 2. MA TRẬN PHÂN QUYỀN CHỈNH SỬA FILE

| Agent | Đường dẫn ĐƯỢC PHÉP tạo / sửa / xóa | Đường dẫn TUYỆT ĐỐI KHÔNG tự ý sửa |
|---|---|---|
| **`agent-1`**<br>*(AI Engineer)* | `ai_engine/**` *(gồm `ai_engine/active_learning/**`)*, `training/**`, `tests/ai/**`, `tests/fixtures/**`, `tests/e2e/**`, `docs/ai_benchmark.md`, `plan-v2/report/YYYY-MM-DD/agent-1.md` | `docs/M24 - MVP.docx`, `docs/M24_MVP_2_ngay_BE_FE.xlsx`, `docs2/**` *(READ-ONLY)*, thư mục lịch sử bản v1 (`plan-v1/**` — *READ-ONLY*), `source-tool/**` *(bản sao cũ, cấm đụng)*, `contracts/**`, `backend/**`, `tests/backend/**`, `scripts/**`, `frontend/**`, `tests/frontend/**`, `docs/demo_script.md`, `plan-v2/README.md`, `plan-v2/plan.md`, `plan-v2/AGENT_RULES.md`, `plan-v2/TASK_BOARD.md`, `plan-v2/v1-completed-handoff.md`, `README.md`, `.gitignore`, `docker-compose.yml`, `docs/known_limitations.md`, `plan-v2/report/YYYY-MM-DD/agent-2.md`, `agent-3.md`, `daily-summary.md` |
| **`agent-2`**<br>*(Frontend Dev)* | `frontend/**`, `tests/frontend/**`, `docs/demo_script.md`, `plan-v2/report/YYYY-MM-DD/agent-2.md` | `docs/M24 - MVP.docx`, `docs/M24_MVP_2_ngay_BE_FE.xlsx`, `docs2/**` *(READ-ONLY)*, thư mục lịch sử bản v1 (`plan-v1/**` — *READ-ONLY*), `source-tool/**` *(bản sao cũ, cấm đụng)*, `contracts/**`, `backend/**`, `tests/backend/**`, `scripts/**`, `ai_engine/**`, `training/**`, `tests/ai/**`, `tests/fixtures/**`, `tests/e2e/**`, `docs/ai_benchmark.md`, `plan-v2/README.md`, `plan-v2/plan.md`, `plan-v2/AGENT_RULES.md`, `plan-v2/TASK_BOARD.md`, `plan-v2/v1-completed-handoff.md`, `README.md`, `.gitignore`, `docker-compose.yml`, `docs/known_limitations.md`, `plan-v2/report/YYYY-MM-DD/agent-1.md`, `agent-3.md`, `daily-summary.md` |
| **`agent-3`**<br>*(Backend Dev & **Integration Owner**)* | `contracts/**`, `backend/**` *(gồm `backend/migrations/**`, `backend/db/schema.sql`)*, `tests/backend/**`, `scripts/**`, `docker-compose.yml`, `README.md`, `.gitignore`, `docs/known_limitations.md`, `plan-v2/README.md`, `plan-v2/plan.md`, `plan-v2/AGENT_RULES.md`, `plan-v2/TASK_BOARD.md`, `plan-v2/v1-completed-handoff.md`, `plan-v2/report/README.md`, `plan-v2/report/templates/**`, `plan-v2/report/YYYY-MM-DD/agent-3.md`, `plan-v2/report/YYYY-MM-DD/daily-summary.md` | `docs/M24 - MVP.docx`, `docs/M24_MVP_2_ngay_BE_FE.xlsx`, `docs2/**` *(READ-ONLY)*, thư mục lịch sử bản v1 (`plan-v1/**` — *READ-ONLY*), `source-tool/**` *(bản sao cũ, cấm đụng)*, `ai_engine/**`, `training/**`, `tests/ai/**`, `tests/fixtures/**`, `tests/e2e/**`, `docs/ai_benchmark.md`, `frontend/**`, `tests/frontend/**`, `docs/demo_script.md`, `plan-v2/report/YYYY-MM-DD/agent-1.md`, `agent-2.md` |

**Quy tắc cứng về file & kiến trúc:**
1. **Không bao giờ để 2 agent cùng tự ý sửa một file.**
2. **Không tự ý ghi đè, xóa hoặc làm vỡ chức năng v1 đang chạy** (`Upload`, `Jobs`, `Inspector`, `Review/CVAT`, `MemoryStat`, `Orchestrator SAHI/DINO`).
3. **Không tự ý sửa `contracts/` hoặc PostgreSQL schema** sau mốc `T01` nếu chưa qua Change Request được `agent-3` (Integration Owner) duyệt.
4. **Tách riêng file dependency manifest:** `agent-1` dùng `ai_engine/requirements.txt` (thêm `scikit-learn` nếu cần cho `T13`), `agent-2` dùng `frontend/package.json`, `agent-3` dùng `backend/requirements.txt`.
5. **Bỏ qua hoàn toàn `source-tool/`:** mọi chỉnh sửa Backend chỉ thực hiện ở `backend/`.

---

## 3. NGUYÊN TẮC NGHIỆP VỤ BẤT BIẾN (v1 + v2)

1. **`v0` tuyệt đối bất biến:** Không ghi đè hay mutate `v0` (đã khóa bởi 2 trigger PostgreSQL). Điểm Critic MVP (`S ∈ [0, 100]`) luôn gắn với `v0`, không thay đổi khi có candidate `v1`.
2. **Điểm heuristic ≠ xác suất đã hiệu chỉnh:** Không hiển thị hay tuyên bố điểm Critic (`S` hoặc điểm Logistic Regression) là xác suất lỗi đã hiệu chỉnh.
3. **Chỉ `VERIFIED` toàn ảnh mới sinh nhãn lỗi `y` và cập nhật `MemoryStat`:** Review dở (`complete=false`) hoặc CVAT import thiếu mapping/chưa xác nhận toàn ảnh không bao giờ tạo `VERIFIED` hay nhãn lỗi `y`.
4. **Tuyệt đối cách ly tập `test`:** Split theo nhóm cảnh/chuỗi (`source_group`/`group_id`) + chống trùng SHA-256; không đưa `split=test` vào pool Active Learning, tập học/hiệu chỉnh Critic, `MemoryStat` hay chọn ngưỡng.
5. **Tách bạch chọn ảnh Active Learning khỏi routing tool:** Một ảnh được chọn vào vòng review Active Learning **không tự kích hoạt** `SAHI`/`DINO`; không chạy `SAHI`/`DINO` trên mọi ảnh chỉ để chấm điểm Critic.
6. **Kiểm soát phiên bản & Activation Gate nghiêm ngặt:** Model Critic mới chỉ được kích hoạt khi vượt qua cả ngưỡng dữ liệu (`train`/`cal`) lẫn ngưỡng đánh giá `cal` (`PR-AUC` & `yield@B` không thấp hơn bản đang active); mọi kích hoạt/rollback phải có log kiểm toán.

---

## 4. QUY TRÌNH PHỐI HỢP, CHANGE REQUEST & BUG HANDOFF

### 4.1. 10 Quy định giám sát bắt buộc
1. Đọc kỹ `docs/`, `docs2/`, `plan-v2/v1-completed-handoff.md`, `contracts/api_contract.md`, `plan-v2/plan.md` và `plan-v2/TASK_BOARD.md` trước khi code.
2. Chỉ thực hiện các task mang quyền sở hữu của mình (`T02/T03/T04/T10/T13/T14` cho `agent-1`; `T07/T08/T11/T15` cho `agent-2`; `T01/T05/T06/T09/T12/T16/T17` cho `agent-3`).
3. Không tự ý mở rộng sang phạm vi Sau MVP (đa dạng mẫu/lớp hiếm, hiệu chỉnh xác suất, fine-tune YOLO tự động, CVAT REST tự động, tối ưu routing/Memory).
4. Mọi đề xuất sửa `contracts/` hoặc file thuộc agent khác phải lập **Change Request (CR)** gửi `agent-3` duyệt trước khi sửa.
5. Phát hiện lỗi ở module của agent khác → lập **Bug Handoff** kèm bước tái hiện & log thật, không tự ý sửa chéo.
6. Bị chặn dependency/dữ liệu → chuyển ngay trạng thái sang `BLOCKED`, ghi rõ lý do trong báo cáo ngày và báo `agent-3`.
7. Mọi thay đổi API/DB phải cập nhật đồng bộ trong `contracts/api_contract.md` + `contracts/active_learning_contract.md` + `plan-v2/plan.md`.
8. Không âm thầm bỏ qua task, không ẩn lỗi, không thay đổi công thức heuristic/ngưỡng gate mà chưa chốt ở `T01`/CR.
9. Không bao giờ tự bịa số liệu benchmark `yield@B`, `recall@B`, thời gian review hay giả vờ vượt gate học lại khi thiếu feedback thật — dùng fixture test có ghi nhãn rõ hoặc ghi `"Chưa kiểm tra"` / `"N/A"`.
10. Mọi bằng chứng kiểm thử và thay đổi đều phải lưu dấu vết đầy đủ trong `plan-v2/report/YYYY-MM-DD/`.

### 4.2. Mẫu Change Request (CR) & Bug Handoff
```markdown
# Change Request
- **CR ID:** CR-YYYYMMDD-XX
- **Người đề xuất:** `agent-[1/2/3]` | **Task:** `[T??]`
- **File / Contract cần sửa:** `<đường dẫn>` (Chủ sở hữu: `agent-[X]`)
- **Nội dung đề xuất & Lý do kỹ thuật:** <chi tiết>
- **Ảnh hưởng tới agent khác:** <module/file>
- **Trạng thái:** PENDING / APPROVED / REJECTED (`agent-3` xác nhận)

# Bug Handoff
- **BUG ID:** BUG-YYYYMMDD-XX | **Mức độ:** P0 / P1 / P2
- **Phát hiện bởi:** `agent-[X]` → **Chuyển cho:** `agent-[Y]`
- **Bước tái hiện & Log thực tế:** <lệnh + output thật>
- **Kỳ vọng theo docs2/ & contracts/:** <chi tiết>
```

---

## 5. QUY TẮC GIT, WORKTREE VÀ BÀN GIAO CODE

1. **Bắt buộc làm việc trên nhánh riêng (tách từ `main` sau mốc `T01`):**
   - `agent-1` (AI): `feature/agent-1-al-<task-id>-<slug>`
   - `agent-2` (FE): `feature/agent-2-al-<task-id>-<slug>`
   - `agent-3` (BE/IO): `feature/agent-3-al-<task-id>-<slug>`
2. **Quy ước Commit:** `<type>(<scope>): [<TaskID>] <mô tả ngắn gọn>` (ví dụ: `feat(ai): [T03] implement v0 heuristic risk scorer and reasons`).
3. **Kiểm tra trước mỗi commit:**
   ```powershell
   git status
   git diff --name-only --cached
   ```
   Xác minh 100% file staged nằm trong quyền sở hữu, không đụng `docs/`, `docs2/`, `source-tool/`, và không commit weights nặng (`*.pt`), `.env`, `node_modules/`, `.venv/` hay dữ liệu thô.
4. **Không tự ý merge vào `main` khi chưa qua kiểm thử và chưa được Integration Owner (`agent-3`) duyệt.**
5. **Cấm `git push --force` trên `main` và `develop`.**

---

## 6. QUY TRÌNH KIỂM THỬ, DEFINITION OF DONE & ZERO FABRICATION

### 6.1. 6 Trạng thái chuẩn của Task
`TODO` | `IN_PROGRESS` | `BLOCKED` | `REVIEW` | `TESTING` | `DONE`

### 6.2. 9 Điều kiện bắt buộc trước khi đánh dấu `DONE`
1. Hoàn thành đủ chức năng đúng mô tả trong `docs2/`, `plan-v2/plan.md` và `contracts/`.
2. Rà soát đủ trường hợp biên (`B=0`, `B=1`, `N<B`, ảnh rỗng, thiếu dữ liệu, `409` stale version, `422` lỗi box, retry worker, gate thiếu dữ liệu, rollback).
3. Chạy đầy đủ kiểm thử đơn vị / tích hợp / UI tương ứng.
4. Xử lý triệt để các lỗi phát sinh.
5. Đánh giá ảnh hưởng sang các module khác.
6. **Xác nhận không gây regression cho tính năng v1** (`24/24` test FE cũ, `tests/ai`, API v1 26 routes).
7. Chạy lint, type-check (`vue-tsc`) và build (khi phân hệ hỗ trợ) đạt `exit 0`.
8. Self-review toàn bộ `git diff` trước khi bàn giao.
9. Ghi rõ lệnh thực thi, output thực tế và bằng chứng vào `plan-v2/report/YYYY-MM-DD/agent-X.md`.

### 6.3. Quy định trung thực về kiểm thử (Zero Fabrication Rule)
- Chưa chạy test → bắt buộc ghi **`CHƯA TEST`** / **`Chưa kiểm tra`**.
- Test lỗi → ghi **`FAILED`** kèm log lỗi, nguyên nhân và hướng xử lý.
- **Tuyệt đối không báo PASS nếu chưa thực sự chạy lệnh; không coi fixture/mock là kết quả nghiệm thu thực tế với dữ liệu thật.**

---

## 7. QUY ĐỊNH BÁO CÁO HẰNG NGÀY & XỬ LÝ XUNG ĐỘT

- Mỗi ngày làm việc v2 tạo thư mục `plan-v2/report/YYYY-MM-DD/` (không ghi đè ngày cũ và không chạm vào `plan-v1/report/` của bản v1):
  - `agent-1` → `plan-v2/report/YYYY-MM-DD/agent-1.md`
  - `agent-2` → `plan-v2/report/YYYY-MM-DD/agent-2.md`
  - `agent-3` → `plan-v2/report/YYYY-MM-DD/agent-3.md` + `plan-v2/report/YYYY-MM-DD/daily-summary.md`
- Tuân thủ đủ 5 mục **A, B, C, D, E** của `plan-v2/report/templates/agent-report-template.md` (xác nhận đã đọc `docs/`, `docs2/` và `plan-v2/v1-completed-handoff.md` ở mục A; trả lời đủ 9 câu kiểm thử ở mục E).
- Khi có xung đột merge/schema/tích hợp, `agent-3` (Integration Owner) áp dụng quy trình 6 bước: *(1) Xác định nguyên nhân → (2) Xác định phạm vi ảnh hưởng → (3) Chỉ định agent sở hữu sửa → (4) Thống nhất phương án qua CR nếu đụng contract → (5) Chạy lại toàn bộ test/lint/build liên quan → (6) Ghi dấu vết vào `daily-summary.md`*.
