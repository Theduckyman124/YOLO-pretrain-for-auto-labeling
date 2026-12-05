# AGENT_RULES.MD — QUY ĐỊNH BẮT BUỘC CHO 3 AI AGENT

> Áp dụng cho toàn bộ thành viên và AI Agent tham gia dự án **M24: Memory-Augmented Agentic AI for Self-Correcting Object Detection Annotation**.
> Tài liệu này thống nhất tuyệt đối với `plan.md` và `TASK_BOARD.md`.

> [!IMPORTANT]
> **QUY ĐỊNH #0 — BẮT BUỘC ĐỌC THƯ MỤC `docs/` TRƯỚC KHI CODE**
> Trước khi viết bất kỳ dòng code nào, cả 3 agent (`agent-1`, `agent-2`, `agent-3`) **BẮT BUỘC** phải đọc kỹ 2 tài liệu gốc trong `docs/` để bám sát 100% luồng nghiệp vụ 6 bước, 7 thực thể DB, 4 cờ rủi ro Critic, vòng lặp CVAT COCO và tiêu chí nghiệm thu:
> - `docs/M24 - MVP.docx` *(CHỈ ĐỌC — READ-ONLY)*
> - `docs/M24_MVP_2_ngay_BE_FE.xlsx` *(CHỈ ĐỌC — READ-ONLY)*
> - `plan.md`, `AGENT_RULES.md`, `TASK_BOARD.md`
>
> **Cấm tuyệt đối** việc sửa, ghi đè, di chuyển hoặc xóa 2 file đặc tả nguồn trong `docs/`.

---

## 1. PHẠM VI TRÁCH NHIỆM & INTEGRATION OWNER

| Agent | Vai trò chính thức | Phạm vi chức năng chính | Integration Owner? |
|---|---|---|---|
| **`agent-1`** *(AI Developer 1)* | **AI Engineer** | AI Engine (`ai_engine/`: YOLO `v0`, Critic 4 cờ `SMALL_DENSE`/`MISSING_SUSPECTED`/`AMBIGUOUS`/`LOW_RISK`, SAHI/DINO Adapters, Merge/Diff, Matching/Precision/Recall/F1/New-FP/`edit_rate` & Calibration), BDD100K Dataset Prep & Fine-Tune (`training/`), QA/CVAT Fixtures & Auto-E2E / 1.000-Image Batch Harness (`tests/fixtures/`, `tests/ai/`, `tests/e2e/`) | Không |
| **`agent-2`** *(AI Developer 2)* | **Frontend Dev** | Frontend Web App tối giản (`frontend/`: **Vue.js 3 / TypeScript / Vite**, API Client/Mock, Upload & Job Polling, Annotation Inspector Before/After `v0`/`v1`/`VERIFIED`, Review Queue & Box Editor, CVAT COCO Export/`import-review` UI, Trace/`MemoryStat`/Metrics Tables), UI Tests & Demo/CVAT Guide | Không |
| **`agent-3`** *(AI Developer 3)* | **Backend Dev** | Backend Core (FastAPI, SQLite 7 thực thể chuẩn, Upload BDD100K/ZIP-Safe, Async Job Worker `max_actions`/`budget_ms`, State Machine 6 bước, Orchestrator + Audit `LOW_RISK` theo `seed`, `MemoryStat`, `ReviewEvent`/Idempotency, CVAT COCO Export & `import-review`, Metrics API), Shared Contracts (`contracts/`) & Đóng gói bàn giao đội Test | **CÓ — Integration Owner** |

**Vai trò đặc biệt của Integration Owner (`agent-3` — Backend Dev):**
- Sở hữu và bảo vệ tính nhất quán của `contracts/` (`api_contract.md`, `class_map.json` BDD100K, `ai_interface.py`, `json_schemas/`).
- Duyệt mọi **Change Request** liên quan tới contract/schema hoặc file dùng chung.
- Kiểm tra tính tương thích, chạy build/test tổng thể và điều phối merge tại 5 mốc `M0`, `IC1`, `IC2`, `IC3`, `IC4`.
- Điều phối xử lý mọi xung đột code và tổng hợp `report/YYYY-MM-DD/daily-summary.md` cuối mỗi ngày.

---

## 2. MA TRẬN PHÂN QUYỀN CHỈNH SỬA FILE

