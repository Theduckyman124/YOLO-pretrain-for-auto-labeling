<script setup lang="ts">
import { computed } from 'vue'
import type {
  ALQueueItemRead,
  ALRoundRead,
  SelectionReviewStatus,
  SelectionSourceType,
} from '@/types/activeLearning'

const props = defineProps<{
  round: ALRoundRead | null
  items: ALQueueItemRead[]
  loading: boolean
  retrying: boolean
  claimingImageId: string | null
  sourceFilter: 'ALL' | SelectionSourceType
  reviewStatusFilter: 'ALL' | SelectionReviewStatus
}>()

const emit = defineEmits<{
  (e: 'update:sourceFilter', val: 'ALL' | SelectionSourceType): void
  (e: 'update:reviewStatusFilter', val: 'ALL' | SelectionReviewStatus): void
  (e: 'open-review', item: ALQueueItemRead): void
  (e: 'retry-round', roundId: string): void
  (e: 'refresh'): void
}>()

const filteredItems = computed(() => {
  return props.items.filter((item) => {
    if (props.sourceFilter !== 'ALL' && item.selection_source !== props.sourceFilter) {
      return false
    }
    if (props.reviewStatusFilter !== 'ALL' && item.review_status !== props.reviewStatusFilter) {
      return false
    }
    return true
  })
})

const roundYieldDisplay = computed(() => {
  if (!props.round) return 'N/A'
  if (props.round.verified_count <= 0 || props.round.yield_rate === null) {
    return 'N/A'
  }
  return `${(props.round.yield_rate * 100).toFixed(1)}%`
})

const isPollingStatus = computed(() => {
  const s = props.round?.status
  return s === 'QUEUED' || s === 'SCORING' || s === 'SELECTING'
})

const canRetry = computed(() => {
  const s = props.round?.status
  return s === 'FAILED' || s === 'COMPLETED_WITH_ERRORS' || s === 'QUEUED'
})

function activeRiskFlagKeys(flags: Record<string, number | boolean | string>): string[] {
  return Object.entries(flags)
    .filter(([, val]) => val === 1 || val === true || val === '1')
    .map(([key]) => key)
}

function formatShortId(id: string | null | undefined): string {
  if (!id) return '—'
  return id.length > 10 ? `${id.slice(0, 8)}…` : id
}

function statusBadgeClass(status: SelectionReviewStatus): string {
  if (status === 'VERIFIED') return 'badge-verified'
  if (status === 'IN_REVIEW') return 'badge-info'
  if (status === 'CANCELLED') return 'badge-danger'
  return 'badge-provisional'
}

function qualityBadgeClass(q: string): string {
  if (q === 'PASS') return 'badge-verified'
  if (q === 'FAIL') return 'badge-danger'
  if (q === 'NEEDS_REVIEW') return 'badge-provisional'
  return 'badge-neutral'
}
</script>

