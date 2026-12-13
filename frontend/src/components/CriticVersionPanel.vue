<script setup lang="ts">
import { ref } from 'vue'
import type {
  ALTrainResponse,
  CriticActivationLogRead,
  CriticVersionRead,
} from '@/types/activeLearning'
import type { Dataset } from '@/types/api'

const props = defineProps<{
  datasets: Dataset[]
  selectedDatasetId: string
  activeVersionId: string
  versions: CriticVersionRead[]
  activationLogs: CriticActivationLogRead[]
  training: boolean
  rollingBackId: string | null
  lastTrainResult: ALTrainResponse | null
}>()

const emit = defineEmits<{
  (
    e: 'trigger-train',
    payload: {
      dataset_id: string | null
      cal_budget_b: number
      cal_seed: number
      actor: string
      run_sync: boolean
    },
  ): void
  (e: 'rollback', payload: { versionId: string; actor: string; reason: string }): void
}>()

const trainScope = ref<'selected' | 'all'>('selected')
const calBudgetB = ref<number>(10)
const calSeed = ref<number>(42)
const trainActor = ref<string>('web_admin')

const pendingRollbackId = ref<string | null>(null)
const rollbackActor = ref<string>('admin')
const rollbackReason = ref<string>('')
const rollbackError = ref<string | null>(null)

function handleTriggerTrain(): void {
  emit('trigger-train', {
    dataset_id: trainScope.value === 'selected' ? props.selectedDatasetId || null : null,
    cal_budget_b: Math.max(1, Math.floor(calBudgetB.value || 10)),
    cal_seed: Math.floor(calSeed.value || 42),
    actor: trainActor.value.trim() || 'web_admin',
    run_sync: true,
  })
}

function openRollback(versionId: string): void {
  pendingRollbackId.value = versionId
  rollbackReason.value = ''
  rollbackError.value = null
}

function cancelRollback(): void {
  pendingRollbackId.value = null
  rollbackError.value = null
}

function confirmRollback(): void {
  if (!pendingRollbackId.value) return
  const reason = rollbackReason.value.trim()
  if (reason.length < 3) {
    rollbackError.value = 'Vui lòng nhập lý do rollback tối thiểu 3 ký tự.'
    return
  }
  emit('rollback', {
    versionId: pendingRollbackId.value,
    actor: rollbackActor.value.trim() || 'admin',
    reason,
  })
  pendingRollbackId.value = null
}

function formatMetric(value: unknown): string {
  if (value === null || value === undefined || value === '') return 'N/A'
  if (typeof value === 'number') {
    return Number.isFinite(value) ? value.toFixed(4) : 'N/A'
  }
  return String(value)
}

function formatHash(hash: string | null): string {
  if (!hash) return '—'
  return hash.length > 14 ? `${hash.slice(0, 12)}…` : hash
}

function actionBadgeClass(action: string): string {
  if (action === 'ACTIVATE') return 'badge-verified'
  if (action === 'ROLLBACK') return 'badge-info'
  if (action === 'REJECT_GATE') return 'badge-provisional'
  return 'badge-neutral'
}
</script>

