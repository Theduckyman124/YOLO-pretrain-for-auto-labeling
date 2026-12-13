<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import {
  activeLearningApi,
  formatActiveLearningError,
  type FormattedApiError,
} from '@/api/activeLearning'
import { apiClient, isMockMode } from '@/api/client'
import ALQueueTable from '@/components/ALQueueTable.vue'
import ALRoundCreator from '@/components/ALRoundCreator.vue'
import type {
  ALQueueItemRead,
  ALRoundRead,
  CriticVersionRead,
  SelectionReviewStatus,
  SelectionSourceType,
} from '@/types/activeLearning'
import type { Dataset } from '@/types/api'

const route = useRoute()
const router = useRouter()

const datasets = ref<Dataset[]>([])
const selectedDatasetId = ref<string>('')
const rounds = ref<ALRoundRead[]>([])
const selectedRoundId = ref<string>('')
const queueItems = ref<ALQueueItemRead[]>([])

const criticVersions = ref<CriticVersionRead[]>([])
const activeCriticVersion = ref<string>('heuristic_v0')

const sourceFilter = ref<'ALL' | SelectionSourceType>('ALL')
const reviewStatusFilter = ref<'ALL' | SelectionReviewStatus>('ALL')

const loadingRounds = ref(false)
const loadingQueue = ref(false)
const creatingRound = ref(false)
const retryingRound = ref(false)
const claimingImageId = ref<string | null>(null)
const apiError = ref<FormattedApiError | null>(null)

let pollTimer: number | null = null

const activeRound = computed<ALRoundRead | null>(
  () => rounds.value.find((r) => r.id === selectedRoundId.value) ?? null,
)

function stopPolling(): void {
  if (pollTimer !== null) {
    window.clearInterval(pollTimer)
    pollTimer = null
  }
}

function maybeStartPolling(rnd: ALRoundRead | null): void {
  stopPolling()
  if (!rnd) return
  if (rnd.status === 'QUEUED' || rnd.status === 'SCORING' || rnd.status === 'SELECTING') {
    pollTimer = window.setInterval(() => {
      void refreshActiveRound(true)
    }, 1500)
  }
}

async function loadCriticVersions(): Promise<void> {
  try {
    const res = await activeLearningApi.listCriticVersions()
    criticVersions.value = res.versions
    activeCriticVersion.value = res.active_version_id
  } catch {
    // Keep default heuristic_v0 if versions endpoint is temporarily unreachable
  }
}

async function loadQueue(roundId: string): Promise<void> {
  if (!roundId) {
    queueItems.value = []
    return
  }
  loadingQueue.value = true
  try {
    queueItems.value = await activeLearningApi.getRoundQueue(roundId)
  } catch (err) {
    apiError.value = formatActiveLearningError(err, 'Không thể tải danh sách chọn ảnh của vòng.')
  } finally {
    loadingQueue.value = false
  }
}

async function refreshActiveRound(silent = false): Promise<void> {
  if (!selectedRoundId.value) return
  if (!silent) apiError.value = null
  try {
    const fresh = await activeLearningApi.getRound(selectedRoundId.value)
    rounds.value = rounds.value.map((r) => (r.id === fresh.id ? fresh : r))
    await loadQueue(fresh.id)
    if (fresh.status !== 'QUEUED' && fresh.status !== 'SCORING' && fresh.status !== 'SELECTING') {
      stopPolling()
    }
  } catch (err) {
    stopPolling()
    if (!silent) {
      apiError.value = formatActiveLearningError(err, 'Không thể làm mới thông tin vòng học.')
    }
  }
}

async function loadRoundsForDataset(datasetId: string, preferredRoundId?: string): Promise<void> {
  loadingRounds.value = true
  apiError.value = null
  stopPolling()
  try {
    const list = await activeLearningApi.listRounds(datasetId ? { dataset_id: datasetId } : {})
    rounds.value = list
    if (list.length > 0) {
      const targetId =
        preferredRoundId && list.some((r) => r.id === preferredRoundId)
          ? preferredRoundId
          : list[0].id
      selectedRoundId.value = targetId
      const targetRound = list.find((r) => r.id === targetId) ?? null
      await loadQueue(targetId)
      maybeStartPolling(targetRound)
    } else {
      selectedRoundId.value = ''
      queueItems.value = []
    }
  } catch (err) {
    apiError.value = formatActiveLearningError(err, 'Không thể tải danh sách vòng Active Learning.')
  } finally {
    loadingRounds.value = false
  }
}

