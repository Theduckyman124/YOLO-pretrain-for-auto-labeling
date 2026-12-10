# Báo cáo công việc hằng ngày — agent-1

## A. Thông tin chung

- **Ngày:** 2026-12-09.
- **Vai trò:** agent-1 — AI Engineer.
- **Tài liệu bắt buộc:** đã đọc tài liệu nguồn v1 `docs/`, đặc tả/phân công v2 `docs2/`, `v2/v1-completed-handoff.md`, contract v1 hiện có, `v2/README.md`, `v2/plan.md`, `v2/AGENT_RULES.md`, `v2/TASK_BOARD.md` và mẫu báo cáo.
- **Branch:** `feature/agent-1-v2-t02-features`.
- **Task:** T02, T03, T04, T10, T13, T14 — toàn bộ sáu task của agent-1.
- **Trạng thái:** **REVIEW** cho phần triển khai AI độc lập. Chưa đánh dấu DONE nghiệm thu tích hợp; còn phụ thuộc T01/T09/T12 và GT thật. Tiếp tục triển khai các phần độc lập theo yêu cầu người dùng hoàn thiện toàn bộ task, không dừng code vì thiếu T01.

## B. Những việc đã hoàn thành

| Task | Kết quả triển khai | File chính |
|---|---|---|
| T02 | Đặc trưng v0, năm cờ E/L/M/D/Q, missing signals, phiên bản/hash cấu hình; nhận hai kiểu tọa độ; giữ nguyên input | `ai_engine/active_learning/features.py`, `config.py` |
| T03 | Công thức `min(100,30E+25L+20M+15D+10Q)`, lý do tiếng Việt, `ranking_score`, kiểm tra feature/config | `ai_engine/active_learning/heuristic_scorer.py` |
| T04 | Lọc test/VERIFIED/review mở/invalid v0; top + audit xác định theo seed; xử lý B<=0, K=1, N<B, trùng ID; manifest hash | `ai_engine/active_learning/sampler.py` |
| T10 | Chỉ complete VERIFIED; ghép 1–1 cùng lớp IoU>=0.5, thứ tự IoU/ID; nhãn y, provenance, chi tiết unmatched/sai lớp/vị trí | `ai_engine/active_learning/error_labeler.py` |
| T13 | Logistic Regression + scaler chỉ fit train; chặn leakage theo split/ID/hash/group; data gate và hai cal metric; JSON artifact/hash, inference, fallback | `ai_engine/active_learning/trainer.py` |
| T14 | Freeze/run Python + CLI; cùng pool/v0/y/B; random 5 seed, heuristic/audit, learned/audit; manifest, raw CSV, summary JSON, N/A đúng mẫu số | `ai_engine/active_learning/benchmark.py` |

Các bổ sung đi kèm:

- `ai_engine/active_learning/__init__.py` export interface; `README.md` hướng dẫn đầu vào/đầu ra và trách nhiệm tích hợp.
- `ai_engine/requirements.txt`: thêm `scikit-learn>=1.4,<2`.
- `tests/ai/conftest.py`, `test_active_learning_features.py`, `test_al_features.py`, `test_al_sampler.py`, `test_al_error_labeler.py`, `test_al_trainer_gate.py`, `test_al_benchmark.py`, `test_al_flow.py`.
- 32 tổ hợp heuristic nằm trong `test_al_features.py` (không có file heuristic test tách riêng).
- `tests/fixtures/al_benchmark_synthetic.json`: 12 record tổng hợp có v0/VERIFIED; không phải ảnh/GT BDD100K.
- `docs/ai_benchmark.md`: cập nhật bằng chứng thực thi synthetic và tình trạng thiếu GT thật.
- Báo cáo hiện tại: `v2/report/2026-12-09/agent-1.md`.

Tất cả file thay đổi thuộc phạm vi agent-1. Không thay đổi backend/frontend/contracts/task board, tài liệu nguồn, lịch sử v1 hoặc `source-tool/`. Chưa commit/push/merge.

