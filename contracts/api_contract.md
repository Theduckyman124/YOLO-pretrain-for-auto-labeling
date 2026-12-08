# API CONTRACT — M24 BACKEND (`agent-3` → `agent-2` FE & QA)

> **Chủ sở hữu:** `agent-3` (Backend Dev & Integration Owner)  
> **Đồng bộ với:** `docs/M24 - MVP.docx`, `plan.md`, `contracts/class_map.json`, `backend/app/main.py`  
> **Cập nhật lần cuối:** `2026-12-06` (Đã nối thật `ai_engine` dùng trọng số `best-mvp.pt` & PostgreSQL 16)

---

## 1. Thông tin kết nối & OpenAPI / Swagger

- **Chạy local:** `http://localhost:8000`
- **Public Tunnel tạm thời (khi BE bật `cloudflared`):** kiểm tra tin nhắn mới nhất từ `agent-3` *(ví dụ `https://<subdomain>.trycloudflare.com`)*
- **Swagger UI (test trực tiếp + có sẵn JSON mẫu):** `<BASE_URL>/docs` *(vào `<BASE_URL>/` tự động redirect sang `/docs`)*
- **ReDoc:** `<BASE_URL>/redoc`
- **OpenAPI JSON (nguồn chuẩn để FE đối chiếu/sinh TypeScript types `frontend/src/types/api.ts`):** `<BASE_URL>/openapi.json`

### Cấu hình mẫu cho FE (`frontend/.env`)
```env
VITE_API_BASE_URL=http://localhost:8000
VITE_USE_MOCK=false
```
> **CORS:** Backend đã mở sẵn cho `http://localhost:5173`, `http://127.0.0.1:5173`, `http://localhost:3000`, `http://127.0.0.1:3000`. Nếu FE chạy port/domain khác, báo `agent-3` bổ sung vào `CORS_ORIGINS`.

---

## 2. Quy ước dữ liệu & Enum dùng chung (BẮT BUỘC đồng bộ)

1. **10 lớp BDD100K chuẩn** (khớp 100% `best-mvp.pt` & [class_map.json](./class_map.json)):
   - `"0": "bike"`, `"1": "bus"`, `"2": "car"`, `"3": "motor"`, `"4": "person"`, `"5": "rider"`, `"6": "traffic light"`, `"7": "traffic sign"`, `"8": "train"`, `"9": "truck"`.
   - **Lưu ý:** Key trong `class_map` bắt buộc là chuỗi số nguyên không âm (`"0".."9"`).
2. **Tọa độ Bounding Box:**
   - Trong toàn bộ JSON API (`annotations`, `reviews`): dùng **pixel tuyệt đối `xyxy`** (`x1, y1, x2, y2` thỏa `x1 >= 0`, `y1 >= 0`, `x2 > x1`, `y2 > y1`).
   - Trong file COCO `.json` (`export/coco` & `import-review`): dùng chuẩn COCO/CVAT **`[x, y, width, height]`** — Backend tự convert 2 chiều.
3. **State Machine 6 bước (`ImageState`):**
   `CREATED` → `VALIDATED` → `DETECTING` → `CRITIQUING` → `ROUTING` → `REPAIRING` → `PROVISIONAL` | `REVIEW_REQUIRED` → `VERIFIED` *(ngoại lệ cô lập theo ảnh: `FAILED` | `CANCELLED`)*.
4. **4 cờ rủi ro Critic chuẩn (`RiskBucket`) & Phân loại Đạt / Không đạt (`QualityStatus`):**
   - `RiskBucket` *(giữ chuẩn kỹ thuật theo `AC04` & `MemoryStat`)*: `SMALL_DENSE` | `MISSING_SUSPECTED` | `AMBIGUOUS` | `LOW_RISK`.
   - `QualityStatus` *(phân tách trực quan cho FE/Reviewer)*:
     - **`PASS`** *(Đạt — dùng được ngay)*: ảnh `PROVISIONAL` (`LOW_RISK` không rơi vào audit, hoặc đã được SAHI/DINO tự sửa thành công tạo `v1` hợp lệ) và ảnh `VERIFIED`.
     - **`NEEDS_REVIEW`** *(Không đạt / Kém — cần người vào review lại)*: ảnh `REVIEW_REQUIRED` (gồm `AMBIGUOUS`, ảnh `SMALL_DENSE`/`MISSING_SUSPECTED` chưa tự sửa đạt, hoặc mẫu `LOW_RISK` được chọn kiểm tra chéo `audit_selected=true`).
     - **`FAIL`** *(Lỗi)*: ảnh hỏng (`is_valid=false`) hoặc xử lý lỗi (`FAILED`).
     - **`PENDING`**: ảnh đang chờ/đang chạy job hoặc bị hủy.
