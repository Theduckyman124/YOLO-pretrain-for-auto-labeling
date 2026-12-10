<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { RouterLink } from 'vue-router'
import {
  activeLearningApi,
  formatActiveLearningError,
  type FormattedApiError,
} from '@/api/activeLearning'
import { apiClient, isMockMode } from '@/api/client'
import ALBenchmarkPanel from '@/components/ALBenchmarkPanel.vue'
import CriticVersionPanel from '@/components/CriticVersionPanel.vue'
import type {
  ALBenchmarksResponse,
  ALRoundRead,
  ALTrainResponse,
  CriticActivationLogRead,
  CriticVersionRead,
} from '@/types/activeLearning'
import type { Dataset } from '@/types/api'

const datasets = ref<Dataset[]>([])
const selectedDatasetId = ref<string>('')
const rounds = ref<ALRoundRead[]>([])

const activeVersionId = ref<string>('heuristic_v0')
const criticVersions = ref<CriticVersionRead[]>([])
const activationLogs = ref<CriticActivationLogRead[]>([])
const benchmarks = ref<ALBenchmarksResponse | null>(null)

const loading = ref(false)
const training = ref(false)
const rollingBackId = ref<string | null>(null)
const lastTrainResult = ref<ALTrainResponse | null>(null)
const apiError = ref<FormattedApiError | null>(null)

const totalSelected = computed(() => rounds.value.reduce((acc, r) => acc + r.selected_count, 0))
const totalVerified = computed(() => rounds.value.reduce((acc, r) => acc + r.verified_count, 0))
const totalErrors = computed(() => rounds.value.reduce((acc, r) => acc + r.error_count, 0))
const overallYield = computed(() => {
  if (totalVerified.value <= 0) return 'N/A'
  return `${((totalErrors.value / totalVerified.value) * 100).toFixed(1)}%`
})

function formatRoundYield(rnd: ALRoundRead): string {
  if (rnd.verified_count <= 0 || rnd.yield_rate === null) return 'N/A'
  return `${(rnd.yield_rate * 100).toFixed(1)}%`
}

async function loadAll(): Promise<void> {
  loading.value = true
  apiError.value = null
  try {
    const [roundList, verRes, benchRes] = await Promise.all([
      activeLearningApi.listRounds(
        selectedDatasetId.value ? { dataset_id: selectedDatasetId.value } : {},
      ),
      activeLearningApi.listCriticVersions(),
      activeLearningApi.getBenchmarks(selectedDatasetId.value || undefined),
    ])
    rounds.value = roundList
    activeVersionId.value = verRes.active_version_id
    criticVersions.value = verRes.versions
    activationLogs.value = verRes.activation_logs
    benchmarks.value = benchRes
  } catch (err) {
    apiError.value = formatActiveLearningError(
      err,
      'Không thể tải dữ liệu kết quả vòng Active Learning.',
    )
  } finally {
    loading.value = false
  }
}

async function handleTriggerTrain(payload: {
  dataset_id: string | null
  cal_budget_b: number
  cal_seed: number
  actor: string
  run_sync: boolean
}): Promise<void> {
  training.value = true
  apiError.value = null
  try {
    lastTrainResult.value = await activeLearningApi.triggerTrain(payload)
    await loadAll()
  } catch (err) {
    apiError.value = formatActiveLearningError(err, 'Kích hoạt học lại Critic thất bại.')
  } finally {
    training.value = false
  }
}

async function handleRollback(payload: {
  versionId: string
  actor: string
  reason: string
}): Promise<void> {
  rollingBackId.value = payload.versionId
  apiError.value = null
  try {
    await activeLearningApi.rollbackCriticVersion(payload.versionId, {
      actor: payload.actor,
      reason: payload.reason,
    })
    await loadAll()
  } catch (err) {
    apiError.value = formatActiveLearningError(err, 'Rollback phiên bản Critic thất bại.')
  } finally {
    rollingBackId.value = null
  }
}

async function init(): Promise<void> {
  try {
    datasets.value = await apiClient.listDatasets()
  } catch {
    datasets.value = []
  }
  await loadAll()
}

watch(selectedDatasetId, () => {
  void loadAll()
})

watch(isMockMode, () => {
  void init()
})

onMounted(() => {
  void init()
})
</script>

