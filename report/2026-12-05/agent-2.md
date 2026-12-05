# BÁO CÁO CÔNG VIỆC HẰNG NGÀY — `agent-2` (FRONTEND DEV — D1/D2)

## A. Thông tin chung
- **Ngày báo cáo:** `2026-12-05`
- **Tên Agent & Vai trò:** `agent-2` *(AI Developer 2 — Frontend Dev: Vue.js 3 / TypeScript Web App, Inspector, Review Queue & CVAT COCO, Benchmark & Trace)*
- **Đã đọc đầy đủ tài liệu trong `docs/` (`docs/M24 - MVP.docx`, `docs/M24_MVP_2_ngay_BE_FE.xlsx`), `plan.md` và đề bài M24 chính thức trước khi code:** `[x] Đã đọc`
- **Branch / Worktree đang làm việc:** `feature/agent-2-d1` *(tách từ `main` `01bc8d8`)*
- **Task ID đã triển khai:** `A2-01`, `A2-02`, `A2-03`, `A2-04`, `A2-05` *(M24: `FE01`..`FE05`)*
- **Trạng thái công việc hiện tại:** `REVIEW` *(Đã hoàn tất toàn bộ luồng End-to-End Frontend theo đề bài M24 — Upload & Auto-Label → Jobs Polling → Annotation Inspector `v0`/`v1` → Review Queue, Box Editor & CVAT COCO 1.0 Round-Trip → Benchmark `Time Saved` / `Precision-Recall-F1` / `Correction Rate` + Agent Trace + `MemoryStat` ở chế độ MOCK; đạt 17/17 Vitest, 0 lỗi lint/tsc/build; chờ `agent-3` khóa `contracts/` tại `A3-00` và mở FastAPI thật để kiểm chứng `IC1`/`IC2` và chuyển mặc định `VITE_USE_MOCK=false` trước khi chốt `DONE`)*

---

