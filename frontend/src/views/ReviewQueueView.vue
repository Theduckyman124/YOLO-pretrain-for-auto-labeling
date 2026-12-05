<script setup lang="ts">
import { RouterLink } from 'vue-router'
</script>

<template>
  <section class="card">
    <h2>Review Queue &amp; CVAT COCO Import/Export (Kế hoạch D2 — Task A2-04)</h2>
    <p class="muted">
      Màn hình này thuộc kế hoạch <strong>Ngày 2 (`A2-04`)</strong>, phụ thuộc API Backend
      <code>A3-05</code> (<code>POST /images/{id}/reviews</code>) và <code>A3-06</code>
      (<code>GET /datasets/{id}/export/coco</code>, <code>POST /datasets/{id}/import-review</code>).
    </p>
    <ul>
      <li>Lọc hàng đợi theo trạng thái (<code>PROVISIONAL</code> / <code>REVIEW_REQUIRED</code> / <code>VERIFIED</code>), 4 cờ rủi ro và <code>audit_selected</code>.</li>
      <li>Chỉnh sửa box (thêm/sửa/xóa), gửi <code>complete=false</code> (lưu nháp) hoặc <code>complete=true</code> (tạo <code>VERIFIED</code> qua Backend, không tự gắn ở client).</li>
      <li>Export COCO JSON sang CVAT và nhập ngược qua <code>import-review</code>.</li>
    </ul>
    <RouterLink to="/inspector" class="btn btn-primary">
      Mở Annotation Inspector (D1)
    </RouterLink>
  </section>
</template>
