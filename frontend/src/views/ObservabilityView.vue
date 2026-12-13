<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { RouterLink } from 'vue-router'
import { apiClient } from '@/api/client'
import AgentTraceTable from '@/components/AgentTraceTable.vue'
// [TEMP HIDDEN - uncomment when needed]
// import BenchmarkHistoryPanel from '@/components/BenchmarkHistoryPanel.vue'
import MemoryStatsTable from '@/components/MemoryStatsTable.vue'
// [TEMP HIDDEN - uncomment when needed]
// import MetricsBenchmarkTable from '@/components/MetricsBenchmarkTable.vue'
// import type { ActionEvent, BenchmarkRecord, Dataset, MemoryStat, MetricsSummary } from '@/types/api'
import type { ActionEvent, Dataset, MemoryStat } from '@/types/api'

const datasets = ref<Dataset[]>([])
const selectedDatasetId = ref('')
// [TEMP HIDDEN - uncomment when needed]
// const metrics = ref<MetricsSummary | null>(null)
// const benchmarks = ref<BenchmarkRecord[]>([])
const memoryStats = ref<MemoryStat[]>([])
const actionEvents = ref<ActionEvent[]>([])
const loading = ref(false)
const errorMessage = ref<string | null>(null)
let loadSeq = 0
let skipNextWatch = false

const selectedDatasetName = computed(() => {
  const found = datasets.value.find((ds) => ds.id === selectedDatasetId.value)
  return found ? `${found.name} (${found.valid_image_count} ảnh)` : ''
})

async function loadObservability(datasetId: string): Promise<void> {
  const seq = ++loadSeq
  loading.value = true
  errorMessage.value = null
  try {
    if (!datasetId) {
      // [TEMP HIDDEN - uncomment when needed]
      // const [mem, bench] = await Promise.all([
      //   apiClient.getMemoryStats(),
      //   apiClient.listBenchmarks(),
      // ])
      // memoryStats.value = mem
      // benchmarks.value = bench
      const mem = await apiClient.getMemoryStats()
      if (seq !== loadSeq) return
      memoryStats.value = mem
      actionEvents.value = []
      return
    }
    // [TEMP HIDDEN - uncomment when needed]
    // const [m, mem, trace, bench] = await Promise.all([
    //   apiClient.getDatasetMetrics(datasetId),
    //   apiClient.getMemoryStats(),
    //   apiClient.listActionEvents(datasetId),
    //   apiClient.listBenchmarks(datasetId),
    // ])
    // metrics.value = m
    // memoryStats.value = mem
    // actionEvents.value = trace
    // benchmarks.value = bench
    const [mem, trace] = await Promise.all([
      apiClient.getMemoryStats(),
      apiClient.listActionEvents(datasetId),
    ])
    if (seq !== loadSeq) return
    memoryStats.value = mem
    actionEvents.value = trace
  } catch (err) {
    if (seq !== loadSeq) return
    errorMessage.value =
      err instanceof Error ? err.message : 'Không thể tải dữ liệu Benchmark, Trace và MemoryStat.'
  } finally {
    if (seq === loadSeq) {
      loading.value = false
    }
  }
}

async function init(): Promise<void> {
  loading.value = true
  errorMessage.value = null
  try {
    // [TEMP HIDDEN - uncomment when needed]
    // const [list, mem, allBench] = await Promise.all([
    //   apiClient.listDatasets(),
    //   apiClient.getMemoryStats(),
    //   apiClient.listBenchmarks(),
    // ])
    // datasets.value = list
    // memoryStats.value = mem
    // benchmarks.value = allBench
    const [list, mem] = await Promise.all([
      apiClient.listDatasets(),
      apiClient.getMemoryStats(),
    ])
    datasets.value = list
    memoryStats.value = mem
    if (list.length > 0) {
      skipNextWatch = true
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
  if (skipNextWatch) {
    skipNextWatch = false
    return
  }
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
    <header class="page-header">
      <div>
        <h1>Benchmark &amp; Trace</h1>
        <p>Đánh giá Baseline → Pilot (Time Saved, Precision/Recall, Correction Rate), bộ nhớ MemoryStat và nhật ký điều phối.</p>
      </div>

      <div class="page-actions">
        <div class="field obs-dataset-field">
          <label for="obs-dataset-select">Batch ảnh</label>
          <select id="obs-dataset-select" v-model="selectedDatasetId" :disabled="loading">
            <option v-if="datasets.length === 0" value="">Chưa có batch ảnh</option>
            <option v-for="ds in datasets" :key="ds.id" :value="ds.id">
              {{ ds.name }} ({{ ds.valid_image_count }} ảnh)
            </option>
          </select>
        </div>
        <button
          type="button"
          class="btn"
          data-testid="refresh-observability-btn"
          :disabled="loading"
          @click="loadObservability(selectedDatasetId)"
        >
          {{ loading ? 'Đang tải...' : 'Làm mới' }}
        </button>
        <RouterLink to="/review-queue" class="btn btn-primary">
          Review &amp; CVAT
        </RouterLink>
      </div>
    </header>

    <div v-if="errorMessage" class="alert-error" role="alert" data-testid="observability-error">
      {{ errorMessage }}
    </div>

    <!-- [TEMP HIDDEN - uncomment when needed]
    <MetricsBenchmarkTable v-if="metrics" :metrics="metrics" />

    <BenchmarkHistoryPanel
      :dataset-id="selectedDatasetId"
      :benchmarks="benchmarks"
      :loading="loading"
      @created="loadObservability(selectedDatasetId)"
    />
    -->

    <AgentTraceTable
      :events="actionEvents"
      :dataset-name="selectedDatasetName"
      :loading="loading"
    />

    <MemoryStatsTable
      :stats="memoryStats"
      :loading="loading"
      @refresh="loadObservability(selectedDatasetId)"
    />
  </div>
</template>