## B. Những việc đã hoàn thành
- **Công việc đã thực hiện:**
  - **`A2-01` (Vue.js 3 / TypeScript / Vite + Light-First Neutral Studio Layout + Typed API Client + Stateful Mock):**
    - Khởi tạo dự án Vue.js 3 (`<script setup lang="ts">`), TypeScript strict, Vite 6, Vue Router 4, ESLint 9 (`eslint-plugin-vue`), `vue-tsc`, Vitest + `@vue/test-utils`.
    - Refactor toàn bộ giao diện sang chuẩn **Light-First Neutral Studio** (kiểu Vercel / Label Studio / Roboflow): mặc định Light Mode phẳng trung tính (`#fafafa` / `#ffffff`, viền `1px` hairline `#e4e4e7`, bo góc gọn `6–8px`, `tabular-nums`, bỏ toàn bộ gradient tím–cyan, glow, glassmorphism, dot-grid, hero banner và emoji), giữ nền xám than phẳng `#121215` riêng cho vùng soi ảnh/vẽ bbox, hỗ trợ chuyển nhanh Dark Mode phẳng chuẩn Linear (`#09090b`) và banner đỏ **`MOCK MODE — KHÔNG DÙNG NGHIỆM THU`**.
    - Định nghĩa đầy đủ kiểu hợp đồng trong `frontend/src/types/api.ts`, `frontend/src/api/client.ts` và `frontend/src/mocks/mockClient.ts` bám sát `docs/M24 - MVP.docx`, `plan.md` và đề bài M24 (state machine 6 bước, 4 cờ Critic, COCO 1.0 export/import, `review_id` idempotency, chặn `MemoryStat` trên `split=test`, `Time Saved`, `Precision/Recall/F1`, `Correction Rate`).
  - **`A2-02` (Upload Images & Auto-Label 1-click + Async Job Polling):**
    - Bỏ trang quản lý Dataset dư thừa (do mô hình YOLO đã train trên Colab), thay bằng trang chủ **`UploadLabelView.vue` (`/upload`)**: kéo thả 1 hoặc nhiều ảnh / chọn cả thư mục / file `.zip` → xem trước lưới thumbnail ảnh thật (`URL.createObjectURL`) → bấm 1 nút **"Upload & Chạy Model Auto-Label"** (`POST /datasets` + tự chạy `POST /jobs` `202` + polling trực tiếp) → click thẳng vào từng ảnh kết quả trong `InspectorView.vue`.
    - Xây `JobProgressPanel.vue` & `JobsView.vue`: Pipeline Stepper 6 bước, polling `GET /jobs/{id}` tự dừng & dọn timer trong `onUnmounted`, hỗ trợ **Hủy Job**, **Retry ảnh lỗi** và bảng lỗi từng ảnh cô lập.
  - **`A2-03` (Annotation Inspector: Overlay `xyxy` & Before/After `v0`/`v1`/`VERIFIED`):**
    - Xây `frontend/src/utils/geometry.ts`, `AnnotationCanvas.vue`, `VersionDiffToggle.vue`, `BoxListPanel.vue`, `InspectorView.vue`: dải thumbnail filmstrip lọc theo 4 cờ Critic, hiển thị `audit_selected`, 4 chế độ đối chiếu (**Đơn phiên bản / Diff Overlay / Thanh kéo Split `curtain_slider` / So sánh song song Before–After**), nút ẩn/hiện HUD và lối tắt mở thẳng ảnh sang **Review & Export CVAT**.
  - **`A2-04` (Review Queue, Box Editor & Vòng lặp CVAT COCO 1.0 — `FE04`):**
    - Xây `BoxEditorToolbar.vue`: chuyển đổi chế độ **Chọn / Sửa Box** và **+ Vẽ Box mới** kéo thả trực tiếp trên SVG, đổi lớp theo 10 class BDD100K, chỉnh tọa độ `x1/y1/x2/y2`, xóa box và hoàn tác.
    - Xây `ReviewSubmitBar.vue`: hiển thị `review_id` ổn định (UUID + nút `New ID`), phân biệt rõ **Lưu nháp (`complete=false`)** (giữ nguyên `PROVISIONAL`, không ghi `MemoryStat`) với **Xác nhận toàn ảnh (`complete=true`)** (trạng thái `VERIFIED` lấy từ phản hồi server, cập nhật `MemoryStat` đúng 1 lần theo `review_id`, gắn nhãn `Idempotent replay` nếu gửi trùng, và chặn cập nhật `MemoryStat` trên `split=test`).
    - Xây `CocoImportExport.vue`: **Convert & Export COCO 1.0 JSON** (`provisional`/`verified`/`all`, bbox chuẩn `[x, y, w, h]`, tải file `.json` thật) + hướng dẫn 3 bước import vào CVAT + **Import Review từ CVAT (`POST /datasets/{id}/import-review`)** kiểm tra hợp lệ JSON/schema/`image_id`/`category_id`, tạo phiên bản `VERIFIED`, tính `correction_rate` và cập nhật `MemoryStat`.
    - Xây `ReviewQueueView.vue`: hàng đợi lọc theo trạng thái (`NEEDS_REVIEW`/`PROVISIONAL`/`VERIFIED`) và 4 Risk Bucket, hỗ trợ query `?dataset_id=...&image_id=...`.
  - **`A2-05` (M24 Benchmark, Agent Trace & `MemoryStat` — `FE05`):**
    - Xây `MetricsBenchmarkTable.vue`: 4 KPI Benchmark bám sát đề bài M24 (**`Time Saved`** Baseline thủ công → Pilot + thanh tiến độ trực quan, **`Precision / Recall / F1`** kèm nhãn minh bạch **`"Chưa có GT"`** khi thiếu ground truth độc lập — tuyệt đối không bịa số, **`Correction Rate / Edit Rate`** kèm breakdown `+thêm / ~sửa / -xóa`, **`Avg Latency & Checkpoint`** kèm cảnh báo **`Unavailable: DINO`**), cùng bảng so sánh chi tiết Baseline → Pilot → `VERIFIED`.
    - Xây `MemoryStatsTable.vue`: bảng kinh nghiệm theo `(risk_bucket, action)` với `(n, k, tỷ lệ hữu ích, ΔF1, fp_rate, avg_cost_ms)` và nhãn nguồn `cold_prior` vs `observed (VERIFIED)`.
    - Xây `AgentTraceTable.vue`: nhật ký quyết định `ActionEvent` có bộ lọc theo Action (`SAHI`/`DINO`/`REVIEW`/`STOP`) và Risk Bucket, hiển thị utility, latency/budget, version `in → out` và cờ `fallback_review`/`unavailable`.
    - Hoàn thiện `ObservabilityView.vue` ghép đầy đủ 3 khu vực và cập nhật sidebar `AppLayout.vue`.
