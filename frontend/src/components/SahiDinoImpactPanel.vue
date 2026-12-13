<script setup lang="ts">
import { computed } from 'vue'
import type { ActionEvent, MemoryStat, MetricsSummary } from '@/types/api'

const props = defineProps<{
  metrics: MetricsSummary | null
  memoryStats: MemoryStat[]
  actionEvents: ActionEvent[]
}>()

const sahiEvents = computed(() =>
  props.actionEvents.filter((e) => e.chosen_action === 'SAHI'),
)
const sahiOkEvents = computed(() => sahiEvents.value.filter((e) => e.status === 'ok'))

const dinoEvents = computed(() =>
  props.actionEvents.filter((e) => e.chosen_action === 'DINO'),
)
const dinoOkEvents = computed(() => dinoEvents.value.filter((e) => e.status === 'ok'))

const skipEvents = computed(() =>
  props.actionEvents.filter((e) => e.chosen_action === 'SKIP' || e.status === 'skipped'),
)

const fallbackEvents = computed(() =>
  props.actionEvents.filter(
    (e) =>
      e.status === 'fallback_review' ||
      e.status === 'timeout' ||
      e.status === 'error' ||
      e.chosen_action === 'FALLBACK_REVIEW',
  ),
)

const totalEvents = computed(() => props.actionEvents.length)

function pct(count: number): number {
  if (totalEvents.value === 0) return 0
  return Math.round((count / totalEvents.value) * 100)
}

function avgLatency(events: ActionEvent[]): string {
  if (events.length === 0) return '—'
  const mean = events.reduce((acc, e) => acc + e.latency_ms, 0) / events.length
  return `${Math.round(mean)} ms`
}

function avgUtility(events: ActionEvent[]): string {
  const valid = events.filter((e) => e.utility !== null)
  if (valid.length === 0) return '—'
  const mean = valid.reduce((acc, e) => acc + (e.utility ?? 0), 0) / valid.length
  return mean.toFixed(2)
}

const sahiMemory = computed<MemoryStat | null>(
  () =>
    props.memoryStats.find((m) => m.risk_bucket === 'SMALL_DENSE' && m.action === 'SAHI') ??
    props.memoryStats.find((m) => m.action === 'SAHI') ??
    null,
)

const dinoMemory = computed<MemoryStat | null>(
  () =>
    props.memoryStats.find((m) => m.risk_bucket === 'MISSING_SUSPECTED' && m.action === 'DINO') ??
    props.memoryStats.find((m) => m.action === 'DINO') ??
    null,
)

const isDinoUnavailable = computed(
  () =>
    Boolean(props.metrics?.unavailable_tools.some((t) => t.toUpperCase().includes('DINO'))) ||
    (dinoEvents.value.length > 0 && dinoOkEvents.value.length === 0),
)
</script>

