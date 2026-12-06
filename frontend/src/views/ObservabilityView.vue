<script setup lang="ts">
import { onMounted, ref, watch } from 'vue'
import { RouterLink } from 'vue-router'
import { apiClient } from '@/api/client'
import AgentTraceTable from '@/components/AgentTraceTable.vue'
import BenchmarkHistoryPanel from '@/components/BenchmarkHistoryPanel.vue'
import MemoryStatsTable from '@/components/MemoryStatsTable.vue'
import MetricsBenchmarkTable from '@/components/MetricsBenchmarkTable.vue'
import type { ActionEvent, BenchmarkRecord, Dataset, MemoryStat, MetricsSummary } from '@/types/api'

const datasets = ref<Dataset[]>([])
const selectedDatasetId = ref('')
const metrics = ref<MetricsSummary | null>(null)
const benchmarks = ref<BenchmarkRecord[]>([])
const memoryStats = ref<MemoryStat[]>([])
const actionEvents = ref<ActionEvent[]>([])
const loading = ref(false)
const errorMessage = ref<string | null>(null)

async function loadObservability(datasetId: string): Promise<void> {
  loading.value = true
  errorMessage.value = null
  try {
    if (!datasetId) {
      const [mem, bench] = await Promise.all([
        apiClient.getMemoryStats(),
        apiClient.listBenchmarks(),
      ])
      memoryStats.value = mem
      benchmarks.value = bench
      return
    }
    const [m, mem, trace, bench] = await Promise.all([
      apiClient.getDatasetMetrics(datasetId),
      apiClient.getMemoryStats(),
      apiClient.listActionEvents(datasetId),
      apiClient.listBenchmarks(datasetId),
    ])
    metrics.value = m
    memoryStats.value = mem
    actionEvents.value = trace
    benchmarks.value = bench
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
    const [list, mem, allBench] = await Promise.all([
      apiClient.listDatasets(),
      apiClient.getMemoryStats(),
      apiClient.listBenchmarks(),
    ])
    datasets.value = list
    memoryStats.value = mem
    benchmarks.value = allBench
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
    <header class="page-header">
      <div>
        <h1>Benchmark &amp; Trace</h1>
        <p>Đánh giá Baseline → Pilot (Time Saved, Precision/Recall, Correction Rate), bộ nhớ MemoryStat và nhật ký điều phối.</p>
      </div>

      <div class="page-actions">
        <div class="field" style="min-width: 220px">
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

    <MetricsBenchmarkTable v-if="metrics" :metrics="metrics" />

    <BenchmarkHistoryPanel
      :dataset-id="selectedDatasetId"
      :benchmarks="benchmarks"
      :loading="loading"
      @created="loadObservability(selectedDatasetId)"
    />

    <MemoryStatsTable
      :stats="memoryStats"
      :loading="loading"
      @refresh="loadObservability(selectedDatasetId)"
    />

    <AgentTraceTable :events="actionEvents" />
  </div>
</template>