5. **Trạng thái phiên bản nhãn (`AnnotationStatus`):**
   `PROVISIONAL` | `VERIFIED`.
   - Bản **`v0`** (`is_baseline: true`, `version_number: 0`) là bất biến (khóa bởi trigger PostgreSQL).
   - **FE tuyệt đối không tự gắn `VERIFIED` ở client**; chỉ khi gọi `POST /images/{id}/reviews` với `complete: true` (hoặc `import-review` từ CVAT) thì Backend mới tạo phiên bản `VERIFIED`.
6. **Job Status (`JobStatus`):**
   `QUEUED` | `RUNNING` | `COMPLETED` | `COMPLETED_WITH_ERRORS` | `FAILED` | `CANCELLED`.
7. **Dataset / Image Split (`SplitType`):**
   `train` | `val` | `calibration` | `test` | `unassigned` *(tập `test` bị chặn cập nhật `MemoryStat`)*.
8. **Error Envelope thống nhất (4xx / 5xx):**
   ```json
   {
     "error_code": "HTTP_404",
     "message": "Dataset not found",
     "details": {}
   }
   ```
   *(Lỗi `422` validation trả `error_code: "VALIDATION_ERROR"` kèm `details.errors`.)*

---

## 3. Danh sách toàn bộ 22 Endpoints (chia theo 4 màn hình FE)

### Màn hình 1 — Datasets & Jobs (`A2-02`)

| Method | Path | Status | Mô tả ngắn |
|---|---|---|---|
| `GET` | `/health` | `200` / `503` | Kiểm tra kết nối Backend & PostgreSQL (`database: "connected"`) |
| `GET` | `/class-map/default` | `200` | Trả 10 lớp chuẩn BDD100K để prefill form tạo dataset |
| `POST` | `/datasets` | `201` | Tạo Dataset mới (`name`, `split`, `class_map`) |
| `POST` | `/datasets/{dataset_id}/upload` | `201` / `400` | Upload nhiều ảnh `.jpg/.png/.bmp/.webp` hoặc file `.zip` (`multipart/form-data`). Tự kiểm tra Pillow, lọc trùng SHA-256, cô lập ảnh hỏng và chặn ZIP path traversal (`400`) |
| `GET` | `/datasets` | `200` | Danh sách datasets (`?limit=50&offset=0`) |
| `GET` | `/datasets/{dataset_id}` | `200` / `404` | Chi tiết dataset & `validation_report` |
| `POST` | `/jobs` | **`202`** | Tạo Async Job auto-label và **tự động chạy nền** (`best-mvp.pt` → Critic → Orchestrator) |
| `GET` | `/jobs` | `200` | Danh sách jobs (`?dataset_id=...&limit=50&offset=0`) |
| `GET` | `/jobs/{job_id}` | `200` / `404` | Polling tiến độ Job (`status`, `progress_pct`, `processed_count`, `failed_count`, `total_count`, `elapsed_ms`, `error_message`) |
| `GET` | `/jobs/{job_id}/items` | `200` | Danh sách checkpoint từng ảnh trong Job (`?state=FAILED`) |
| `POST` | `/jobs/{job_id}/cancel` | `200` | Hủy Job đang chờ/chạy |
| `POST` | `/jobs/{job_id}/retry` | **`202`** | Chạy lại các ảnh `FAILED`/`CANCELLED` trong Job |

#### Ví dụ Request/Response chính — Màn hình 1

**1. `POST /datasets`**
```json
{
  "name": "bdd100k_demo",
  "description": "BDD100K traffic dataset",
  "split": "train",
  "class_map": {
    "0": "bike", "1": "bus", "2": "car", "3": "motor", "4": "person",
    "5": "rider", "6": "traffic light", "7": "traffic sign", "8": "train", "9": "truck"
  },
  "storage_path": null
}
```

**2. `POST /datasets/{dataset_id}/upload`** *(multipart/form-data)*
- Form fields:
  - `files`: 1 hoặc nhiều file ảnh hoặc `.zip` (bắt buộc)
  - `source_group`: chuỗi tùy chọn (nhóm video/sequence chống leakage)
- Response `201`:
```json
{
  "dataset_id": "<UUID>",
  "uploaded_files": 2,
  "valid_images_added": 2,
  "corrupt_files_added": 0,
  "duplicate_files_skipped": 0,
  "dataset_totals": { "total_files": 2, "valid_images": 2, "corrupt_files": 0, "duplicate_files": 0 },
  "corrupt_details": [],
  "duplicate_details": []
}
```

