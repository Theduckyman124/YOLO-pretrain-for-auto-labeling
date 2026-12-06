# M24 Backend (FastAPI + PostgreSQL) — `agent-3`

Phân hệ Backend cho dự án **M24: Memory-Augmented Agentic AI for Self-Correcting Object Detection Annotation**, sử dụng **FastAPI + SQLAlchemy 2.0 + PostgreSQL 16 + Alembic**.

## 1. Cấu trúc thư mục

```text
backend/
├── docker-compose.yml              # Khởi chạy PostgreSQL 16 + tự nạp db/schema.sql
├── requirements.txt                # Dependencies tách riêng cho agent-3
├── .env.example                    # Mẫu biến môi trường DATABASE_URL, CORS, budgets
├── alembic.ini                     # Cấu hình Alembic migrations
├── db/
│   ├── schema.sql                  # DDL PostgreSQL chuẩn (10 bảng, triggers bất biến v0, seed cold_prior)
│   └── erd.md                      # Tài liệu thiết kế DB & sơ đồ ERD
├── migrations/                     # Alembic migrations (0001_initial_schema.py)
└── app/
    ├── config.py                   # Pydantic Settings
    ├── main.py                     # FastAPI app, CORS, unified error envelope
    ├── db/                         # Base, Session, SQLAlchemy 2.0 ORM Models
    ├── schemas/                    # Pydantic v2 Enums & DTOs
    ├── repositories/               # Data-access layer tách biệt
    ├── api/                        # REST Routers (health, datasets, jobs, annotations, reviews, memory, coco, metrics)
    └── services/                   # Tầng nghiệp vụ (sẽ nối tiếp A3-02..A3-06)
```

## 2. Khởi chạy PostgreSQL nhanh bằng Docker

```powershell
cd backend
Copy-Item .env.example .env
docker compose up -d
docker compose ps
```

PostgreSQL chạy tại `localhost:5432` (`m24_db` / `m24_user` / `m24_pass`) và tự động nạp toàn bộ schema + trigger + cold-start prior từ `backend/db/schema.sql`.

> **Nếu cài PostgreSQL local (không dùng Docker):** tạo database `m24_db`, cập nhật `DATABASE_URL` trong `backend/.env`, sau đó chạy `alembic upgrade head` (hoặc `psql -f db/schema.sql`).

## 3. Cài đặt môi trường Python (`.venv` đồng bộ toàn team) & chạy FastAPI

Tạo/kích hoạt `.venv` ở **thư mục gốc dự án** để đồng bộ Python `3.12.x` giữa `backend/` (`agent-3`) và `ai_engine/` (`agent-1`):

```powershell
# Từ thư mục gốc YOLO-pretrain-for-auto-labeling/
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r backend/requirements.txt

# (Khi tích hợp AI Engine của agent-1 ở IC1/IC2, cài thêm trong cùng .venv):
# pip install -r ai_engine/requirements.txt

# Di chuyển vào backend/ để chạy migration & FastAPI
cd backend
# (Tùy chọn nếu dùng PostgreSQL local chưa init qua Docker)
alembic upgrade head

# Chạy server dev tại http://localhost:8000
uvicorn app.main:app --reload --port 8000
```

Kiểm tra nhanh:
- Health check kết nối PostgreSQL: `GET http://localhost:8000/health`
- Swagger UI / OpenAPI: `http://localhost:8000/docs`

## 4. Danh sách Endpoint lõi đã khai báo

| Nhóm | Method & Path | Ghi chú |
|---|---|---|
| Health | `GET /health` | Kiểm tra kết nối PostgreSQL (`SELECT 1`) |
| Datasets | `POST /datasets`, `GET /datasets`, `GET /datasets/{id}`, `GET /datasets/{id}/images` | Quản lý dataset BDD100K & danh sách ảnh |
| Jobs | `POST /jobs` (`202`), `GET /jobs`, `GET /jobs/{id}`, `POST /jobs/{id}/cancel`, `POST /jobs/{id}/retry` | Job bất đồng bộ với `max_actions`, `budget_ms`, `audit_seed` |
| Annotations | `GET /images/{id}/annotations`, `GET /images/{id}/trace` | Danh sách phiên bản `v0`/`v1`/`VERIFIED` & trace `ActionEvent` |
| Reviews | `GET /datasets/{id}/review-queue`, `POST /images/{id}/reviews` | Hỗ trợ idempotency theo `review_id` & tách `complete=false`/`true` |
| Memory | `GET /memory` | Bảng `MemoryStat` theo `(risk_bucket, action)` |
| CVAT COCO | `GET /datasets/{id}/export/coco`, `POST /datasets/{id}/import-review` | Endpoint khung cho `A3-06` |
| Metrics | `GET /datasets/{id}/metrics`, `POST /benchmarks`, `GET /benchmarks` | Tổng hợp trạng thái, `edit_rate`, benchmark trên GT độc lập |