<template>
  <section class="card" data-testid="critic-version-panel">
    <div class="card-header">
      <div>
        <h2 style="margin: 0">Học lại Critic &amp; Quản lý Phiên bản (<code>T12 / N08</code>)</h2>
        <span class="muted" style="font-size: 12.5px">
          Huấn luyện Logistic Regression chỉ từ nhãn lỗi <code>VERIFIED</code> (loại hoàn toàn
          <code>split="test"</code>), vượt Data Gate (<code>≥100 train / ≥30 cal</code>) &amp;
          <code>cal</code> Gate (<code>PR-AUC</code>, <code>yield@B</code>) mới kích hoạt.
        </span>
      </div>
      <span class="badge badge-verified mono" data-testid="panel-active-critic">
        Active: {{ activeVersionId }}
      </span>
    </div>

    <div class="subpanel" style="margin-bottom: 14px">
      <h4 style="margin: 0 0 8px; font-size: 13px">Kích hoạt học lại Critic (<code>POST /al/train</code>)</h4>
      <form class="critic-train-form" @submit.prevent="handleTriggerTrain">
        <div class="field field-train-scope">
          <label for="al-train-scope">Phạm vi dữ liệu phản hồi VERIFIED</label>
          <select id="al-train-scope" v-model="trainScope" :disabled="training">
            <option value="selected">Batch đang chọn (loại split=test)</option>
            <option value="all">Toàn hệ thống (loại split=test)</option>
          </select>
        </div>

        <div class="field field-train-num">
          <label for="al-train-b">Cal Budget B</label>
          <input
            id="al-train-b"
            v-model.number="calBudgetB"
            type="number"
            min="1"
            max="500"
            :disabled="training"
          />
        </div>

        <div class="field field-train-num">
          <label for="al-train-seed">Cal Seed</label>
          <input id="al-train-seed" v-model.number="calSeed" type="number" :disabled="training" />
        </div>

        <div class="field field-train-actor">
          <label for="al-train-actor">Người thực hiện</label>
          <input id="al-train-actor" v-model="trainActor" type="text" :disabled="training" />
        </div>

        <button
          type="submit"
          class="btn btn-primary critic-train-btn"
          :disabled="training"
          data-testid="trigger-al-train-btn"
        >
          {{ training ? 'Đang chạy học lại & kiểm Gate...' : 'Học lại Critic (202)' }}
        </button>
      </form>

      <div
        v-if="lastTrainResult"
        class="train-outcome"
        :class="lastTrainResult.activated ? 'outcome-ok' : 'outcome-warn'"
        data-testid="al-train-outcome"
      >
        <div style="display: flex; align-items: center; gap: 8px; flex-wrap: wrap">
          <span
            class="badge"
            :class="lastTrainResult.activated ? 'badge-verified' : 'badge-provisional'"
          >
            {{ lastTrainResult.status }}
          </span>
          <span class="mono" style="font-size: 12px">
            Active: <strong>{{ lastTrainResult.active_version_id }}</strong>
          </span>
          <span class="muted" style="font-size: 12px">
            train={{ lastTrainResult.train_count }} • cal={{ lastTrainResult.cal_count }}
          </span>
        </div>
        <p style="margin: 6px 0 0; font-size: 12.5px">{{ lastTrainResult.reason }}</p>
      </div>
    </div>

    <div
      v-if="pendingRollbackId"
      class="rollback-dialog"
      role="region"
      aria-label="Xác nhận Rollback Critic"
      data-testid="rollback-confirm-box"
    >
      <h4 style="margin: 0 0 8px; font-size: 13px">
        Xác nhận Rollback Critic về phiên bản <code>{{ pendingRollbackId }}</code>
      </h4>
      <div v-if="rollbackError" class="alert-error" style="margin-bottom: 8px">
        {{ rollbackError }}
      </div>
      <div class="rollback-form-row">
        <div class="field field-rb-actor">
          <label for="rb-actor">Quản trị viên (actor)</label>
          <input id="rb-actor" v-model="rollbackActor" type="text" data-testid="rollback-actor-input" />
        </div>
        <div class="field field-rb-reason">
          <label for="rb-reason">Lý do rollback (bắt buộc)</label>
          <input
            id="rb-reason"
            v-model="rollbackReason"
            type="text"
            placeholder="Ví dụ: Yield vòng mới giảm, quay về heuristic_v0"
            data-testid="rollback-reason-input"
          />
        </div>
        <div class="rollback-actions">
          <button type="button" class="btn btn-sm" @click="cancelRollback">Hủy</button>
          <button
            type="button"
            class="btn btn-sm btn-danger"
            data-testid="confirm-rollback-btn"
            @click="confirmRollback"
          >
            Xác nhận Rollback
          </button>
        </div>
      </div>
    </div>

    <h3 style="margin: 14px 0 8px">Danh sách phiên bản Critic ({{ versions.length }})</h3>
    <div class="table-wrap" style="margin-bottom: 16px">
      <table class="data-table" data-testid="critic-versions-table">
        <thead>
          <tr>
            <th>Version ID</th>
            <th>Loại mô hình</th>
            <th>Trạng thái</th>
            <th>Artifact Hash (SHA-256)</th>
            <th>Cal Metrics (PR-AUC / yield@B)</th>
            <th>Kết quả Gate</th>
            <th>Thao tác</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="cv in versions" :key="cv.version_id" :data-testid="`critic-row-${cv.version_id}`">
            <td class="mono" style="font-weight: 600">{{ cv.version_id }}</td>
            <td><code>{{ cv.model_type }}</code></td>
            <td>
              <span v-if="cv.is_active" class="badge badge-verified">ACTIVE</span>
              <span v-else class="badge badge-neutral">INACTIVE</span>
            </td>
            <td class="mono" :title="cv.artifact_hash ?? ''">{{ formatHash(cv.artifact_hash) }}</td>
            <td class="mono" style="font-size: 11.5px">
              <template v-if="Object.keys(cv.cal_metrics ?? {}).length > 0">
                PR-AUC: {{ formatMetric(cv.cal_metrics.pr_auc ?? cv.cal_metrics.candidate_pr_auc) }}
                • yield@B: {{ formatMetric(cv.cal_metrics.yield_at_b ?? cv.cal_metrics.candidate_yield_at_b) }}
              </template>
              <span v-else class="muted">N/A</span>
            </td>
            <td style="max-width: 240px">
              <span class="badge" :class="cv.gate_passed ? 'badge-verified' : 'badge-provisional'">
                {{ cv.gate_passed ? 'PASS' : 'REJECTED' }}
              </span>
              <div v-if="cv.gate_reason" class="muted" style="font-size: 11.5px; margin-top: 3px">
                {{ cv.gate_reason }}
              </div>
            </td>
            <td>
              <button
                v-if="!cv.is_active"
                type="button"
                class="btn btn-sm"
                :disabled="rollingBackId === cv.version_id"
                :data-testid="`rollback-btn-${cv.version_id}`"
                @click="openRollback(cv.version_id)"
              >
                {{ rollingBackId === cv.version_id ? 'Đang rollback...' : 'Rollback về bản này' }}
              </button>
              <span v-else class="muted" style="font-size: 11.5px">Đang sử dụng</span>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <h3 style="margin: 0 0 8px">Nhật ký kích hoạt &amp; Rollback ({{ activationLogs.length }})</h3>
    <div v-if="activationLogs.length === 0" class="muted" style="font-size: 12.5px">
      Chưa có sự kiện chuyển đổi phiên bản Critic nào.
    </div>
    <div v-else class="table-wrap">
      <table class="data-table" data-testid="critic-logs-table">
        <thead>
          <tr>
            <th>Hành động</th>
            <th>Chuyển đổi</th>
            <th>Actor</th>
            <th>Lý do</th>
            <th>Thời điểm</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="lg in activationLogs" :key="lg.id">
            <td>
              <span class="badge" :class="actionBadgeClass(lg.action)">{{ lg.action }}</span>
            </td>
            <td class="mono" style="font-size: 11.5px">
              {{ lg.from_version_id ?? '—' }} → {{ lg.to_version_id ?? '—' }}
            </td>
            <td class="mono">{{ lg.actor }}</td>
            <td style="max-width: 340px">{{ lg.reason }}</td>
            <td class="mono muted" style="font-size: 11px">{{ lg.created_at }}</td>
          </tr>
        </tbody>
      </table>
    </div>
  </section>