| Agent | Đường dẫn ĐƯỢC PHÉP tạo / sửa / xóa | Đường dẫn TUYỆT ĐỐI KHÔNG tự ý sửa |
|---|---|---|
| **`agent-1`**<br>*(AI Engineer)* | `ai_engine/**`, `training/**`, `tests/ai/**`, `tests/fixtures/**`, `tests/e2e/**`, `docs/ai_benchmark.md`, `report/YYYY-MM-DD/agent-1.md` | `docs/M24 - MVP.docx`, `docs/M24_MVP_2_ngay_BE_FE.xlsx` *(READ-ONLY)*, `contracts/**`, `backend/**`, `tests/backend/**`, `scripts/**`, `frontend/**`, `tests/frontend/**`, `docs/demo_script.md`, `plan.md`, `AGENT_RULES.md`, `TASK_BOARD.md`, `README.md`, `.gitignore`, `docs/known_limitations.md`, `report/YYYY-MM-DD/agent-2.md`, `agent-3.md`, `daily-summary.md` |
| **`agent-2`**<br>*(Frontend Dev)* | `frontend/**`, `tests/frontend/**`, `docs/demo_script.md`, `report/YYYY-MM-DD/agent-2.md` | `docs/M24 - MVP.docx`, `docs/M24_MVP_2_ngay_BE_FE.xlsx` *(READ-ONLY)*, `contracts/**`, `backend/**`, `tests/backend/**`, `scripts/**`, `ai_engine/**`, `training/**`, `tests/ai/**`, `tests/fixtures/**`, `tests/e2e/**`, `docs/ai_benchmark.md`, `plan.md`, `AGENT_RULES.md`, `TASK_BOARD.md`, `README.md`, `.gitignore`, `docs/known_limitations.md`, `report/YYYY-MM-DD/agent-1.md`, `agent-3.md`, `daily-summary.md` |
| **`agent-3`**<br>*(Backend Dev & **Integration Owner**)* | `contracts/**`, `backend/**`, `tests/backend/**`, `scripts/**`, `README.md`, `.gitignore`, `plan.md`, `AGENT_RULES.md`, `TASK_BOARD.md`, `docs/known_limitations.md`, `report/README.md`, `report/templates/**`, `report/YYYY-MM-DD/agent-3.md`, `report/YYYY-MM-DD/daily-summary.md` | `docs/M24 - MVP.docx`, `docs/M24_MVP_2_ngay_BE_FE.xlsx` *(READ-ONLY)*, `ai_engine/**`, `training/**`, `tests/ai/**`, `tests/fixtures/**`, `tests/e2e/**`, `docs/ai_benchmark.md`, `frontend/**`, `tests/frontend/**`, `docs/demo_script.md`, `report/YYYY-MM-DD/agent-1.md`, `agent-2.md` |

**Quy tắc cứng về file:**
1. **Không bao giờ để 2 agent cùng tự ý sửa một file.**
2. **Không tự ý ghi đè, xóa hoặc sửa đổi code do agent khác viết.**
3. **Không tự ý thay đổi API contract, cấu trúc SQLite, `class_map.json` hoặc `ai_interface.py`** sau mốc `M0` nếu chưa qua Change Request được `agent-3` (Integration Owner) duyệt.
4. **Tách riêng file dependency manifest:** `agent-1` dùng `ai_engine/requirements.txt`, `agent-2` dùng `frontend/package.json`, `agent-3` dùng `backend/requirements.txt`.

---

## 3. QUY TRÌNH PHỐI HỢP, CHANGE REQUEST & BUG HANDOFF

### 3.1. 10 Quy định giám sát bắt buộc
1. Đọc kỹ `docs/M24 - MVP.docx`, `docs/M24_MVP_2_ngay_BE_FE.xlsx`, `plan.md` và `TASK_BOARD.md` trước khi bắt đầu code.
2. Chỉ thực hiện các task mang tiền tố vai trò của mình (`A1-xx` cho `agent-1`, `A2-xx` cho `agent-2`, `A3-xx` cho `agent-3`).
3. Không tự ý mở rộng phạm vi (scope creep) ngoài MVP (D1–D2 MVP lõi & D3 bàn giao đội Test 1.000 ảnh BDD100K).
4. Nếu cần thay đổi file thuộc agent khác hoặc cần sửa `contracts/`, bắt buộc gửi **Change Request** cho agent sở hữu và chờ xác nhận.
5. Nếu phát hiện lỗi nằm ở module của agent khác, không tự ý sửa sang file của họ — tạo **Bug Handoff** rõ bước tái hiện và chuyển cho agent sở hữu.
6. Nếu gặp dependency chưa hoàn thành khiến không thể đi tiếp, chuyển ngay trạng thái task sang `BLOCKED`, ghi rõ nguyên nhân trong báo cáo ngày và báo Integration Owner (`agent-3`).
7. Mọi thay đổi kiến trúc hoặc API contract phải được thống nhất trước khi code và cập nhật lại trong `contracts/` + `plan.md`.
8. Nếu phát sinh task mới ngoài danh sách 23 task ban đầu, Integration Owner (`agent-3`) phải cập nhật vào `plan.md` và `TASK_BOARD.md` trước khi thực hiện.
9. Không âm thầm bỏ qua task, không ẩn lỗi, không tự ý đổi phương án đã chốt (ví dụ: không giả lập output Grounding DINO khi bị OOM).
10. Mọi thay đổi quan trọng, blocker và bằng chứng kiểm thử phải có dấu vết đầy đủ trong báo cáo hằng ngày `report/YYYY-MM-DD/`.

