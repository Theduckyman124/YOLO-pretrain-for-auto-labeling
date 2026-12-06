# Thiết kế Database PostgreSQL — Dự án M24 (Agent 3 — Backend Dev)

Tài liệu này mô tả chi tiết thiết kế cơ sở dữ liệu **PostgreSQL 16+** cho phân hệ Backend của dự án **M24: Memory-Augmented Agentic AI for Self-Correcting Object Detection Annotation**, bám sát 100% 7 thực thể lõi và các nguyên tắc bất biến trong `docs/M24 - MVP.docx` & `plan.md`.

> **Lưu ý về đổi từ SQLite → PostgreSQL:** Tài liệu kế hoạch gốc đề xuất SQLite cho MVP nhanh (`R04`). Với vai trò **Integration Owner (`agent-3`)**, nếu chốt triển khai bằng PostgreSQL, cần ghi nhận Change Request ngắn và đồng bộ lại `plan.md` / `README.md`.

---

## 1. Sơ đồ quan hệ thực thể (ERD)

```mermaid
erDiagram
    datasets ||--o{ images : "contains"
    datasets ||--o{ jobs : "runs"
    datasets ||--o{ review_events : "receives"
    datasets ||--o{ benchmarks : "evaluated_in"

    jobs ||--o{ job_items : "tracks"
    jobs ||--o{ annotation_versions : "produces"
    jobs ||--o{ action_events : "logs"
    jobs ||--o{ benchmarks : "measured_by"

    images ||--o{ job_items : "checkpointed_in"
    images ||--o{ annotation_versions : "has_versions"
    images ||--o{ action_events : "traces"
    images ||--o{ review_events : "reviewed_by"

    annotation_versions ||--o{ boxes : "contains"
    annotation_versions ||--o{ annotation_versions : "parent_version"
    annotation_versions ||--o{ review_events : "base_or_result"

    boxes ||--o{ boxes : "source_box"

    datasets {
        uuid id PK
        varchar name
        varchar split "train|val|calibration|test|unassigned"
        jsonb class_map "BDD100K class_id -> class_name"
        int valid_images
        int corrupt_files
        int duplicate_files
    }

    images {
        uuid id PK
        uuid dataset_id FK
        int external_image_id "COCO image_id round-trip"
        varchar filename
        char sha256 "dedup per dataset"
        varchar split
        boolean is_valid
        varchar status "6-step state machine"
        varchar risk_bucket "SMALL_DENSE|MISSING_SUSPECTED|AMBIGUOUS|LOW_RISK"
        boolean audit_selected
    }

    jobs {
        uuid id PK
        uuid dataset_id FK
        varchar status "QUEUED|RUNNING|COMPLETED|FAILED|CANCELLED"
        int max_actions
        int budget_ms
        int audit_seed
        float audit_ratio
        int total_count
        int processed_count
        int failed_count
        bigint elapsed_ms
    }

    job_items {
        uuid id PK
        uuid job_id FK
        uuid image_id FK
        varchar state
        int actions_used
        int budget_used_ms
        int retry_count
        text error_message
    }

    annotation_versions {
        uuid id PK
        uuid image_id FK
        uuid job_id FK
        uuid parent_version_id FK
        int version_number "0=v0 immutable"
        varchar version_tag
        varchar status "PROVISIONAL|VERIFIED"
        varchar source
        boolean is_baseline "Trigger-protected"
        jsonb diff_summary
    }

    boxes {
        uuid id PK
        uuid version_id FK
        int class_id
        varchar class_name
        float x1
        float y1
        float x2
        float y2
        float confidence
        varchar provenance "yolo_baseline|sahi|dino|cvat_import|human"
        varchar diff_status "kept|added|modified|removed"
    }

    action_events {
        uuid id PK
        uuid job_id FK
        uuid image_id FK
        int step_index
        varchar state
        varchar risk_bucket
        varchar action "DETECT|CRITIC|SAHI|DINO|REVIEW|STOP|AUDIT"
        varchar tool_status "ok|unavailable|timeout|oom|error|budget_exceeded"
        float utility_score
        text reason
        int latency_ms
    }

    review_events {
        uuid id PK
        uuid review_id UK "Idempotency key"
        uuid dataset_id FK
        uuid image_id FK
        uuid base_version_id FK
        uuid result_version_id FK
        varchar source "web_ui|cvat_import"
        boolean complete "true -> VERIFIED"
        float edit_rate
        float delta_f1
        float new_fp_rate
        boolean memory_updated
    }

    memory_stats {
        uuid id PK
        varchar risk_bucket UK
        varchar action UK
        int n
        int k
        float delta_f1
        float fp_rate
        float avg_cost_ms
        float prior_n
        varchar stat_source "cold_prior|val_calibration|observed"
    }

    benchmarks {
        uuid id PK
        uuid dataset_id FK
        uuid job_id FK
        varchar method
        varchar split
        varchar model_version
        float precision
        float recall
        float f1
        float new_fp_rate
        float edit_rate
        jsonb unavailable_tools
    }
```

---

## 2. Ánh xạ 10 bảng với 7 thực thể chuẩn & Quy tắc nghiệp vụ M24

