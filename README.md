# M24 — Gán nhãn vật thể giao thông có hỗ trợ AI

M24 là ứng dụng web hỗ trợ tạo, kiểm tra và cải thiện nhãn vật thể giao thông trên ảnh BDD100K. YOLO tạo annotation gốc `v0`; Critic xếp hạng ảnh cần được người duyệt xem trước. Reviewer có thể sửa nhãn trên Web hoặc qua quy trình xuất/nhập COCO với CVAT. Chỉ review đã xác nhận toàn ảnh (`VERIFIED`) mới tạo feedback cho Active Learning.

Các điểm chính:

- Quản lý dataset, upload ảnh hoặc ZIP an toàn, chạy job gán nhãn và theo dõi tiến độ.
- Xem và chỉnh bounding box; giữ `v0` bất biến, lưu các phiên bản annotation riêng.
- Dùng Critic và Active Learning để tạo hàng đợi review theo ngân sách `B` và seed.
- Hỗ trợ review trên Web và trao đổi COCO 1.0 với CVAT.
- Theo dõi phiên bản Critic, điều kiện kích hoạt, rollback và benchmark.

Điểm Critic là **điểm xếp hạng ưu tiên**, không phải xác suất lỗi đã hiệu chỉnh. Active Learning không tự chạy SAHI/Grounding DINO trên ảnh được chọn. Tập `test` được loại khỏi chọn mẫu, huấn luyện và cập nhật Memory.

## Demo và tài liệu trình bày

- **Live demo:** 
- **Video demo:** Chưa có link được cấu hình.
- **Slide trình bày:** Chưa có link được cấu hình.
- **Repository:** 

## Kiến trúc

```mermaid
flowchart LR
    User[Reviewer / Operator]
    Web[Vue 3 Web App]
    API[FastAPI REST API]
    Jobs[Job Worker / Services]
    AI[AI Engine<br/>YOLO · Critic · SAHI · Grounding DINO]
    AL[Active Learning<br/>features · scoring · sampling · training]
    DB[(PostgreSQL 16<br/>datasets · annotations · jobs · reviews · Critic versions)]
    Store[(MinIO<br/>uploaded images · artifacts)]
    CVAT[CVAT<br/>COCO 1.0 import / export]

    User --> Web
    Web <-->|REST / JSON| API
    API --> Jobs
    Jobs --> AI
    Jobs --> AL
    API <--> DB
    Jobs <--> DB
    API <--> Store
    Web <-->|upload / download COCO| CVAT
    CVAT --> Web
```

Luồng dữ liệu chính: ảnh được upload vào storage và lưu metadata trong PostgreSQL; job tạo annotation `v0`; Critic xếp hạng ảnh để review; Web/CVAT gửi kết quả xác minh về backend. Backend đối chiếu `v0` với `VERIFIED`, lưu feedback và chỉ kích hoạt Critic mới khi vượt các gate dữ liệu và hiệu năng.

## Công nghệ

| Thành phần | Công nghệ |
| --- | --- |
| Web | Vue 3, TypeScript, Vite |
| API và worker | Python 3.12, FastAPI, SQLAlchemy, Alembic |
| AI | Ultralytics YOLO, Critic, SAHI và Grounding DINO adapters |
| Database | PostgreSQL 16 |
| Image/object storage | MinIO |
| Local stack | Docker Compose |

## Chạy toàn hệ thống bằng Docker

Yêu cầu: Docker Engine/Desktop với Docker Compose. Từ thư mục gốc:

```bash
cp .env.example .env
```

Kiểm tra `YOLO_WEIGHTS_DRIVE_ID` trong `.env` và bảo đảm tài khoản chạy Docker có quyền tải checkpoint. Sau đó chạy:

```bash
docker compose up -d --build
docker compose ps
```

Compose khởi động PostgreSQL, MinIO, backend và frontend. Khi các dịch vụ báo healthy, mở:

| Dịch vụ | Địa chỉ mặc định |
| --- | --- |
| Web App | [http://localhost:5174](http://localhost:5174) |
| Swagger UI | [http://localhost:8001/docs](http://localhost:8001/docs) |
| Health check | [http://localhost:8001/health](http://localhost:8001/health) |
| MinIO Console | [http://localhost:9003](http://localhost:9003) |
| PostgreSQL | `localhost:5433` |

YOLO checkpoint được tải khi inference cần model; Grounding DINO được tải từ Hugging Face khi cần. Model cache được giữ trong Docker volume `m24_model_cache`. Nếu cần đổi cổng hoặc cấu hình dịch vụ, xem các biến trong `.env.example` và `docker-compose.yml`.

Để dừng và giữ dữ liệu:

```bash
docker compose down
```

Để xóa cả volume dữ liệu và khởi tạo lại từ đầu:

```bash
docker compose down -v
```

Trên Windows PowerShell có thể dùng script tiện ích:

```powershell
.\scripts\run_docker.ps1 -Rebuild
.\scripts\run_docker.ps1 -Down
```

## Chạy frontend riêng

Khởi động backend và các dịch vụ phụ thuộc trước, rồi chạy:

```bash
cd frontend
cp .env.example .env
npm ci
npm run dev
```

Vite mặc định mở ứng dụng tại `http://localhost:5173`. Cấu hình API và chế độ mock nằm trong `frontend/.env.example`.

## Kiểm thử và kiểm tra chất lượng

Các kiểm thử được chia theo phân hệ trong [`tests/`](tests/). Fixture AI là dữ liệu tổng hợp; chúng không đại diện cho benchmark BDD100K thật.

### AI Engine

```bash
python -m pip install -r ai_engine/requirements.txt pytest
python -m pytest tests/ai
```

### Backend và E2E

Các test backend/E2E cần PostgreSQL 16 và tạo/reset database riêng tên `m24_test_al`. Khởi động PostgreSQL trước; nếu dùng Compose gốc (host port `5433`), đặt port test tương ứng.

Linux/macOS:

```bash
TEST_PG_PORT=5433 python -m pytest tests/backend tests/e2e
```

Windows PowerShell:

```powershell
$env:TEST_PG_PORT = "5433"
python -m pytest tests/backend tests/e2e
```

Nếu PostgreSQL dùng cấu hình khác, có thể đặt `TEST_DATABASE_URL`, `TEST_PG_USER`, `TEST_PG_PASS`, `TEST_PG_HOST`, `TEST_PG_PORT` và `TEST_PG_ADMIN_DB`. Test fixture kết nối database quản trị để tạo database kiểm thử và chạy Alembic migrations.

### Frontend

```bash
cd frontend
npm ci
npm test
npm run lint
npm run type-check
npm run build
```




## Cấu trúc repository

```text
ai_engine/      AI inference, Critic, Active Learning, evaluation, repair, merge
backend/        FastAPI, database models/migrations, repositories, services
contracts/      API/AI contracts, class map, JSON schemas
docs/           Demo, benchmark và giới hạn đã biết
frontend/       Ứng dụng Vue 3
scripts/        Docker helper và cấu hình container frontend
tests/          AI, backend, E2E, frontend và fixtures
training/       Chuẩn bị dữ liệu, cấu hình và đánh giá checkpoint YOLO
```

## Giới hạn hiện tại

Benchmark trên tập test BDD100K có ground truth thật chưa được xác nhận trong checkout này. Không diễn giải kết quả fixture tổng hợp là chất lượng mô hình trên dữ liệu thực. Xem [docs/ai_benchmark.md](docs/ai_benchmark.md) và [docs/known_limitations.md](docs/known_limitations.md) để biết chi tiết.