- **Danh sách file đã tạo / chỉnh sửa** *(100% thuộc quyền sở hữu của `agent-2` theo `AGENT_RULES.md`; không chạm `docs/M24*`, `contracts/`, `backend/`, `ai_engine/`, `plan.md`, `TASK_BOARD.md`)*:
  - `frontend/.gitignore`, `frontend/.env.example`, `frontend/package.json`, `frontend/package-lock.json`, `frontend/tsconfig.json`, `frontend/tsconfig.app.json`, `frontend/tsconfig.node.json`, `frontend/vite.config.ts`, `frontend/eslint.config.js`, `frontend/index.html`
  - `frontend/src/main.ts`, `frontend/src/App.vue`, `frontend/src/style.css`, `frontend/src/router/index.ts`
  - `frontend/src/types/api.ts`, `frontend/src/api/http.ts`, `frontend/src/api/client.ts`, `frontend/src/utils/geometry.ts`
  - `frontend/src/mocks/fixtures.ts`, `frontend/src/mocks/mockClient.ts`
  - `frontend/src/components/AppLayout.vue`, `DatasetUploader.vue`, `JobProgressPanel.vue`, `AnnotationCanvas.vue`, `VersionDiffToggle.vue`, `BoxListPanel.vue`, `BoxEditorToolbar.vue`, `ReviewSubmitBar.vue`, `CocoImportExport.vue`, `MetricsBenchmarkTable.vue`, `MemoryStatsTable.vue`, `AgentTraceTable.vue`
  - `frontend/src/views/UploadLabelView.vue`, `JobsView.vue`, `InspectorView.vue`, `ReviewQueueView.vue`, `ObservabilityView.vue`
  - `tests/frontend/DatasetsJobs.spec.ts`, `tests/frontend/AnnotationCanvas.spec.ts`, `tests/frontend/ReviewFlow.spec.ts`, `tests/frontend/Observability.spec.ts`
  - `report/2026-12-05/agent-2.md`
- **Kết quả thực tế đạt được:** Toàn bộ 5 kiểm tra tĩnh & tự động (`eslint tests/frontend`, `eslint src`, `vue-tsc --noEmit`, `vitest run` **17/17 test across 4 spec files**, `vite build`) đều **PASSED** với mã thoát `0` (0 lỗi, 0 cảnh báo).

---

## C. Những việc chưa hoàn thành
- **Task chưa chuyển sang `DONE` hoàn toàn:**
  - `A2-01`..`A2-05` (đã hoàn tất toàn bộ UI, luồng end-to-end & unit test ở chế độ MOCK; chưa nối kiểm chứng HTTP thật với FastAPI của `agent-3` tại `IC1`/`IC2` và chưa chuyển mặc định `VITE_USE_MOCK=false` trong `.env.example` do backend chưa chạy).
  - `A2-06` (UI Regression ≥30 ảnh trên backend thật & viết `docs/demo_script.md` — chờ `IC2`).
- **Đang vướng ở đâu:** Hiện repo chưa có thư mục `contracts/` (`A3-00`) và chưa có FastAPI server (`A3-01`..`A3-05`) trên `origin/main` nên chưa thể chạy integration test với API thật.
- **Nguyên nhân chưa hoàn thành phần nối API thật:** Phụ thuộc đầu ra từ `agent-3` (`A3-00`..`A3-05`) và đầu ra từ `agent-1` (`A1-01`..`A1-04`).
- **Có phụ thuộc vào agent khác hay không:** Có — `agent-3` (`A3-00`..`A3-05`) và `agent-1` (`A1-01`..`A1-04`).

---

## D. Kế hoạch tiếp theo
- **Công việc cần thực hiện tiếp theo:**
  1. Ngay khi `agent-3` commit `contracts/` (`A3-00`) và mở FastAPI (`A3-01`..`A3-05`), đối chiếu 1-1 `frontend/src/types/api.ts` + `frontend/src/api/client.ts`, chuyển `VITE_USE_MOCK=false` làm mặc định và chạy integration test `IC1`/`IC2` đầy đủ (Upload ảnh/ZIP thật → Job polling → Inspector → Review & CVAT Export/Import → Benchmark & `MemoryStat`).
  2. Hoàn tất `A2-06`: kiểm thử hồi quy giao diện trên ≥30 ảnh thật và soạn kịch bản demo `docs/demo_script.md` khớp đúng kết quả chạy thực tế.
- **Task ưu tiên hàng đầu:** Đồng bộ `contracts/` & chạy integration test API thật `IC1`/`IC2`.
- **Cần agent khác hỗ trợ những gì:**
  - `agent-3` (Integration Owner): sớm hoàn tất `A3-00` (`contracts/api_contract.md`, `contracts/class_map.json`), bật CORS cho `http://localhost:5173`, và xác nhận các endpoint đang dùng trong `frontend/src/api/client.ts` (`/health`, `/datasets`, `/jobs`, `/jobs/{id}`, `/jobs/{id}/cancel`, `/jobs/{id}/retry`, `/datasets/{id}/images`, `/datasets/{id}/review-queue`, `/datasets/{id}/trace`, `/datasets/{id}/export/coco`, `/datasets/{id}/import-review`, `/datasets/{id}/metrics`, `/images/{id}/annotations`, `/images/{id}/reviews`, `/memory`).
  - `agent-1` (AI Engineer): gửi mẫu JSON `DetectionResult` & `MetricsSummary` thật để đối chiếu chính xác trường `precision`/`recall`/`f1`/`correction_rate`/`time_saved_pct`.
- **Nguy cơ ảnh hưởng tiến độ:** Nếu `contracts/api_contract.md` của `agent-3` dùng tên field khác `frontend/src/types/api.ts`, sẽ cần ~15–30 phút cập nhật adapter trong `frontend/src/api/client.ts`.

