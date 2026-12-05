<script setup lang="ts">
import { computed } from 'vue'
import type { MetricsSummary } from '@/types/api'

const props = defineProps<{
  metrics: MetricsSummary
}>()

function formatPct(value: number | null, decimals = 1): string {
  if (value === null || Number.isNaN(value)) return 'Chưa có GT'
  return `${(value * 100).toFixed(decimals)}%`
}

function formatSignedPct(value: number | null): string {
  if (value === null || Number.isNaN(value)) return 'Chưa có GT'
  const sign = value > 0 ? '+' : ''
  return `${sign}${(value * 100).toFixed(1)}%`
}

const timeSavedClamped = computed(() => {
  if (props.metrics.time_saved_pct === null) return 0
  return Math.max(0, Math.min(100, props.metrics.time_saved_pct))
})

const correctionRateLabel = computed(() => {
  if (props.metrics.correction_rate === null) return 'Chưa có review'
  return `${Math.round(props.metrics.correction_rate * 100)}%`
})
</script>

<template>
  <section class="benchmark-wrap" data-testid="metrics-benchmark-table">
    <div class="kpi-grid">
      <div class="kpi-card" data-testid="kpi-time-saved">
        <div class="kpi-meta">
          <span class="kpi-label">Time Saved (Baseline → Pilot)</span>
          <span class="kpi-value" style="color: var(--ok)">
            {{ metrics.time_saved_pct !== null ? `${metrics.time_saved_pct}%` : 'Chưa đo' }}
          </span>
          <span class="kpi-sub">
            Thủ công {{ metrics.manual_sec_per_image }}s/ảnh → Pilot {{ metrics.pilot_sec_per_image }}s/ảnh
          </span>
        </div>
        <div class="kpi-icon" aria-hidden="true">⏱</div>
      </div>

      <div class="kpi-card" data-testid="kpi-prf1">
        <div class="kpi-meta">
          <span class="kpi-label">Precision / Recall / F1</span>
          <template v-if="metrics.has_ground_truth && metrics.precision !== null && metrics.recall !== null">
            <span class="kpi-value">
              {{ formatPct(metrics.precision) }} / {{ formatPct(metrics.recall) }}
            </span>
            <span class="kpi-sub">
              F1: <strong>{{ formatPct(metrics.f1) }}</strong>
              <template v-if="metrics.delta_f1 !== null">
                (ΔF1 {{ formatSignedPct(metrics.delta_f1) }})
              </template>
            </span>
          </template>
          <template v-else>
            <div style="margin: 4px 0 2px">
              <span class="badge badge-provisional" data-testid="no-gt-badge">Chưa có GT</span>
            </div>
            <span class="kpi-sub">Cần Ground Truth độc lập để tính P / R / F1</span>
          </template>
        </div>
        <div class="kpi-icon" aria-hidden="true">🎯</div>
      </div>

      <div class="kpi-card" data-testid="kpi-correction-rate">
        <div class="kpi-meta">
          <span class="kpi-label">Correction Rate (Edit Rate)</span>
          <span class="kpi-value" style="color: var(--cyan)">
            {{ correctionRateLabel }}
          </span>
          <span class="kpi-sub">
            +{{ metrics.boxes_added }} thêm • ~{{ metrics.boxes_modified }} sửa • -{{ metrics.boxes_removed }} xóa
            ({{ metrics.verified_images }} VERIFIED)
          </span>
        </div>
        <div class="kpi-icon" aria-hidden="true">✏</div>
      </div>

      <div class="kpi-card" data-testid="kpi-latency">
        <div class="kpi-meta">
          <span class="kpi-label">Avg Latency &amp; Checkpoint</span>
          <span class="kpi-value">{{ metrics.avg_latency_ms }} ms</span>
          <span class="kpi-sub mono">
            {{ metrics.checkpoint }} • {{ metrics.processed_images }} ok / {{ metrics.failed_images }} lỗi
          </span>
        </div>
        <div class="kpi-icon" aria-hidden="true">⚡</div>
      </div>
    </div>

    <div class="card">
      <div class="card-header">
        <div>
          <h3 style="margin-bottom: 3px">Bảng Benchmark Đề bài M24 (Baseline → Pilot → VERIFIED)</h3>
          <span class="muted" style="font-size: 12.5px">
            {{ metrics.status_label }}
          </span>
        </div>
        <div class="status-pills">
          <span
            class="badge"
            :class="metrics.has_ground_truth ? 'badge-verified' : 'badge-provisional'"
          >
            {{ metrics.has_ground_truth ? 'Có Ground Truth' : 'Chưa có GT' }}
          </span>
          <span
            v-for="tool in metrics.unavailable_tools"
            :key="tool"
            class="badge badge-danger"
            data-testid="unavailable-tool-badge"
          >
            Unavailable: {{ tool }}
          </span>
        </div>
      </div>

      <div class="time-bar-box">
        <div class="time-bar-labels">
          <span>Tiết kiệm thời gian gán nhãn (CVAT Manual vs YOLO Pre-Annotation Pilot)</span>
          <strong class="mono">
            {{ metrics.time_saved_pct !== null ? `-${metrics.time_saved_pct}% thời gian` : 'N/A' }}
          </strong>
        </div>
        <div class="time-track" role="progressbar" :aria-valuenow="timeSavedClamped" aria-valuemin="0" aria-valuemax="100">
          <div class="time-fill" :style="{ width: `${timeSavedClamped}%` }" />
        </div>
      </div>

      <div class="table-wrap">
        <table class="data-table">
          <thead>
            <tr>
              <th>Chỉ số đo (M24 Brief)</th>
              <th>Baseline (Thủ công / YOLO v0)</th>
              <th>Pilot (Pre-Annotation v1 + CVAT)</th>
              <th>Ghi chú minh bạch</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td><strong>Time Saved</strong></td>
              <td class="mono">{{ metrics.manual_sec_per_image }} s / ảnh (gán tay)</td>
              <td class="mono">
                {{ metrics.pilot_sec_per_image }} s / ảnh
                <span v-if="metrics.time_saved_pct !== null" class="badge badge-verified" style="margin-left: 6px">
                  Tiết kiệm {{ metrics.time_saved_pct }}%
                </span>
              </td>
              <td class="muted">Đo trung bình thời gian sửa nhãn sau pre-annotation</td>
            </tr>

            <tr>
              <td><strong>Precision</strong></td>
              <td class="mono">{{ formatPct(metrics.baseline_precision) }}</td>
              <td class="mono">{{ formatPct(metrics.precision) }}</td>
              <td class="muted">
                {{ metrics.has_ground_truth ? 'So khớp IoU ≥ 0.50 với GT BDD100K' : 'Không tự bịa số khi thiếu tập GT' }}
              </td>
            </tr>

            <tr>
              <td><strong>Recall</strong></td>
              <td class="mono">{{ formatPct(metrics.baseline_recall) }}</td>
              <td class="mono">{{ formatPct(metrics.recall) }}</td>
              <td class="muted">
                {{ metrics.has_ground_truth ? 'Đo khả năng giảm bỏ sót vật thể nhỏ/mật độ cao' : 'Gắn nhãn "Chưa có GT" khi chưa có ground truth' }}
              </td>
            </tr>

            <tr>
              <td><strong>F1-Score &amp; ΔF1</strong></td>
              <td class="mono">{{ formatPct(metrics.baseline_f1) }}</td>
              <td class="mono">
                {{ formatPct(metrics.f1) }}
                <span v-if="metrics.has_ground_truth && metrics.delta_f1 !== null" class="badge badge-info" style="margin-left: 6px">
                  ΔF1 {{ formatSignedPct(metrics.delta_f1) }}
                </span>
              </td>
              <td class="muted">So sánh chất lượng v1 sau SAHI/DINO so với v0 bất biến</td>
            </tr>

            <tr>
              <td><strong>Correction Rate (Edit Rate)</strong></td>
              <td class="mono">100% (vẽ lại từ đầu)</td>
              <td class="mono">
                <strong>{{ correctionRateLabel }}</strong>
                <span class="muted" style="margin-left: 6px">
                  (+{{ metrics.boxes_added }} / ~{{ metrics.boxes_modified }} / -{{ metrics.boxes_removed }})
                </span>
              </td>
              <td class="muted">Tỷ lệ box phải thêm/sửa/xóa khi chốt VERIFIED trên Web/CVAT</td>
            </tr>

            <tr>
              <td><strong>New FP Rate</strong></td>
              <td class="mono">—</td>
              <td class="mono">{{ formatPct(metrics.new_fp_rate) }}</td>
              <td class="muted">Cảnh báo false-positive mới phát sinh sau bước Repair</td>
            </tr>

            <tr>
              <td><strong>Throughput &amp; Latency</strong></td>
              <td class="mono">{{ metrics.checkpoint }}</td>
              <td class="mono">{{ metrics.avg_latency_ms }} ms / ảnh</td>
              <td class="muted">
                Đã xử lý {{ metrics.processed_images }} ảnh ({{ metrics.verified_images }} VERIFIED, {{ metrics.failed_images }} lỗi)
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </section>
</template>

<style scoped>
.status-pills {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.time-bar-box {
  background: var(--bg-elevated);
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  padding: 12px 14px;
  margin-bottom: 14px;
}

.time-bar-labels {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  gap: 8px;
  font-size: 12.5px;
  margin-bottom: 8px;
  color: var(--text-secondary);
}

.time-track {
  width: 100%;
  height: 10px;
  border-radius: 999px;
  background: var(--surface-muted);
  border: 1px solid var(--border);
  overflow: hidden;
}

.time-fill {
  height: 100%;
  border-radius: 999px;
  background: linear-gradient(90deg, var(--primary) 0%, var(--cyan) 55%, var(--ok) 100%);
  transition: width 0.35s ease;
}
</style>

