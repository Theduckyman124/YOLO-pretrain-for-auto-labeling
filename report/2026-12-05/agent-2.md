# BÁO CÁO CÔNG VIỆC HẰNG NGÀY — `agent-2` (FRONTEND DEV — D1)

## A. Thông tin chung
- **Ngày báo cáo:** `2026-12-05`
- **Tên Agent & Vai trò:** `agent-2` *(AI Developer 2 — Frontend Dev: Vue.js 3/TypeScript Web App tối giản, Inspector, Review Queue & CVAT UI)*
- **Đã đọc đầy đủ tài liệu trong `docs/` (`docs/M24 - MVP.docx`, `docs/M24_MVP_2_ngay_BE_FE.xlsx`) và `plan.md` trước khi code:** `[ ] Đã đọc` *(bắt buộc đánh dấu trước khi bắt đầu code)*
- **Branch / Worktree đang làm việc:** Chưa tách *(chờ commit M0 của `agent-3` để tạo `feature/agent-2-d1`)*
- **Task ID đang phụ trách hôm nay (D1):** `A2-01`, `A2-02`, `A2-03` *(M24: `FE01`, `FE02`, `FE03`)*
- **Trạng thái công việc hiện tại:** `TODO` *(Khởi tạo form đầu ngày D1 — chưa bắt đầu triển khai code)*

---

## B. Những việc đã hoàn thành
- **Công việc đã thực hiện:**
  - Chưa triển khai code (đang chờ chốt M0 `contracts/api_contract.md` và `contracts/class_map.json` từ `agent-3`).
- **Danh sách file đã tạo / chỉnh sửa:**
  - Chưa có.
- **Chức năng đã bổ sung / thay đổi:**
  - Chưa có.
- **Kết quả thực tế đạt được:**
  - Môi trường `Node v22.18.0` và `npm 10.9.3` đã sẵn sàng cho khởi tạo Vite + Vue.js 3 + TypeScript ở `A2-01`.

---

## C. Những việc chưa hoàn thành
- **Task chưa hoàn thành:** `A2-01` (0%), `A2-02` (0%), `A2-03` (0%).
- **Đang vướng ở đâu:** Chờ hoàn thành M0 (`A3-00`) để khóa cấu trúc JSON API trước khi viết `frontend/src/types/api.ts` và mock client.
- **Nguyên nhân chưa hoàn thành:** Đang ở giai đoạn lập kế hoạch và thiết lập điều phối.
- **Có phụ thuộc vào agent khác hay không:** Có — phụ thuộc `A3-00` (`agent-3`) để khởi tạo; cuối D1 (`IC1`) sẽ nối API thật với `A3-02`/`A3-03` và đối chiếu schema box `v0` từ `A1-01` (`agent-1`).

---

## D. Kế hoạch tiếp theo
- **Công việc cần thực hiện:**
  1. Đọc kỹ `docs/M24 - MVP.docx` & `docs/M24_MVP_2_ngay_BE_FE.xlsx`, phối hợp chốt `contracts/api_contract.md` (gồm CVAT COCO & `import-review`) ở M0.
  2. Triển khai `A2-01` (Vue.js 3/TS/Vite tối giản, layout 4 tab, typed API client, mock fixture có banner `MOCK MODE`).
  3. Triển khai `A2-02` (Dataset upload BDD100K, tạo Job `max_actions`/`budget_ms`, polling progress, hiển thị lỗi ảnh hỏng/trùng).
  4. Triển khai `A2-03` (Annotation Inspector overlay box `xyxy` chuẩn tỷ lệ ảnh + toggle Before/After `v0`/`v1`/`VERIFIED`).
  5. Nối thử với FastAPI thật của `agent-3` tại mốc `IC1`.
- **Task ưu tiên hàng đầu:** `A2-01` (nền tảng cho `A2-02` và `A2-03`).
- **Cần agent khác hỗ trợ những gì:**
  - `agent-3` chốt sớm `A3-00` và bật CORS trên FastAPI ở `A3-01`.
  - `agent-1` cung cấp mẫu payload `DetectionResult` thật từ `A1-01` để đối chiếu hiển thị overlay tọa độ `xyxy`.
- **Nguy cơ ảnh hưởng tiến độ:** Nếu `contracts/api_contract.md` thay đổi sau D1 sẽ tốn công sửa type và component; cần khóa chặt ở M0.

---

## E. Báo cáo kiểm thử (Bắt buộc — Không tự tạo kết quả)

1. **Đã kiểm tra code (self-review `git diff`) chưa?** `CHƯA TEST` — Chưa bắt đầu triển khai code.
2. **Đã chạy unit test chưa?** `CHƯA TEST` — Chưa khởi tạo `frontend/` và `tests/frontend/`.
3. **Đã chạy integration test chưa?** `CHƯA TEST` — Chưa đến mốc `IC1`.
4. **Đã chạy build chưa?** `CHƯA TEST` — Chưa chạy `npm run build`.
5. **Đã chạy lint và type-check chưa?** `CHƯA TEST` — Chưa chạy `npm run lint` và `npx vue-tsc --noEmit`.
6. **Kết quả chi tiết từng bài test:**
   | Loại test | Lệnh thực thi | Kết quả (`CHƯA TEST`/`PASSED`/`FAILED`) | Bằng chứng / Output tóm tắt |
   |---|---|---|---|
   | Component / UI test (`tests/frontend` — Vitest + `@vue/test-utils`) | *(chưa chạy)* | `CHƯA TEST` | Chưa có mã nguồn |
   | Lint / Type-check (`eslint`, `vue-tsc`) | *(chưa chạy)* | `CHƯA TEST` | Chưa có mã nguồn |
   | Production build (`vite build`) | *(chưa chạy)* | `CHƯA TEST` | Chưa có mã nguồn |
7. **Có lỗi nào phát sinh không?** Chưa chạy kiểm thử nên chưa xác định lỗi.
8. **Những phần nào chưa được kiểm thử?** Toàn bộ `A2-01`, `A2-02`, `A2-03`.
9. **Có đảm bảo code không ảnh hưởng đến chức năng cũ (regression) không?** Chưa kiểm chứng regression (repo chưa có source code).
