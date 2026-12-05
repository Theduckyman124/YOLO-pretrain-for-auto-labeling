<script setup lang="ts">
import { RouterLink } from 'vue-router'
</script>

<template>
  <div>
    <div class="page-hero">
      <div>
        <div class="hero-eyebrow">STEP 06 • D2 ROADMAP (TASK A2-05)</div>
        <h1>Agent Trace, MemoryStat &amp; Metrics</h1>
        <p>
          Tại mốc <code>IC2</code>, tắt mặc định Mock (<code>VITE_USE_MOCK=false</code>) và kết nối 100% API thật của
          <code>agent-3</code> để quan sát quyết định điều phối, bộ nhớ kinh nghiệm và bảng chỉ số benchmark.
        </p>
      </div>
      <RouterLink to="/jobs" class="btn btn-primary">Xem Jobs &amp; Progress (D1)</RouterLink>
    </div>

    <div class="kpi-grid">
      <div class="card" style="margin-bottom: 0">
        <span class="badge badge-info" style="margin-bottom: 10px">ActionEvent</span>
        <h3>1. Agent Trace</h3>
        <p class="muted" style="font-size: 13px; margin: 0">
          Hiển thị từng quyết định Orchestrator: risk bucket, hành động chọn
          (<code>SAHI</code> / <code>DINO</code> / <code>REVIEW</code> / <code>STOP</code>), utility,
          <code>budget_ms</code> tiêu thụ và cờ fallback / <code>unavailable</code>.
        </p>
      </div>

      <div class="card" style="margin-bottom: 0">
        <span class="badge badge-provisional" style="margin-bottom: 10px">MemoryStat</span>
        <h3>2. Bảng Kinh nghiệm</h3>
        <p class="muted" style="font-size: 13px; margin: 0">
          Theo dõi <code>(n, k, delta_f1, fp_rate, avg_cost_ms)</code> theo cặp
          <code>(risk_bucket, action)</code> kèm nhãn nguồn <code>cold_prior</code> vs <code>observed</code>.
        </p>
      </div>

      <div class="card" style="margin-bottom: 0">
        <span class="badge badge-verified" style="margin-bottom: 10px">Benchmark</span>
        <h3>3. Bảng Chỉ số Chất lượng</h3>
        <p class="muted" style="font-size: 13px; margin: 0">
          Tổng hợp <code>Precision</code>, <code>Recall</code>, <code>F1</code>, <code>new_fp_rate</code>,
          <strong><code>edit_rate</code></strong>, <code>latency_ms</code> và checkpoint; gắn nhãn rõ
          <code>"Chưa có GT"</code> / <code>"Unavailable"</code> khi dữ liệu thiếu.
        </p>
      </div>
    </div>
  </div>
</template>