<template>
  <section v-if="round" class="card" data-testid="al-queue-panel">
    <div class="card-header">
      <div>
        <div style="display: flex; align-items: center; gap: 8px; flex-wrap: wrap">
          <h2 style="margin: 0">
            Vòng #{{ round.round_index }} — Danh sách ưu tiên kiểm duyệt
          </h2>
          <span
            class="badge"
            :class="
              round.status === 'FAILED'
                ? 'badge-danger'
                : round.status === 'COMPLETED' || round.status === 'READY'
                  ? 'badge-verified'
                  : 'badge-info'
            "
            data-testid="al-round-status"
          >
            {{ round.status }}
          </span>
          <span class="badge badge-neutral mono">Critic: {{ round.critic_version }}</span>
          <span class="badge badge-neutral mono">B={{ round.budget_b }} • seed={{ round.seed }}</span>
        </div>
        <p class="muted" style="margin: 5px 0 0; font-size: 12px" data-testid="ranking-score-disclaimer">
          <strong>Lưu ý nghiệp vụ:</strong> Điểm ưu tiên <code>0–100</code> (<code>ranking_score</code>)
          chỉ dùng để xếp hạng ảnh đáng kiểm chứng trước — <strong>KHÔNG phải xác suất lỗi đã hiệu chỉnh</strong>.
        </p>
      </div>

      <div style="display: flex; gap: 8px; flex-wrap: wrap">
        <button type="button" class="btn btn-sm" :disabled="loading" @click="emit('refresh')">
          {{ loading ? 'Đang tải...' : 'Làm mới' }}
        </button>
        <button
          v-if="canRetry"
          type="button"
          class="btn btn-sm btn-primary"
          :disabled="retrying"
          data-testid="retry-al-round-btn"
          @click="emit('retry-round', round.id)"
        >
          {{ retrying ? 'Đang thử lại...' : 'Thử lại an toàn (Retry)' }}
        </button>
      </div>
    </div>

    <div v-if="round.error_message" class="alert-error" role="alert" data-testid="al-round-error">
      <strong>Lỗi vòng học:</strong> {{ round.error_message }}
    </div>

    <div v-if="isPollingStatus" class="alert-info" data-testid="al-round-polling-banner">
      Worker đang chấm điểm <code>v0</code> và chọn mẫu <code>top_risk + audit</code> ở chế độ nền
      (trạng thái <code>{{ round.status }}</code>). Danh sách sẽ tự động cập nhật…
    </div>

    <div class="kpi-grid" style="margin-bottom: 14px">
      <div class="kpi-card">
        <span class="kpi-label">Pool hợp lệ (loại test / đã duyệt)</span>
        <span class="kpi-value">{{ round.pool_size }}</span>
        <span class="kpi-sub">Ngân sách yêu cầu B = {{ round.budget_b }}</span>
      </div>
      <div class="kpi-card">
        <span class="kpi-label">Đã chọn trong vòng</span>
        <span class="kpi-value" data-testid="al-selected-count">{{ round.selected_count }}</span>
        <span class="kpi-sub">
          Ưu tiên (top_risk): <strong>{{ round.top_risk_count }}</strong> • Audit ngẫu nhiên:
          <strong>{{ round.audit_count }}</strong>
        </span>
      </div>
      <div class="kpi-card">
        <span class="kpi-label">Đã xác nhận toàn ảnh (VERIFIED)</span>
        <span class="kpi-value" data-testid="al-verified-count">
          {{ round.verified_count }} / {{ round.selected_count }}
        </span>
        <span class="kpi-sub">Chỉ ảnh VERIFIED mới sinh nhãn lỗi y</span>
      </div>
      <div class="kpi-card">
        <span class="kpi-label">Ảnh phát hiện lỗi (y=1) / Yield vòng</span>
        <span class="kpi-value" data-testid="al-yield-rate">{{ roundYieldDisplay }}</span>
        <span class="kpi-sub">{{ round.error_count }} ảnh lỗi trên {{ round.verified_count }} ảnh đã duyệt</span>
      </div>
    </div>

    <div class="filter-bar">
      <div class="filter-group">
        <label for="al-filter-source">Nguồn chọn</label>
        <select
          id="al-filter-source"
          :value="sourceFilter"
          data-testid="al-filter-source"
          @change="emit('update:sourceFilter', ($event.target as HTMLSelectElement).value as 'ALL' | SelectionSourceType)"
        >
          <option value="ALL">Tất cả nguồn ({{ items.length }})</option>
          <option value="top_risk">Ưu tiên (top_risk)</option>
          <option value="audit">Kiểm tra ngẫu nhiên (audit)</option>
        </select>
      </div>

      <div class="filter-group">
        <label for="al-filter-status">Trạng thái duyệt</label>
        <select
          id="al-filter-status"
          :value="reviewStatusFilter"
          data-testid="al-filter-status"
          @change="emit('update:reviewStatusFilter', ($event.target as HTMLSelectElement).value as 'ALL' | SelectionReviewStatus)"
        >
          <option value="ALL">Mọi trạng thái</option>
          <option value="PENDING">PENDING (Chờ duyệt)</option>
          <option value="IN_REVIEW">IN_REVIEW (Đang duyệt)</option>
          <option value="VERIFIED">VERIFIED (Đã xác minh)</option>
          <option value="CANCELLED">CANCELLED</option>
        </select>
      </div>

      <span class="muted filter-count">
        Hiển thị <strong>{{ filteredItems.length }}</strong> / {{ items.length }} ảnh
      </span>
    </div>

    <div v-if="loading && items.length === 0" class="empty-box">
      Đang tải danh sách ưu tiên của vòng…
    </div>

    <div v-else-if="filteredItems.length === 0" class="empty-box" data-testid="al-queue-empty">
      <template v-if="round.budget_b === 0">
        Ngân sách <code>B = 0</code> nên vòng này không chọn ảnh nào.
      </template>
      <template v-else-if="round.pool_size === 0 || items.length === 0">
        Không có ảnh hợp lệ trong pool (ảnh phải có <code>v0</code>, chưa <code>VERIFIED</code>,
        không có review mở và không thuộc <code>split="test"</code>).
      </template>
      <template v-else>
        Không có ảnh nào khớp bộ lọc hiện tại.
      </template>
    </div>

    <div v-else class="table-wrap">
      <table class="data-table" data-testid="al-queue-table">
        <thead>
          <tr>
            <th>#</th>
            <th>Ảnh &amp; Split</th>
            <th>Điểm ưu tiên (0–100)</th>
            <th>Lý do chọn &amp; Tín hiệu</th>
            <th>Nguồn chọn</th>
            <th>Phiên bản nhãn</th>
            <th>Quality &amp; Trạng thái</th>
            <th>Hành động</th>
          </tr>
        </thead>
        <tbody>
          <tr
            v-for="item in filteredItems"
            :key="item.selection_id"
            :data-testid="`al-queue-row-${item.image_id}`"
          >
            <td class="mono">{{ item.rank }}</td>

            <td>
              <div class="mono" style="font-weight: 500">{{ item.filename }}</div>
              <div class="muted" style="font-size: 11px">
                #{{ item.external_image_id }} • {{ item.width ?? '?' }}×{{ item.height ?? '?' }} •
                split=<code>{{ item.split }}</code>
              </div>
            </td>

            <td>
              <div class="score-cell">
                <strong class="mono score-num">{{ item.score.toFixed(1) }}</strong>
                <span class="muted" style="font-size: 10.5px">/100 ({{ item.score_type }})</span>
              </div>
              <div class="flag-list">
                <span
                  v-for="flag in activeRiskFlagKeys(item.risk_flags)"
                  :key="flag"
                  class="badge badge-provisional mono"
                >
                  {{ flag }}
                </span>
              </div>
            </td>

            <td class="reasons-cell">
              <div v-if="item.reasons.length > 0" class="reasons-list">
                <span v-for="(reason, idx) in item.reasons" :key="idx" class="reason-pill">
                  {{ reason }}
                </span>
              </div>
              <span v-else class="muted">—</span>

              <div
                v-if="item.missing_signals.length > 0"
                class="missing-box"
                :data-testid="`missing-signals-${item.image_id}`"
              >
                Thiếu tín hiệu: {{ item.missing_signals.join(', ') }}
              </div>
            </td>

            <td>
              <span
                class="badge"
                :class="item.selection_source === 'top_risk' ? 'badge-danger' : 'badge-info'"
                :data-testid="`source-badge-${item.image_id}`"
              >
                {{ item.selection_source === 'top_risk' ? 'top_risk (Ưu tiên)' : 'audit (Ngẫu nhiên)' }}
              </span>
            </td>

            <td class="mono" style="font-size: 11.5px">
              <div>v0: <code>{{ formatShortId(item.v0_id) }}</code></div>
              <div v-if="item.latest_version_id && item.latest_version_id !== item.v0_id">
                latest: <code>{{ formatShortId(item.latest_version_id) }}</code>
              </div>
              <div v-if="item.verified_version_id" style="color: var(--ok)">
                VERIFIED: <code>{{ formatShortId(item.verified_version_id) }}</code>
              </div>
            </td>

            <td>
              <div style="display: flex; flex-direction: column; gap: 4px; align-items: flex-start">
                <span class="badge" :class="statusBadgeClass(item.review_status)">
                  {{ item.review_status }}
                </span>
                <span class="badge" :class="qualityBadgeClass(item.quality_status)">
                  {{ item.quality_status }}
                </span>
                <span
                  v-if="item.error_label_y !== null"
                  class="badge"
                  :class="item.error_label_y === 1 ? 'badge-danger' : 'badge-verified'"
                >
                  {{ item.error_label_y === 1 ? 'y=1 (v0 có lỗi)' : 'y=0 (v0 khớp)' }}
                </span>
              </div>
            </td>

            <td>
              <button
                type="button"
                class="btn btn-sm"
                :class="item.review_status === 'VERIFIED' ? '' : 'btn-primary'"
                :disabled="claimingImageId === item.image_id"
                :data-testid="`open-al-review-${item.image_id}`"
                @click="emit('open-review', item)"
              >
                {{
                  claimingImageId === item.image_id
                    ? 'Đang mở...'
                    : item.review_status === 'VERIFIED'
                      ? 'Xem / Sửa lại'
                      : 'Duyệt toàn ảnh'
                }}
              </button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  </section>
