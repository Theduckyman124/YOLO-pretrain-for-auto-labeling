<script setup lang="ts">
import { computed, onUnmounted, ref, watch } from 'vue'
import { apiClient } from '@/api/client'
import type { Job, JobStatus } from '@/types/api'

const TERMINAL_STATUSES = new Set<JobStatus>([
  'COMPLETED',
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
let timerId: number | null = null

const isTerminal = computed(() => TERMINAL_STATUSES.has(currentJob.value.status))

const budgetUsedPct = computed(() => {
  if (currentJob.value.budget_ms <= 0) return 0
  return Math.min(100, Math.round((currentJob.value.elapsed_ms / currentJob.value.budget_ms) * 100))
})

const statusBadgeClass = computed(() => {
  switch (currentJob.value.status) {
    case 'COMPLETED':
      return 'badge-verified'
    case 'PARTIAL_FAILED':
    case 'CANCELLED':
      return 'badge-provisional'
    case 'FAILED':
      return 'badge-danger'
    default:
      return 'badge-info'
  }
})

function stopPolling(): void {
  if (timerId !== null) {
    window.clearInterval(timerId)
    timerId = null
  }
  polling.value = false
}

async function pollOnce(): Promise<void> {
  try {
    pollError.value = null
    const fresh = await apiClient.getJob(currentJob.value.id)
    currentJob.value = fresh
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
    return
  }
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
    emit('updated', updated)
    startPolling()
  } catch (err) {
    pollError.value = err instanceof Error ? err.message : 'Không thể chạy lại các ảnh lỗi.'
  } finally {
    actionBusy.value = false
  }
}

watch(
  () => props.job,
  (next) => {
    currentJob.value = { ...next }
    if (TERMINAL_STATUSES.has(next.status)) {
      stopPolling()
    } else {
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
        <div style="display: flex; align-items: center; gap: 8px; flex-wrap: wrap">
          <h3 style="margin: 0">
            Job <span class="mono">{{ currentJob.id }}</span>
          </h3>
          <span class="badge" :class="statusBadgeClass" data-testid="job-status-badge">
            {{ currentJob.status }}
          </span>
          <span v-if="polling" class="badge badge-info">
            <span class="pulse-dot" /> Đang polling
          </span>
        </div>
        <div class="muted" style="font-size: 12.5px; margin-top: 3px">
          Dataset: <code>{{ currentJob.dataset_id }}</code>
        </div>
      </div>

      <div class="header-actions">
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
          :class="{ active: !isTerminal }"
          :style="{ width: `${currentJob.progress_pct}%` }"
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
      <div class="tele-tile">
        <span class="tele-label">Ngân sách thời gian ({{ budgetUsedPct }}%)</span>
        <strong class="mono">{{ currentJob.elapsed_ms }} / {{ currentJob.budget_ms }} ms</strong>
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

    <div v-if="currentJob.item_errors.length > 0" style="margin-top: 16px" data-testid="job-errors-table">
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
  border-top: 3px solid var(--primary);
}

.header-actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
}

.pulse-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--primary);
  display: inline-block;
  animation: pulse 1.2s infinite;
}

@keyframes pulse {
  0%, 100% { opacity: 1; transform: scale(1); }
  50% { opacity: 0.35; transform: scale(0.8); }
}

.progress-wrapper {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 14px;
}

.progress-bar-track {
  flex: 1;
  height: 11px;
  background: #e2e8f0;
  border-radius: 999px;
  overflow: hidden;
}

.progress-bar-fill {
  height: 100%;
  background: linear-gradient(90deg, #4f46e5 0%, #0ea5e9 100%);
  border-radius: 999px;
  transition: width 0.25s ease;
}

.progress-bar-fill.active {
  background-size: 200% 100%;
  animation: shimmer 1.8s linear infinite;
}

@keyframes shimmer {
  0% { background-position: 100% 0; }
  100% { background-position: -100% 0; }
}

.progress-label {
  font-size: 13.5px;
  font-weight: 700;
  min-width: 44px;
  text-align: right;
  color: var(--primary);
}

.telemetry-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(165px, 1fr));
  gap: 10px;
}

.tele-tile {
  background: var(--bg-subtle);
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  padding: 9px 12px;
  display: flex;
  flex-direction: column;
  gap: 3px;
}

.tele-label {
  font-size: 11px;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.03em;
  color: var(--text-muted);
}

.tele-tile strong {
  font-size: 13.5px;
  color: var(--text);
}
</style>
