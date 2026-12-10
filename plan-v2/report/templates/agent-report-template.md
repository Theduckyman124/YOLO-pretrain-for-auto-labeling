# BÁO CÁO CÔNG VIỆC HẰNG NGÀY — `agent-[1 / 2 / 3]`

## A. Thông tin chung
- **Ngày báo cáo:** `YYYY-MM-DD` *(Ngày làm việc v2: `D1`–`D12`)*
- **Tên Agent & Vai trò:** `agent-[1/2/3]` — *(`agent-1`: AI Engineer | `agent-2`: Frontend Dev — Vue.js 3 + TypeScript | `agent-3`: Backend Dev & Integration Owner — FastAPI + PostgreSQL 16)*
- **Đã đọc đầy đủ tài liệu bắt buộc trước khi code** (`docs/`, `docs2/M24_Active_Learning_Dac_ta.docx`, `docs2/M24_Active_Learning_Phan_cong.xlsx`, `plan-v2/v1-completed-handoff.md`, `contracts/`, `plan-v2/plan.md`, `plan-v2/AGENT_RULES.md`, `plan-v2/TASK_BOARD.md`): `[ ] Đã đọc` / `[ ] Chưa đọc`
- **Branch / Worktree đang làm việc:** `feature/agent-X-al-...`
- **Task ID đang phụ trách hôm nay:** `[T??, T??]`
- **Trạng thái công việc hiện tại:** `TODO` / `IN_PROGRESS` / `BLOCKED` / `REVIEW` / `TESTING` / `DONE`

---

## B. Những việc đã hoàn thành
- **Công việc đã thực hiện:**
  - *(Liệt kê cụ thể theo từng Task ID `T01`–`T17`, không ghi chung chung)*
- **Danh sách file đã tạo / chỉnh sửa** *(xác nhận 100% thuộc quyền sở hữu theo `plan-v2/AGENT_RULES.md`; không sửa `docs/`, `docs2/`, thư mục `plan-v1/` của bản v1 và không đụng vào `source-tool/`)*:
  - `<path/to/file>`
- **Chức năng đã bổ sung / thay đổi:**
  - *(Mô tả cụ thể hành vi, endpoint, interface hoặc component)*
- **Kết quả thực tế đạt được:**
  - *(Ghi kết quả đo kiểm được thực tế, commit hash nếu có)*

---

## C. Những việc chưa hoàn thành
- **Task chưa hoàn thành:**
  - *(Ghi Task ID và % hoàn thành ước tính; ghi "Không có" nếu đã hoàn tất toàn bộ kế hoạch ngày)*
- **Đang vướng ở đâu:**
  - *(Mô tả điểm nghẽn cụ thể)*
- **Nguyên nhân chưa hoàn thành:**
  - *(Nêu rõ nguyên nhân kỹ thuật / dữ liệu / thời gian)*
- **Có phụ thuộc vào agent khác hay không:**
  - *(Nếu có, ghi rõ phụ thuộc agent nào, Task ID nào và đã thông báo chưa)*

---

## D. Kế hoạch tiếp theo
- **Công việc cần thực hiện ngày tiếp theo:**
  - *(Liệt kê theo thứ tự thực hiện)*
- **Task ưu tiên hàng đầu:**
  - *(Task ID ưu tiên nhất)*
- **Cần agent khác hỗ trợ những gì (Change Request / Bug Handoff nếu có):**
  - *(Ghi rõ yêu cầu hoặc "Không có")*
- **Nguy cơ ảnh hưởng tiến độ:**
  - *(Nêu rõ rủi ro phát sinh và đề xuất xử lý)*

---

## E. Báo cáo kiểm thử (Bắt buộc — Không tự tạo kết quả)

> Quy ước: Chưa chạy ghi **`CHƯA TEST`**; lỗi ghi **`FAILED`**; chỉ ghi **`PASSED`** khi đã chạy lệnh thực tế và có bằng chứng kèm theo.

1. **Đã kiểm tra code (self-review `git diff`) chưa?** `CHƯA TEST` / `ĐÃ KIỂM TRA` — *(Ghi chú chi tiết)*
2. **Đã chạy unit test chưa?** `CHƯA TEST` / `PASSED` / `FAILED` — *(Lệnh chạy & tóm tắt output)*
3. **Đã chạy integration test chưa?** `CHƯA TEST` / `PASSED` / `FAILED` / `N/A` — *(Lệnh chạy & tóm tắt output)*
4. **Đã chạy build chưa?** `CHƯA TEST` / `PASSED` / `FAILED` / `N/A` — *(Lệnh chạy & tóm tắt output)*
5. **Đã chạy lint và type-check chưa?** `CHƯA TEST` / `PASSED` / `FAILED` / `N/A` — *(Lệnh chạy & tóm tắt output)*
6. **Kết quả chi tiết từng bài test:**
   | Loại test | Lệnh thực thi | Kết quả (`CHƯA TEST`/`PASSED`/`FAILED`) | Bằng chứng / Output tóm tắt |
   |---|---|---|---|
   | Unit test | `...` | `CHƯA TEST` | — |
   | Integration / E2E | `...` | `CHƯA TEST` | — |
   | Lint / Type-check / Build | `...` | `CHƯA TEST` | — |
7. **Có lỗi nào phát sinh không?**
   - *(Nếu có: mô tả lỗi, trích log thật, nguyên nhân dự kiến và phương án xử lý. Nếu chưa chạy test, ghi "Chưa chạy kiểm thử nên chưa xác định lỗi".)*
8. **Những phần nào chưa được kiểm thử?**
   - *(Liệt kê rõ mọi phần chưa chạy test)*
9. **Có đảm bảo code không ảnh hưởng đến chức năng cũ (regression) không?**
   - *(Ghi rõ cơ sở kiểm chứng thực tế; nếu chưa chạy regression test, ghi rõ "Chưa kiểm chứng regression")*
