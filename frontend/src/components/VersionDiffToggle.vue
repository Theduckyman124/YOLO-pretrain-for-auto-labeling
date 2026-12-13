<script setup lang="ts">
import type { AnnotationVersion } from '@/types/api'

export type ViewMode = 'single' | 'diff_overlay' | 'side_by_side' | 'curtain_slider'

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
          Song song
        </button>
        <button
          type="button"
          class="seg-btn"
          :class="{ active: viewMode === 'curtain_slider' }"
          :disabled="versions.length < 2"
          data-testid="mode-slider-btn"
          @click="emit('update:viewMode', 'curtain_slider')"
        >
          Thanh kéo Split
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
  gap: 12px;
  padding: 10px 14px;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  box-shadow: var(--shadow-sm);
  margin-bottom: 14px;
}

.group {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
}

.group-label {
  font-size: 11px;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  color: var(--text-muted);
}

.segmented {
  display: inline-flex;
  flex-wrap: wrap;
  gap: 3px;
  padding: 3px;
  background: var(--surface-muted);
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
}

.seg-btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 4px 10px;
  border-radius: 4px;
  border: 1px solid transparent;
  background: transparent;
  color: var(--text-secondary);
  font-size: 12.5px;
  font-weight: 500;
}

.seg-btn:hover:not(:disabled):not(.active) {
  background: var(--surface);
  color: var(--text);
}

.seg-btn.active {
  background: var(--surface);
  color: var(--text);
  border-color: var(--border-strong);
  font-weight: 600;
  box-shadow: var(--shadow-sm);
}

.seg-btn.active:hover:not(:disabled) {
  background: var(--surface);
  color: var(--text);
}

.immut-tag {
  font-size: 10.5px;
  color: var(--text-muted);
}

@media (max-width: 640px) {
  .toggle-bar {
    padding: 10px 12px;
    align-items: stretch;
  }

  .group {
    width: 100%;
    flex-direction: column;
    align-items: flex-start;
    gap: 6px;
  }

  .segmented {
    width: 100%;
  }

  .seg-btn {
    flex: 1 1 auto;
    justify-content: center;
    padding: 5px 8px;
    font-size: 12px;
  }
}
</style>