### 3.2. Mẫu yêu cầu thay đổi file / contract (Change Request — CR)
```markdown
- **CR ID:** CR-YYYYMMDD-XX
- **Người đề xuất:** `agent-[1/2/3]` | **Task liên quan:** `[A?-??]`
- **File / Contract cần sửa:** `<đường dẫn file>` (Chủ sở hữu: `agent-[X]`)
- **Nội dung thay đổi đề xuất:** <mô tả chính xác trường/endpoint/hàm cần thêm hoặc sửa>
- **Lý do kỹ thuật:** <tại sao bắt buộc phải đổi>
- **Ảnh hưởng tới các agent khác:** <liệt kê module/file bị tác động>
- **Trạng thái:** PENDING / APPROVED / REJECTED (`agent-3` Integration Owner xác nhận)
```

### 3.3. Mẫu chuyển lỗi liên module (Bug Handoff)
```markdown
- **BUG ID:** BUG-YYYYMMDD-XX
- **Phát hiện bởi:** `agent-[X]` | **Chuyển cho chủ sở hữu:** `agent-[Y]`
- **Mức độ:** P0 (Blocker) / P1 / P2
- **Bước tái hiện / Lệnh chạy:** `<lệnh hoặc request cụ thể>`
- **Kết quả thực tế (log/status code):** `<dán log thật>`
- **Kết quả kỳ vọng (theo contracts/ & docs/):** `<mô tả theo contract>`
```

---

## 4. QUY TẮC GIT, WORKTREE VÀ BÀN GIAO CODE

1. **Bắt buộc làm việc trên nhánh riêng** (ưu tiên tách bằng `git worktree` như hướng dẫn trong `plan.md` Mục 6.2):
   - `agent-1` (AI): `feature/agent-1-<task-id>-<slug>`
   - `agent-2` (FE): `feature/agent-2-<task-id>-<slug>`
   - `agent-3` (BE/IO): `feature/agent-3-<task-id>-<slug>`
2. **Quy ước Commit:** `<type>(<scope>): [<TaskID>] <mô tả ngắn gọn>` (ví dụ: `feat(ai): [A1-04] implement 4-bucket critic and merge diff`).
3. **Kiểm tra trước mỗi commit:**
   ```powershell
   git status
   git diff --name-only --cached
   ```
   Xác minh 100% file đã stage nằm trong quyền chỉnh sửa của mình, không sửa 2 file gốc trong `docs/`, và không commit weights nặng (`*.pt`), database chạy thử (`*.db`), dataset raw hay `node_modules/`.
4. **Không tự ý merge vào `develop` hoặc `main` khi chưa qua kiểm thử và chưa được Integration Owner (`agent-3`) duyệt.**
5. **Cấm `git push --force` trên `main` và `develop`.**

---

## 5. QUY TRÌNH KIỂM THỬ & DEFINITION OF DONE (DoD)

### 5.1. 6 Trạng thái chuẩn của Task
| Trạng thái | Ý nghĩa bắt buộc |
|---|---|
| `TODO` | Chưa bắt đầu thực hiện |
| `IN_PROGRESS` | Đang triển khai code / tài liệu |
| `BLOCKED` | Đang bị chặn bởi dependency, lỗi kỹ thuật hoặc thiếu dữ liệu đầu vào (bắt buộc nêu rõ nguyên nhân) |
| `REVIEW` | Đã hoàn thành code và self-review, đang chờ Integration Owner (`agent-3`) kiểm tra / review PR |
| `TESTING` | Đang chạy test (unit / integration / UI / E2E) để xác minh tiêu chí nghiệm thu |
| `DONE` | Đạt **100% cả 9 điều kiện DoD** và có bằng chứng kiểm thử thật |

