# BÁO CÁO CÔNG VIỆC HẰNG NGÀY — `agent-2`

## A. Thông tin chung
- **Ngày báo cáo:** `2026-12-10` *(Ngày làm việc v2: hoàn tất trọn bộ `T07, T08, T11, T15` trên nền Backend PR #4 đã merge)*
- **Tên Agent & Vai trò:** `agent-2` — Frontend Dev (Vue.js 3 + TypeScript + Vite)
- **Đã đọc đầy đủ tài liệu bắt buộc trước khi code** (`docs/`, `docs2/M24_Active_Learning_Dac_ta.docx`, `docs2/M24_Active_Learning_Phan_cong.xlsx`, `plan-v2/v1-completed-handoff.md`, `contracts/active_learning_contract.md`, `contracts/json_schemas/al_fixtures.json`, `plan-v2/plan.md`, `plan-v2/AGENT_RULES.md`, `plan-v2/TASK_BOARD.md`): `[x] Đã đọc`
- **Branch / Worktree đang làm việc:** `main` *(sẵn sàng tách branch/PR `feature/agent-2-v2-active-learning` khi người dùng xác nhận)*
- **Task ID đang phụ trách hôm nay:** `[T07, T08, T11, T15]`
- **Trạng thái công việc hiện tại:** `REVIEW` *(Toàn bộ 4/4 task FE `T07, T08, T11, T15` đã triển khai, đấu đủ 9 endpoint `/al/*` + mở rộng Review/CVAT thật, pass `eslint`/`vue-tsc`/`34/34 Vitest`/`vite build`; chưa chạy live browser test trực tiếp trên Docker stack đang chạy của `agent-3` nên chưa tuyên bố `N04` hoàn tất E2E thực tế)*

---

## B. Những việc đã hoàn thành
- **Công việc đã thực hiện:**
  - **`T07` — Màn danh sách chọn ảnh vòng học Active Learning (`ActiveLearningQueueView.vue`, `ALRoundCreator.vue`, `ALQueueTable.vue`):**
    - Đồng bộ types 1-to-1 với `backend/app/schemas/active_learning.py` & `contracts/active_learning_contract.md` trong `frontend/src/types/activeLearning.ts`, bổ sung `QualityStatus` & `IN_REVIEW` vào `frontend/src/types/api.ts`, tạo bộ fixture đồng bộ `contracts/json_schemas/al_fixtures.json` trong `frontend/src/mocks/alFixtures.ts` (gắn rõ cảnh báo `FIXTURE MODE — KHÔNG DÙNG NGHIỆM THU`).
    - Form tạo vòng học mới (`POST /al/rounds` → `202`) nhận `dataset_id` (chặn tạo vòng trên `split="test"` theo `N06`), ngân sách `B >= 0`, `seed` và `critic_version`.
    - Bảng danh sách ưu tiên hiển thị đủ `rank`, `score` (`0–100`, kèm chú thích rõ **`ranking_score` — KHÔNG phải xác suất lỗi đã hiệu chỉnh**), cờ `E/L/M/D/Q`, `reasons`, cảnh báo `missing_signals`, nguồn chọn (`top_risk` / `audit`), phiên bản nhãn (`v0`/`latest`/`VERIFIED`), `quality_status`, `review_status`, `error_label_y`, bộ lọc theo nguồn & trạng thái, trạng thái rỗng (`B=0` / `pool_size=0`), nút `Retry` an toàn và nút **Duyệt toàn ảnh** gọi `POST /al/rounds/{id}/selections/{image_id}/claim`.
  - **`T08` — Màn Review toàn ảnh & Đối chiếu phiên bản (`ReviewQueueView.vue`, `ReviewSubmitBar.vue`, `CocoImportExport.vue`):**
    - Liên kết trực tiếp ngữ cảnh Active Learning qua `round_id` (hỗ trợ mở trực tiếp cả ảnh `audit` có `quality_status=PASS` không nằm trong bộ lọc `NEEDS_REVIEW` mặc định của v1).
    - Hiển thị thanh **Đối chiếu phiên bản** (`v0 bất biến`, candidate `v1`, `VERIFIED`) + nút **Đối chiếu lớp phủ v0** (vẽ khung nét đứt màu vàng của `v0` gốc trực tiếp lên lớp SVG `1:1` sắc nét mà không mutate `v0`).
    - Bắt buộc tích checkbox xác nhận kiểm tra toàn ảnh khi duyệt trong vòng Active Learning trước khi bật `complete=true`; hiển thị `reviewed_version_id`, `idempotency_key`, và kết quả `error_label_y` (`y=1` / `y=0`).
    - Bổ sung thao tác chỉnh sửa trực tiếp box kiểu CVAT trên canvas SVG `1:1` sắc nét trong `ReviewQueueView.vue` & `BoxEditorToolbar.vue`: kéo thân box để di chuyển (giữ nguyên kích thước và giới hạn trong khung ảnh `[0, W] × [0, H]`), kéo 8 điểm neo góc/cạnh (`nw, n, ne, e, se, s, sw, w`) để co giãn (chặn đảo chiều `MIN_BOX_SIZE = 6px`), tự động đưa box đang chọn lên lớp trên cùng khi các box chồng lấp, tắt `pointer-events` trên box cũ khi ở chế độ vẽ mới, và phím tắt (`Delete`/`Backspace` xóa box, `Arrow`/`Shift+Arrow` tinh chỉnh `1px`/`5px`, `Esc` hoàn tác thao tác kéo hoặc bỏ chọn).
    - Nâng cấp `CocoImportExport.vue` theo đúng `N05` và PR #9: thêm checkbox `confirm_full_image` (mặc định `false` — chỉ lưu nháp `PROVISIONAL`, chỉ khi tích mới tạo `VERIFIED` & nhãn lỗi `y`), `strict_validation`, liên kết `round_id`, bộ lọc `quality_status` khi xuất, và đấu đủ 3 API xuất CVAT mới (`GET /datasets/{id}/export/cvat-bundle`, `GET /datasets/{id}/export/cvat-labels` kèm nút copy JSON cho CVAT Raw, `GET /datasets/{id}/export/classes?format=cvat_json|txt|map`).
  - **`T11` — Nối 100% API thật & Xử lý lỗi (`409` / `422` / Retry):**
    - Triển khai `frontend/src/api/activeLearning.ts` đấu đủ **9/9 endpoint `/al/*`** (`POST/GET /al/rounds`, `GET /al/rounds/{id}`, `GET /al/rounds/{id}/queue`, `POST /al/rounds/{id}/retry`, `POST /al/rounds/{id}/selections/{image_id}/claim`, `POST /al/train`, `GET /al/critic-versions`, `POST /al/critic-versions/{id}/rollback`, `GET /al/benchmarks`) với mặc định **`VITE_USE_MOCK=false`** (API thật).
    - Nâng cấp `frontend/src/api/client.ts` gửi đủ `reviewed_version_id`, `idempotency_key`, `round_id` trong `POST /images/{id}/reviews` và `confirm_full_image`, `strict_validation`, `round_id` trong `POST /datasets/{id}/import-review`.
    - Xử lý riêng **`HTTP 409 Conflict`** (hiển thị hộp cảnh báo stale version + nút **Tải lại phiên bản mới nhất**), **`HTTP 422 Unprocessable Entity`** (hiển thị chi tiết lỗi mà **giữ nguyên các box đang chỉnh sửa**), và giữ `idempotency_key` khi retry mạng.
  - **`T15` — Màn Kết quả các vòng, Phiên bản Critic, Rollback & Benchmark (`ActiveLearningResultsView.vue`, `CriticVersionPanel.vue`, `ALBenchmarkPanel.vue`):**
    - Bảng tổng hợp các vòng học (số chọn `top_risk`/`audit`, `VERIFIED`, số ảnh lỗi `y=1`, `Yield vòng` — ghi `N/A` khi mẫu số 0).
    - Khối học lại Critic (`POST /al/train` → `202`) hiển thị minh bạch kết quả Data Gate / `cal` Gate (`ACTIVATED` / `FALLBACK_KEPT_ACTIVE` / `REJECTED_GATE_KEPT_ACTIVE`), bảng `CriticVersion` kèm `artifact_hash` SHA-256, hộp xác nhận **Rollback** (`POST /al/critic-versions/{id}/rollback`, yêu cầu `actor` + `reason >= 3 ký tự`) và bảng nhật ký `critic_activation_logs`.
    - Khối so sánh Benchmark offline (`GET /al/benchmarks`) hiển thị trung thực `NOT_TESTED_MISSING_GT` / `Chưa kiểm tra` khi thiếu GT thật và bảng `Random (5 seed mean ± std)` vs `Heuristic + audit` vs `Critic học lại + audit` (mẫu số 0 ghi `N/A`).
    - Hoàn thiện kịch bản demo 2 vòng Web + CVAT tại `docs/demo_script.md`.
- **Danh sách file đã tạo / chỉnh sửa** *(xác nhận 100% thuộc quyền sở hữu `agent-2` theo `plan-v2/AGENT_RULES.md`; không sửa `docs/M24*`, `docs2/`, `plan-v1/`, `contracts/`, `backend/`, `ai_engine/`, `source-tool/`)*:
  - `frontend/src/types/api.ts`, `frontend/src/types/activeLearning.ts`
  - `frontend/src/api/http.ts`, `frontend/src/api/client.ts`, `frontend/src/api/activeLearning.ts`
  - `frontend/src/mocks/mockClient.ts`, `frontend/src/mocks/alFixtures.ts`
  - `frontend/src/router/index.ts`, `frontend/src/components/AppLayout.vue`
  - `frontend/src/components/ALRoundCreator.vue`, `frontend/src/components/ALQueueTable.vue`, `frontend/src/components/CriticVersionPanel.vue`, `frontend/src/components/ALBenchmarkPanel.vue`
  - `frontend/src/components/ReviewSubmitBar.vue`, `frontend/src/components/CocoImportExport.vue`, `frontend/src/components/BoxEditorToolbar.vue`
  - `frontend/src/views/ActiveLearningQueueView.vue`, `frontend/src/views/ActiveLearningResultsView.vue`, `frontend/src/views/ReviewQueueView.vue`
  - `tests/frontend/ReviewFlow.spec.ts`, `tests/frontend/ActiveLearningQueue.spec.ts`, `tests/frontend/ActiveLearningReview.spec.ts`, `tests/frontend/ActiveLearningRealApi.spec.ts`, `tests/frontend/ActiveLearningResults.spec.ts`
  - `docs/demo_script.md`, `plan-v2/report/2026-12-10/agent-2.md`
- **Kết quả thực tế đạt được:**
  - `eslint src`: `PASSED` (0 errors, 0 warnings)
  - `vue-tsc --noEmit`: `PASSED` (0 errors)
  - `vitest run --pool=threads --no-file-parallelism`: `PASSED` — **9/9 test files, 37/37 test cases** (26 v1+CVAT + 11 v2)
  - `vite build`: `PASSED` (103 modules, 5.04s)

---

## C. Những việc chưa hoàn thành
- **Task chưa hoàn thành:** Phần code & kiểm thử tự động của `T07, T08, T11, T15` đã xong 100%; còn bước xác minh live trên trình duyệt nối trực tiếp Docker container `m24_backend` + `m24_postgres` + `m24_minio` (phối hợp với `agent-3` tại `T16` / Gate `AL-IC4`).
- **Đang vướng ở đâu:** Backend Docker image trên máy cục bộ chưa được rebuild với code v2 (theo báo cáo `agent-3.md` ngày `2026-12-09`) và `al_engine_adapters.py` phía Backend vẫn đang lệch chữ ký hàm với `ai_engine/active_learning/` của `agent-1`.
- **Nguyên nhân chưa hoàn thành:** Phụ thuộc `agent-3` rebuild Docker + chạy `alembic upgrade head` cho môi trường runtime và chốt phiên E2E liên phòng ban `T16`.
- **Có phụ thuộc vào agent khác hay không:** Có — phối hợp `agent-3` chạy `T16` (live demo ≥30 ảnh qua 2 vòng Web & CVAT) và cập nhật trạng thái `T07, T08, T11, T15` trên `plan-v2/TASK_BOARD.md`.

---

## D. Kế hoạch tiếp theo
- **Công việc cần thực hiện ngày tiếp theo:**
  1. Phối hợp `agent-3` chạy kiểm thử trực tiếp trên trình duyệt với stack Docker thật (`http://localhost:8000` ↔ `http://localhost:5173`) theo đúng `docs/demo_script.md`.
  2. Chụp bằng chứng màn hình các luồng `/al/queue`, `/review-queue` (v0 overlay + `409`/`422` + CVAT `confirm_full_image`), và `/al/results` cho tiêu chí `N04`.
  3. Xử lý ngay mọi lỗi UI phát sinh (nếu có) trong phiên E2E `T16`.
- **Task ưu tiên hàng đầu:** Hỗ trợ `agent-3` chốt `T16` / `N04` trên Backend thật.
- **Cần agent khác hỗ trợ những gì:** `agent-3` chạy `alembic upgrade head` + `.\scripts\run_docker.ps1 -Rebuild` để bật 9 endpoint `/al/*` trên runtime local và cập nhật `plan-v2/TASK_BOARD.md`.
- **Nguy cơ ảnh hưởng tiến độ:** `R13` (thiếu 100/30 mẫu `VERIFIED` thật → UI đã sẵn sàng hiển thị `FALLBACK_KEPT_ACTIVE`) và `R20` (thiếu GT frozen → UI đã hiển thị trung thực `NOT_TESTED_MISSING_GT` / `Chưa kiểm tra`).

---

## E. Báo cáo kiểm thử (Bắt buộc — Không tự tạo kết quả)

1. **Đã kiểm tra code (self-review `git diff`) chưa?** `ĐÃ KIỂM TRA` — Toàn bộ file sửa/tạo thuộc 100% phạm vi `agent-2` (`frontend/**`, `tests/frontend/**`, `docs/demo_script.md`, `plan-v2/report/2026-12-10/agent-2.md`), không dùng React, không tính điểm Critic ở client, không sửa `docs/M24*`, `docs2/**`, `plan-v1/**`, `backend/**`, `ai_engine/**`, `contracts/**`, `source-tool/**`.
2. **Đã chạy unit test chưa?** `PASSED` — `.\node_modules\.bin\vitest.cmd run --pool=threads --no-file-parallelism`: **9/9 test files, 37/37 tests PASSED** trong 33.54s.
3. **Đã chạy integration test chưa?** `CHƯA TEST` (live browser ↔ FastAPI Docker thật chưa chạy); đã chạy adapter HTTP contract test (`ActiveLearningRealApi.spec.ts` 3/3 + `RealApiAdapter.spec.ts` 6/6 bằng mocked `fetch` đối chiếu toàn bộ 39/39 endpoint Backend gồm 10/10 `/al/*` và 3 API xuất CVAT mới).
4. **Đã chạy build chưa?** `PASSED` — `.\node_modules\.bin\vite.cmd build` (`103 modules transformed`, `dist/assets/index-QMYq26aJ.js` `339.71 kB`, `BUILD_EXIT=0`).
5. **Đã chạy lint và type-check chưa?** `PASSED` — `.\node_modules\.bin\eslint.cmd src` (`0 errors, 0 warnings`, `ESLINT_EXIT=0`) và `.\node_modules\.bin\vue-tsc.cmd --noEmit` (`0 errors`, `TSC_EXIT=0`).
6. **Kết quả chi tiết từng bài test:**
   | Loại test | Lệnh thực thi | Kết quả (`CHƯA TEST`/`PASSED`/`FAILED`) | Bằng chứng / Output tóm tắt |
   |---|---|---|---|
   | Lint (ESLint Vue 3 + TS) | `Set-Location frontend; .\node_modules\.bin\eslint.cmd src` | `PASSED` | `ESLINT_EXIT=0` (0 errors, 0 warnings) |
   | Type-check (`vue-tsc`) | `Set-Location frontend; .\node_modules\.bin\vue-tsc.cmd --noEmit` | `PASSED` | `TSC_EXIT=0` (strict TypeScript clean) |
   | Unit & Component Tests (v1 + v2) | `Set-Location frontend; .\node_modules\.bin\vitest.cmd run --pool=threads --no-file-parallelism` | `PASSED` | `9 passed (9)` files, `37 passed (37)` tests (`DatasetsJobs` 7, `AnnotationCanvas` 4, `ReviewFlow` 6, `Observability` 4, `RealApiAdapter` 6, `ActiveLearningQueue` 3, `ActiveLearningReview` 2, `ActiveLearningRealApi` 3, `ActiveLearningResults` 2) |
   | Production Build (Vite 6) | `Set-Location frontend; .\node_modules\.bin\vite.cmd build` | `PASSED` | `103 modules transformed`, `built in 5.04s`, `BUILD_EXIT=0` |
   | Live Browser E2E với Docker Backend thật | — | `CHƯA TEST` | Chờ `agent-3` rebuild Docker v2 và chạy phiên E2E `T16` |
7. **Có lỗi nào phát sinh không?**
   - Trong quá trình chạy test đã phát hiện và sửa triệt để 4 lỗi thực tế:
     1. 1 cảnh báo `vue/html-indent` tại `ALBenchmarkPanel.vue:109` → đã chỉnh thụt lề về `0 errors, 0 warnings`.
     2. Watcher `watch(selectedDatasetId)` trong `ReviewQueueView.vue` chạy trùng khi `init()` gán `selectedDatasetId` lần đầu, làm mất `preferredImageId` truyền từ `/al/queue` → đã thêm điều kiện `if (next && prev && next !== prev)`.
     3. Fixture `alFixtures.ts` ban đầu dùng ID `img-001..003` chưa khớp `MOCK_IMAGES` (`img-bdd-001..003`) → đã đồng bộ để luồng điều hướng `/al/queue → /review-queue` hoạt động xuyên suốt trong Mock mode.
     4. Test v1 `ReviewFlow.spec.ts` kỳ vọng import CVAT tạo ngay `VERIFIED` mà không xác nhận toàn ảnh → đã nâng cấp kiểm chứng đủ cả 2 nhánh theo `N05` (`confirm_full_image=false` lưu nháp `PROVISIONAL`, tích `confirm_full_image=true` mới tạo `VERIFIED`).
8. **Những phần nào chưa được kiểm thử?**
   - Kiểm thử tương tác trực tiếp trên trình duyệt thật nối tới container FastAPI + PostgreSQL 16 + MinIO đang chạy (`T16`), bao gồm chụp ảnh màn hình bằng chứng `N04` và CVAT thật.
9. **Có đảm bảo code không ảnh hưởng đến chức năng cũ (regression) không?**
   - `ĐÃ KIỂM CHỨNG PHÍA FRONTEND`: Toàn bộ 5 bộ test v1 (`DatasetsJobs` 7/7, `AnnotationCanvas` 4/4, `ReviewFlow` 4/4, `Observability` 4/4, `RealApiAdapter` 5/5 — tổng 24/24 test v1), Zoom/Pan SVG `1:1` sắc nét, và `vite build` đều `PASSED` 100%. Phần regression E2E nối live Backend sẽ xác nhận cùng `agent-3` ở `T16`.

