# M24: Memory-Augmented Agentic AI for Self-Correcting Object Detection Annotation

Hệ thống hỗ trợ tự động gán nhãn vật thể giao thông BDD100K (YOLO `v0` bất biến → Critic 4 cờ rủi ro → Orchestrator điều phối SAHI / Grounding DINO / Review theo `MemoryStat` & ngân sách → Web Review / CVAT COCO round-trip → cập nhật `MemoryStat` chỉ từ dữ liệu `VERIFIED`).

---

## 1. Chạy trọn bộ hệ thống bằng 1 lệnh Docker (DB + BE/AI + FE)

### Điều kiện chuẩn bị
1. Cài sẵn **Docker Desktop** (đang chạy).
2. Tạo file `.env` từ `.env.example` và kiểm tra `YOLO_WEIGHTS_DRIVE_ID` trỏ tới checkpoint YOLO được chia sẻ từ Google Drive.
3. Grounding DINO được tải tự động từ Hugging Face khi chạy lần đầu. Checkpoint được lưu trong volume Docker `m24_model_cache`, bên ngoài source code.

### Khởi chạy (Windows PowerShell — từ thư mục gốc dự án)
```powershell
# Chỉ cần làm một lần: tạo cấu hình local (chứa Drive File ID, không chứa checkpoint)
Copy-Item .env.example .env

# Cách 1 (khuyên dùng — tự phát hiện nếu cổng 5432 bận và tự đổi sang 5433):
.\scripts\run_docker.ps1 -Rebuild

# Hoặc Cách 2 (dùng thẳng docker compose):
docker compose up -d --build
```

YOLO tải xuống lười (khi inference đầu tiên cần model); file phải được chia sẻ để tài khoản chạy Docker có thể tải bằng File ID. Grounding DINO dùng repository ID `IDEA-Research/grounding-dino-tiny`; lần đầu cần truy cập Hugging Face.

Sau khi cả 4 container (`m24_postgres`, `m24_minio`, `m24_backend`, `m24_frontend`) chuyển trạng thái **`healthy`**, truy cập trực tiếp:
- **Frontend Web App (Vue 3):** http://localhost:5174
- **Backend Swagger UI:** http://localhost:8001/docs
- **Backend Health Check (DB + MinIO):** http://localhost:8001/health
- **MinIO Console (quản lý ảnh đã upload):** http://localhost:9003 — user `minioadmin`, pass `minioadmin123`, bucket `m24-images` (S3 API ở cổng `9002`).
- **PostgreSQL 16 (tự nạp 10 bảng + 2 trigger `v0` + 16 dòng `memory_stats`):** `localhost:5433` — user `m24_user`, pass `m24_pass`, db `m24_db`.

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