### 5.2. 9 Điều kiện bắt buộc trước khi đánh dấu `DONE`
1. Hoàn thành đầy đủ chức năng đúng mô tả trong `plan.md`, `contracts/` và `docs/`.
2. Đã rà soát lại logic xử lý và các trường hợp biên/ngoại lệ.
3. Đã thực thi các bài kiểm thử phù hợp với task.
4. Đã kiểm tra và xử lý các lỗi phát sinh.
5. Đã đánh giá ảnh hưởng đến các module liên quan.
6. Đã kiểm tra code mới không gây lỗi (regression) cho chức năng cũ.
7. Đã chạy kiểm tra build, lint và type-check (khi phân hệ hỗ trợ).
8. Đã thực hiện self-review toàn bộ `git diff` trước khi bàn giao.
9. Đã ghi nhận lệnh chạy, kết quả kiểm thử và bằng chứng thực tế vào báo cáo ngày.

### 5.3. Quy định trung thực về kiểm thử (Zero Fabrication Rule)
- Nếu chưa chạy test: bắt buộc ghi **`CHƯA TEST`**.
- Nếu test thất bại: bắt buộc ghi **`FAILED`** kèm log lỗi, nguyên nhân dự kiến và kế hoạch khắc phục.
- **Tuyệt đối không báo PASS nếu chưa thực sự chạy lệnh test.**
- **Tuyệt đối không nghiệm thu dữ liệu mock là tính năng hoàn tất.**

---

## 6. QUY ĐỊNH BÁO CÁO HẰNG NGÀY BẮT BUỘC

- Mỗi ngày làm việc tạo 1 thư mục theo ngày thực tế: `report/YYYY-MM-DD/`. **Không ghi đè lịch sử ngày trước.**
- Quyền ghi báo cáo:
  - `agent-1` (AI Engineer) → `report/YYYY-MM-DD/agent-1.md`
  - `agent-2` (Frontend Dev) → `report/YYYY-MM-DD/agent-2.md`
  - `agent-3` (Backend Dev / Integration Owner) → `report/YYYY-MM-DD/agent-3.md` & `report/YYYY-MM-DD/daily-summary.md`
- Nội dung báo cáo phải tuân thủ đầy đủ 5 phần **A, B, C, D, E** trong `report/templates/agent-report-template.md` (đặc biệt xác nhận đã đọc `docs/` ở mục A và trả lời đủ 9 câu hỏi kiểm thử ở mục E).
- Cuối ngày, **`agent-3` (Integration Owner)** tổng hợp vào `report/YYYY-MM-DD/daily-summary.md`. Nếu agent nào chưa nộp báo cáo, ghi nguyên văn **`Chưa nhận được báo cáo`**, tuyệt đối không tự suy đoán tiến độ.

---

## 7. QUY TRÌNH XỬ LÝ XUNG ĐỘT (CONFLICT RESOLUTION)

Khi xảy ra merge conflict, xung đột schema, hoặc lỗi tích hợp giữa 2 phân hệ, **`agent-3` (Integration Owner)** thực hiện đủ **6 bước bắt buộc**:
1. **Xác định nguyên nhân:** Kiểm tra commit/diff gây xung đột hoặc sai lệch contract/luồng `docs/`.
2. **Xác định phạm vi ảnh hưởng:** Liệt kê chính xác các file, module và task bị ảnh hưởng.
3. **Chỉ định agent chịu trách nhiệm xử lý:** Giao cho agent sở hữu file/module tương ứng theo Bảng phân quyền (Mục 2); nếu liên quan `contracts/`, `agent-3` trực tiếp chốt và cập nhật `contracts/` trước rồi `agent-1`/`agent-2` đồng bộ phần của mình.
4. **Đề xuất và thống nhất phương án xử lý:** Ghi rõ phương án sửa (giữ contract hay tạo Change Request), tránh vá tạm gây vỡ luồng khác.
5. **Kiểm tra lại sau khi xử lý:** Chạy lại build, lint/type-check và bài test của cả các module liên quan sau khi xử lý.
6. **Ghi nhận dấu vết:** Cập nhật nguyên nhân, cách giải quyết và kết quả test vào `report/YYYY-MM-DD/daily-summary.md` (và cập nhật `plan.md` / `TASK_BOARD.md` nếu có thay đổi kế hoạch).
