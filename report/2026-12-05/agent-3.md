# BÁO CÁO CÔNG VIỆC HẰNG NGÀY — `agent-3` (BACKEND DEV & INTEGRATION OWNER — D1)

## A. Thông tin chung
- **Ngày báo cáo:** `2026-12-05`
- **Tên Agent & Vai trò:** `agent-3` *(AI Developer 3 — Backend Dev & **Integration Owner**: FastAPI, SQLite, Orchestration, MemoryStat, Review/CVAT COCO, Metrics & Contracts)*
- **Đã đọc đầy đủ tài liệu trong `docs/` (`docs/M24 - MVP.docx`, `docs/M24_MVP_2_ngay_BE_FE.xlsx`) và `plan.md` trước khi code:** `[ ] Đã đọc` *(bắt buộc đánh dấu trước khi bắt đầu code)*
- **Branch / Worktree đang làm việc:** `main` *(chưa tạo commit M0 và chưa tách `feature/agent-3-d1`)*
- **Task ID đang phụ trách hôm nay (D1):** `A3-00`, `A3-01`, `A3-02`, `A3-03` *(M24: `BA01`, `BE01`, `BE02`, `BE03`)*
- **Trạng thái công việc hiện tại:** `TODO` *(Khởi tạo form đầu ngày D1 — chưa bắt đầu triển khai code)*

---

## B. Những việc đã hoàn thành
- **Công việc đã thực hiện:**
  - Chưa triển khai code dự án (mới hoàn tất thiết lập kế hoạch điều phối `plan.md`, `AGENT_RULES.md`, `TASK_BOARD.md` và thư mục `report/`).
- **Danh sách file đã tạo / chỉnh sửa:**
  - Chưa có file source code nào được tạo.
- **Chức năng đã bổ sung / thay đổi:**
  - Chưa có.
- **Kết quả thực tế đạt được:**
  - Sẵn sàng chạy mốc **M0 (`A3-00`)** ngay sau khi chủ dự án xác nhận danh sách lớp BDD100K & đường dẫn dataset.

---

## C. Những việc chưa hoàn thành
- **Task chưa hoàn thành:** `A3-00` (0%), `A3-01` (0%), `A3-02` (0%), `A3-03` (0%).
- **Đang vướng ở đâu:** Chưa nhận xác nhận bộ `class_map` BDD100K thực tế, đường dẫn 1.000 ảnh BDD100K và lệnh bắt đầu code.
- **Nguyên nhân chưa hoàn thành:** Đang ở giai đoạn lập kế hoạch và thiết lập điều phối.
- **Có phụ thuộc vào agent khác hay không:** `A3-03` phụ thuộc đầu ra `YOLODetector` `v0` từ `A1-01` (`agent-1`).

---

## D. Kế hoạch tiếp theo
- **Công việc cần thực hiện:**
  1. Đọc kỹ `docs/M24 - MVP.docx` & `docs/M24_MVP_2_ngay_BE_FE.xlsx`; hoàn thành **`A3-00`** (initial commit trên `main`, khóa `contracts/` gồm `api_contract.md`, `class_map.json` BDD100K, `ai_interface.py` 4 cờ chuẩn, `json_schemas/` 7 thực thể DB, tách 3 worktree).
  2. Triển khai tuần tự `A3-01` (FastAPI + SQLite 7 bảng chuẩn) → `A3-02` (Upload BDD100K/ZIP-safe + Job 202 `max_actions`/`budget_ms` + Worker) → `A3-03` (State machine 6 bước + adapters + `v0` bất biến).
  3. Điều phối mốc tích hợp cuối D1 (`IC1`) và cập nhật `report/2026-12-05/daily-summary.md`.
- **Task ưu tiên hàng đầu:** `A3-00` (mở khóa song song cho `agent-1` và `agent-2`).
- **Cần agent khác hỗ trợ những gì:**
  - `agent-1` rà soát nhanh `contracts/ai_interface.py` ở M0 và bàn giao sớm `A1-01` (`YOLODetector`) trong giờ 2–4 của D1.
  - `agent-2` rà soát nhanh `contracts/api_contract.md` ở M0.
- **Nguy cơ ảnh hưởng tiến độ:** Tải Backend + Integration Owner căng (`R04`); giữ SQLite + async worker tối giản và khóa cứng contract tại M0.

---

## E. Báo cáo kiểm thử (Bắt buộc — Không tự tạo kết quả)

1. **Đã kiểm tra code (self-review `git diff`) chưa?** `CHƯA TEST` — Chưa bắt đầu triển khai code.
2. **Đã chạy unit test chưa?** `CHƯA TEST` — Chưa có mã nguồn và unit test trong `tests/backend/`.
3. **Đã chạy integration test chưa?** `CHƯA TEST` — Chưa đến mốc `IC1`.
4. **Đã chạy build chưa?** `CHƯA TEST` — Chưa khởi tạo phân hệ `backend/`.
5. **Đã chạy lint và type-check chưa?** `CHƯA TEST` — Chưa có file Python để kiểm tra.
6. **Kết quả chi tiết từng bài test:**
   | Loại test | Lệnh thực thi | Kết quả (`CHƯA TEST`/`PASSED`/`FAILED`) | Bằng chứng / Output tóm tắt |
   |---|---|---|---|
   | Unit test (`tests/backend`) | *(chưa chạy)* | `CHƯA TEST` | Chưa có mã nguồn |
   | Integration (`IC1`) | *(chưa chạy)* | `CHƯA TEST` | Chưa đến mốc tích hợp |
   | Lint / Syntax check | *(chưa chạy)* | `CHƯA TEST` | Chưa có mã nguồn |
7. **Có lỗi nào phát sinh không?** Chưa chạy kiểm thử nên chưa xác định lỗi.
8. **Những phần nào chưa được kiểm thử?** Toàn bộ `A3-00`, `A3-01`, `A3-02`, `A3-03`.
9. **Có đảm bảo code không ảnh hưởng đến chức năng cũ (regression) không?** Chưa kiểm chứng regression (repo chưa có source code).
