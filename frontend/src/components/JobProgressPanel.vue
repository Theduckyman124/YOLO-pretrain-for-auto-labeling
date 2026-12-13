<script setup lang="ts">
import { computed, onUnmounted, ref, watch } from 'vue'
import { RouterLink } from 'vue-router'
import { apiClient } from '@/api/client'
import type { Job, JobItemCheckpoint, JobStatus } from '@/types/api'

const TERMINAL_STATUSES = new Set<JobStatus>([
  'COMPLETED',
  'COMPLETED_WITH_ERRORS',
  'PARTIAL_FAILED',
  'CANCELLED',
  'FAILED',
])

const props = withDefaults(
  defineProps<{
    job: Job
    pollIntervalMs?: number
  }>(),
  {
    pollIntervalMs: 1500,
  },
)

const emit = defineEmits<{
  (e: 'updated', job: Job): void
}>()

const currentJob = ref<Job>({ ...props.job })
const polling = ref(false)
const actionBusy = ref(false)
const pollError = ref<string | null>(null)
const showItems = ref(false)
const loadingItems = ref(false)
const jobItems = ref<JobItemCheckpoint[]>([])
let timerId: number | null = null
let clockTimerId: number | null = null

const liveElapsedMs = ref<number>(props.job.elapsed_ms)
let clockBaseElapsedMs = props.job.elapsed_ms
let clockAnchorMs = Date.now()
let lastTrackedJobId = props.job.id

const isTerminal = computed(() => TERMINAL_STATUSES.has(currentJob.value.status))
const isRunning = computed(() => currentJob.value.status === 'RUNNING')

const displayElapsedMs = computed(() =>
  isRunning.value ? liveElapsedMs.value : currentJob.value.elapsed_ms,
)

const budgetUsedPct = computed(() => {
  if (currentJob.value.budget_ms <= 0) return 0
  return Math.min(100, Math.round((displayElapsedMs.value / currentJob.value.budget_ms) * 100))
})

const pipelineStageIndex = computed(() => {
  const s = currentJob.value.status
  if (s === 'CREATED' || s === 'QUEUED') return 1
  if (s === 'VALIDATED') return 2
  if (s === 'RUNNING') {
    if (currentJob.value.progress_pct < 40) return 3
    if (currentJob.value.progress_pct < 75) return 4
    return 5
  }
  if (s === 'COMPLETED' || s === 'COMPLETED_WITH_ERRORS' || s === 'PARTIAL_FAILED') return 6
  return 2
})

const stages = [
  { id: 1, label: 'Queued (202)' },
  { id: 2, label: 'Validated' },
  { id: 3, label: 'YOLO v0' },
  { id: 4, label: 'Critic 4-Risk' },
  { id: 5, label: 'Repair v1' },
  { id: 6, label: 'Provisional Ready' },
]

const statusBadgeClass = computed(() => {
  switch (currentJob.value.status) {
    case 'COMPLETED':
      return 'badge-verified'
    case 'COMPLETED_WITH_ERRORS':
    case 'PARTIAL_FAILED':
    case 'CANCELLED':
      return 'badge-provisional'
    case 'FAILED':
      return 'badge-danger'
    default:
      return 'badge-info'
  }
})

function stopClock(): void {
  if (clockTimerId !== null) {
    window.clearInterval(clockTimerId)
    clockTimerId = null
  }
}

function syncClockWithJob(job: Job, resetForNewJob = false): void {
  const now = Date.now()
  if (TERMINAL_STATUSES.has(job.status)) {
    stopClock()
    clockBaseElapsedMs = job.elapsed_ms
    liveElapsedMs.value = job.elapsed_ms
    clockAnchorMs = now
    return
  }

  if (job.status !== 'RUNNING') {
    stopClock()
    clockBaseElapsedMs = job.elapsed_ms
    liveElapsedMs.value = job.elapsed_ms
    clockAnchorMs = now
    return
  }

  // Derive realistic starting elapsed time when image #1 has not yet committed elapsed_ms
  let serverElapsed = job.elapsed_ms
  if (serverElapsed === 0 && job.started_at) {
    const startedMs = Date.parse(job.started_at)
    if (!Number.isNaN(startedMs)) {
      const diff = now - startedMs
      if (diff >= 0 && diff <= 3_600_000) {
        serverElapsed = Math.round(diff)
      }
    }
  }

  // Keep ticker monotonic while RUNNING so polls returning 0ms mid-image never snap backwards
  const nextBase = resetForNewJob ? serverElapsed : Math.max(liveElapsedMs.value, serverElapsed)
  clockBaseElapsedMs = nextBase
  liveElapsedMs.value = nextBase
  clockAnchorMs = now

  if (clockTimerId === null) {
    clockTimerId = window.setInterval(() => {
      liveElapsedMs.value = clockBaseElapsedMs + Math.max(0, Date.now() - clockAnchorMs)
    }, 100)
  }
}

