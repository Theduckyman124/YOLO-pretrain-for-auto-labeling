<script setup lang="ts">
import { ref } from 'vue'
import { apiClient } from '@/api/client'
import type { BenchmarkRecord, DatasetSplit } from '@/types/api'

const props = defineProps<{
  datasetId: string
  benchmarks: BenchmarkRecord[]
  loading?: boolean
}>()

const emit = defineEmits<{
  (e: 'created', record: BenchmarkRecord): void
}>()

const showForm = ref(false)
const submitting = ref(false)
const errorMessage = ref<string | null>(null)

const name = ref('BDD100K Val Benchmark')
const method = ref('pilot_v1')
const split = ref<DatasetSplit>('val')
const modelVersion = ref('best-mvp.pt')
const imageCount = ref(50)
const precision = ref<string>('0.86')
const recall = ref<string>('0.81')
const f1 = ref<string>('0.834')
const deltaF1 = ref<string>('0.062')
const newFpRate = ref<string>('0.04')
const editRate = ref<string>('0.22')
const avgLatencyMs = ref<string>('580')
const unavailableToolsText = ref('')

function parseOptionalNumber(raw: string): number | null {
  const trimmed = raw.trim()
  if (!trimmed) return null
  const num = Number(trimmed)
  return Number.isNaN(num) ? null : num
}

function formatPct(val: number | null): string {
  if (val === null) return '—'
  return `${(val * 100).toFixed(1)}%`
}

async function handleCreate(): Promise<void> {
  errorMessage.value = null
  if (!name.value.trim() || !method.value.trim() || !modelVersion.value.trim()) {
    errorMessage.value = 'Vui lòng nhập đủ tên benchmark, phương pháp và phiên bản model.'
    return
  }

  submitting.value = true
  try {
    const tools = unavailableToolsText.value
      .split(',')
      .map((s) => s.trim())
      .filter(Boolean)

    const created = await apiClient.createBenchmark({
      dataset_id: props.datasetId || null,
      name: name.value.trim(),
      method: method.value.trim(),
      split: split.value,
      model_version: modelVersion.value.trim(),
      image_count: Math.max(0, Number(imageCount.value) || 0),
      precision: parseOptionalNumber(precision.value),
      recall: parseOptionalNumber(recall.value),
      f1: parseOptionalNumber(f1.value),
      delta_f1: parseOptionalNumber(deltaF1.value),
      new_fp_rate: parseOptionalNumber(newFpRate.value),
      edit_rate: parseOptionalNumber(editRate.value),
      avg_latency_ms: parseOptionalNumber(avgLatencyMs.value),
      unavailable_tools: tools,
    })
    showForm.value = false
    emit('created', created)
  } catch (err) {
    errorMessage.value = err instanceof Error ? err.message : 'Không thể lưu benchmark.'
  } finally {
    submitting.value = false
  }
}
</script>

