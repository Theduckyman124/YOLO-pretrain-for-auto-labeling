<script setup lang="ts">
import type { AnnotationVersion } from '@/types/api'

export type ViewMode = 'single' | 'diff_overlay' | 'side_by_side'

defineProps<{
  versions: AnnotationVersion[]
  selectedVersionId: string
  viewMode: ViewMode
}>()

const emit = defineEmits<{
  (e: 'update:selectedVersionId', versionId: string): void
  (e: 'update:viewMode', mode: ViewMode): void
}>()
</script>

<template>
  <div class="toggle-bar" data-testid="version-diff-toggle">
    <div class="group">
      <span class="group-label">Phiên bản nhãn:</span>
      <button
        v-for="ver in versions"
        :key="ver.id"
        type="button"
        class="btn"
        :class="{ 'btn-primary': selectedVersionId === ver.id }"
        :data-testid="`version-btn-${ver.version_tag}`"
        @click="emit('update:selectedVersionId', ver.id)"
      >
        <span>{{ ver.version_tag }}</span>
        <span
          class="badge"
          :class="ver.label_status === 'VERIFIED' ? 'badge-verified' : 'badge-provisional'"
        >
          {{ ver.label_status }}
        </span>
        <span v-if="ver.is_immutable" class="muted" style="font-size: 11px">(bất biến)</span>
      </button>
    </div>

    <div class="group">
      <span class="group-label">Chế độ xem Before / After:</span>
      <button
        type="button"
        class="btn"
        :class="{ 'btn-primary': viewMode === 'single' }"
        data-testid="mode-single-btn"
        @click="emit('update:viewMode', 'single')"
      >
        Đơn phiên bản
      </button>
      <button
        type="button"
        class="btn"
        :class="{ 'btn-primary': viewMode === 'diff_overlay' }"
        :disabled="versions.length < 2"
        data-testid="mode-diff-btn"
        @click="emit('update:viewMode', 'diff_overlay')"
      >
        Diff Overlay (v0 vs đang chọn)
      </button>
      <button
        type="button"
        class="btn"
        :class="{ 'btn-primary': viewMode === 'side_by_side' }"
        :disabled="versions.length < 2"
        data-testid="mode-side-btn"
        @click="emit('update:viewMode', 'side_by_side')"
      >
        So sánh song song (Before / After)
      </button>
    </div>
  </div>
</template>

<style scoped>
.toggle-bar {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  padding: 10px 12px;
  background: var(--surface-muted);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  margin-bottom: 12px;
}

.group {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
}

.group-label {
  font-size: 12px;
  font-weight: 600;
  color: var(--text-muted);
  margin-right: 4px;
}
</style>