function stopPolling(): void {
  if (timerId !== null) {
    window.clearInterval(timerId)
    timerId = null
  }
  stopClock()
  polling.value = false
}

async function pollOnce(): Promise<void> {
  try {
    pollError.value = null
    const fresh = await apiClient.getJob(currentJob.value.id)
    currentJob.value = fresh
    syncClockWithJob(fresh, false)
    emit('updated', fresh)
    if (TERMINAL_STATUSES.has(fresh.status)) {
      stopPolling()
    }
  } catch (err) {
    pollError.value = err instanceof Error ? err.message : 'Lỗi polling trạng thái job.'
    stopPolling()
  }
}

function startPolling(): void {
  stopPolling()
  if (TERMINAL_STATUSES.has(currentJob.value.status)) {
    syncClockWithJob(currentJob.value, false)
    return
  }
  syncClockWithJob(currentJob.value, false)
  polling.value = true
  timerId = window.setInterval(() => {
    void pollOnce()
  }, props.pollIntervalMs)
}

async function handleCancel(): Promise<void> {
  actionBusy.value = true
  pollError.value = null
  try {
    const updated = await apiClient.cancelJob(currentJob.value.id)
    currentJob.value = updated
    syncClockWithJob(updated, false)
    emit('updated', updated)
    stopPolling()
  } catch (err) {
    pollError.value = err instanceof Error ? err.message : 'Không thể hủy job.'
  } finally {
    actionBusy.value = false
  }
}

async function handleRetry(): Promise<void> {
  actionBusy.value = true
  pollError.value = null
  try {
    const updated = await apiClient.retryJob(currentJob.value.id)
    currentJob.value = updated
    syncClockWithJob(updated, true)
    emit('updated', updated)
    startPolling()
  } catch (err) {
    pollError.value = err instanceof Error ? err.message : 'Không thể chạy lại các ảnh lỗi.'
  } finally {
    actionBusy.value = false
  }
}

async function toggleJobItems(): Promise<void> {
  showItems.value = !showItems.value
  if (!showItems.value) return
  loadingItems.value = true
  try {
    jobItems.value = await apiClient.listJobItems(currentJob.value.id)
  } catch (err) {
    pollError.value = err instanceof Error ? err.message : 'Không thể tải checkpoint từng ảnh.'
  } finally {
    loadingItems.value = false
  }
}

watch(
  () => props.job,
  (next) => {
    const jobChanged = next.id !== lastTrackedJobId
    lastTrackedJobId = next.id
    currentJob.value = { ...next }
    if (jobChanged) {
      showItems.value = false
      jobItems.value = []
      liveElapsedMs.value = next.elapsed_ms
      clockBaseElapsedMs = next.elapsed_ms
    }
    syncClockWithJob(next, jobChanged)
    if (TERMINAL_STATUSES.has(next.status)) {
      stopPolling()
    } else if (!polling.value || jobChanged) {
      startPolling()
    }
  },
  { immediate: true, deep: true },
)

onUnmounted(() => {
  stopPolling()
})
</script>