async function handleCreateRound(payload: {
  dataset_id: string
  budget_b: number
  seed: number
  critic_version: string | null
}): Promise<void> {
  creatingRound.value = true
  apiError.value = null
  try {
    const created = await activeLearningApi.createRound(payload)
    rounds.value = [created, ...rounds.value.filter((r) => r.id !== created.id)]
    selectedRoundId.value = created.id
    sourceFilter.value = 'ALL'
    reviewStatusFilter.value = 'ALL'
    await loadQueue(created.id)
    maybeStartPolling(created)
  } catch (err) {
    apiError.value = formatActiveLearningError(err, 'Tạo vòng Active Learning thất bại.')
  } finally {
    creatingRound.value = false
  }
}

async function handleRetryRound(roundId: string): Promise<void> {
  retryingRound.value = true
  apiError.value = null
  try {
    const retried = await activeLearningApi.retryRound(roundId)
    rounds.value = rounds.value.map((r) => (r.id === retried.id ? retried : r))
    await loadQueue(retried.id)
    maybeStartPolling(retried)
  } catch (err) {
    apiError.value = formatActiveLearningError(err, 'Thử lại vòng Active Learning thất bại.')
  } finally {
    retryingRound.value = false
  }
}

async function handleOpenReview(item: ALQueueItemRead): Promise<void> {
  apiError.value = null
  claimingImageId.value = item.image_id
  try {
    if (item.review_status === 'PENDING') {
      const claimed = await activeLearningApi.claimSelection(item.round_id, item.image_id)
      queueItems.value = queueItems.value.map((q) =>
        q.selection_id === claimed.selection_id ? claimed : q,
      )
    }
    await router.push({
      path: '/review-queue',
      query: {
        dataset_id: activeRound.value?.dataset_id ?? selectedDatasetId.value,
        image_id: item.image_id,
        round_id: item.round_id,
      },
    })
  } catch (err) {
    apiError.value = formatActiveLearningError(err, 'Không thể khóa ảnh để mở duyệt.')
  } finally {
    claimingImageId.value = null
  }
}

async function init(): Promise<void> {
  apiError.value = null
  try {
    const [dsList] = await Promise.all([apiClient.listDatasets(), loadCriticVersions()])
    datasets.value = dsList

    const qDataset = typeof route.query.dataset_id === 'string' ? route.query.dataset_id : ''
    const qRound = typeof route.query.round_id === 'string' ? route.query.round_id : ''

    if (qDataset && dsList.some((d) => d.id === qDataset)) {
      selectedDatasetId.value = qDataset
    } else if (dsList.length > 0) {
      const nonTest = dsList.find((d) => d.split !== 'test')
      selectedDatasetId.value = (nonTest ?? dsList[0]).id
    }

    if (selectedDatasetId.value) {
      await loadRoundsForDataset(selectedDatasetId.value, qRound || undefined)
    }
  } catch (err) {
    apiError.value = formatActiveLearningError(err, 'Không thể khởi tạo trang Active Learning.')
  }
}

watch(selectedDatasetId, (next, prev) => {
  if (next && prev && next !== prev) {
    void loadRoundsForDataset(next)
  }
})

watch(selectedRoundId, (next, prev) => {
  if (next && prev && next !== prev) {
    const found = rounds.value.find((r) => r.id === next) ?? null
    void loadQueue(next)
    maybeStartPolling(found)
  }
})

watch(isMockMode, () => {
  void init()
})

onMounted(() => {
  void init()
})

onUnmounted(() => {
  stopPolling()
})
</script>

