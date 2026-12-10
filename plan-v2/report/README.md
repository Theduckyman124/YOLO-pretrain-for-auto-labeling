# QUY ĐỊNH BÁO CÁO HẰNG NGÀY GIAI ĐOẠN v2 (`plan-v2/report/`)

Thư mục `plan-v2/report/` lưu trữ toàn bộ lịch sử báo cáo hằng ngày của 3 AI Agent và báo cáo tổng hợp của Integration Owner (**`agent-3` — Backend Dev**) cho giai đoạn **v2 — Active Learning cho Critic** (tách hoàn toàn khỏi thư mục `plan-v1/report/` lịch sử của bản v1).

## Cấu trúc thư mục bắt buộc

```text
plan-v2/
├── v1-completed-handoff.md            # Báo cáo bàn giao hiện trạng v1 MVP đã hoàn thành (BẮT BUỘC đọc trước khi làm v2)
└── report/
    ├── README.md
    ├── templates/
    │   ├── agent-report-template.md       # Mẫu báo cáo hằng ngày cho từng agent (bắt buộc đủ mục A–E)
    │   ├── daily-summary-template.md      # Mẫu tổng hợp cuối ngày cho Integration Owner (agent-3)
    │   └── final-acceptance-template.md   # Mẫu báo cáo nghiệm thu cuối giai đoạn v2 (N01–N10) & regression v1
    └── YYYY-MM-DD/                        # Tạo thư mục mới cho mỗi ngày làm việc thực tế giai đoạn v2 (D1–D12)
        ├── agent-1.md                     # agent-1 (AI Engineer)
        ├── agent-2.md                     # agent-2 (Frontend Dev — Vue.js 3 + TypeScript)
        ├── agent-3.md                     # agent-3 (Backend Dev / Integration Owner — FastAPI + PostgreSQL 16)
        └── daily-summary.md               # Tổng hợp cuối ngày bởi agent-3
```

## Quy tắc bắt buộc
1. **Dùng ngày thực tế** theo định dạng `YYYY-MM-DD`. **Tuyệt đối không ghi đè hoặc xóa báo cáo của ngày trước**, và **tuyệt đối không sửa thư mục `plan-v1/report/` lịch sử của bản v1** ở gốc repo.
2. **Xác nhận đọc đủ tài liệu đầu vào:** Trong mục A của mỗi báo cáo ngày, mỗi agent bắt buộc xác nhận đã đọc `docs/` (READ-ONLY), `docs2/` (READ-ONLY), `plan-v2/v1-completed-handoff.md`, `plan-v2/plan.md`, `plan-v2/AGENT_RULES.md`, `plan-v2/TASK_BOARD.md`.
3. **Đúng quyền sở hữu file:**
   - `agent-1` (AI Engineer) chỉ ghi vào `plan-v2/report/YYYY-MM-DD/agent-1.md`.
   - `agent-2` (Frontend Dev — Vue 3) chỉ ghi vào `plan-v2/report/YYYY-MM-DD/agent-2.md`.
   - `agent-3` (Backend Dev — Integration Owner) chỉ ghi vào `plan-v2/report/YYYY-MM-DD/agent-3.md` và `plan-v2/report/YYYY-MM-DD/daily-summary.md`.
4. **Trung thực 100% về kiểm thử:**
   - Chưa chạy test → ghi **`CHƯA TEST`**.
   - Test thất bại → ghi **`FAILED`** + trích log lỗi, nguyên nhân dự kiến và hướng xử lý.
   - Cấm tự tạo hoặc suy đoán kết quả kiểm thử; cấm ghi pass khi chưa chạy lệnh thật; không bịa số liệu `yield@B` / `recall@B` (mẫu số bằng 0 ghi `N/A`).
5. **Quy tắc tổng hợp cuối ngày (`daily-summary.md`):**
   - Integration Owner (`agent-3`) chỉ tổng hợp dựa trên báo cáo đã nộp.
   - Nếu agent nào chưa nộp báo cáo cuối ngày, ghi nguyên văn **`Chưa nhận được báo cáo`** — không tự suy đoán tiến độ.