**3. `POST /jobs`** → `202 Accepted`
```json
{
  "dataset_id": "<DATASET_ID>",
  "max_actions": 1,
  "budget_ms": 30000,
  "audit_seed": 42,
  "audit_ratio": 0.05,
  "model_version": "best-mvp.pt"
}
```
> **Routing mặc định theo 4 cờ Critic:** `LOW_RISK` → `STOP` (`PASS`, + mẫu audit `audit_seed`), `SMALL_DENSE` → **`SAHI`**, `MISSING_SUSPECTED` → **`DINO`** *(chạy CPU tránh OOM MX150 2GB)*, `AMBIGUOUS` → **`REVIEW`** (`NEEDS_REVIEW`).
Response (`GET /jobs/{job_id}` khi xong):
```json
{
  "id": "<JOB_ID>",
  "dataset_id": "<DATASET_ID>",
  "status": "COMPLETED",
  "max_actions": 1,
  "budget_ms": 5000,
  "audit_seed": 42,
  "audit_ratio": 0.05,
  "model_version": "best-mvp:d39aa60491ec",
  "total_count": 2,
  "processed_count": 2,
  "failed_count": 0,
  "elapsed_ms": 8693,
  "progress_pct": 100.0,
  "error_message": null
}
```

---

### Màn hình 2 — Annotation Inspector (`A2-03`)

| Method | Path | Status | Mô tả ngắn |
|---|---|---|---|
| `GET` | `/datasets/{dataset_id}/images` | `200` | Danh sách ảnh (`?quality_status=PASS\|NEEDS_REVIEW\|FAIL\|PENDING&status=&risk_bucket=&audit_selected=&valid_only=false&limit=100&offset=0`) |
| `GET` | `/images/{image_id}` | `200` / `404` | Metadata 1 ảnh (`width`, `height`, `status`, **`quality_status`**, `risk_bucket`, `risk_reasons`, `audit_selected`) |
| `GET` | `/images/{image_id}/file` | `200` / `404` | Trả binary ảnh gốc để gắn vào `<img>` / `<canvas>` |
| `GET` | `/images/{image_id}/annotations` | `200` | Trả toàn bộ phiên bản (`v0`, `v1`, `VERIFIED`) kèm `boxes` (`xyxy`) để toggle Before/After |
| `POST` | `/images/{image_id}/annotations` | `201` | Tạo phiên bản nhãn mới (phục vụ test/adapter; không ghi đè `v0`) |

#### Ví dụ Response `GET /images/{image_id}/annotations`
```json
[
  {
    "id": "<VERSION_ID>",
    "image_id": "<IMAGE_ID>",
    "job_id": "<JOB_ID>",
    "parent_version_id": null,
    "version_number": 0,
    "version_tag": "v0",
    "status": "PROVISIONAL",
    "source": "yolo_baseline",
    "model_version": "best-mvp:d39aa60491ec",
    "is_baseline": true,
    "diff_summary": {},
    "boxes": [
      {
        "id": "<BOX_ID>",
        "class_id": 2,
        "class_name": "car",
        "x1": 386.57,
        "y1": 433.24,
        "x2": 548.68,
        "y2": 575.64,
        "confidence": 0.8572,
        "provenance": "yolo_baseline",
        "diff_status": null,
        "attributes": {}
      }
    ]
  }
]
```

---

### Màn hình 3 — Review Queue, Box Editor & CVAT COCO (`A2-04`)

| Method | Path | Status | Mô tả ngắn |
|---|---|---|---|
| `GET` | `/datasets/{dataset_id}/review-queue` | `200` | Hàng đợi kiểm duyệt ảnh kém (**mặc định trả `quality_status=NEEDS_REVIEW`**; hỗ trợ lọc `?quality_status=&status=&risk_bucket=&audit_selected=&limit=100&offset=0`) |
| `POST` | `/images/{image_id}/reviews` | `201` | Lưu nháp (`complete=false`) hoặc xác nhận toàn ảnh (`complete=true`). **Idempotent theo `review_id`** |
| `GET` | `/datasets/{dataset_id}/export/coco` | `200` | Xuất file COCO 1.0 JSON cho CVAT (`?scope=provisional\|verified\|all&quality_status=PASS\|NEEDS_REVIEW&download=true`) |
| `POST` | `/datasets/{dataset_id}/import-review` | `200` / `400` | Nhập ngược file COCO JSON đã sửa từ CVAT (`multipart/form-data`: `file`, `reviewer`, optional `import_batch_id`) |