<template>
  <section class="card" data-testid="benchmark-history-panel">
    <div class="card-header">
      <div>
        <h3 style="margin-bottom: 3px">
          Lịch sử Benchmark Ground Truth (<code>GET/POST /benchmarks</code>)
        </h3>
        <span class="muted" style="font-size: 12.5px">
          Lưu kết quả đánh giá độc lập (Baseline <code>v0</code> vs Pilot <code>v1</code>) trên tập <code>val</code>/<code>test</code> để cập nhật KPI Precision / Recall / F1.
        </span>
      </div>
      <button
        type="button"
        class="btn btn-sm btn-primary"
        data-testid="toggle-benchmark-form-btn"
        @click="showForm = !showForm"
      >
        {{ showForm ? 'Đóng biểu mẫu' : '+ Ghi nhận Benchmark GT' }}
      </button>
    </div>

    <div v-if="errorMessage" class="alert-error" role="alert" data-testid="benchmark-error">
      {{ errorMessage }}
    </div>

    <form
      v-if="showForm"
      class="bench-form"
      data-testid="benchmark-create-form"
      @submit.prevent="handleCreate"
    >
      <div class="bench-grid-primary">
        <div class="field bench-span-2">
          <label for="bench-name">Tên đợt benchmark</label>
          <input id="bench-name" v-model="name" type="text" :disabled="submitting" />
        </div>
        <div class="field">
          <label for="bench-method">Phương pháp</label>
          <select id="bench-method" v-model="method" :disabled="submitting">
            <option value="baseline_v0">baseline_v0</option>
            <option value="pilot_v1">pilot_v1</option>
            <option value="sahi_only">sahi_only</option>
            <option value="agentic_memory">agentic_memory</option>
          </select>
        </div>
        <div class="field">
          <label for="bench-split">Split</label>
          <select id="bench-split" v-model="split" :disabled="submitting">
            <option value="val">val</option>
            <option value="test">test</option>
            <option value="calibration">calibration</option>
            <option value="train">train</option>
          </select>
        </div>
        <div class="field">
          <label for="bench-model">Model / Weights</label>
          <input id="bench-model" v-model="modelVersion" type="text" :disabled="submitting" />
        </div>
        <div class="field">
          <label for="bench-count">Số ảnh</label>
          <input id="bench-count" v-model.number="imageCount" type="number" min="0" :disabled="submitting" />
        </div>
      </div>

      <div class="bench-grid-metrics">
        <div class="field">
          <label for="bench-precision">Precision (0–1)</label>
          <input id="bench-precision" v-model="precision" type="text" placeholder="0.86" :disabled="submitting" />
        </div>
        <div class="field">
          <label for="bench-recall">Recall (0–1)</label>
          <input id="bench-recall" v-model="recall" type="text" placeholder="0.81" :disabled="submitting" />
        </div>
        <div class="field">
          <label for="bench-f1">F1 (0–1)</label>
          <input id="bench-f1" v-model="f1" type="text" placeholder="0.834" :disabled="submitting" />
        </div>
        <div class="field">
          <label for="bench-delta-f1">ΔF1</label>
          <input id="bench-delta-f1" v-model="deltaF1" type="text" placeholder="0.062" :disabled="submitting" />
        </div>
        <div class="field">
          <label for="bench-fp">New FP (0–1)</label>
          <input id="bench-fp" v-model="newFpRate" type="text" placeholder="0.04" :disabled="submitting" />
        </div>
        <div class="field">
          <label for="bench-edit">Edit Rate</label>
          <input id="bench-edit" v-model="editRate" type="text" placeholder="0.22" :disabled="submitting" />
        </div>
        <div class="field">
          <label for="bench-lat">Latency (ms)</label>
          <input id="bench-lat" v-model="avgLatencyMs" type="text" placeholder="580" :disabled="submitting" />
        </div>
        <div class="field bench-span-2">
          <label for="bench-unavail">Unavailable tools</label>
          <input id="bench-unavail" v-model="unavailableToolsText" type="text" placeholder="DINO, SAHI" :disabled="submitting" />
        </div>
        <div class="bench-submit-wrap">
          <button
            type="submit"
            class="btn btn-primary"
            data-testid="submit-benchmark-btn"
            :disabled="submitting"
          >
            {{ submitting ? 'Đang lưu...' : 'Lưu Benchmark' }}
          </button>
        </div>
      </div>
    </form>

    <div v-if="!loading && benchmarks.length === 0" class="muted" style="font-size: 13px; padding: 8px 0">
      Chưa có bản ghi benchmark Ground Truth nào. Bấm <strong>+ Ghi nhận Benchmark GT</strong> để lưu kết quả đo độc lập.
    </div>

    <div v-else class="table-wrap">
      <table class="data-table">
        <thead>
          <tr>
            <th>Tên / Phương pháp</th>
            <th>Split</th>
            <th>Model</th>
            <th>Số ảnh</th>
            <th>Precision</th>
            <th>Recall</th>
            <th>F1 / ΔF1</th>
            <th>Edit Rate</th>
            <th>Latency</th>
            <th>Unavailable</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="b in benchmarks" :key="b.id" :data-testid="`benchmark-row-${b.id}`">
            <td>
              <strong>{{ b.name }}</strong>
              <span class="badge badge-neutral mono" style="margin-left: 6px">{{ b.method }}</span>
            </td>
            <td><span class="badge badge-info">{{ b.split }}</span></td>
            <td class="mono">{{ b.model_version }}</td>
            <td class="mono">{{ b.image_count }}</td>
            <td class="mono">{{ formatPct(b.precision) }}</td>
            <td class="mono">{{ formatPct(b.recall) }}</td>
            <td class="mono">
              {{ formatPct(b.f1) }}
              <span v-if="b.delta_f1 !== null" class="muted">
                ({{ b.delta_f1 >= 0 ? '+' : '' }}{{ (b.delta_f1 * 100).toFixed(1) }}%)
              </span>
            </td>
            <td class="mono">{{ formatPct(b.edit_rate) }}</td>
            <td class="mono">{{ b.avg_latency_ms !== null ? `${Math.round(b.avg_latency_ms)} ms` : '—' }}</td>
            <td>
              <span
                v-for="tool in b.unavailable_tools"
                :key="tool"
                class="badge badge-danger"
                style="margin-right: 4px"
              >
                {{ tool }}
              </span>
              <span v-if="b.unavailable_tools.length === 0" class="muted">—</span>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  </section>
</template>

<style scoped>
.bench-form {
  background: var(--bg);
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  padding: 14px;
  margin-bottom: 14px;
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.bench-grid-primary {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 145px), 1fr));
  gap: 10px;
  align-items: end;
}

.bench-grid-metrics {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 115px), 1fr));
  gap: 10px;
  align-items: end;
}

.bench-span-2 {
  grid-column: span 2;
}

.bench-submit-wrap {
  display: flex;
  align-items: flex-end;
}

.bench-submit-wrap .btn {
  width: 100%;
}

@media (max-width: 560px) {
  .bench-span-2 {
    grid-column: span 1;
  }

  .bench-grid-primary,
  .bench-grid-metrics {
    grid-template-columns: repeat(auto-fit, minmax(min(100%, 130px), 1fr));
  }
}
</style>

