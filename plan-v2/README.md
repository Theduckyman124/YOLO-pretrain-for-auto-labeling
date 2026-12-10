# M24 — THƯ MỤC ĐIỀU PHỐI GIAI ĐOẠN v2: ACTIVE LEARNING CHO CRITIC

> **Nguyên tắc tách bản v1 / v2:** Toàn bộ tài liệu kế hoạch, quy tắc, bảng tiến độ, báo cáo bàn giao và báo cáo ngày của **giai đoạn v2** được đặt riêng trong thư mục `plan-v2/`. **Tuyệt đối không chỉnh sửa hoặc ghi đè** các tài liệu kế hoạch/báo cáo của bản v1 trong `plan-v1/` (`plan-v1/plan.md`, `plan-v1/AGENT_RULES.md`, `plan-v1/TASK_BOARD.md`, `plan-v1/report/`) cũng như hai thư mục đặc tả gốc (`docs/`, `docs2/`).

---

## Thứ tự đọc bắt buộc cho cả 3 AI Agent trước khi code v2

1. **[`plan-v2/v1-completed-handoff.md`](v1-completed-handoff.md)** — Báo cáo bàn giao hiện trạng hệ thống **v1 MVP** đã merge trên `main` (`d00ba8b`): 10 bảng PostgreSQL 16 + 2 trigger `v0`, 26 OpenAPI routes, 5 màn hình Vue 3, `best-mvp.pt`, và 5 cảnh báo kỹ thuật cần tránh (như bỏ qua thư mục `source-tool/`).
2. **`docs/` *(READ-ONLY)*** — Đặc tả gốc v1 (`docs/M24 - MVP.docx`, `docs/M24_MVP_2_ngay_BE_FE.xlsx`) để bám sát luồng nghiệp vụ nền tảng.
3. **`docs2/` *(READ-ONLY)*** — Đặc tả cập nhật v2:
   - `docs2/M24_Active_Learning_Dac_ta.docx` (*Active Learning cho Critic — Đặc tả triển khai v1.0*)
   - `docs2/M24_Active_Learning_Phan_cong.xlsx` (*17 task `T01`–`T17`, 166 giờ, `D1`–`D12`, 10 tiêu chí nghiệm thu `N01`–`N10`*)
4. **[`plan-v2/plan.md`](plan.md)** — Kế hoạch tổng thể v2 (kiến trúc, công thức heuristic, budget sampler, nhãn lỗi `y`, retrain Logistic Regression + gate, benchmark `yield@B`/`recall@B`, lịch biểu `D1`–`D12`, cổng tích hợp `AL-M0`–`AL-IC4`).
5. **[`plan-v2/AGENT_RULES.md`](AGENT_RULES.md)** — Phân quyền thư mục, bất biến v1 + v2, quy tắc kiểm thử trung thực và bảo vệ bản v1.
6. **[`plan-v2/TASK_BOARD.md`](TASK_BOARD.md)** — Bảng phân công chi tiết `T01`–`T17` và bảng theo dõi 10 tiêu chí nghiệm thu `N01`–`N10`.
7. **`contracts/api_contract.md` & `contracts/class_map.json`** — Hợp đồng API và 10 lớp BDD100K v1 hiện hành (và `contracts/active_learning_contract.md` sau khi `agent-3` chốt `T01`).

---

## Cấu trúc thư mục `plan-v2/`

```text
plan-v2/
├── README.md                                  # Hướng dẫn khởi động & thứ tự đọc tài liệu v2
├── v1-completed-handoff.md                    # Báo cáo tổng kết những việc đã hoàn thành ở v1 (d00ba8b)
├── plan.md                                    # Kế hoạch cập nhật hệ thống v2 (Single Source of Truth cho v2)
├── AGENT_RULES.md                             # Quy định phân quyền & kỷ luật làm việc cho 3 AI Agent ở v2
├── TASK_BOARD.md                              # Bảng theo dõi 17 task (T01–T17, 166h) & 10 tiêu chí (N01–N10)
└── report/
    ├── README.md                              # Quy định báo cáo hằng ngày giai đoạn v2
    ├── templates/
    │   ├── agent-report-template.md           # Mẫu báo cáo ngày cho từng agent (A–E)
    │   ├── daily-summary-template.md          # Mẫu tổng hợp cuối ngày của Integration Owner (agent-3)
    │   └── final-acceptance-template.md       # Mẫu báo cáo nghiệm thu cuối v2 (N01–N10 + regression v1)
    └── YYYY-MM-DD/                            # Báo cáo thực tế theo ngày làm việc v2 (D1–D12)
```

## Phân vai nhanh 3 AI Agent (giữ nguyên từ v1)
- **`agent-1` (AI Engineer — 56h):** `T02`, `T03`, `T04`, `T10`, `T13`, `T14` — viết code trong `ai_engine/active_learning/`, `tests/ai/`, báo cáo tại `plan-v2/report/YYYY-MM-DD/agent-1.md`.
- **`agent-2` (Frontend Dev — Vue.js 3 / TS — 40h):** `T07`, `T08`, `T11`, `T15` — viết code trong `frontend/`, `tests/frontend/` *(cấm React)*, báo cáo tại `plan-v2/report/YYYY-MM-DD/agent-2.md`.
- **`agent-3` (Backend Dev & Integration Owner — FastAPI + PostgreSQL 16 — 70h):** `T01`, `T05`, `T06`, `T09`, `T12`, `T16`, `T17` — viết code trong `contracts/`, `backend/` *(cấm sửa `source-tool/`)*, `tests/backend/`, `tests/e2e/`, cập nhật `plan-v2/TASK_BOARD.md` và báo cáo tại `plan-v2/report/YYYY-MM-DD/agent-3.md` & `daily-summary.md`.