</template>

<style scoped>
.filter-bar {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-end;
  gap: 12px;
  margin-bottom: 12px;
}

.filter-group {
  display: flex;
  flex-direction: column;
  gap: 4px;
  flex: 0 1 210px;
  min-width: 170px;
}

.filter-group select {
  width: 100%;
}

.filter-count {
  font-size: 12px;
  margin-left: auto;
}

.reasons-cell {
  min-width: 210px;
  max-width: 300px;
}

.filter-group label {
  font-size: 11.5px;
  font-weight: 500;
  color: var(--text-secondary);
}

.empty-box {
  padding: 24px 16px;
  border: 1px dashed var(--border-strong);
  border-radius: var(--radius-sm);
  text-align: center;
  font-size: 13px;
  color: var(--text-muted);
}

.score-cell {
  display: flex;
  align-items: baseline;
  gap: 5px;
}

.score-num {
  font-size: 15px;
  color: var(--text);
}

.flag-list {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  margin-top: 4px;
}

.reasons-list {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
}

.reason-pill {
  font-size: 11.5px;
  padding: 2px 7px;
  border-radius: 4px;
  background: var(--surface-muted);
  border: 1px solid var(--border);
  color: var(--text-secondary);
}

.missing-box {
  margin-top: 5px;
  padding: 3px 7px;
  border-radius: 4px;
  background: var(--warn-bg);
  border: 1px solid var(--warn-border);
  color: var(--warn);
  font-size: 11px;
  font-weight: 500;
}

@media (max-width: 640px) {
  .filter-group {
    flex: 1 1 100%;
    min-width: 0;
  }

  .filter-count {
    margin-left: 0;
    width: 100%;
  }
}
</style>