</template>

<style scoped>
.subpanel {
  background: var(--bg);
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  padding: 14px;
}

.train-outcome {
  margin-top: 12px;
  padding: 10px 12px;
  border-radius: var(--radius-sm);
  border: 1px solid var(--border);
}

.outcome-ok {
  background: var(--ok-bg);
  border-color: var(--ok-border);
  color: var(--ok);
}

.outcome-warn {
  background: var(--warn-bg);
  border-color: var(--warn-border);
  color: var(--warn);
}

.rollback-dialog {
  background: var(--warn-bg);
  border: 1px solid var(--warn-border);
  border-radius: var(--radius-sm);
  padding: 12px 14px;
  margin-bottom: 14px;
}

.critic-train-form,
.rollback-form-row {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  align-items: flex-end;
}

.field-train-scope {
  flex: 1.2 1 220px;
}

.field-train-num {
  flex: 0 1 115px;
  min-width: 100px;
}

.field-train-actor,
.field-rb-actor {
  flex: 0 1 160px;
  min-width: 130px;
}

.field-rb-reason {
  flex: 1 1 240px;
}

.rollback-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

@media (max-width: 640px) {
  .field-train-scope,
  .field-train-actor,
  .field-rb-actor,
  .field-rb-reason {
    flex: 1 1 100%;
    min-width: 0;
  }

  .field-train-num {
    flex: 1 1 calc(50% - 6px);
    min-width: 0;
  }

  .critic-train-btn,
  .rollback-actions {
    width: 100%;
  }

  .rollback-actions > .btn {
    flex: 1 1 auto;
  }
}
</style>