<template>
  <section class="card job-card" data-testid="job-progress-panel">
    <div class="card-header">
      <div>
        <div style="display: flex; align-items: center; gap: 9px; flex-wrap: wrap">
          <h3 style="margin: 0">
            Job <span class="mono">{{ currentJob.id }}</span>
          </h3>
          <span class="badge" :class="statusBadgeClass" data-testid="job-status-badge">
            {{ currentJob.status }}
          </span>
          <span v-if="polling" class="badge badge-info">
            <span class="spinner" aria-hidden="true" data-testid="job-loading-spinner" />
            {{ isRunning ? 'Đang xử lý...' : 'Đang chờ...' }}
          </span>
        </div>
        <div class="muted" style="font-size: 12.5px; margin-top: 4px">
          Dataset: <code>{{ currentJob.dataset_id }}</code>
        </div>
      </div>

      <div class="header-actions">
        <button
          type="button"
          class="btn btn-sm"
          :disabled="loadingItems"
          data-testid="toggle-job-items-btn"
          @click="toggleJobItems"
        >
          {{ showItems ? 'Ẩn checkpoint ảnh' : 'Checkpoint từng ảnh' }}
        </button>
        <button
          type="button"
          class="btn btn-sm"
          :disabled="actionBusy"
          data-testid="job-refresh-btn"
          @click="pollOnce"
        >
          Làm mới
        </button>
        <button
          v-if="!isTerminal"
          type="button"
          class="btn btn-sm btn-danger"
          :disabled="actionBusy"
          data-testid="job-cancel-btn"
          @click="handleCancel"
        >
          Hủy Job
        </button>
        <button
          v-if="currentJob.failed_count > 0 || currentJob.status === 'FAILED' || currentJob.status === 'CANCELLED'"
          type="button"
          class="btn btn-sm btn-primary"
          :disabled="actionBusy"
          data-testid="job-retry-btn"
          @click="handleRetry"
        >
          Retry ảnh lỗi
        </button>
      </div>
    </div>

    <div v-if="pollError" class="alert-error" role="alert" data-testid="job-poll-error">
      {{ pollError }}
    </div>

    <div class="stepper" aria-label="Pipeline stage progress">
      <div
        v-for="st in stages"
        :key="st.id"
        class="step-item"
        :class="{
          done: pipelineStageIndex > st.id,
          current: pipelineStageIndex === st.id,
        }"
      >
        <span class="step-num">{{ st.id }}</span>
        <span class="step-label">{{ st.label }}</span>
      </div>
    </div>

    <div class="progress-wrapper">
      <div
        class="progress-bar-track"
        role="progressbar"
        :aria-valuenow="currentJob.progress_pct"
        aria-valuemin="0"
        aria-valuemax="100"
      >
        <div
          class="progress-bar-fill"
          :class="{
            active: !isTerminal,
            indeterminate: isRunning && currentJob.progress_pct === 0,
          }"
          :style="
            isRunning && currentJob.progress_pct === 0
              ? undefined
              : { width: `${currentJob.progress_pct}%` }
          "
        />
      </div>
      <span class="progress-label mono" data-testid="job-progress-pct">
        {{ currentJob.progress_pct }}%
      </span>
    </div>

    <div class="telemetry-grid">
      <div class="tele-tile">
        <span class="tele-label">Ảnh đã xử lý</span>
        <strong class="mono">{{ currentJob.processed_count }} / {{ currentJob.total_count }}</strong>
      </div>
      <div class="tele-tile">
        <span class="tele-label">Ảnh lỗi cô lập</span>
        <strong class="mono" :style="{ color: currentJob.failed_count > 0 ? 'var(--danger)' : 'var(--ok)' }">
          {{ currentJob.failed_count }}
        </strong>
      </div>
      <div class="tele-tile" data-testid="job-budget-tile">
        <span class="tele-label tele-label-row">
          Ngân sách thời gian ({{ budgetUsedPct }}%)
          <span
            v-if="isRunning"
            class="spinner spinner-sm"
            aria-hidden="true"
            data-testid="budget-loading-spinner"
          />
        </span>
        <strong class="mono" data-testid="job-elapsed-ms">
          {{ displayElapsedMs }} / {{ currentJob.budget_ms }} ms
        </strong>
      </div>
      <div class="tele-tile">
        <span class="tele-label">max_actions</span>
        <strong class="mono">{{ currentJob.max_actions }} lượt / ảnh</strong>
      </div>
      <div class="tele-tile">
        <span class="tele-label">Audit mẫu LOW_RISK</span>
        <strong class="mono">seed {{ currentJob.audit_seed }} ({{ Math.round(currentJob.audit_ratio * 100) }}%)</strong>
      </div>
    </div>

    <div v-if="showItems" style="margin-top: 16px" data-testid="job-items-table">
      <div class="card-header" style="margin-bottom: 8px">
        <h4 style="margin: 0; font-size: 13px">
          Checkpoint từng ảnh (<code>GET /jobs/{{ currentJob.id.slice(0, 8) }}/items</code>)
        </h4>
        <span class="muted mono" style="font-size: 12px">{{ jobItems.length }} ảnh</span>
      </div>
      <div v-if="loadingItems" class="muted" style="font-size: 12.5px">Đang tải checkpoint...</div>
      <div v-else-if="jobItems.length === 0" class="muted" style="font-size: 12.5px">
        Chưa có checkpoint ảnh nào cho Job này.
      </div>
      <div v-else class="table-wrap">
        <table class="data-table">
          <thead>
            <tr>
              <th>Image ID</th>
              <th>State</th>
              <th>Actions</th>
              <th>Budget Used</th>
              <th>Retry</th>
              <th>Lỗi</th>
              <th style="text-align: right">Mở</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="item in jobItems" :key="item.id">
              <td class="mono">{{ item.image_id.slice(0, 12) }}</td>
              <td>
                <span
                  class="badge"
                  :class="
                    item.state === 'VERIFIED' || item.state === 'PROVISIONAL'
                      ? 'badge-verified'
                      : item.state === 'FAILED'
                        ? 'badge-danger'
                        : 'badge-provisional'
                  "
                >
                  {{ item.state }}
                </span>
              </td>
              <td class="mono">{{ item.actions_used }}</td>
              <td class="mono">{{ item.budget_used_ms }} ms</td>
              <td class="mono">{{ item.retry_count }}</td>
              <td class="muted">{{ item.error_message ?? '—' }}</td>
              <td style="text-align: right">
                <RouterLink
                  :to="`/inspector?dataset_id=${encodeURIComponent(currentJob.dataset_id)}&image_id=${encodeURIComponent(item.image_id)}`"
                  class="btn btn-sm"
                >
                  Inspector
                </RouterLink>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <div v-if="currentJob.item_errors.length > 0" style="margin-top: 18px" data-testid="job-errors-table">
      <h4 style="margin: 0 0 8px; font-size: 13.5px; color: var(--danger)">
        Danh sách ảnh lỗi đã cô lập (không làm hỏng toàn Job)
      </h4>
      <div class="table-wrap">
        <table class="data-table">
          <thead>
            <tr>
              <th>Image ID</th>
              <th>File</th>
              <th>Mã lỗi</th>
              <th>Chi tiết</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="err in currentJob.item_errors" :key="err.image_id">
              <td class="mono">{{ err.image_id }}</td>
              <td class="mono">{{ err.file_name }}</td>
              <td><span class="badge badge-danger">{{ err.error_code }}</span></td>
              <td>{{ err.message }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </section>
</template>

<style scoped>
.job-card {
  border-color: var(--border);
}

.header-actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
}

