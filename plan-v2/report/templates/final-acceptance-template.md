# BÁO CÁO NGHIỆM THU CUỐI CÙNG GIAI ĐOẠN v2 — ACTIVE LEARNING CHO CRITIC (DỰ ÁN M24)

- **Đề tài:** Memory-Augmented Agentic AI for Self-Correcting Object Detection Annotation — **v2: Active Learning cho Critic**
- **Tài liệu chuẩn đối chiếu:** `docs2/M24_Active_Learning_Dac_ta.docx`, `docs2/M24_Active_Learning_Phan_cong.xlsx`, `plan-v2/v1-completed-handoff.md`
- **Ngày lập báo cáo:** `YYYY-MM-DD`
- **Người lập:** `agent-3` *(Backend Dev — Integration Owner)* — xác nhận cùng `agent-1` (AI Engineer) & `agent-2` (Frontend Dev — Vue 3)
- **Branch / Commit nghiệm thu:** `main` (`<commit-hash>`)
- **Trạng thái nghiệm thu tổng thể:** `PASS` / `PARTIAL PASS` / `FAIL` *(Cấm tuyên bố 100% hoàn thành nếu còn lỗi P0, bất kỳ tiêu chí `N01`–`N10` nào chưa Đạt, hoặc phá vỡ hồi quy v1)*

---

## 1. Các chức năng v2 đã hoàn thành (`T01`–`T17`)
- *(Liệt kê từng module/chức năng thực sự đã chạy end-to-end với API thật trên PostgreSQL 16 + Vue 3, kèm Task ID `T01`–`T17`)*

## 2. Các chức năng chưa hoàn thành (hoặc chạy ở chế độ fallback)
- *(Ghi minh bạch mọi chức năng chưa hoàn thiện, trường hợp chưa đủ mẫu để kích hoạt Critic v1+ nên đang fallback về Heuristic v0, hoặc trường hợp `N/A` khi mẫu số bằng 0)*

## 3. Kết quả kiểm thử tổng thể & Bảng 10 tiêu chí nghiệm thu v2 (`N01`–`N10`)

### 3.1. Kết quả thực thi bộ kiểm thử tự động & build
| Hạng mục | Lệnh chạy thực tế | Kết quả | Chi tiết pass/fail |
|---|---|---|---|
| AI Engine Tests (`tests/ai` — v1 + v2 Active Learning) | `pytest tests/ai` | `CHƯA TEST` | — |
| Backend Tests (`tests/backend` — PostgreSQL 16 + Alembic + API `/al/*`) | `pytest tests/backend` | `CHƯA TEST` | — |
| E2E Active Learning (≥30 ảnh, 2 vòng Web/CVAT) | `pytest tests/e2e` | `CHƯA TEST` | — |
| Frontend Lint / Type-check / Test / Build (Vue 3) | `npm run lint; npx vue-tsc --noEmit; npm test; npm run build` | `CHƯA TEST` | — |

