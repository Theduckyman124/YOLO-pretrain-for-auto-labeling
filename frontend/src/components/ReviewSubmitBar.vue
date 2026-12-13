<script setup lang="ts">
import { ref, watch } from 'vue'
import type { FormattedApiError } from '@/api/activeLearning'
import type { ReviewEventResponse } from '@/types/api'

const props = defineProps<{
  reviewId: string
  reviewedVersionId?: string | null
  roundId?: string | null
  requireExplicitConfirm?: boolean
  submitting: boolean
  lastResponse: ReviewEventResponse | null
  errorMessage: string | null
  apiError?: FormattedApiError | null
}>()

const emit = defineEmits<{
  (e: 'submit', payload: { complete: boolean; reviewer: string; notes: string }): void
  (e: 'regenerate-review-id'): void
  (e: 'reload-latest'): void
}>()

const reviewer = ref('reviewer-qa')
const notes = ref('')
const fullImageConfirmed = ref(!props.requireExplicitConfirm)

watch(
  () => [props.reviewedVersionId, props.requireExplicitConfirm] as const,
  ([, requireConfirm]) => {
    fullImageConfirmed.value = !requireConfirm
  },
)

function handleAction(complete: boolean): void {
  if (complete && props.requireExplicitConfirm && !fullImageConfirmed.value) {
    return
  }
  emit('submit', {
    complete,
    reviewer: reviewer.value.trim() || 'reviewer-qa',
    notes: notes.value.trim(),
  })
}
</script>

