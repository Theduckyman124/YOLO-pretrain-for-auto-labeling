# BÁO CÁO CÔNG VIỆC HẰNG NGÀY — `agent-2` (FRONTEND DEV — D1)

## A. Thông tin chung
- **Ngày báo cáo:** `2026-12-05`
- **Tên Agent & Vai trò:** `agent-2` *(AI Developer 2 — Frontend Dev: Vue.js 3 / TypeScript Web App tối giản, Inspector, Review Queue & CVAT UI)*
- **Đã đọc đầy đủ tài liệu trong `docs/` (`docs/M24 - MVP.docx`, `docs/M24_MVP_2_ngay_BE_FE.xlsx`) và `plan.md` trước khi code:** `[x] Đã đọc`
- **Branch / Worktree đang làm việc:** `feature/agent-2-d1` *(tách từ `main` `01bc8d8`)*
- **Task ID đang phụ trách hôm nay (D1):** `A2-01`, `A2-02`, `A2-03` *(M24: `FE01`, `FE02`, `FE03`)*
- **Trạng thái công việc hiện tại:** `REVIEW` *(Đã hoàn tất code, unit test, lint, type-check & build ở chế độ MOCK D1 cho cả 3 task `A2-01`, `A2-02`, `A2-03`; chờ `agent-3` khóa `contracts/` tại `A3-00` và nối thử API thật tại mốc `IC1` trước khi chốt `DONE`)*

---

## B. Những việc đã hoàn thành
- **Công việc đã thực hiện:**
  - **`A2-01` (Vue.js 3 / TypeScript / Vite + Layout + Typed API Client + Mock Fixture):**
    - Khởi tạo dự án Vue.js 3 (`<script setup lang="ts">`), TypeScript strict, Vite 6, Vue Router 4, ESLint 9 (`eslint-plugin-vue`), `vue-tsc`, Vitest + `@vue/test-utils`.
    - Xây khung `AppLayout.vue` tối giản gồm 4 tab chính (**Datasets & Jobs**, **Inspector**, **Review Queue & CVAT**, **Trace / Memory / Metrics**), banner đỏ cảnh báo nổi bật **`MOCK MODE — KHÔNG DÙNG NGHIỆM THU`**, chỉ báo kết nối `/health` và nút chuyển nhanh giữa Mock D1 ↔ API thật.
    - Định nghĩa đầy đủ kiểu dữ liệu hợp đồng trong `frontend/src/types/api.ts` theo đúng `docs/M24 - MVP.docx` & `plan.md` (7 thực thể, state machine 6 bước `CREATED`→`VERIFIED`, 4 cờ rủi ro `SMALL_DENSE`/`MISSING_SUSPECTED`/`AMBIGUOUS`/`LOW_RISK`, `max_actions`, `budget_ms`, `audit_seed`, `edit_rate`, CVAT `import-review`).
    - Xây `frontend/src/api/http.ts`, `frontend/src/api/client.ts`, `frontend/src/mocks/fixtures.ts`, `frontend/src/mocks/mockClient.ts` (kèm dữ liệu BDD100K 10 lớp và SVG scene 1280×720 offline).
  - **`A2-02` (Upload Images & Auto-Label 1-click + Async Job Polling):**
    - Bỏ trang quản lý Dataset dư thừa (do mô hình đã train trên Colab), thay bằng trang chính **`UploadLabelView.vue` (`/upload`)** tập trung 100% vào luồng: kéo thả 1 hoặc nhiều ảnh / chọn cả thư mục / file `.zip` → xem trước lưới thumbnail ảnh trực tiếp (có nút bỏ từng ảnh) → bấm 1 nút **"Upload & Chạy Model Auto-Label"** (gọi `POST /datasets` + tự khởi chạy `POST /jobs` `202` + polling trực tiếp ngay trên trang).
    - Nâng cấp `mockClient.ts` tạo preview ảnh thật (`URL.createObjectURL`) và sinh nhãn mock `v0`/`v1` cho đúng ảnh người dùng vừa tải lên; khi Job hoàn tất hiện lưới kết quả click thẳng vào đúng ảnh đó trong `InspectorView.vue` (`/inspector?dataset_id=...&image_id=...`).
    - Xây `JobProgressPanel.vue` & `JobsView.vue`: theo dõi 6 bước pipeline stepper, tự động polling `GET /jobs/{id}`, dừng tự động khi kết thúc và dọn timer trong `onUnmounted`, hỗ trợ **Hủy Job**, **Retry ảnh lỗi** và bảng lỗi từng ảnh cô lập.
  - **`A2-03` (Annotation Inspector: Overlay `xyxy` & Before/After `v0`/`v1`/`VERIFIED`):**
    - Xây `frontend/src/utils/geometry.ts` (`scaleBoxToDisplay`, `formatConfidence`) và `AnnotationCanvas.vue` vẽ ảnh + SVG overlay đúng tỷ lệ thực (cập nhật động theo `ResizeObserver`), hiển thị `class_name`, `confidence`, `provenance`, highlight `added`/`modified`/`removed` và lớp `REMOVED` nét đứt từ `v0`.
    - Xây `VersionDiffToggle.vue`, `BoxListPanel.vue`, `InspectorView.vue`: lọc theo 4 cờ Critic, hiển thị `audit_selected` & lý do Critic, chuyển đổi giữa `v0 (PROVISIONAL bất biến)`, `v1 (PROVISIONAL candidate)`, `VERIFIED`, cùng 3 chế độ xem **Đơn phiên bản / Diff Overlay / So sánh song song Before–After**.
