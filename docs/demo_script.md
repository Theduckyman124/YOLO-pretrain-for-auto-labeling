# KỊCH BẢN DEMO GIAO DIỆN WEB (VUE 3) & QUY TRÌNH CVAT — M24 v1 + v2 ACTIVE LEARNING

> **Phụ trách:** `agent-2` (Frontend Dev — Vue.js 3 + TypeScript + Vite)  
> **Cập nhật:** `2026-12-10`  
> **Yêu cầu tiên quyết:** Backend FastAPI + PostgreSQL 16 + MinIO đang chạy thật tại `http://localhost:8000` (`docker compose up -d --build` hoặc `.\scripts\run_docker.ps1 -Rebuild`) và `frontend/.env` đặt `VITE_USE_MOCK=false`.

---

## 1. Khởi chạy giao diện với Backend thật

```powershell
cd frontend
npm install
npm run dev
```
- Mở `http://localhost:5173`.
- Xác nhận góc dưới thanh sidebar hiển thị **`FastAPI Live`** (chấm xanh) và **KHÔNG** có banner đỏ `MOCK MODE — KHÔNG DÙNG NGHIỆM THU`.

---

## 2. Kịch bản Demo 2 Vòng Active Learning (Web UI + CVAT COCO — `N04`, `N05`, `N08`, `N10`)

### Bước 1 — Nạp tập ảnh demo (≥30 ảnh, `split="train"` hoặc `split="calibration"`) & Tạo `v0`
1. Mở mục **Upload Images** (`/upload`), đặt tên batch, chọn `split="train"` *(lưu ý: không dùng `split="test"` để tạo vòng Active Learning)*.
2. Tải lên ≥30 ảnh BDD100K (hoặc file `.zip`), bấm chạy auto-label (`POST /jobs` → `202`).
3. Chờ hoàn tất tại **Jobs** (`/jobs`) để mọi ảnh hợp lệ có phiên bản gốc **`v0` (`PROVISIONAL`, bất biến)**; có thể kiểm tra trực quan tại **Inspector** (`/inspector`) với Zoom `100%–600%` + lớp SVG `1:1` sắc nét.

### Bước 2 — Vòng 1 Active Learning: Tạo vòng & Xem hàng đợi ưu tiên (`/al/queue`)
1. Mở mục **AL Priority Queue** (`/al/queue`).
2. Chọn batch ảnh ở form **Tạo vòng Active Learning mới**, nhập ngân sách `B = 10` và `Audit Seed = 42`, giữ mặc định Active Critic (`heuristic_v0`), bấm **Tạo vòng chọn ảnh (202)** (`POST /al/rounds`).
3. Xác minh bảng kết quả hiển thị đầy đủ (`N04`):
   - Trạng thái vòng chuyển `QUEUED/SCORING/SELECTING` → `READY`.
   - Số lượng ảnh chọn đúng `min(B, N)` gồm **`top_risk`** (ưu tiên) + **`audit`** (ngẫu nhiên theo `seed`), tách biệt hoàn toàn khỏi `SAHI`/`DINO`.
   - Điểm xếp hạng `0–100` đi kèm chú thích rõ **không phải xác suất đã hiệu chỉnh** (`ranking_score`), cờ `E/L/M/D/Q`, danh sách lý do ngắn, cảnh báo thiếu tín hiệu (nếu có), `quality_status` và trạng thái duyệt.
   - Thử bộ lọc **Nguồn chọn** (`top_risk` / `audit`) và **Trạng thái duyệt**.

