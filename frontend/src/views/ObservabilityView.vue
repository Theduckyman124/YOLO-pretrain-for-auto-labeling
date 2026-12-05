<script setup lang="ts">
import { RouterLink } from 'vue-router'
</script>

<template>
  <div>
    <div class="page-title-bar">
      <div>
        <h1>Agent Trace, MemoryStat &amp; Metrics</h1>
        <p>Kế hoạch Ngày 2 (`A2-05`) — tắt Mock mặc định (<code>VITE_USE_MOCK=false</code>) và nối 100% API thật.</p>
      </div>
      <RouterLink to="/jobs" class="btn btn-primary">Xem Jobs &amp; Progress (D1)</RouterLink>
    </div>

    <div class="kpi-grid">
      <div class="card" style="margin-bottom: 0">
        <span class="badge badge-info" style="margin-bottom: 8px">ActionEvent</span>
        <h3>1. Agent Trace</h3>
        <p class="muted" style="font-size: 13px; margin: 0">
          Theo dõi chi tiết từng quyết định Orchestrator: risk bucket, hành động chọn
          (<code>SAHI</code> / <code>DINO</code> / <code>REVIEW</code> / <code>STOP</code>), utility,
          <code>budget_ms</code> tiêu thụ và cờ fallback / <code>unavailable</code>.
        </p>
      </div>

      <div class="card" style="margin-bottom: 0">
        <span class="badge badge-provisional" style="margin-bottom: 8px">MemoryStat</span>
        <h3>2. Bảng Kinh nghiệm (Memory)</h3>
        <p class="muted" style="font-size: 13px; margin: 0">
          Hiển thị <code>(n, k, delta_f1, fp_rate, avg_cost_ms)</code> theo cặp
          <code>(risk_bucket, action)</code> kèm nguồn minh bạch <code>cold_prior</code> vs <code>observed</code>.
        </p>
      </div>

      <div class="card" style="margin-bottom: 0">
        <span class="badge badge-verified" style="margin-bottom: 8px">Benchmark</span>
        <h3>3. Bảng Chỉ số Chất lượng</h3>
        <p class="muted" style="font-size: 13px; margin: 0">
          Tổng hợp <code>Precision</code>, <code>Recall</code>, <code>F1</code>, <code>new_fp_rate</code>,
          <strong><code>edit_rate</code></strong>, <code>latency_ms</code> và checkpoint; gắn nhãn rõ
          <code>"Chưa có GT"</code> / <code>"Unavailable"</code> khi thiếu dữ liệu.
        </p>
      </div>
    </div>
  </div>
</template>