#### Ví dụ Request `POST /images/{image_id}/reviews`
```json
{
  "review_id": "22222222-2222-4222-8222-222222222222",
  "base_version_id": "<V0_OR_V1_VERSION_ID>",
  "source": "web_ui",
  "reviewer": "reviewer_01",
  "complete": true,
  "boxes": [
    {
      "class_id": 2,
      "class_name": "car",
      "x1": 386.0,
      "y1": 433.0,
      "x2": 549.0,
      "y2": 576.0,
      "confidence": null,
      "provenance": "human",
      "attributes": {}
    }
  ],
  "notes": "Đã kiểm duyệt đủ toàn ảnh"
}
```
> **Idempotency & Memory Rules (`AC08`/`AC09`):**
> - FE tạo 1 UUID `review_id` cho mỗi lượt xác nhận. Nếu gửi trùng cùng `review_id` (double-click / retry mạng), Backend trả lại kết quả cũ kèm `"idempotent_replay": true` và **không cộng dồn `MemoryStat`**.
> - `complete: false`: chỉ tạo bản nháp `PROVISIONAL`, `"memory_updated": false`, `"memory_skip_reason": "incomplete_review"`.
> - `complete: true`: tạo phiên bản `VERIFIED` riêng, tính `added_boxes`, `modified_boxes`, `removed_boxes`, `edit_rate`, `delta_f1`, `new_fp_rate`, và cập nhật `MemoryStat` (trừ khi `split == "test"`).

#### Cách tải file COCO JSON cho nút Export trên FE
```ts
const downloadUrl =
  `${import.meta.env.VITE_API_BASE_URL}/datasets/${datasetId}/export/coco` +
  `?scope=${scope}&download=true`; // scope: "provisional" | "verified" | "all"
window.open(downloadUrl, "_blank");
```

---

### Màn hình 4 — Agent Trace, MemoryStat & Metrics / Benchmark (`A2-05`)

| Method | Path | Status | Mô tả ngắn |
|---|---|---|---|
| `GET` | `/images/{image_id}/trace` | `200` | Lịch sử các bước `ActionEvent` của 1 ảnh (`step_index`, `state`, `risk_bucket`, `action`, `tool_status`, `utility_score`, `reason`, `latency_ms`, `payload`) |
| `GET` | `/memory` | `200` | Bảng 16 dòng `MemoryStat` (`?risk_bucket=...`): `n`, `k`, `delta_f1`, `fp_rate`, `avg_cost_ms`, `prior_n`, `stat_source` (`cold_prior` \| `val_calibration` \| `observed`) |
| `GET` | `/datasets/{dataset_id}/metrics` | `200` | Tổng hợp chỉ số vận hành (**`quality_summary`** gồm `pass_count`/`needs_review_count`/`fail_count`/`pass_rate`, `status_counts`, `risk_bucket_counts`, `audit_selected_count`, `verified_reviews_count`, `avg_edit_rate`, `box_edits_summary`, `avg_latency_ms`, `ground_truth_status`, `benchmarks`) |
| `GET` | `/benchmarks` | `200` | Danh sách benchmark (`?dataset_id=...`) |
| `POST` | `/benchmarks` | `201` | Lưu kết quả benchmark trên tập GT độc lập (`precision`, `recall`, `f1`, `delta_f1`, `new_fp_rate`, `edit_rate`, `avg_latency_ms`, `unavailable_tools`) |

> **Lưu ý hiển thị UI khi thiếu dữ liệu (`AC16`):**
> - Khi `ground_truth_status === "no_ground_truth"`, FE gắn nhãn rõ `"Chưa có GT"`.
> - Khi `tool_status === "unavailable"` trong Trace (ví dụ `SAHI`/`DINO` chưa cài hoặc OOM) hoặc tên tool nằm trong `unavailable_tools`, FE gắn nhãn rõ `"Tool chưa chạy / Unavailable"`.

---

## 4. Luồng gọi API chuẩn trên FE (End-to-End)

```text
1. GET  /health & GET /class-map/default
2. POST /datasets                              -> dataset_id
3. POST /datasets/{dataset_id}/upload          -> ảnh hợp lệ + báo cáo hỏng/trùng
4. POST /jobs                                  -> 202 + job_id (auto-label chạy nền)
5. Poll GET /jobs/{job_id}                     -> tới khi status = COMPLETED
6. GET  /datasets/{dataset_id}/images          -> chọn ảnh mở Inspector
7. GET  /images/{image_id}/file + /annotations + /trace
8. Duyệt ảnh:
   - Trên Web: GET /datasets/{id}/review-queue -> POST /images/{id}/reviews (complete=true)
   - Qua CVAT: GET /datasets/{id}/export/coco?scope=provisional&download=true
               -> sửa trên CVAT -> POST /datasets/{id}/import-review
9. Xem bảng tổng hợp: GET /memory & GET /datasets/{dataset_id}/metrics & GET /benchmarks
```
