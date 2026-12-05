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
      return 'badge-neutral'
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
  <section class="card" data-testid="job-progress-panel">
    <div class="panel-header">
      <div>
        <h3 style="margin-bottom: 4px">
          Job <span class="mono">{{ currentJob.id }}</span>
        </h3>
        <span class="muted">Dataset: <code>{{ currentJob.dataset_id }}</code></span>
      </div>
      <div class="header-actions">
        <span class="badge" :class="statusBadgeClass" data-testid="job-status-badge">
          {{ currentJob.status }}
        </span>
        <span v-if="polling" class="badge badge-neutral">Đang polling...</span>
        <button
          type="button"
          class="btn"
          :disabled="actionBusy"
          data-testid="job-refresh-btn"
          @click="pollOnce"
        >
          Làm mới
        </button>
        <button
          v-if="!isTerminal"
          type="button"
          class="btn btn-danger"
          :disabled="actionBusy"
          data-testid="job-cancel-btn"
          @click="handleCancel"
        >
          Hủy Job
        </button>
        <button
          v-if="currentJob.failed_count > 0 || currentJob.status === 'FAILED' || currentJob.status === 'CANCELLED'"
          type="button"
          class="btn btn-primary"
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
      <div class="progress-bar-track" role="progressbar" :aria-valuenow="currentJob.progress_pct" aria-valuemin="0" aria-valuemax="100">
        <div class="progress-bar-fill" :style="{ width: `${currentJob.progress_pct}%` }" />
      </div>
      <span class="mono" data-testid="job-progress-pct">{{ currentJob.progress_pct }}%</span>
    </div>

    <div class="metrics-strip">
      <div><strong>Đã xử lý:</strong> {{ currentJob.processed_count }} / {{ currentJob.total_count }}</div>
      <div><strong>Ảnh lỗi:</strong> {{ currentJob.failed_count }}</div>
      <div><strong>Thời gian:</strong> {{ currentJob.elapsed_ms }} ms / {{ currentJob.budget_ms }} ms</div>
      <div><strong>max_actions:</strong> {{ currentJob.max_actions }}</div>
      <div><strong>audit_seed:</strong> {{ currentJob.audit_seed }} ({{ Math.round(currentJob.audit_ratio * 100) }}%)</div>
    </div>

    <div v-if="currentJob.item_errors.length > 0" style="margin-top: 12px" data-testid="job-errors-table">
      <h4 style="margin: 0 0 8px">Danh sách ảnh lỗi đã cô lập (không làm hỏng toàn Job)</h4>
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
  </section>
</template>

<style scoped>
.panel-header {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 10px;
  margin-bottom: 12px;
}

.header-actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
}

.progress-wrapper {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 12px;
}

.progress-bar-track {
  flex: 1;
  height: 12px;
  background: var(--surface-muted);
  border: 1px solid var(--border);
  border-radius: 999px;
  overflow: hidden;
}

.progress-bar-fill {
  height: 100%;
  background: var(--primary);
  transition: width 0.2s ease;
}

.metrics-strip {
  display: flex;
  flex-wrap: wrap;
  gap: 16px;
  font-size: 13px;
  padding: 8px 10px;
  background: var(--surface-muted);
  border-radius: var(--radius);
}
</style>
