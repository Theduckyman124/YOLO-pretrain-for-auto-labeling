<script setup lang="ts">
import { RouterLink } from 'vue-router'
</script>

<template>
  <section class="card">
    <h2>Agent Trace, MemoryStat &amp; Metrics (Kế hoạch D2 — Task A2-05)</h2>
    <p class="muted">
      Màn hình này thuộc kế hoạch <strong>Ngày 2 (`A2-05`)</strong>, phụ thuộc API Backend
      <code>A3-04</code> (Orchestrator / <code>ActionEvent</code>) và <code>A3-06</code>
      (<code>GET /memory</code>, <code>GET /datasets/{id}/metrics</code>).
    </p>
    <ul>
      <li>Bảng Agent Trace (<code>ActionEvent</code>: risk bucket, action, utility, reason, <code>budget_ms</code>, fallback/unavailable).</li>
      <li>Bảng <code>MemoryStat</code> theo <code>(risk_bucket, action)</code> phân biệt <code>cold_prior</code> vs <code>observed</code>.</li>
      <li>Bảng Metrics &amp; Benchmark (<code>Precision</code>, <code>Recall</code>, <code>F1</code>, <code>new_fp_rate</code>, <code>edit_rate</code>, <code>latency_ms</code>) gắn nhãn rõ khi thiếu GT hoặc tool chưa chạy.</li>
    </ul>
    <RouterLink to="/jobs" class="btn btn-primary">
      Xem Jobs &amp; Progress (D1)
    </RouterLink>
  </section>
</template>