---

## E. Báo cáo kiểm thử (Bắt buộc — Không tự tạo kết quả)

1. **Đã kiểm tra code (self-review `git diff` & `git status`) chưa?** `ĐÃ KIỂM TRA` — 100% file chỉnh sửa nằm trong `frontend/`, `tests/frontend/` và `report/2026-12-05/agent-2.md`; `node_modules/` và `dist/` được ignore qua `frontend/.gitignore`; không có thay đổi ngoài phạm vi `agent-2`.
2. **Đã chạy unit test chưa?** `PASSED` — `npm test` (`vitest run`) chạy 4 file test, **17/17 test passed**.
3. **Đã chạy integration test chưa?** `CHƯA TEST` — Chưa có FastAPI backend của `agent-3` (`A3-01`..`A3-05`) nên chưa test nối API thật tại `IC1`/`IC2`.
4. **Đã chạy build chưa?** `PASSED` — `npm run build` (`vite build`) tạo bundle production thành công (`83 modules`, `dist/assets/index-*.js ~224 kB`, `dist/assets/index-*.css ~29.7 kB`, exit code `0`, 0 warning).
5. **Đã chạy lint và type-check chưa?** `PASSED` — `npm run lint` (`eslint src`), lint riêng `tests/frontend`, và `npx vue-tsc --noEmit` đều thoát mã `0` (0 error, 0 warning).
6. **Kết quả chi tiết từng bài test:**
   | Loại test | Lệnh thực thi | Kết quả (`CHƯA TEST`/`PASSED`/`FAILED`) | Bằng chứng / Output tóm tắt |
   |---|---|---|---|
   | Lint (`frontend/src`) | `npm run lint` (trong `frontend/`) | `PASSED` | `LINT=0` (0 errors, 0 warnings) |
   | Lint (`tests/frontend`) | `.\frontend\node_modules\.bin\eslint.cmd --config frontend\eslint.config.js tests\frontend` | `PASSED` | `TEST_LINT=0` (0 errors, 0 warnings) |
   | Type-check (`vue-tsc`) | `npx vue-tsc --noEmit` (trong `frontend/`) | `PASSED` | `TSC=0` |
   | Unit / Flow test | `npm test` (`vitest run` trong `frontend/`) | `PASSED` | `Test Files 4 passed (4), Tests 17 passed (17)` (`DatasetsJobs.spec.ts` 7/7, `AnnotationCanvas.spec.ts` 3/3, `ReviewFlow.spec.ts` 4/4, `Observability.spec.ts` 3/3) |
   | Production build | `npm run build` (`vite build` trong `frontend/`) | `PASSED` | `built`, `83 modules`, `~224 kB` JS / `~29.7 kB` CSS, `BUILD=0` |
   | Integration test API thật (`IC1`/`IC2`) | *(chưa chạy — chờ FastAPI `agent-3`)* | `CHƯA TEST` | Đang chờ `A3-00`..`A3-05` |
7. **Có lỗi nào phát sinh không?**
   - Trong quá trình chạy test `ReviewFlow.spec.ts`, gặp lỗi `File.prototype.text()` không tồn tại trong môi trường `jsdom` (khi test import file COCO JSON) và phát hiện 1 block method bị trùng trong `mockClient.ts` gây cảnh báo esbuild.
   - **Đã xử lý xong:** xóa block method trùng lặp trong `frontend/src/mocks/mockClient.ts`, bổ sung helper `readFileAsText` có fallback `FileReader`, và dùng `vi.waitFor` trong `tests/frontend/ReviewFlow.spec.ts`. Chạy lại toàn bộ 5 lệnh đều đạt mã thoát `0` và 0 cảnh báo.
8. **Những phần nào chưa được kiểm thử?**
   - Kết nối HTTP thật (CORS, FormData upload ảnh/ZIP thật, polling `GET /jobs/{id}`, load ảnh `/images/{id}/file`, export/import COCO thật với CVAT trên FastAPI của `agent-3` tại `IC1`/`IC2`).
   - E2E regression trên trình duyệt với ≥30 ảnh thật (`A2-06`).
9. **Có đảm bảo code không ảnh hưởng đến chức năng cũ (regression) không?**
   - `ĐÃ KIỂM CHỨNG PHẠM VI` — Toàn bộ thay đổi chỉ nằm trên nhánh riêng `feature/agent-2-d1` trong phạm vi sở hữu của `agent-2` (`frontend/`, `tests/frontend/`, `report/2026-12-05/agent-2.md`); 10/10 bài test D1 cũ (`DatasetsJobs.spec.ts` + `AnnotationCanvas.spec.ts`) vẫn pass cùng 7 bài test mới (`ReviewFlow.spec.ts` + `Observability.spec.ts`).