<template>
  <section class="card" data-testid="sahi-dino-impact-panel">
    <div class="card-header" style="margin-bottom: 12px">
      <div>
        <h2 style="margin: 0">Đóng góp của SAHI &amp; Grounding DINO (Selective Agentic Repair)</h2>
        <span class="muted" style="font-size: 12.5px">
          Thay vì chạy tool nặng tràn lan lên mọi ảnh, Critic 4-Risk + MemoryStat chỉ kích hoạt
          <code>SAHI</code> / <code>DINO</code> trên ảnh rủi ro cao và bỏ qua ảnh <code>LOW_RISK</code>.
        </span>
      </div>
      <span class="badge badge-neutral mono">{{ totalEvents }} lượt điều phối</span>
    </div>

    <div v-if="totalEvents > 0" class="routing-bar-wrap" data-testid="agent-routing-bar">
      <div class="routing-bar">
        <div
          v-if="sahiOkEvents.length > 0"
          class="routing-seg seg-sahi"
          :style="{ width: `${pct(sahiOkEvents.length)}%` }"
          :title="`SAHI OK: ${sahiOkEvents.length}`"
        />
        <div
          v-if="dinoOkEvents.length > 0"
          class="routing-seg seg-dino"
          :style="{ width: `${pct(dinoOkEvents.length)}%` }"
          :title="`DINO OK: ${dinoOkEvents.length}`"
        />
        <div
          v-if="skipEvents.length > 0"
          class="routing-seg seg-skip"
          :style="{ width: `${pct(skipEvents.length)}%` }"
          :title="`Bỏ qua (LOW_RISK): ${skipEvents.length}`"
        />
        <div
          v-if="fallbackEvents.length > 0"
          class="routing-seg seg-fallback"
          :style="{ width: `${pct(fallbackEvents.length)}%` }"
          :title="`Fallback / Review: ${fallbackEvents.length}`"
        />
      </div>
      <div class="routing-legend mono">
        <span><i class="dot-sahi" /> SAHI OK: {{ sahiOkEvents.length }} ({{ pct(sahiOkEvents.length) }}%)</span>
        <span><i class="dot-dino" /> DINO OK: {{ dinoOkEvents.length }} ({{ pct(dinoOkEvents.length) }}%)</span>
        <span><i class="dot-skip" /> Bỏ qua LOW_RISK: {{ skipEvents.length }} ({{ pct(skipEvents.length) }}%)</span>
        <span><i class="dot-fallback" /> Fallback / Review: {{ fallbackEvents.length }} ({{ pct(fallbackEvents.length) }}%)</span>
      </div>
    </div>

    <div class="impact-grid">
      <div class="impact-card impact-sahi" data-testid="impact-card-sahi">
        <div class="impact-top">
          <strong>✦ SAHI (Sliced Inference)</strong>
          <span class="badge badge-neutral mono">{{ sahiOkEvents.length }}/{{ sahiEvents.length }} ok</span>
        </div>
        <p class="impact-desc">
          Chia ảnh thành lát cắt chồng lấp để bắt vật thể nhỏ/xa bị YOLO toàn ảnh bỏ sót (<code>SMALL_DENSE</code>).
        </p>
        <div class="impact-metrics mono">
          <div><span class="muted">Độ trễ TB:</span> <strong>{{ avgLatency(sahiOkEvents) }}</strong></div>
          <div><span class="muted">Utility TB:</span> <strong>{{ avgUtility(sahiEvents) }}</strong></div>
          <div v-if="sahiMemory">
            <span class="muted">Memory ΔF1:</span>
            <strong>+{{ (sahiMemory.mean_delta_f1 * 100).toFixed(1) }}%</strong>
            <span class="muted"> (n={{ sahiMemory.n }}, {{ sahiMemory.source }})</span>
          </div>
        </div>
      </div>

      <div class="impact-card impact-dino" data-testid="impact-card-dino">
        <div class="impact-top">
          <strong>✦ Grounding DINO (Open-Vocab)</strong>
          <span
            class="badge mono"
            :class="isDinoUnavailable ? 'badge-provisional' : 'badge-verified'"
          >
            {{ isDinoUnavailable ? 'Fallback / Thiếu VRAM' : `${dinoOkEvents.length}/${dinoEvents.length} ok` }}
          </span>
        </div>
        <p class="impact-desc">
          Xác minh bằng text-prompt khi nghi sót hoặc mơ hồ lớp (<code>MISSING_SUSPECTED</code>, <code>AMBIGUOUS</code>); tự fallback an toàn nếu phần cứng không đủ.
        </p>
        <div class="impact-metrics mono">
          <div><span class="muted">Độ trễ TB:</span> <strong>{{ avgLatency(dinoOkEvents) }}</strong></div>
          <div><span class="muted">Utility TB:</span> <strong>{{ avgUtility(dinoEvents) }}</strong></div>
          <div v-if="dinoMemory">
            <span class="muted">Memory ΔF1:</span>
            <strong>+{{ (dinoMemory.mean_delta_f1 * 100).toFixed(1) }}%</strong>
            <span class="muted"> (n={{ dinoMemory.n }}, {{ dinoMemory.source }})</span>
          </div>
        </div>
      </div>

      <div class="impact-card impact-value" data-testid="impact-card-routing">
        <div class="impact-top">
          <strong>Hiệu quả Tổng hợp (v0 → v1)</strong>
          <span v-if="metrics" class="badge badge-verified mono">
            Tiết kiệm {{ metrics.time_saved_pct.toFixed(1) }}% thời gian
          </span>
        </div>
        <p class="impact-desc">
          Chỉ chạy sửa chữa trên ảnh cần thiết giúp giảm công chỉnh tay mà vẫn giữ tốc độ xử lý toàn batch.
        </p>
        <div class="impact-metrics mono">
          <div v-if="metrics">
            <span class="muted">Biến động box:</span>
            <strong>+{{ metrics.boxes_added }} mới · ~{{ metrics.boxes_modified }} sửa · -{{ metrics.boxes_removed }} lọc</strong>
          </div>
          <div v-if="metrics">
            <span class="muted">Correction rate:</span>
            <strong>{{ (metrics.correction_rate * 100).toFixed(1) }}%</strong>
          </div>
          <div>
            <span class="muted">Tỷ lệ bỏ qua an toàn:</span>
            <strong>{{ pct(skipEvents.length) }}%</strong>
          </div>
        </div>
      </div>
    </div>
  </section>
</template>

<style scoped>
.routing-bar-wrap {
  margin-bottom: 14px;
}

.routing-bar {
  display: flex;
  width: 100%;
  height: 10px;
  border-radius: 999px;
  overflow: hidden;
  background: var(--surface-muted);
  border: 1px solid var(--border);
}

.routing-seg {
  height: 100%;
  min-width: 6px;
}

.seg-sahi,
.dot-sahi {
  background: #9333ea;
}

.seg-dino,
.dot-dino {
  background: #0891b2;
}

.seg-skip,
.dot-skip {
  background: #16a34a;
}

.seg-fallback,
.dot-fallback {
  background: #d97706;
}

.routing-legend {
  display: flex;
  flex-wrap: wrap;
  gap: 14px;
  margin-top: 7px;
  font-size: 11.5px;
  color: var(--text-secondary);
}

.routing-legend span {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}

.routing-legend i {
  display: inline-block;
  width: 9px;
  height: 9px;
  border-radius: 3px;
}

.impact-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 260px), 1fr));
  gap: 12px;
}

.impact-card {
  padding: 13px 14px;
  border-radius: var(--radius-sm);
  border: 1px solid var(--border);
  background: var(--bg);
  display: flex;
  flex-direction: column;
  gap: 8px;
  min-width: 0;
}

.impact-sahi {
  border-top: 3px solid #9333ea;
}

.impact-dino {
  border-top: 3px solid #0891b2;
}

.impact-value {
  border-top: 3px solid #16a34a;
}

.impact-top {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
  font-size: 13px;
}

.impact-desc {
  margin: 0;
  font-size: 12px;
  color: var(--text-muted);
  line-height: 1.45;
}

.impact-metrics {
  display: flex;
  flex-direction: column;
  gap: 4px;
  font-size: 12px;
  padding-top: 6px;
  border-top: 1px solid var(--border);
}
</style>