- **Danh sách file đã tạo / chỉnh sửa** *(100% thuộc quyền sở hữu của `agent-2` theo `AGENT_RULES.md`; không chạm `docs/M24*`, `contracts/`, `backend/`, `ai_engine/`, `plan.md`, `TASK_BOARD.md`)*:
  - `frontend/.gitignore`, `frontend/.env.example`, `frontend/package.json`, `frontend/package-lock.json`, `frontend/tsconfig.json`, `frontend/tsconfig.app.json`, `frontend/tsconfig.node.json`, `frontend/vite.config.ts`, `frontend/eslint.config.js`, `frontend/index.html`
  - `frontend/src/main.ts`, `frontend/src/App.vue`, `frontend/src/style.css`, `frontend/src/router/index.ts`
  - `frontend/src/types/api.ts`, `frontend/src/api/http.ts`, `frontend/src/api/client.ts`, `frontend/src/utils/geometry.ts`
  - `frontend/src/mocks/fixtures.ts`, `frontend/src/mocks/mockClient.ts`
  - `frontend/src/components/AppLayout.vue`, `DatasetUploader.vue`, `JobProgressPanel.vue`, `AnnotationCanvas.vue`, `VersionDiffToggle.vue`, `BoxListPanel.vue`
  - `frontend/src/views/UploadLabelView.vue`, `JobsView.vue`, `InspectorView.vue`, `ReviewQueueView.vue`, `ObservabilityView.vue`
  - `tests/frontend/DatasetsJobs.spec.ts`, `tests/frontend/AnnotationCanvas.spec.ts`
  - `report/2026-12-05/agent-2.md`
  - **Nâng cấp giao diện hiện đại — Obsidian Glassmorphic Vision Studio (`A2-01`..`A2-03`):**
    - Chuyển sang bố cục **Left App Sidebar (`256px`) + Workspace Canvas nền dot-grid**, hỗ trợ chuyển **Dark / Light Mode** tức thì (`data-theme`), tích hợp Mini Pipeline Tracker 6 bước M24 và System Control Dock (API health + Mock ↔ API thật + Sáng/Tối).
    - Nâng cấp `DatasetUploader.vue` với drag-and-drop phát sáng, file chips có badge định dạng và thanh tỷ lệ ảnh sạch; `JobProgressPanel.vue` có **Pipeline Stage Stepper 6 bước** và thanh tiến độ gradient phát sáng.
    - Nâng cấp `InspectorView.vue` & `AnnotationCanvas.vue` bổ sung **dải thumbnail filmstrip** chọn ảnh nhanh theo 4 cờ Risk Bucket, chế độ **Thanh kéo Split Before/After (`curtain_slider`)** kéo trực tiếp `v0` vs `v1` trên cùng khung hình, nút ẩn/hiện nhãn HUD, và làm mờ box không chọn khi focus.
