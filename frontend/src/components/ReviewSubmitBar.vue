<script setup lang="ts">
import { ref } from 'vue'
import type { ReviewEventResponse } from '@/types/api'

defineProps<{
  reviewId: string
  submitting: boolean
  lastResponse: ReviewEventResponse | null
  errorMessage: string | null
}>()

const emit = defineEmits<{
  (e: 'submit', payload: { complete: boolean; reviewer: string; notes: string }): void
  (e: 'regenerate-review-id'): void
}>()

const reviewer = ref('reviewer-qa')
const notes = ref('')

function handleAction(complete: boolean): void {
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
        <h3 style="margin: 0">Xác nhận Review &amp; Cập nhật MemoryStat</h3>
        <span class="muted" style="font-size: 12px">
          Chỉ khi bấm <strong>Xác nhận toàn ảnh (<code>complete=true</code>)</strong> Backend mới tạo bản
          <code>VERIFIED</code> và cập nhật <code>MemoryStat</code> đúng 1 lần theo <code>review_id</code>.
        </span>
      </div>
      <div style="display: flex; align-items: center; gap: 6px">
        <code class="mono" style="font-size: 11px" data-testid="review-id-display">{{ reviewId }}</code>
        <button type="button" class="btn btn-sm" :disabled="submitting" @click="emit('regenerate-review-id')">
          New ID
        </button>
      </div>
    </div>

    <div v-if="errorMessage" class="alert-error" role="alert" data-testid="review-error">
      {{ errorMessage }}
    </div>

    <div class="form-row" style="margin-bottom: 12px">
      <div class="field" style="width: 190px">
        <label for="reviewer-name">Người kiểm duyệt</label>
        <input id="reviewer-name" v-model="reviewer" type="text" :disabled="submitting" />
      </div>
      <div class="field" style="flex: 1 1 240px">
        <label for="review-notes">Ghi chú sửa nhãn (tùy chọn)</label>
        <input
          id="review-notes"
          v-model="notes"
          type="text"
          placeholder="Ví dụ: Đã bổ sung 1 pedestrian bị khuất, xóa box sai lớp..."
          :disabled="submitting"
        />
      </div>
      <div style="display: flex; gap: 8px; flex-wrap: wrap">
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
          :disabled="submitting"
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
.review-result {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  padding-top: 10px;
  border-top: 1px solid var(--border);
}
</style>