.live-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--accent);
  animation: pulse 1.4s infinite;
}

@keyframes pulse {
  0%, 100% { opacity: 1; transform: scale(1); }
  50% { opacity: 0.35; transform: scale(0.8); }
}

.stepper {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 120px), 1fr));
  gap: 8px;
  margin-bottom: 16px;
}

.step-item {
  display: flex;
  align-items: center;
  gap: 7px;
  padding: 7px 10px;
  border-radius: 8px;
  background: var(--surface-muted);
  border: 1px solid var(--border);
  font-size: 12px;
  color: var(--text-muted);
}

.step-num {
  width: 20px;
  height: 20px;
  border-radius: 50%;
  display: grid;
  place-items: center;
  font-family: 'JetBrains Mono', monospace;
  font-size: 11px;
  font-weight: 700;
  background: var(--bg-elevated);
  border: 1px solid var(--border-strong);
  flex-shrink: 0;
}

.step-item.done {
  border-color: var(--ok-border);
  background: var(--ok-bg);
  color: var(--ok);
}

.step-item.done .step-num {
  background: var(--ok);
  border-color: var(--ok);
  color: #ffffff;
}

.step-item.current {
  border-color: var(--accent-border);
  background: var(--accent-soft);
  color: var(--text);
  font-weight: 600;
}

.step-item.current .step-num {
  background: var(--accent);
  border-color: var(--accent);
  color: #ffffff;
}

.progress-wrapper {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 14px;
}

.progress-bar-track {
  flex: 1;
  height: 6px;
  background: var(--surface-muted);
  border-radius: 999px;
  overflow: hidden;
}

.progress-bar-fill {
  height: 100%;
  background: var(--accent);
  border-radius: 999px;
  transition: width 0.25s ease;
}

.progress-bar-fill.indeterminate {
  width: 32%;
  animation: progress-slide 1.3s ease-in-out infinite;
}

@keyframes progress-slide {
  0% {
    transform: translateX(-100%);
  }
  100% {
    transform: translateX(350%);
  }
}

.spinner {
  display: inline-block;
  width: 11px;
  height: 11px;
  border: 2px solid currentColor;
  border-right-color: transparent;
  border-radius: 50%;
  animation: spin 0.7s linear infinite;
  flex-shrink: 0;
}

.spinner-sm {
  width: 10px;
  height: 10px;
  border-width: 1.75px;
  color: var(--accent);
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}

.tele-label-row {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}

.progress-label {
  font-size: 13.5px;
  font-weight: 600;
  min-width: 44px;
  text-align: right;
  color: var(--text);
}

.telemetry-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 155px), 1fr));
  gap: 10px;
}

.tele-tile {
  background: var(--bg-elevated);
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  padding: 11px 13px;
  display: flex;
  flex-direction: column;
  gap: 4px;
  min-width: 0;
}

.tele-label {
  font-size: 10.5px;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: var(--text-muted);
}

.tele-tile strong {
  font-size: 14px;
  color: var(--text);
  overflow-wrap: anywhere;
}

@media (max-width: 560px) {
  .step-item {
    padding: 6px 8px;
    font-size: 11.5px;
  }

  .tele-tile {
    padding: 9px 10px;
  }

  .tele-tile strong {
    font-size: 13px;
  }
}
</style>
