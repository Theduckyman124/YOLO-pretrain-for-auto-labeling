# M24 Backend (FastAPI + PostgreSQL + Docker) — `agent-3`

Phân hệ Backend cho dự án **M24: Memory-Augmented Agentic AI for Self-Correcting Object Detection Annotation**, sử dụng **FastAPI + SQLAlchemy 2.0 + PostgreSQL 16 + Alembic + `ai_engine`**.

- **Tài liệu hợp đồng API cho FE & QA:** [`../contracts/api_contract.md`](../contracts/api_contract.md) & [`../contracts/class_map.json`](../contracts/class_map.json)
- **Thiết kế Database & ERD:** [`db/erd.md`](db/erd.md) & [`db/schema.sql`](db/schema.sql)

---

## 1. Cấu trúc thư mục

```text
backend/
├── Dockerfile                      # Image Python 3.12-slim chạy FastAPI + ai_engine (CPU portable)
├── Dockerfile.dockerignore         # Loại trừ .venv, .env, storage, *.pt khỏi build context
├── docker-compose.yml              # 2 services: postgres (PostgreSQL 16 auto-init) + backend (FastAPI)
├── requirements.txt                # Dependencies tách riêng cho agent-3
├── pyproject.toml                  # Cấu hình ruff & pytest
├── .env.example                    # Mẫu biến môi trường DATABASE_URL, CORS, budgets
├── alembic.ini                     # Cấu hình Alembic migrations
├── db/
│   ├── schema.sql                  # DDL PostgreSQL chuẩn (10 bảng, trigger bất biến v0, seed 16 cold_prior)
│   └── erd.md                      # Tài liệu thiết kế DB & sơ đồ ERD
├── migrations/                     # Alembic migrations (0001_initial_schema.py)
└── app/
    ├── config.py                   # Pydantic Settings
    ├── main.py                     # FastAPI app, Swagger (/docs), CORS, unified ErrorEnvelope
    ├── db/                         # Base, Session, SQLAlchemy 2.0 ORM Models
    ├── schemas/                    # Pydantic v2 Enums & DTOs
    ├── repositories/               # Data-access layer tách biệt
    ├── api/                        # 8 REST Routers (22 endpoints)
    └── services/                   # dataset_service, engine_adapters, orchestrator, pipeline_service,
                                    # job_worker, review_service, coco_service
```

---

## 2. Cách 1 (Khuyên dùng cho đồng đội / đội Test): Chạy trọn bộ bằng Docker (1 lệnh)

> Cấu hình `YOLO_WEIGHTS_DRIVE_ID` trong file `.env` ở thư mục gốc. Backend tải checkpoint YOLO từ Google Drive khi inference đầu tiên cần model; Grounding DINO được tải từ `IDEA-Research/grounding-dino-tiny` trên Hugging Face. Các file được cache trong Docker volume `m24_model_cache`, không nằm trong source tree.

```powershell
cd backend

# Khởi chạy CẢ PostgreSQL 16 (tự nạp schema.sql) + FastAPI Backend + AI Engine
docker compose up -d --build

# Kiểm tra trạng thái healthy của cả 2 container
docker compose ps
```

Sau khi cả 2 container báo `(healthy)`:
- **Swagger UI:** `http://localhost:8000/docs`
- **Health Check:** `http://localhost:8000/health` → `{"status": "ok", "database": "connected"}`
- **PostgreSQL:** `localhost:5432` (`m24_db` / `m24_user` / `m24_pass`)

> **Lưu ý khi đụng cổng local:** Nếu máy đã cài PostgreSQL ở cổng `5432` hoặc đang chạy ứng dụng ở cổng `8000`, chỉ cần đổi cổng ngoài trước khi chạy:
> ```powershell
> $env:POSTGRES_PORT='5433'; $env:BACKEND_PORT='8001'
> docker compose up -d --build
> ```
>
> **Dừng & dọn container:**
> - Giữ nguyên dữ liệu DB: `docker compose down`
> - Xóa sạch volume để khởi tạo lại DB mới từ đầu: `docker compose down -v`

---

## 3. Cách 2 (Phát triển local): Chỉ chạy PostgreSQL bằng Docker + chạy FastAPI bằng `.venv`

```powershell
# 1. Chỉ khởi chạy container PostgreSQL (tự nạp đủ 10 bảng + 16 cold_prior)
cd backend
Copy-Item .env.example .env
docker compose up -d postgres --wait

# 2. Kích hoạt .venv ở thư mục gốc dự án (Python 3.12.x)
cd ..
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r backend/requirements.txt
pip install -r ai_engine/requirements.txt

# 3. Chạy FastAPI dev server (hot-reload) tại http://localhost:8000
uvicorn app.main:app --app-dir backend --host 0.0.0.0 --port 8000 --reload
```

> **Nếu dùng PostgreSQL cài trực tiếp trên máy (không dùng Docker):** cập nhật `DATABASE_URL` trong `backend/.env`, sau đó chạy `cd backend; ..\.venv\Scripts\alembic.exe upgrade head` (hoặc chạy trực tiếp `db/schema.sql`).