| # | Bảng PostgreSQL | Nhóm | Vai trò & Quy tắc nghiệp vụ áp đặt ở tầng DB |
|---|---|---|---|
| 1 | `datasets` | **Thực thể lõi #1** | Lưu dataset BDD100K, `class_map` (`JSONB`), `split` (`train`/`val`/`calibration`/`test`), thống kê file hợp lệ/hỏng/trùng (`AC01`). |
| 2 | `images` | Bảng hỗ trợ | Lưu từng ảnh kèm `external_image_id` (khớp round-trip COCO CVAT — `AC10`, `H3`), partial unique index `(dataset_id, sha256) WHERE is_valid = TRUE` chống trùng ảnh, `source_group` chống data leakage (`R05`), state machine 6 bước, 4 cờ rủi ro Critic (`AC04`) và `audit_selected` (`AC05`). |
| 3 | `jobs` | **Thực thể lõi #2** | Lưu job bất đồng bộ (`POST /jobs` → `202`), ngân sách `max_actions`, `budget_ms`, `audit_seed`, `audit_ratio`, progress (`total_count`, `processed_count`, `failed_count`, `elapsed_ms`) (`AC02`, `AC05`). |
| 4 | `job_items` | Bảng hỗ trợ | Checkpoint từng ảnh trong batch 1.000 ảnh BDD100K (`R08`, `H1`); cô lập lỗi từng ảnh, hỗ trợ resume/retry khi chạy dài. |
| 5 | `annotation_versions` | **Thực thể lõi #3** | Tách cứng `status IN ('PROVISIONAL', 'VERIFIED')` (**Rule #1**, `AC08`). Trigger `trg_prevent_baseline_version_mutation` **chặn tuyệt đối UPDATE/DELETE** trên `v0` (`is_baseline = TRUE OR version_number = 0`) (**Rule #2**, `AC06`, `H2`). |
| 6 | `boxes` | **Thực thể lõi #4** | Lưu tọa độ `xyxy` kèm `CHECK (x2 > x1 AND y2 > y1)`, `confidence ∈ [0, 1]`, `provenance`, `diff_status`. Trigger `trg_prevent_baseline_box_mutation` bảo vệ bất biến mọi box thuộc `v0`. |
| 7 | `action_events` | **Thực thể lõi #5** | Ghi dấu vết toàn bộ vòng đời (Critic, Orchestrator utility, SAHI/DINO, fallback `unavailable`/`oom`/`timeout`/`budget_exceeded`, `latency_ms`) phục vụ `GET /images/{id}/trace` (`AC05`, `AC11`). |
| 8 | `review_events` | **Thực thể lõi #6** | Khóa `UNIQUE(review_id)` đảm bảo **idempotency** (`AC09`, `R07`). Constraint `ck_review_memory_only_when_complete` cấm `memory_updated = TRUE` khi `complete = FALSE`. Hỗ trợ cả `web_ui` và `cvat_import`. |
| 9 | `memory_stats` | **Thực thể lõi #7** | Khóa `UNIQUE(risk_bucket, action)` (4 cờ × 4 hành động = 16 dòng). Có sẵn seed **cold-start prior** (`stat_source = 'cold_prior'`, `prior_n = 5.0`) để smoothing và chạy ngay khi chưa có dữ liệu duyệt (`AC07`, `R09`). |
| 10 | `benchmarks` | Bảng hỗ trợ | Lưu kết quả đánh giá trên GT độc lập (`Precision`, `Recall`, `F1`, `new_fp_rate`, `edit_rate`, `avg_latency_ms`) và trường `unavailable_tools` ghi rõ công cụ chưa chạy (`AC16`). |

---

## 3. Ràng buộc bảo vệ 4 nguyên tắc bất biến ngay tại PostgreSQL

1. **Tách biệt `PROVISIONAL` vs `VERIFIED`:** Cột `annotation_versions.status` dùng `CHECK (status IN ('PROVISIONAL', 'VERIFIED'))` và `CHECK (NOT is_baseline OR status = 'PROVISIONAL')`.
2. **Bất biến nhãn gốc `v0`:** Hai trigger `trg_prevent_baseline_version_mutation` và `trg_prevent_baseline_box_mutation` ném ngoại lệ PostgreSQL `check_violation` nếu bất kỳ câu lệnh nào cố `UPDATE`/`DELETE` phiên bản `v0` hoặc box của `v0`.
3. **Chống ô nhiễm & cộng dồn `MemoryStat`:**
   - `review_events.review_id` là `UNIQUE` → gửi trùng trả `idempotent_replay=true`, không cộng dồn lần 2.
   - `ck_review_memory_only_when_complete` chặn cập nhật Memory khi `complete = FALSE`.
   - Tầng service kiểm tra `dataset.split != 'test'` và `image.split != 'test'` trước khi cộng vào `memory_stats` (nếu là tập `test`, ghi `memory_updated = FALSE`, `memory_skip_reason = 'test_split_blocked'`).
4. **Hiệu năng cho batch 1.000 ảnh BDD100K:** Đầy đủ B-Tree index trên toàn bộ khóa ngoại, `(dataset_id, status)`, `(dataset_id, risk_bucket)`, `(job_id, state)`, `(image_id, step_index)` và partial unique index cho SHA-256.
