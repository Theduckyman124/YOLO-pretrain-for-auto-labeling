# BÁO CÁO CÔNG VIỆC HẰNG NGÀY — `agent-1` (AI ENGINEER — D1)

## A. Thông tin chung
- **Ngày báo cáo:** `2026-12-05`
- **Tên Agent & Vai trò:** `agent-1` *(AI Developer 1 — AI Engineer: YOLO Training, AI Engine, Critic/Repair, Evaluation & QA/E2E Test Harness)*
- **Đã đọc đầy đủ tài liệu trong `docs/` (`docs/M24 - MVP.docx`, `docs/M24_MVP_2_ngay_BE_FE.xlsx`) và `plan.md` trước khi code:** `[ ] Đã đọc` *(bắt buộc đánh dấu trước khi bắt đầu code)*
- **Branch / Worktree đang làm việc:** Chưa tách *(chờ commit M0 của `agent-3` để tạo `feature/agent-1-d1`)*
- **Task ID đang phụ trách hôm nay (D1):** `A1-01` *(ưu tiên đầu)*, `A1-02`, `A1-03` *(M24: `AI02`, `AI01`, `AI03`, `BA02`, `QA01`)*
- **Trạng thái công việc hiện tại:** `TODO` *(Khởi tạo form đầu ngày D1 — chưa bắt đầu triển khai code)*

---

## B. Những việc đã hoàn thành
- **Công việc đã thực hiện:**
  - Chưa triển khai code (đang chờ chốt M0 `contracts/ai_interface.py` và `contracts/class_map.json` từ `agent-3`).
- **Danh sách file đã tạo / chỉnh sửa:**
  - Chưa có.
- **Chức năng đã bổ sung / thay đổi:**
  - Chưa có.
- **Kết quả thực tế đạt được:**
  - Đã ghi nhận giới hạn GPU cục bộ (`NVIDIA GeForce MX150 2048 MiB VRAM`) và phương án giảm thiểu rủi ro `R01`, `R02`, `R05`, `R09`, `R10`.

---

## C. Những việc chưa hoàn thành
- **Task chưa hoàn thành:** `A1-01` (0%), `A1-02` (0%), `A1-03` (0%).
- **Đang vướng ở đâu:** Chờ hoàn thành M0 (`A3-00`), đường dẫn bộ 1.000 ảnh BDD100K + GT và xác nhận hạ tầng GPU cho fine-tune YOLO.
- **Nguyên nhân chưa hoàn thành:** Đang ở giai đoạn khởi tạo kế hoạch, chưa vào pha code.
- **Có phụ thuộc vào agent khác hay không:** Có — phụ thuộc `A3-00` (`agent-3` khóa `contracts/ai_interface.py` và `contracts/class_map.json`).

---

## D. Kế hoạch tiếp theo
- **Công việc cần thực hiện:**
  1. Đọc kỹ `docs/M24 - MVP.docx` & `docs/M24_MVP_2_ngay_BE_FE.xlsx`, phối hợp với `agent-3` chốt `contracts/ai_interface.py` (4 cờ `SMALL_DENSE`/`MISSING_SUSPECTED`/`AMBIGUOUS`/`LOW_RISK`) và `contracts/class_map.json` BDD100K tại M0.
  2. Triển khai ngay **`A1-01`** (`YOLODetector` sinh `v0` + smoke test pretrained) để mở khóa `A3-03` cho `agent-3`.
  3. Triển khai **`A1-02`** (kiểm tra 1.000 ảnh BDD100K/GT, split theo nguồn chống leakage, `manifest.json`, `data.yaml`).
  4. Triển khai **`A1-03`** (khởi chạy fine-tune YOLO + xây bộ `tests/fixtures/` & file CVAT COCO mẫu cho `QA01`/`QA02`/demo ≥30 ảnh).
- **Task ưu tiên hàng đầu:** `A1-01` (nhằm không block `agent-3` ở `A3-03`).
- **Cần agent khác hỗ trợ những gì:**
  - `agent-3` chốt sớm `A3-00` và tạo worktree.
  - Chủ dự án xác nhận đường dẫn 1.000 ảnh BDD100K và hạ tầng GPU (cloud/Colab hay máy cục bộ MX150 2GB).
- **Nguy cơ ảnh hưởng tiến độ:** GPU local chỉ có 2 GB VRAM (`R10`) có thể khiến fine-tune YOLO chậm/OOM và Grounding DINO phải chạy fallback `unavailable` (`R01`, `R02`).

---

## E. Báo cáo kiểm thử (Bắt buộc — Không tự tạo kết quả)

1. **Đã kiểm tra code (self-review `git diff`) chưa?** `CHƯA TEST` — Chưa bắt đầu triển khai code.
2. **Đã chạy unit test chưa?** `CHƯA TEST` — Chưa có mã nguồn trong `ai_engine/`, `training/`, `tests/ai/`.
3. **Đã chạy integration test chưa?** `CHƯA TEST` — Chưa đến mốc `IC1`.
4. **Đã chạy build chưa?** `CHƯA TEST` — Chưa cài `ai_engine/requirements.txt`.
5. **Đã chạy lint và type-check chưa?** `CHƯA TEST` — Chưa có mã nguồn.
6. **Kết quả chi tiết từng bài test:**
   | Loại test | Lệnh thực thi | Kết quả (`CHƯA TEST`/`PASSED`/`FAILED`) | Bằng chứng / Output tóm tắt |
   |---|---|---|---|
   | Unit & Smoke test (`tests/ai`) | *(chưa chạy)* | `CHƯA TEST` | Chưa có mã nguồn |
   | Contract fixture test | *(chưa chạy)* | `CHƯA TEST` | Chưa có fixtures |
   | E2E test (`tests/e2e`) | *(chưa chạy)* | `CHƯA TEST` | Kế hoạch D2 (`A1-07`) & D3 (`A1-08`) |
7. **Có lỗi nào phát sinh không?** Chưa chạy kiểm thử nên chưa xác định lỗi.
8. **Những phần nào chưa được kiểm thử?** Toàn bộ `A1-01`, `A1-02`, `A1-03`.
9. **Có đảm bảo code không ảnh hưởng đến chức năng cũ (regression) không?** Chưa kiểm chứng regression (repo chưa có source code).