<template>
  <div class="review-bar card" data-testid="review-submit-bar" style="margin-bottom: 0">
    <div class="card-header" style="margin-bottom: 10px">
      <div>
        <h3 style="margin: 0">Xác nhận Review Toàn Ảnh &amp; Sinh Nhãn Lỗi <code>y</code> / MemoryStat</h3>
        <span class="muted" style="font-size: 12px">
          Chỉ khi bấm <strong>Xác nhận toàn ảnh (<code>complete=true</code>)</strong> Backend mới tạo bản
          <code>VERIFIED</code>, sinh nhãn lỗi <code>y</code> cho Active Learning và cập nhật
          <code>MemoryStat</code> đúng 1 lần theo <code>idempotency_key</code>.
        </span>
      </div>
      <div style="display: flex; align-items: center; gap: 6px; flex-wrap: wrap">
        <span v-if="reviewedVersionId" class="badge badge-neutral mono" data-testid="reviewed-version-badge">
          ver: {{ reviewedVersionId.slice(0, 8) }}
        </span>
        <code class="mono" style="font-size: 11px" data-testid="review-id-display">{{ reviewId }}</code>
        <button type="button" class="btn btn-sm" :disabled="submitting" @click="emit('regenerate-review-id')">
          New ID
        </button>
      </div>
    </div>

    <div
      v-if="apiError && apiError.kind === 'conflict_409'"
      class="conflict-box"
      role="alert"
      data-testid="review-conflict-409"
    >
      <div style="display: flex; justify-content: space-between; align-items: flex-start; gap: 10px; flex-wrap: wrap">
        <div>
          <strong>{{ apiError.title }}</strong>
          <p style="margin: 4px 0 0; font-size: 12.5px">{{ apiError.message }}</p>
        </div>
        <div style="display: flex; gap: 6px; flex-wrap: wrap">
          <button
            type="button"
            class="btn btn-sm btn-primary"
            data-testid="reload-latest-version-btn"
            @click="emit('reload-latest')"
          >
            Tải lại phiên bản mới nhất
          </button>
          <button
            type="button"
            class="btn btn-sm"
            @click="emit('regenerate-review-id')"
          >
            Tạo khóa gửi mới
          </button>
        </div>
      </div>
    </div>

    <div
      v-else-if="apiError && apiError.kind === 'validation_422'"
      class="alert-error"
      role="alert"
      data-testid="review-validation-422"
    >
      <strong>{{ apiError.title }}:</strong> {{ apiError.message }}
      <div class="muted" style="font-size: 11.5px; margin-top: 4px">
        Các box bạn đang chỉnh sửa vẫn được giữ nguyên — hãy kiểm tra lại tọa độ/lớp rồi gửi lại.
      </div>
    </div>

    <div v-else-if="errorMessage" class="alert-error" role="alert" data-testid="review-error">
      {{ errorMessage }}
    </div>

    <label
      v-if="requireExplicitConfirm"
      class="confirm-check"
      data-testid="full-image-confirm-wrap"
    >
      <input
        v-model="fullImageConfirmed"
        type="checkbox"
        :disabled="submitting"
        data-testid="full-image-confirm-checkbox"
      />
      <span>
        Tôi xác nhận <strong>đã kiểm tra toàn bộ ảnh</strong> (đủ vật thể, đúng lớp &amp; khung bao)
        để tạo bản <code>VERIFIED</code> và sinh nhãn lỗi <code>y</code> cho vòng học
        <code v-if="roundId">{{ roundId.slice(0, 8) }}</code>.
      </span>
    </label>

    <div class="form-row review-form-row" style="margin-bottom: 12px">
      <div class="field field-reviewer">
        <label for="reviewer-name">Người kiểm duyệt</label>
        <input id="reviewer-name" v-model="reviewer" type="text" :disabled="submitting" />
      </div>
      <div class="field field-notes">
        <label for="review-notes">Ghi chú sửa nhãn (tùy chọn)</label>
        <input
          id="review-notes"
          v-model="notes"
          type="text"
          placeholder="Ví dụ: Đã bổ sung 1 pedestrian bị khuất, xóa box sai lớp..."
          :disabled="submitting"
        />
      </div>
      <div class="review-submit-actions">
        <button
          type="button"
          class="btn"
          data-testid="review-draft-btn"
          :disabled="submitting"
          @click="handleAction(false)"
        >
          Lưu nháp (complete=false)
        </button>
        <button
          type="button"
          class="btn btn-primary"
          data-testid="review-complete-btn"
          :disabled="submitting || (requireExplicitConfirm && !fullImageConfirmed)"
          @click="handleAction(true)"
        >
          {{ submitting ? 'Đang gửi...' : 'Xác nhận toàn ảnh (complete=true)' }}
        </button>
      </div>
    </div>

    <div v-if="lastResponse" class="review-result" data-testid="review-result-banner">
      <span
        class="badge"
        :class="lastResponse.label_status === 'VERIFIED' ? 'badge-verified' : 'badge-provisional'"
      >
        {{ lastResponse.version_tag }} • {{ lastResponse.label_status }}
      </span>
      <span
        v-if="lastResponse.error_label_y !== null && lastResponse.error_label_y !== undefined"
        class="badge"
        :class="lastResponse.error_label_y === 1 ? 'badge-danger' : 'badge-verified'"
        data-testid="review-error-label-y"
      >
        {{
          lastResponse.error_label_y === 1
            ? 'Nhãn học Critic: y=1 (v0 có lỗi)'
            : 'Nhãn học Critic: y=0 (v0 khớp toàn bộ)'
        }}
      </span>
      <span v-if="lastResponse.memory_updated" class="badge badge-info">
        MemoryStat đã cập nhật (+1)
      </span>
      <span v-else-if="lastResponse.idempotent_replay" class="badge badge-provisional">
        Idempotent replay — chống cập nhật trùng MemoryStat
      </span>
      <span v-else class="badge badge-neutral">
        Chưa cập nhật MemoryStat ({{ lastResponse.memory_skip_reason ?? 'bản nháp / split test' }})
      </span>
    </div>
  </div>
</template>

<style scoped>
.conflict-box {
  background: var(--warn-bg);
  border: 1px solid var(--warn-border);
  color: var(--warn);
  border-radius: var(--radius-sm);
  padding: 10px 12px;
  margin-bottom: 12px;
}

.confirm-check {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  padding: 9px 11px;
  margin-bottom: 12px;
  background: var(--surface-muted);
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  font-size: 12.5px;
  color: var(--text);
  cursor: pointer;
}

.confirm-check input[type='checkbox'] {
  margin-top: 2px;
  width: 15px;
  height: 15px;
  flex-shrink: 0;
}

.review-result {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  padding-top: 10px;
  border-top: 1px solid var(--border);
}

.field-reviewer {
  flex: 0 1 190px;
  min-width: 150px;
}

.field-notes {
  flex: 1 1 240px;
}

.review-submit-actions {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}

@media (max-width: 640px) {
  .field-reviewer,
  .field-notes {
    flex: 1 1 100%;
    min-width: 0;
  }

  .review-submit-actions {
    width: 100%;
  }

  .review-submit-actions > .btn {
    flex: 1 1 100%;
    width: 100%;
  }
}
</style>