**Kết quả chạy cuối:** driver synthetic gọi labeler → features → train100/cal30 → lưu artifact → CLI load bằng hash → freeze/run trên 12 record. Exit 0. Model tổng hợp vượt gate, nhưng không thay active pointer. Chi tiết số liệu và lệnh trong `docs/ai_benchmark.md`.

## C. Những việc chưa hoàn thành

Phần code của 6/6 task đã triển khai. Các điều kiện nghiệm thu còn thiếu:

1. **T01 / agent-3:** chưa có `contracts/active_learning_contract.md` và interface v2 chính thức để đối chiếu. B=10, seed=24, random seeds `[24,42,101,202,303]` hiện là mặc định phát triển được ghi rõ; chưa tuyên bố AL-M0 được duyệt.
2. **T09/T12 / agent-3:** cần nối labeler vào transaction Web/CVAT, snapshot feedback active, model registry/activation/rollback và audit log. Thuật toán Python không thay thế ràng buộc PostgreSQL, kiểm tra lineage/bounds/class map hoặc khóa review đồng thời.
3. **T14/N09:** **Chưa kiểm tra (thiếu dữ liệu GT thật)**. Chưa có frozen BDD100K test pool đã VERIFIED toàn ảnh; không có số liệu benchmark thực tế.
4. **Kiểm thử cuối:** lượt full-suite trước có `119 passed, 1 skipped`; chưa chạy lại toàn bộ sau các sửa cuối (ràng buộc match IoU trong feedback, thêm ba test case, chỉnh CLI subparser). Không coi kết quả cũ là PASS của toàn bộ snapshot cuối.
5. **Nghiệm thu hệ thống:** chưa chạy API/DB/UI E2E, CVAT thật, rollback registry, concurrency hoặc Python 3.12. Không tuyên bố N01–N10/AL-IC4 hoàn tất.

Các phụ thuộc được ghi tại báo cáo bàn giao này; chưa gửi thông báo qua dịch vụ bên ngoài.

## D. Bàn giao và thứ tự tích hợp

1. **T01 → AI:** chốt interface/config/split/fixture; ánh xạ các hàm trong package README vào shared contract. Các thuật toán đã sẵn sàng để đối chiếu.
2. **T06:** gọi features → heuristic hoặc model active → `select_round_images`; reserve/recheck ID trong transaction, lưu version/config/hash của lượt chấm điểm.
3. **T09:** validate lineage, tọa độ và class map; sau xác nhận VERIFIED toàn ảnh gọi `compute_error_label`, lưu y/details/label rule/`match_iou_threshold`; vô hiệu feedback cũ bằng `is_active=false`.
4. **T12:** cung cấp snapshot train/cal active với source_group và SHA thật; gọi `train_critic`; chỉ chuyển active khi gate passed trong transaction registry. Rollback bằng artifact cũ cùng hash đã lưu, có audit log.
5. **T14/T15:** chạy freeze/run trên GT thật đã đóng băng; backend đọc `summary.json`, FE hiển thị đúng `N/A`/trạng thái learned.
6. **T16/T17:** chạy lại suite trên snapshot cuối và Python 3.12, tích hợp ≥30 ảnh qua hai vòng với PostgreSQL/Web/CVAT, hoàn tất nghiệm thu. Test luồng 30 record trong `tests/ai/test_al_flow.py` chỉ là mô phỏng thuần Python, không phải E2E thật.

Không có thay đổi API/DB được tự ý áp dụng; không cần sửa chéo file để bàn giao các module AI hiện tại.

## E. Báo cáo kiểm thử

### 1. Self-review

**ĐÃ KIỂM TRA:** đọc các module mới, README và phạm vi thay đổi; `git diff --check` exit 0. File mới chưa tracked đã được đọc trực tiếp và lint, không chỉ dựa vào `git diff`.

### 2. Unit tests

Hai lượt chạy trước các sửa cuối đã có kết quả:

```bash
python -m pytest tests/ai/test_active_learning_features.py tests/ai/test_al_features.py tests/ai/test_al_sampler.py tests/ai/test_al_error_labeler.py tests/ai/test_al_trainer_gate.py tests/ai/test_al_benchmark.py -q
# 102 passed in 1.50s
python -m pytest tests/ai -q
# 119 passed, 1 skipped, 5 warnings in 4.50s
```