### Bước 3 — Vòng 1: Duyệt toàn ảnh trên Web UI (`/review-queue`)
1. Từ dòng đầu tiên trong `/al/queue`, bấm **Duyệt toàn ảnh** (hệ thống tự gọi `POST /al/rounds/{round_id}/selections/{image_id}/claim` chuyển `PENDING → IN_REVIEW` và mở `/review-queue?dataset_id=...&image_id=...&round_id=...`).
2. Trên màn **Review & CVAT**:
   - Quan sát khung ngữ cảnh Active Learning phía trên (điểm xếp hạng, lý do, `top_risk`/`audit`) và thanh **Đối chiếu phiên bản** (`v0 bất biến`, candidate `v1` nếu có).
   - Bật nút **Đối chiếu lớp phủ v0** để hiện khung nét đứt màu vàng của `v0` gốc trên lớp SVG `1:1` sắc nét; chỉnh/thêm/xóa box.
   - Thử bấm **Lưu nháp (`complete=false`)** → trạng thái ảnh giữ `PROVISIONAL`, **không** sinh nhãn lỗi `y` và **không** tăng `MemoryStat`.
   - Bấm **New ID**, tích ô **Tôi xác nhận đã kiểm tra toàn bộ ảnh**, rồi bấm **Xác nhận toàn ảnh (`complete=true`)** → Backend trả `VERIFIED` + badge nhãn học Critic **`y=1 (v0 có lỗi)`** hoặc **`y=0 (v0 khớp toàn bộ)`**.
   - Bấm gửi lại cùng `review_id` → hiển thị `Idempotent replay`, không tạo bản ghi trùng.
   - *(Kiểm tra `409 Conflict` / `422`)*: nếu phiên bản bị cập nhật bởi tab khác, hộp cảnh báo `409 Conflict` xuất hiện cùng nút **Tải lại phiên bản mới nhất**; nếu box lỗi biên (`422`), hộp lỗi chi tiết hiển thị nhưng giữ nguyên các box đang chỉnh sửa.

### Bước 4 — Vòng 2 Active Learning: Quy trình CVAT COCO 1.0 (`N05`)
1. Quay lại `/al/queue`, tạo **Vòng #2** (`B = 10`, `seed = 42`) → xác minh ảnh đã `VERIFIED` ở vòng 1 và ảnh `test` **không** xuất hiện lại.
2. Mở **Review & CVAT** (`/review-queue`), tại khối **Vòng lặp Convert & CVAT Import**:
   - Chọn `provisional` → bấm **Export COCO 1.0 JSON** (`GET /datasets/{id}/export/coco?scope=provisional`) để tải file có sẵn `m24_image_uuid` và `m24_version_id`.
   - Import vào CVAT (*Actions → Upload annotations → COCO 1.0*), kiểm duyệt **toàn ảnh** và chỉnh box, sau đó export lại (*Actions → Export task dataset → COCO 1.0*).
   - Tải file JSON từ CVAT lên ô **Import Review từ CVAT**:
     - Khi **bỏ tích** `confirm_full_image` → nút hiện **Import Nháp (PROVISIONAL)**, chỉ lưu nháp `PROVISIONAL`, không tạo `VERIFIED` hay nhãn lỗi `y`.
     - Khi **tích** `confirm_full_image=true` → nút hiện **Import Review (VERIFIED)** (`POST /datasets/{id}/import-review`), tạo `VERIFIED`, sinh nhãn lỗi `y` theo cùng quy tắc Web UI và cập nhật `MemoryStat`.

### Bước 5 — Kết quả các vòng, Học lại Critic, Rollback & Benchmark (`/al/results`)
1. Mở mục **AL Rounds & Critic** (`/al/results`).
2. Xem **Bảng tổng hợp từng vòng** (vòng #1, vòng #2, số chọn `top_risk`/`audit`, số `VERIFIED`, số ảnh lỗi `y=1`, `Yield vòng` hoặc `N/A` nếu chưa có ảnh duyệt).
3. Trong khối **Học lại Critic & Quản lý Phiên bản**, bấm **Học lại Critic (202)** (`POST /al/train`):
   - Nếu dữ liệu `VERIFIED` thật chưa đủ Data Gate (`>= 100 train` & `>= 30 cal`), hệ thống hiển thị trung thực `FALLBACK_KEPT_ACTIVE`, giữ nguyên `heuristic_v0` và ghi nhật ký `REJECT_GATE`.
   - Nếu có bản Critic mới đã kích hoạt, bấm **Rollback về bản này** ở phiên bản trước, nhập `actor` và lý do để kiểm chứng chuyển con trỏ active và nhật ký `ROLLBACK`.
4. Kiểm tra khối **So sánh Benchmark Offline (`N09`)**:
   - Khi chưa có tập `test` GT thật, hệ thống hiển thị trung thực trạng thái **`NOT_TESTED_MISSING_GT` / `Chưa kiểm tra`** (tuyệt đối không bịa số).
   - Khi có báo cáo benchmark (`GET /al/benchmarks`), hiển thị bảng so sánh `Random (5 seed, mean ± std)` vs `Heuristic + audit` vs `Critic học lại + audit` với `yield@B` và `recall@B` (mẫu số `0` ghi `N/A`).

