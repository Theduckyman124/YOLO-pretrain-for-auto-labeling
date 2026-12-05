# BÁO CÁO CÔNG VIỆC HẰNG NGÀY — `agent-1` (AI ENGINEER)

## A. Thông tin chung
- **Ngày báo cáo:** `2026-12-05`
- **Tên Agent & Vai trò:** `agent-1` — AI Engineer
- **Đã đọc docs/ và plan trước khi code:** Đã đọc; đặc tả DOCX/XLSX, `plan.md`, `AGENT_RULES.md`, `TASK_BOARD.md`.
- **Branch / Worktree đang làm việc:** `ntduc` (repo hiện đang ở nhánh này; chưa có worktree `feature/agent-1-*`).
- **Checkpoint do quản lý cung cấp:** `best-mvp.pt`, 5,438,469 bytes, SHA-256 `d39aa60491eccca21bd45b5505fa9ee867fc724c25c8608fa062239fa312de4e`; archive metadata nhận diện YOLO26n và 10 class names BDD100K.
- **Trạng thái chung:** `IN_PROGRESS` — đã triển khai phần lớn AI library và unit tests; nghiệm thu inference/benchmark/E2E/batch còn bị chặn bởi dependency, shared contracts, backend và dataset/GT chưa có.

## B. Những việc đã hoàn thành
- **Đã triển khai theo task:**
  - `A1-01`: `YOLODetector` nhận checkpoint cố định, chọn CUDA/CPU, trả box `xyxy`, class, confidence, `model_version`, latency và nhãn `v0`/`PROVISIONAL`.
  - `A1-02`: validator COCO/image kiểm tra ảnh hỏng, thiếu, SHA-256 trùng, class, bbox biên, tên đường dẫn an toàn; converter xuất YOLO labels, `data.yaml`, manifest, split theo source/video/sequence và từ chối chạy nếu thiếu metadata nhóm nguồn.
  - `A1-03`: script fine-tune có seed/config/checkpoint metadata; fixture Critic tổng hợp và COCO hợp lệ/không hợp lệ.
  - `A1-04`: Critic bốn bucket, SAHI/DINO adapters báo `unavailable` rõ ràng khi lỗi/thiếu dependency/model, merge/diff không mutate baseline.
  - `A1-05`: IoU matching, Precision/Recall/F1, delta F1, new-FP, edit rate, cold prior, smoothing và chặn cập nhật từ `split=test`.
  - `A1-06`: evaluator ghi hash/config/split/metrics từ Ultralytics; chưa chạy trên GT.
- **File được tạo/sửa trong phạm vi agent-1:** `ai_engine/**`, `training/**`, `tests/ai/**`, `tests/fixtures/**`, `docs/ai_benchmark.md`, báo cáo này.
- **Kết quả kiểm thử thực tế:** lần chạy cuối `python -m pytest tests/ai -q -rs` → `17 passed, 1 skipped`; `python -m compileall -q ai_engine training tests/ai` → thành công; `git diff --check` → không có whitespace error.
- **Checkpoint:** metadata được đọc an toàn từ archive; SHA-256 và model/class metadata ghi ở `docs/ai_benchmark.md`. Không có benchmark metric được tuyên bố.

## C. Những việc chưa hoàn thành / Blocker

| Task | Trạng thái | Còn thiếu / nguyên nhân |
|---|---|---|
| `A1-01` | `BLOCKED` nghiệm thu inference | Runtime hiện tại `ultralytics==8.0.0` không tải được YOLO26 checkpoint dưới PyTorch hiện tại (`UnpicklingError` do `weights_only`); package requirement đã ghi `ultralytics>=8.4.0`, nhưng môi trường chưa được cập nhật. `contracts/` và ảnh giao thông thật cũng chưa có. Smoke test được skip với lý do cụ thể, không báo pass. |
| `A1-02` | `BLOCKED` nghiệm thu dữ liệu thật | Không có 1.000 ảnh BDD100K, GT COCO hay source/sequence metadata và shared `class_map.json`; chỉ test bằng bộ dữ liệu synthetic trong pytest. |
| `A1-03` | `IN_PROGRESS` | Script/config có; chưa chạy training smoke vì không có dataset và Ultralytics runtime phù hợp. QA fixtures hiện là synthetic, chưa có ≥30 ảnh BDD100K, ảnh corrupt/duplicate thật hoặc QA pack dùng được làm benchmark. Checkpoint user gửi được tích hợp làm inference checkpoint mặc định. |
| `A1-04` | `IN_PROGRESS` | Logic unit test pass; chưa có SAHI runtime smoke, DINO local weights/dependency hoặc ảnh thật. DINO hiện trả unavailable khi model path thiếu. |
| `A1-05` | `IN_PROGRESS` | Metric/calibration unit tests pass; chưa đối chiếu độc lập với GT thật / backend MemoryStat. |
| `A1-06` | `BLOCKED` benchmark | Evaluator đã viết, nhưng không có GT split; checkpoint cũng chưa load được bằng runtime hiện tại. Không có Precision/Recall/F1/mAP thật để ghi. |
| `A1-07` | `BLOCKED` E2E | `A3-04`, `A3-06`, backend API và ≥30 ảnh BDD100K chưa có trong checkout; chưa viết/chạy E2E nhắm tới API chưa được cung cấp. |
| `A1-08` | `BLOCKED` batch D3 | Cần A1-07, `A3-07`, backend chạy thật và bộ 1.000 ảnh/GT; chưa thể chạy hoặc tuyên bố 0 crash/OOM. |