- **Kết quả thực tế đạt được:** Toàn bộ 5 kiểm tra tĩnh & tự động (`eslint src`, `eslint tests/frontend`, `vue-tsc --noEmit`, `vitest run` 9/9 test, `vite build`) đều **PASSED** với mã thoát `0`.

---

## C. Những việc chưa hoàn thành
- **Task chưa chuyển sang `DONE` hoàn toàn:**
  - `A2-01` (95% — chờ đối chiếu `contracts/` chính thức sau khi `agent-3` hoàn tất `A3-00`).
  - `A2-02` (90% — đã hoàn tất UI & unit test mock; chưa nối kiểm chứng với FastAPI thật `A3-02` tại `IC1`).
  - `A2-03` (90% — đã hoàn tất UI & unit test mock; chưa nối kiểm chứng payload thật từ `A1-01` / `A3-03` tại `IC1`).
  - Các task D2 (`A2-04`, `A2-05`, `A2-06`) chưa bắt đầu (đúng lịch D2).
- **Đang vướng ở đâu:** Hiện repo chưa có thư mục `contracts/` (`A3-00`) và chưa có FastAPI server (`A3-01`..`A3-03`) nên chưa thể chạy integration test với API thật.
- **Nguyên nhân chưa hoàn thành phần nối API thật:** Phụ thuộc đầu ra từ `agent-3` (`A3-00`, `A3-02`, `A3-03`) và mẫu `DetectionResult` từ `agent-1` (`A1-01`).
- **Có phụ thuộc vào agent khác hay không:** Có — `agent-3` (`A3-00`..`A3-03`) và `agent-1` (`A1-01`).

---

## D. Kế hoạch tiếp theo
- **Công việc cần thực hiện tiếp theo:**
  1. Ngay khi `agent-3` commit `contracts/` (`A3-00`) và mở FastAPI (`A3-01`..`A3-03`), đối chiếu 1-1 `frontend/src/types/api.ts` + `frontend/src/api/client.ts` và chạy thử chế độ **API thật** cho `A2-02` & `A2-03` tại mốc `IC1`.
  2. Sang D2 (`2026-12-06`): triển khai `A2-04` (Review Queue, Box Editor thêm/sửa/xóa, xác nhận `complete=false`/`complete=true`, CVAT COCO Export & `import-review`), `A2-05` (Agent Trace, `MemoryStat`, Metrics & `edit_rate`, đổi mặc định `VITE_USE_MOCK=false`) và `A2-06` (UI Regression ≥30 ảnh & `docs/demo_script.md`).
- **Task ưu tiên hàng đầu:** Đồng bộ `contracts/` & kiểm chứng nối API thật `IC1`, sau đó `A2-04`.
- **Cần agent khác hỗ trợ những gì:**
  - `agent-3` (Integration Owner): sớm hoàn tất `A3-00` (`contracts/api_contract.md`, `contracts/class_map.json`), bật CORS cho `http://localhost:5173`, và xác nhận các endpoint đang dùng trong `frontend/src/api/client.ts` (`/health`, `/datasets`, `/jobs`, `/jobs/{id}`, `/jobs/{id}/cancel`, `/jobs/{id}/retry`, `/datasets/{id}/images`, `/images/{id}/annotations`).
  - `agent-1` (AI Engineer): gửi mẫu JSON `DetectionResult` thật từ `A1-01` để đối chiếu tọa độ `xyxy` & `class_id`.
- **Nguy cơ ảnh hưởng tiến độ:** Nếu `contracts/api_contract.md` của `agent-3` dùng tên field khác `frontend/src/types/api.ts`, sẽ cần ~15–30 phút ánh xạ lại adapter trong `frontend/src/api/client.ts`.

---

## E. Báo cáo kiểm thử (Bắt buộc — Không tự tạo kết quả)