<template>
  <div data-testid="al-results-view">
    <header class="page-header">
      <div>
        <h1>Active Learning — Kết quả các vòng, Critic Versions &amp; Benchmark</h1>
        <p>
          Theo dõi tiến độ chọn mẫu, tỷ lệ phát hiện lỗi (<code>y=1</code>) trên các ảnh đã
          <code>VERIFIED</code>, học lại Critic có cổng <code>train/cal</code>, rollback và so sánh
          benchmark offline.
        </p>
      </div>
      <div class="page-actions">
        <div class="field" style="min-width: 220px">
          <label for="al-res-dataset-select">Lọc theo Batch ảnh</label>
          <select id="al-res-dataset-select" v-model="selectedDatasetId">
            <option value="">Tất cả Batch ảnh</option>
            <option v-for="ds in datasets" :key="ds.id" :value="ds.id">
              {{ ds.name }} (split={{ ds.split }})
            </option>
          </select>
        </div>
        <button type="button" class="btn" :disabled="loading" @click="loadAll">
          {{ loading ? 'Đang tải...' : 'Làm mới' }}
        </button>
        <RouterLink to="/al/queue" class="btn btn-primary">Mở hàng đợi vòng học</RouterLink>
      </div>
    </header>

    <div v-if="apiError" class="alert-error" role="alert" data-testid="al-results-error">
      <strong>{{ apiError.title }}:</strong> {{ apiError.message }}
    </div>

    <div class="kpi-grid">
      <div class="kpi-card">
        <span class="kpi-label">Tổng số vòng học</span>
        <span class="kpi-value" data-testid="al-kpi-rounds">{{ rounds.length }}</span>
        <span class="kpi-sub">Active Critic: <code>{{ activeVersionId }}</code></span>
      </div>
      <div class="kpi-card">
        <span class="kpi-label">Tổng ảnh đã chọn</span>
        <span class="kpi-value">{{ totalSelected }}</span>
        <span class="kpi-sub">Tách biệt hoàn toàn tập test</span>
      </div>
      <div class="kpi-card">
        <span class="kpi-label">Tổng ảnh đã VERIFIED</span>
        <span class="kpi-value">{{ totalVerified }}</span>
        <span class="kpi-sub">Nguồn tạo nhãn lỗi y duy nhất</span>
      </div>
      <div class="kpi-card">
        <span class="kpi-label">Ảnh lỗi phát hiện (y=1) / Yield tổng</span>
        <span class="kpi-value" data-testid="al-kpi-yield">{{ overallYield }}</span>
        <span class="kpi-sub">{{ totalErrors }} ảnh lỗi / {{ totalVerified }} ảnh VERIFIED</span>
      </div>
    </div>

    <section class="card">
      <div class="card-header">
        <h2 style="margin: 0">Tổng hợp kết quả từng vòng Active Learning ({{ rounds.length }})</h2>
      </div>

      <div v-if="rounds.length === 0" class="muted" style="padding: 14px 0; font-size: 13px" data-testid="al-results-empty-rounds">
        Chưa có vòng Active Learning nào được tạo. Vào mục <strong>AL Queue</strong> để khởi tạo vòng đầu tiên.
      </div>

      <div v-else class="table-wrap">
        <table class="data-table" data-testid="al-rounds-summary-table">
          <thead>
            <tr>
              <th>Vòng</th>
              <th>Trạng thái</th>
              <th>Critic Version</th>
              <th>Ngân sách B / Seed</th>
              <th>Pool</th>
              <th>Đã chọn (top / audit)</th>
              <th>Đã VERIFIED</th>
              <th>Ảnh lỗi (y=1)</th>
              <th>Yield vòng</th>
              <th>Hành động</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="rnd in rounds" :key="rnd.id" :data-testid="`al-summary-row-${rnd.id}`">
              <td class="mono" style="font-weight: 600">#{{ rnd.round_index }}</td>
              <td>
                <span
                  class="badge"
                  :class="
                    rnd.status === 'FAILED'
                      ? 'badge-danger'
                      : rnd.status === 'COMPLETED' || rnd.status === 'READY'
                        ? 'badge-verified'
                        : 'badge-info'
                  "
                >
                  {{ rnd.status }}
                </span>
              </td>
              <td class="mono">{{ rnd.critic_version }}</td>
              <td class="mono">B={{ rnd.budget_b }} • seed={{ rnd.seed }}</td>
              <td class="mono">{{ rnd.pool_size }}</td>
              <td class="mono">
                <strong>{{ rnd.selected_count }}</strong> ({{ rnd.top_risk_count }} / {{ rnd.audit_count }})
              </td>
              <td class="mono">{{ rnd.verified_count }}</td>
              <td class="mono">{{ rnd.error_count }}</td>
              <td class="mono" style="font-weight: 600">{{ formatRoundYield(rnd) }}</td>
              <td>
                <RouterLink
                  :to="{ path: '/al/queue', query: { dataset_id: rnd.dataset_id, round_id: rnd.id } }"
                  class="btn btn-sm"
                >
                  Mở queue
                </RouterLink>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>

    <CriticVersionPanel
      :datasets="datasets"
      :selected-dataset-id="selectedDatasetId"
      :active-version-id="activeVersionId"
      :versions="criticVersions"
      :activation-logs="activationLogs"
      :training="training"
      :rolling-back-id="rollingBackId"
      :last-train-result="lastTrainResult"
      @trigger-train="handleTriggerTrain"
      @rollback="handleRollback"
    />

    <ALBenchmarkPanel :benchmarks="benchmarks" :loading="loading" />
  </div>
</template>