Shared `contracts/` chưa tồn tại; các mapping trong `ai_engine` bám tên trường của `plan.md` ở mức nội bộ và cần đối chiếu/adapt sau khi Integration Owner chốt `contracts/ai_interface.py` và `class_map.json`. Checkpoint `best-mvp.pt` là tệp không được commit theo quy tắc dự án; hiện vẫn là untracked artifact.

## D. Kế hoạch tiếp theo
1. Nhận đường dẫn 1.000 ảnh + COCO GT, class map chuẩn và metadata video/sequence; chạy validator rồi tạo manifest/split 800/100/100 theo nhóm nguồn.
2. Cài runtime Ultralytics tương thích YOLO26 (`ai_engine/requirements.txt` yêu cầu `>=8.4.0`) trong môi trường dự án được quản lý; chạy smoke inference trên ảnh giao thông thật.
3. Đồng bộ output với shared contract sau M0; chạy SAHI thật nếu khả dụng, ghi DINO unavailable nếu thiếu weights/VRAM.
4. Chạy benchmark trên val độc lập, khóa model/config/hash và cập nhật số liệu thật vào `docs/ai_benchmark.md`.
5. Khi backend/API và 30 ảnh có mặt, hoàn thành A1-07 E2E; sau khi gate D2 qua và dữ liệu đủ, chạy batch 1.000 ảnh cho A1-08.
- **Task ưu tiên:** mở blocker dữ liệu/runtime/contract để nghiệm thu A1-01/A1-02, rồi A1-06; A1-07/08 phụ thuộc backend và gate tích hợp.
- **Yêu cầu đầu vào:** đường dẫn dataset + GT + video/sequence metadata; class map chuẩn; shared contracts từ `agent-3`; môi trường Ultralytics YOLO26 tương thích; server/backend cho E2E.
- **Rủi ro:** không đánh giá checkpoint hay chạy E2E trên synthetic data thay cho BDD100K/GT thật.

## E. Báo cáo kiểm thử (không suy đoán kết quả)
1. **Self-review `git diff`:** Đã rà soát các tệp mới trong phạm vi `agent-1`; chưa có thay đổi của agent khác trong diff.
2. **Unit tests:** `PASSED` cho logic synthetic — `python -m pytest tests/ai -q -rs` → 17 passed, 1 skipped.
3. **Integration tests:** `CHƯA TEST` — backend và shared contracts chưa có.
4. **Build:** `N/A` — Python package, chưa có build pipeline.
5. **Lint/type-check:** `CHƯA TEST` — repo chưa có cấu hình lint/type-check cho phân hệ.
6. **Kết quả từng nhóm:**

   | Loại test | Lệnh | Kết quả | Bằng chứng |
   |---|---|---|---|
   | Unit/logic AI và data prep | `python -m pytest tests/ai -q -rs` | `PASSED` | 17 passed; kiểm thử metrics, critic, merge, calibration, fixture, dataset synthetic. |
   | Checkpoint inference | Bao gồm trong pytest `test_yolo_detector.py` | `BLOCKED` (pytest skip) | `UnpicklingError`: Ultralytics 8.0.0 + PyTorch serialization mặc định không tải checkpoint YOLO26. Không có detection output. |
   | Bytecode compilation | `python -m compileall -q ai_engine training tests/ai` | `PASSED` | Không lỗi cú pháp. |
   | Dataset 1k / benchmark | Chưa chạy | `CHƯA TEST` | Không có dataset/GT. |
   | Backend E2E | Chưa chạy | `CHƯA TEST` | Backend/contracts/API chưa có. |

7. **Lỗi phát sinh:** Trong lúc phát triển, test converter ban đầu bắt nhầm ID COCO category 1-based với YOLO class ID 0-based; đã sửa mapping theo tên category và chạy lại toàn bộ. Trạng thái cuối: 17 test pass. Checkpoint smoke còn bị chặn bởi runtime incompatibility nêu trên. Đã thử cài Ultralytics mới trong `/tmp`; pip không truy cập được `pypi.org` do DNS/network bị chặn. Ultralytics cũng phát một số warning dependency/deprecation.
8. **Chưa được kiểm thử:** model inference thật sau runtime upgrade; SAHI thật; DINO model thật; split/manifest trên BDD100K 1k; benchmark GT; fine-tune smoke; CVAT/API contract integration; E2E ≥30 và batch 1.000 ảnh.
9. **Regression:** chưa có chức năng cũ hoặc backend tích hợp để chạy regression; chưa thể xác nhận regression ngoài các unit tests mới.