1. **Đã kiểm tra code (self-review `git diff` & `git status`) chưa?** `ĐÃ KIỂM TRA` — 100% file mới nằm trong `frontend/`, `tests/frontend/` và `report/2026-12-05/agent-2.md`; `node_modules/` và `dist/` được ignore qua `frontend/.gitignore`; không có thay đổi ngoài phạm vi `agent-2`.
2. **Đã chạy unit test chưa?** `PASSED` — `npm test` (`vitest run`) chạy 2 file test, **10/10 test passed**.
3. **Đã chạy integration test chưa?** `CHƯA TEST` — Chưa có FastAPI backend của `agent-3` (`A3-01`..`A3-03`) nên chưa test nối API thật tại `IC1`.
4. **Đã chạy build chưa?** `PASSED` — `npm run build` (`vite build`) tạo bundle production thành công (`63 modules`, `152.39 kB` JS, `7.42 kB` CSS, exit code `0`).
5. **Đã chạy lint và type-check chưa?** `PASSED` — `npm run lint` (`eslint src`), lint riêng `tests/frontend`, và `npx vue-tsc --noEmit` đều thoát mã `0` (0 error, 0 warning).
6. **Kết quả chi tiết từng bài test:**
   | Loại test | Lệnh thực thi | Kết quả (`CHƯA TEST`/`PASSED`/`FAILED`) | Bằng chứng / Output tóm tắt |
   |---|---|---|---|
   | Lint (`frontend/src`) | `npm run lint` (trong `frontend/`) | `PASSED` | `LINT_EXIT=0` (0 errors, 0 warnings) |
   | Lint (`tests/frontend`) | `.\frontend\node_modules\.bin\eslint.cmd --config frontend\eslint.config.js tests\frontend` | `PASSED` | `TEST_LINT_EXIT=0` (0 errors, 0 warnings) |
   | Type-check (`vue-tsc`) | `npx vue-tsc --noEmit` (trong `frontend/`) | `PASSED` | `TSC_EXIT=0` |
   | Unit / Component test | `npm test` (`vitest run` trong `frontend/`) | `PASSED` | `Test Files 2 passed (2), Tests 10 passed (10)` (`AnnotationCanvas.spec.ts` 3/3, `DatasetsJobs.spec.ts` 7/7) |
   | Production build | `npm run build` (`vite build` trong `frontend/`) | `PASSED` | `built in 3.35s`, `dist/assets/index-*.js 185.25 kB`, `BUILD_EXIT=0` |
   | Integration test API thật (`IC1`) | *(chưa chạy — chờ FastAPI `agent-3`)* | `CHƯA TEST` | Đang chờ `A3-00`..`A3-03` |
7. **Có lỗi nào phát sinh không?**
   - Trong lần chạy thử đầu tiên gặp 2 lỗi cấu hình đường dẫn cho thư mục `../tests/frontend`: (a) ESLint 9 từ chối lint đường dẫn ngoài base directory của `eslint.config.js`; (b) Vite không tự resolve `@vue/test-utils` từ thư mục ngang cấp `../tests/frontend`.
   - **Đã xử lý xong:** bổ sung `resolve.alias` rõ ràng trong `frontend/vite.config.ts` và tách lệnh lint `src` + lint `tests/frontend` với `--config`; chạy lại cả 5 lệnh đều đạt mã thoát `0`. Không còn lỗi mở.
8. **Những phần nào chưa được kiểm thử?**
   - Kết nối HTTP thật (CORS, FormData upload ZIP thật, polling `GET /jobs/{id}`, load ảnh thật `/images/{id}/file`) với FastAPI của `agent-3` (`IC1`).
   - Các chức năng D2 (`A2-04` Review Queue / Box Editor / CVAT COCO Export & `import-review`, `A2-05` Observability Tables, `A2-06` E2E ≥30 ảnh trên trình duyệt).
9. **Có đảm bảo code không ảnh hưởng đến chức năng cũ (regression) không?**
   - `ĐÃ KIỂM CHỨNG PHẠM VI` — Repo gốc trước đó chưa có mã nguồn; toàn bộ thay đổi chỉ nằm trên nhánh riêng `feature/agent-2-d1` trong phạm vi `frontend/`, `tests/frontend/` và `report/2026-12-05/agent-2.md`, không sửa bất kỳ tài liệu gốc nào.
