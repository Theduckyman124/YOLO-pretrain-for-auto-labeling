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
      <span class="group-label">Phiên bản nhãn</span>
      <div class="segmented">
        <button
          v-for="ver in versions"
          :key="ver.id"
          type="button"
          class="seg-btn"
          :class="{ active: selectedVersionId === ver.id }"
          :data-testid="`version-btn-${ver.version_tag}`"
          @click="emit('update:selectedVersionId', ver.id)"
        >
          <span class="mono" style="font-weight: 700">{{ ver.version_tag }}</span>
          <span
            class="badge"
            :class="ver.label_status === 'VERIFIED' ? 'badge-verified' : 'badge-provisional'"
          >
            {{ ver.label_status }}
          </span>
          <span v-if="ver.is_immutable" class="immut-tag">bất biến</span>
        </button>
      </div>
    </div>

    <div class="group">
      <span class="group-label">Chế độ Before / After</span>
      <div class="segmented">
        <button
          type="button"
          class="seg-btn"
          :class="{ active: viewMode === 'single' }"
          data-testid="mode-single-btn"
          @click="emit('update:viewMode', 'single')"
        >
          Đơn phiên bản
        </button>
        <button
          type="button"
          class="seg-btn"
          :class="{ active: viewMode === 'diff_overlay' }"
          :disabled="versions.length < 2"
          data-testid="mode-diff-btn"
          @click="emit('update:viewMode', 'diff_overlay')"
        >
          Diff Overlay
        </button>
        <button
          type="button"
          class="seg-btn"
          :class="{ active: viewMode === 'side_by_side' }"
          :disabled="versions.length < 2"
          data-testid="mode-side-btn"
          @click="emit('update:viewMode', 'side_by_side')"
        >
          Song song (Before / After)
        </button>
      </div>
    </div>
  </div>
</template>

<style scoped>
.toggle-bar {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 14px;
  padding: 12px 16px;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  box-shadow: var(--shadow-xs);
  margin-bottom: 16px;
}

.group {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px;
}

.group-label {
  font-size: 11.5px;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  color: var(--text-muted);
}

.segmented {
  display: inline-flex;
  flex-wrap: wrap;
  gap: 4px;
  padding: 4px;
  background: #f1f5f9;
  border: 1px solid var(--border);
  border-radius: 8px;
}

.seg-btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 5px 10px;
  border-radius: 6px;
  border: 1px solid transparent;
  background: transparent;
  color: var(--text-secondary);
  font-size: 12.5px;
  font-weight: 500;
}

.seg-btn:hover:not(:disabled):not(.active) {
  background: rgba(255, 255, 255, 0.7);
  color: var(--text);
}

.seg-btn.active {
  background: var(--surface);
  color: var(--primary);
  border-color: var(--primary-border);
  box-shadow: var(--shadow-xs);
  font-weight: 600;
}

.immut-tag {
  font-size: 10.5px;
  color: var(--text-muted);
}
</style>
