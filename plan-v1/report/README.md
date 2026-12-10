# QUY ĐỊNH BÁO CÁO HẰNG NGÀY (`report/`)

Thư mục `report/` lưu trữ toàn bộ lịch sử báo cáo hằng ngày của 3 AI Agent và báo cáo tổng hợp của Integration Owner (**`agent-3` — Backend Dev**).

## Cấu trúc thư mục bắt buộc

```text
report/
├── README.md
├── templates/
│   ├── agent-report-template.md       # Mẫu báo cáo hằng ngày cho từng agent (bắt buộc đủ mục A–E)
│   ├── daily-summary-template.md      # Mẫu tổng hợp cuối ngày cho Integration Owner (agent-3)
│   └── final-acceptance-template.md   # Mẫu báo cáo nghiệm thu cuối dự án & bàn giao Test
├── 2026-12-05/                        # Ngày làm việc thực tế D1
│   ├── agent-1.md                     # agent-1 (AI Engineer)
│   ├── agent-2.md                     # agent-2 (Frontend Dev)
│   ├── agent-3.md                     # agent-3 (Backend Dev / Integration Owner)
│   └── daily-summary.md               # Tổng hợp cuối ngày bởi agent-3
└── YYYY-MM-DD/                        # Tạo thư mục mới cho mỗi ngày làm việc tiếp theo (2026-12-06, 2026-12-07)
```

## Quy tắc bắt buộc
1. **Dùng ngày thực tế** theo định dạng `YYYY-MM-DD`. **Tuyệt đối không ghi đè hoặc xóa báo cáo của ngày trước.**
2. **Đúng quyền sở hữu file:**
   - `agent-1` (AI Engineer) chỉ ghi vào `report/YYYY-MM-DD/agent-1.md`.
   - `agent-2` (Frontend Dev) chỉ ghi vào `report/YYYY-MM-DD/agent-2.md`.
   - `agent-3` (Backend Dev — Integration Owner) chỉ ghi vào `report/YYYY-MM-DD/agent-3.md` và `report/YYYY-MM-DD/daily-summary.md`.
3. **Trung thực 100% về kiểm thử:**
   - Chưa chạy test → ghi **`CHƯA TEST`**.
   - Test thất bại → ghi **`FAILED`** + trích log lỗi, nguyên nhân dự kiến và hướng xử lý.
   - Cấm tự tạo hoặc suy đoán kết quả kiểm thử; cấm ghi pass khi chưa chạy lệnh thật.
4. **Quy tắc tổng hợp cuối ngày (`daily-summary.md`):**
   - Integration Owner (`agent-3`) chỉ tổng hợp dựa trên báo cáo đã nộp.
   - Nếu agent nào chưa nộp báo cáo cuối ngày, ghi nguyên văn **`Chưa nhận được báo cáo`** — không tự suy đoán tiến độ.
