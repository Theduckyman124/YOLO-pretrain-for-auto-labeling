<script setup lang="ts">
import { RouterLink } from 'vue-router'
</script>

<template>
  <div>
    <div class="page-hero">
      <div>
        <div class="hero-eyebrow">STEP 05 • D2 ROADMAP (TASK A2-04)</div>
        <h1>Review Queue &amp; CVAT COCO Round-Trip</h1>
        <p>
          Phân tách tuyệt đối <code>PROVISIONAL</code> vs <code>VERIFIED</code> — kết nối trực tiếp API
          <code>A3-05</code> (<code>POST /images/{id}/reviews</code>) và <code>A3-06</code>
          (<code>export/coco</code> &amp; <code>import-review</code>).
        </p>
      </div>
      <RouterLink to="/inspector" class="btn btn-primary">Mở Annotation Inspector (D1)</RouterLink>
    </div>

    <div class="grid-2">
      <section class="card">
        <div class="card-header">
          <h3 style="margin: 0">1. Hàng đợi duyệt &amp; Chỉnh sửa trực tiếp</h3>
          <span class="badge badge-info">Task A2-04</span>
        </div>
        <p class="muted" style="margin-top: 0">
          Lọc ảnh theo trạng thái (<code>PROVISIONAL</code> / <code>REVIEW_REQUIRED</code> / <code>VERIFIED</code>),
          4 cờ Critic và cờ <code>audit_selected</code>.
        </p>
        <ul class="feature-list">
          <li>Vẽ mới, điều chỉnh tọa độ/lớp và xóa bounding box trực tiếp trên canvas.</li>
          <li>Tách biệt nút <strong>Lưu nháp (<code>complete=false</code>)</strong> và <strong>Xác nhận toàn ảnh (<code>complete=true</code>)</strong>.</li>
          <li>Không tự gắn <code>VERIFIED</code> ở phía client; giữ idempotency theo <code>review_id</code>.</li>
        </ul>
      </section>

      <section class="card">
        <div class="card-header">
          <h3 style="margin: 0">2. Vòng lặp Xuất / Nhập COCO với CVAT</h3>
          <span class="badge badge-verified">Bước 5 (.docx)</span>
        </div>
        <p class="muted" style="margin-top: 0">
          Xuất COCO JSON chuẩn CVAT cho đội Test chỉnh sửa tay rồi đồng bộ ngược tạo bản <code>VERIFIED</code>.
        </p>
        <ul class="feature-list">
          <li><strong>Export COCO:</strong> <code>GET /datasets/{id}/export/coco?scope=provisional|verified|all</code>.</li>
          <li><strong>Import Review CVAT:</strong> <code>POST /datasets/{id}/import-review</code> đối chiếu <code>image_id</code>, <code>class_id</code>, box.</li>
          <li>Chỉ cập nhật <code>MemoryStat</code> đúng 1 lần từ dữ liệu <code>VERIFIED</code> (chặn tập <code>test</code>).</li>
        </ul>
      </section>
    </div>
  </div>
</template>

<style scoped>
.feature-list {
  margin: 10px 0 0;
  padding-left: 18px;
  color: var(--text-secondary);
  display: flex;
  flex-direction: column;
  gap: 7px;
  font-size: 13px;
}
</style>
