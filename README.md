# M24: Memory-Augmented Agentic AI for Self-Correcting Object Detection Annotation

Hệ thống hỗ trợ tự động gán nhãn vật thể giao thông BDD100K (YOLO `v0` bất biến → Critic 4 cờ rủi ro → Orchestrator điều phối SAHI / Grounding DINO / Review theo `MemoryStat` & ngân sách → Web Review / CVAT COCO round-trip → cập nhật `MemoryStat` chỉ từ dữ liệu `VERIFIED`).

---

## 1. Chạy trọn bộ hệ thống bằng 1 lệnh Docker (DB + BE/AI + FE)

### Điều kiện chuẩn bị
1. Cài sẵn **Docker Desktop** (đang chạy).
2. Đặt file trọng số YOLO tại thư mục gốc repo: `./best-mvp.pt`.
3. *(Tùy chọn cho Grounding DINO local)* Tải model `IDEA-Research/grounding-dino-tiny` vào `./weights/grounding-dino-tiny/` *(nếu bỏ qua, DINO tự động fallback `unavailable` → `REVIEW_REQUIRED` an toàn)*.

### Khởi chạy (Windows PowerShell — từ thư mục gốc dự án)
```powershell
# Cách 1 (khuyên dùng — tự phát hiện nếu cổng 5432 bận và tự đổi sang 5433):
.\scripts\run_docker.ps1 -Rebuild

# Hoặc Cách 2 (dùng thẳng docker compose):
docker compose up -d --build
```

Sau khi cả 4 container (`m24_postgres`, `m24_minio`, `m24_backend`, `m24_frontend`) chuyển trạng thái **`healthy`**, truy cập trực tiếp:
- **Frontend Web App (Vue 3):** http://localhost:5173
- **Backend Swagger UI:** http://localhost:8000/docs
- **Backend Health Check (DB + MinIO):** http://localhost:8000/health
- **MinIO Console (quản lý ảnh đã upload):** http://localhost:9001 — user `minioadmin`, pass `minioadmin123`, bucket `m24-images` (S3 API ở cổng `9000`).
- **PostgreSQL 16 (tự nạp 10 bảng + 2 trigger `v0` + 16 dòng `memory_stats`):** `localhost:5432` *(hoặc `5433` nếu máy đã cài PostgreSQL local)* — user `m24_user`, pass `m24_pass`, db `m24_db`.

### Dừng hệ thống
```powershell
# Dừng container, giữ nguyên dữ liệu DB & ảnh đã upload:
.\scripts\run_docker.ps1 -Down
# Hoặc: docker compose down

# Dừng và xóa sạch volume DB/storage để làm mới từ đầu:
.\scripts\run_docker.ps1 -Down -ResetDb
# Hoặc: docker compose down -v
```

---

## 2. Tài liệu kỹ thuật liên quan
- Hợp đồng API cho FE & QA (22 endpoints, `quality_status` `PASS`/`NEEDS_REVIEW`, CVAT COCO): [`contracts/api_contract.md`](contracts/api_contract.md) & [`contracts/class_map.json`](contracts/class_map.json)
- Thiết kế Database PostgreSQL & ERD: [`backend/db/erd.md`](backend/db/erd.md) & [`backend/db/schema.sql`](backend/db/schema.sql)
- Hướng dẫn chạy riêng Backend local (`.venv`): [`backend/README.md`](backend/README.md)
- Kế hoạch điều phối 3 AI Agent:
  - Giai đoạn v1 (MVP Baseline — đã hoàn thành): [`plan-v1/plan.md`](plan-v1/plan.md), [`plan-v1/AGENT_RULES.md`](plan-v1/AGENT_RULES.md), [`plan-v1/TASK_BOARD.md`](plan-v1/TASK_BOARD.md), `plan-v1/report/`
  - Giai đoạn v2 (Active Learning cho Critic): [`plan-v2/README.md`](plan-v2/README.md), [`plan-v2/v1-completed-handoff.md`](plan-v2/v1-completed-handoff.md), [`plan-v2/plan.md`](plan-v2/plan.md), [`plan-v2/AGENT_RULES.md`](plan-v2/AGENT_RULES.md), [`plan-v2/TASK_BOARD.md`](plan-v2/TASK_BOARD.md)