<template>
  <div data-testid="al-queue-view">
    <header class="page-header">
      <div>
        <h1>Active Learning — Hàng đợi ưu tiên Critic</h1>
        <p>
          Chọn đúng ngân sách <code>B</code> ảnh đáng kiểm chứng nhất (<code>top_risk + audit</code>)
          dựa trên phiên bản gốc <code>v0</code> bất biến để tăng hiệu quả phát hiện lỗi nhãn.
        </p>
      </div>
      <div class="page-actions">
        <RouterLink to="/al/results" class="btn">
          Xem kết quả vòng &amp; Critic versions
        </RouterLink>
      </div>
    </header>

    <div v-if="isMockMode" class="alert-info" data-testid="al-fixture-notice">
      <strong>FIXTURE MODE — KHÔNG DÙNG NGHIỆM THU:</strong> Dữ liệu vòng học đang hiển thị từ
      fixture tổng hợp (<code>contracts/json_schemas/al_fixtures.json</code>). Tắt Mock ở sidebar
      để nối 100% FastAPI Backend thật.
    </div>

    <div
      v-if="apiError"
      class="alert-error"
      role="alert"
      data-testid="al-api-error"
    >
      <div style="display: flex; justify-content: space-between; align-items: flex-start; gap: 10px; flex-wrap: wrap">
        <div>
          <strong>{{ apiError.title }}:</strong> {{ apiError.message }}
        </div>
        <button
          type="button"
          class="btn btn-sm"
          @click="refreshActiveRound()"
        >
          Thử lại
        </button>
      </div>
    </div>

    <ALRoundCreator
      v-model:selected-dataset-id="selectedDatasetId"
      :datasets="datasets"
      :critic-versions="criticVersions"
      :active-critic-version="activeCriticVersion"
      :creating="creatingRound"
      @create-round="handleCreateRound"
    />

    <section class="card" style="padding: 12px 16px" data-testid="al-round-selector-bar">
      <div class="field">
        <label for="al-round-select">Chọn vòng học đã tạo ({{ rounds.length }})</label>
        <div class="round-selector-controls">
          <select
            id="al-round-select"
            v-model="selectedRoundId"
            :disabled="loadingRounds || rounds.length === 0"
            data-testid="al-round-select"
          >
            <option v-if="rounds.length === 0" value="">
              Chưa có vòng Active Learning nào cho batch này
            </option>
            <option v-for="rnd in rounds" :key="rnd.id" :value="rnd.id">
              Vòng #{{ rnd.round_index }} • {{ rnd.status }} • B={{ rnd.budget_b }} (chọn
              {{ rnd.selected_count }}: {{ rnd.top_risk_count }} top + {{ rnd.audit_count }} audit) •
              VERIFIED {{ rnd.verified_count }}/{{ rnd.selected_count }} • {{ rnd.critic_version }}
            </option>
          </select>

          <button
            type="button"
            class="btn"
            :disabled="loadingRounds"
            @click="loadRoundsForDataset(selectedDatasetId, selectedRoundId)"
          >
            {{ loadingRounds ? 'Đang tải...' : 'Tải lại danh sách vòng' }}
          </button>
        </div>
      </div>
    </section>

    <ALQueueTable
      v-if="activeRound"
      v-model:source-filter="sourceFilter"
      v-model:review-status-filter="reviewStatusFilter"
      :round="activeRound"
      :items="queueItems"
      :loading="loadingQueue"
      :retrying="retryingRound"
      :claiming-image-id="claimingImageId"
      @open-review="handleOpenReview"
      @retry-round="handleRetryRound"
      @refresh="refreshActiveRound()"
    />

    <section v-else class="card empty-rounds" data-testid="al-no-rounds-empty">
      <h3 style="margin-bottom: 6px">Chưa có vòng Active Learning nào</h3>
      <p class="muted" style="margin: 0; font-size: 13px">
        Chọn một batch ảnh đã chạy auto-label (có phiên bản <code>v0</code>, không thuộc
        <code>split="test"</code>), nhập ngân sách <code>B</code> và <code>seed</code> rồi bấm
        <strong>Tạo vòng chọn ảnh (202)</strong> ở phía trên.
      </p>
    </section>
  </div>
</template>

<style scoped>
.round-selector-controls {
  display: flex;
  align-items: stretch;
  gap: 10px;
  flex-wrap: wrap;
}

.round-selector-controls select {
  flex: 1 1 280px;
  width: 100%;
  min-width: 0;
  max-width: 100%;
}

.empty-rounds {
  padding: 28px 20px;
  text-align: center;
}

@media (max-width: 640px) {
  .round-selector-controls select {
    flex: 1 1 100%;
  }

  .round-selector-controls > .btn {
    width: 100%;
  }
}
</style>

