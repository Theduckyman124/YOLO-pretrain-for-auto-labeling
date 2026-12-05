<script setup lang="ts">
import { onMounted, ref, watch } from 'vue'
import { RouterLink } from 'vue-router'
import { apiClient } from '@/api/client'
import AgentTraceTable from '@/components/AgentTraceTable.vue'
import MemoryStatsTable from '@/components/MemoryStatsTable.vue'
import MetricsBenchmarkTable from '@/components/MetricsBenchmarkTable.vue'
import type { ActionEvent, Dataset, MemoryStat, MetricsSummary } from '@/types/api'

const datasets = ref<Dataset[]>([])
const selectedDatasetId = ref('')
const metrics = ref<MetricsSummary | null>(null)
const memoryStats = ref<MemoryStat[]>([])
const actionEvents = ref<ActionEvent[]>([])
const loading = ref(false)
const errorMessage = ref<string | null>(null)

async function loadObservability(datasetId: string): Promise<void> {
  if (!datasetId) return
  loading.value = true
  errorMessage.value = null
  try {
    const [m, mem, trace] = await Promise.all([
      apiClient.getDatasetMetrics(datasetId),
      apiClient.getMemoryStats(),
      apiClient.listActionEvents(datasetId),
    ])
    metrics.value = m
    memoryStats.value = mem
    actionEvents.value = trace
  } catch (err) {
    errorMessage.value =
      err instanceof Error ? err.message : 'Không thể tải dữ liệu Benchmark, Trace và MemoryStat.'
  } finally {
    loading.value = false
  }
}

async function init(): Promise<void> {
  loading.value = true
  errorMessage.value = null
  try {
    const list = await apiClient.listDatasets()
    datasets.value = list
    if (list.length > 0) {
      selectedDatasetId.value = list[0].id
      await loadObservability(list[0].id)
    }
  } catch (err) {
    errorMessage.value = err instanceof Error ? err.message : 'Không thể tải danh sách batch ảnh.'
  } finally {
    loading.value = false
  }
}

watch(selectedDatasetId, (next, prev) => {
  if (next && next !== prev) {
    void loadObservability(next)
  }
})

onMounted(() => {
  void init()
})
</script>

<template>
  <div data-testid="observability-view">
    <div class="page-hero">
      <div>
        <div class="hero-eyebrow">STEP 06 • M24 BENCHMARK, AGENT TRACE &amp; MEMORYSTAT</div>
        <h1>Benchmark &amp; Observability</h1>
        <p>
          Đánh giá hiệu quả pipeline <strong>Baseline → Pilot</strong> theo đúng đề bài M24
          (<code>Time Saved</code>, <code>Precision / Recall / F1</code>, <code>Correction Rate</code>),
          đồng thời quan sát nhật ký điều phối Agent và bộ nhớ kinh nghiệm <code>MemoryStat</code>.
        </p>
      </div>

      <div class="hero-controls">
        <div class="field" style="min-width: 220px">
          <label for="obs-dataset-select">Batch ảnh đánh giá</label>
          <select id="obs-dataset-select" v-model="selectedDatasetId" :disabled="loading">
            <option v-for="ds in datasets" :key="ds.id" :value="ds.id">
              {{ ds.name }} ({{ ds.valid_image_count }} ảnh)
            </option>
          </select>
        </div>
        <button
          type="button"
          class="btn"
          data-testid="refresh-observability-btn"
          :disabled="loading || !selectedDatasetId"
          @click="loadObservability(selectedDatasetId)"
        >
          {{ loading ? 'Đang tải...' : 'Làm mới' }}
        </button>
        <RouterLink to="/review-queue" class="btn btn-primary">
          Mở Review &amp; CVAT →
        </RouterLink>
      </div>
    </div>

    <div v-if="errorMessage" class="alert-error" role="alert" data-testid="observability-error">
      {{ errorMessage }}
    </div>

    <MetricsBenchmarkTable v-if="metrics" :metrics="metrics" />

    <MemoryStatsTable
      :stats="memoryStats"
      :loading="loading"
      @refresh="loadObservability(selectedDatasetId)"
    />

    <AgentTraceTable :events="actionEvents" />
  </div>
</template>

<style scoped>
.hero-controls {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-end;
  gap: 10px;
}
</style>