**Snapshot cuối: CHƯA TEST lại toàn bộ.** Các test threshold feedback, từng điều kiện metric gate và flow hai vòng được bổ sung sau lượt full-suite trên.

### 3. Integration

**Đã chạy chuỗi module AI trên synthetic:**

```bash
PYTHONPATH=. python /tmp/m24-al-checks-20261209/run_synthetic.py
```

Exit 0. Đây là bằng chứng chương trình chạy liên tiếp, không phải bộ E2E backend. Manifest, model, train/cal inputs, raw CSV và summary nằm trong `/tmp/m24-al-checks-20261209/`; số liệu đã chép vào `docs/ai_benchmark.md` để không phụ thuộc tuổi thọ thư mục tạm.

**DB/API/UI/CVAT/rollback registry: CHƯA TEST.**

### 4. Build

Package Python không có frontend build. Lượt `python -m compileall -q ai_engine/active_learning` trước đã exit 0; chưa chạy lại compileall sau sửa cuối. CLI hiện tại đã thực thi thành công trên Python 3.13.5.

### 5. Lint/type-check

**PASSED** trên snapshot code cuối, Ruff 0.17.6 (cài riêng `/tmp/m24-al-quality`, không sửa dependency runtime):

```bash
/tmp/m24-al-quality/bin/ruff check ai_engine/active_learning tests/ai/conftest.py tests/ai/test_al*.py tests/ai/test_active_learning_features.py --select E,F,I,B,UP --line-length 100 --target-version py312
# All checks passed!
```

Type-check: **CHƯA TEST**, chưa thiết lập riêng mypy/pyright cho package này.

### 6. Tổng hợp kết quả

| Hạng mục | Kết quả | Giới hạn |
|---|---|---|
| Unit AL, lượt trước | 102 passed | Trước sửa cuối |
| Regression toàn `tests/ai`, lượt trước | 119 passed, 1 skipped, 5 warnings | Trước sửa cuối; không gồm backend/FE |
| Synthetic training + CLI cuối | Exit 0 | Train100/cal30, fixture test12; không phải GT thật |
| Cal synthetic | Candidate và active đều PR-AUC=1, yield@6=1 | Gate passed không đồng nghĩa active production |
| Benchmark synthetic random | yield@6/recall@6 mean=0.6, std=0.0816496581 | 5 seed, population std |
| Benchmark synthetic heuristic/learned | Cả hai yield@6=recall@6=5/6 | 5 top + 1 audit |
| Ruff cuối | All checks passed | E,F,I,B,UP; không thay type-check |
| Real benchmark / hệ thống E2E | CHƯA TEST | Thiếu GT thật và tích hợp |

### 7. Lỗi/cảnh báo đã gặp

- Đã chỉnh so sánh float trong test confidence mean dùng approximate; xử lý lỗi lint import/format, zip strict và lambda binding.
- Lượt full-suite trước có một YOLO checkpoint smoke bị skip khi runtime cũ không load/infer checkpoint; test đó bắt exception rồi skip. Chưa lấy log `-ra` ở snapshot cuối để khẳng định exception cụ thể.
- Các warning cũ liên quan dependency runtime (Ultralytics/thop/pkg_resources/distutils); chưa nâng cấp toàn môi trường để tránh ảnh hưởng v1 ngoài phạm vi task.
- Synthetic driver cuối không báo lỗi; không có bằng chứng full-suite cuối nên không khẳng định đã loại hết lỗi.

### 8. Chưa kiểm thử

Full-suite sau sửa cuối, Python 3.12, PostgreSQL concurrency/retry/idempotency, API `409`/`422`, Web/CVAT round-trip, activation/rollback audit, GPU inference và GT thật.

### 9. Regression

Lượt regression AI trước đạt 119 pass/1 skip. Không chỉnh module AI v1; package AL không tự chạy SAHI/DINO hoặc sửa v0. Chưa xác nhận regression của snapshot cuối hoặc của toàn hệ thống FE/BE; quyền xác nhận nghiệm thu chung thuộc agent-3 sau tích hợp.