### 3.2. Kết quả đối chiếu 10 tiêu chí nghiệm thu (`N01`–`N10`)
| Mã | Nhóm | Tiêu chí nghiệm thu (theo `docs2/M24_Active_Learning_Phan_cong.xlsx`) | Phụ trách | Kết quả (`Đạt`/`Chưa đạt`/`Chưa kiểm tra`) | Bằng chứng / Đường dẫn log |
|---|---|---|---|---|---|
| `N01` | Chấm điểm | Điểm ưu tiên heuristic luôn trong khoảng `0–100`, có lý do ngắn và đánh dấu khi thiếu tín hiệu; không gọi là xác suất đã hiệu chuẩn | `agent-1` | `Chưa kiểm tra` | — |
| `N02` | Chọn ảnh | Một vòng chọn tối đa `min(B, N)` ảnh, không trùng lặp, có mẫu kiểm tra ngẫu nhiên theo `seed` và loại trừ tập `test` cũng như ảnh đã duyệt | `agent-1` | `Chưa kiểm tra` | — |
| `N03` | Toàn vẹn dữ liệu | Nhãn gốc `v0` không bị ghi đè; thao tác duyệt kiểm tra phiên bản để tránh ghi đè lẫn nhau (`409` khi cũ); gửi lặp không tạo bản ghi trùng | `agent-3` | `Chưa kiểm tra` | — |
| `N04` | Giao diện Web | Hiển thị điểm ưu tiên, lý do chọn, nguồn chọn (`top`/`audit`), phiên bản nhãn, trạng thái duyệt và tổng hợp kết quả vòng (Vue 3) | `agent-2` | `Chưa kiểm tra` | — |
| `N05` | Nhãn lỗi học | Chỉ ảnh đã hoàn tất duyệt toàn ảnh (`VERIFIED`) mới sinh nhãn lỗi `y`; dữ liệu từ giao diện Web và nhập từ CVAT dùng cùng quy tắc | `agent-3` | `Chưa kiểm tra` | — |
| `N06` | Chống rò rỉ dữ liệu | Chia `train`/`cal`/`test` theo nhóm ảnh; ảnh thuộc `test` không bao giờ dùng để huấn luyện, hiệu chuẩn hay chọn ngưỡng | `agent-1` | `Chưa kiểm tra` | — |
| `N07` | Chạy nền & Tách luồng | Tác vụ chạy nền cho phép thử lại mà không sinh trùng dữ liệu; luồng chọn ảnh duyệt tách khỏi luồng gọi công cụ sửa `SAHI`/`DINO` | `agent-3` | `Chưa kiểm tra` | — |
| `N08` | Học lại an toàn | Lưu mô hình Critic theo phiên bản kèm mã kiểm tra (`hash`); chỉ kích hoạt khi vượt cổng dữ liệu và cải thiện trên `cal` (`PR-AUC`, `yield@B`); lỗi thì quay về bản trước | `agent-1` | `Chưa kiểm tra` | — |
| `N09` | Đánh giá khoa học | So sánh trên cùng tập `test` đóng băng, cùng ngân sách `B`, cùng `v0` và `y`: ngẫu nhiên 5 `seed` (`mean ± std`), heuristic + kiểm tra, mô hình học lại + kiểm tra (`yield@B`, `recall@B`, mẫu số 0 ghi `N/A`) | `agent-1` | `Chưa kiểm tra` | — |
| `N10` | Thực tế & Bàn giao | Chạy trọn luồng trên ít nhất 30 ảnh, đủ 2 vòng duyệt qua Web hoặc CVAT, có tài liệu chạy lại và danh sách giới hạn đã biết | `agent-3` | `Chưa kiểm tra` | — |

### 3.3. Kiểm tra không phá vỡ hồi quy v1 (Regression Check)
| Hạng mục v1 | Kết quả (`PASS`/`FAIL`/`CHƯA TEST`) | Bằng chứng |
|---|---|---|
| 26 endpoint v1 hiện hữu trên `backend/` giữ nguyên hợp đồng phản hồi | `CHƯA TEST` | — |
| 2 trigger bất biến `v0` + 10 bảng PostgreSQL v1 hoạt động bình thường sau `alembic upgrade head` | `CHƯA TEST` | — |
| Luồng v1 trên Vue 3 (`Jobs`, `Review Queue`, `Box Editor` với zoom/pan SVG 1:1 sắc nét, `CVAT`, `Benchmark`) không regression | `CHƯA TEST` | — |
| `MemoryStat` v1 chỉ cập nhật từ `VERIFIED` 1 lần, không trộn lẫn với bảng/luồng Active Learning v2 | `CHƯA TEST` | — |

## 4. Các lỗi đã xử lý trong quá trình phát triển
- *(Liệt kê các bug P0/P1 đã sửa, commit/task sửa)*

## 5. Các lỗi còn tồn tại & Known Limitations
- *(Liệt kê trung thực lỗi còn mở, mức độ ảnh hưởng và link tới `docs/known_limitations.md`)*

## 6. Đánh giá chất lượng code
- Tuân thủ kiến trúc module & ranh giới phân quyền file (`plan-v2/AGENT_RULES.md`): ...
- Tình trạng lint, type-check, unit/integration coverage: ...
- Điểm mạnh & nợ kỹ thuật cần xử lý tiếp theo: ...

## 7. Đánh giá mức độ hoàn thành giai đoạn v2
- Số task `DONE` / Tổng số task v2: `X / 17`
- Số tiêu chí nghiệm thu `N01`–`N10` đạt: `Y / 10`
- Tình trạng hồi quy v1: `CHƯA TEST` / `PASS` / `FAIL`
- Kết luận trung thực mức độ sẵn sàng bàn giao & demo: ...

## 8. Những công việc cần thực hiện tiếp theo
1. ...
2. ...
