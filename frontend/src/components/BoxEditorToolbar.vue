<script setup lang="ts">
import type { ClassMap } from '@/types/api'
import { getClassColor } from '@/utils/classColors'

export type EditorMode = 'select' | 'draw'

withDefaults(
  defineProps<{
    mode: EditorMode
    activeClassId: number
    classMap: ClassMap
    boxCount: number
    dirty: boolean
    canUndo?: boolean
    canRedo?: boolean
    undoCount?: number
    redoCount?: number
  }>(),
  {
    canUndo: false,
    canRedo: false,
    undoCount: 0,
    redoCount: 0,
  },
)

const emit = defineEmits<{
  (e: 'update:mode', mode: EditorMode): void
  (e: 'update:activeClassId', classId: number): void
  (e: 'reset-boxes'): void
  (e: 'undo'): void
  (e: 'redo'): void
}>()
</script>

<template>
  <div class="editor-toolbar" data-testid="box-editor-toolbar">
    <div class="toolbar-row">
      <div class="mode-group">
        <button
          type="button"
          class="btn btn-sm"
          :class="{ 'btn-primary': mode === 'select' }"
          data-testid="tool-select-btn"
          @click="emit('update:mode', 'select')"
        >
          Chọn / Sửa Box
        </button>
        <button
          type="button"
          class="btn btn-sm"
          :class="{ 'btn-primary': mode === 'draw' }"
          data-testid="tool-draw-btn"
          @click="emit('update:mode', 'draw')"
        >
          + Vẽ Box mới
        </button>
      </div>

      <div class="class-picker">
        <label for="draw-class-select" class="muted" style="font-size: 12px">Lớp vẽ mới:</label>
        <i class="class-dot" :style="{ background: getClassColor(activeClassId) }" />
        <select
          id="draw-class-select"
          :value="activeClassId"
          @change="emit('update:activeClassId', Number(($event.target as HTMLSelectElement).value))"
        >
          <option v-for="(label, cid) in classMap" :key="cid" :value="Number(cid)">
            #{{ cid }} {{ label }}
          </option>
        </select>
      </div>

      <div class="toolbar-right">
        <span class="badge badge-neutral mono">{{ boxCount }} box</span>
        <span v-if="dirty" class="badge badge-provisional">Chưa lưu thay đổi</span>
        <div class="history-group" role="group" aria-label="Hoàn tác và làm lại">
          <button
            type="button"
            class="btn btn-sm"
            data-testid="undo-btn"
            title="Hoàn tác (Ctrl+Z)"
            :disabled="!canUndo"
            @click="emit('undo')"
          >
            ↶ Undo{{ undoCount > 0 ? ` (${undoCount})` : '' }}
          </button>
          <button
            type="button"
            class="btn btn-sm"
            data-testid="redo-btn"
            title="Làm lại (Ctrl+Y / Ctrl+Shift+Z)"
            :disabled="!canRedo"
            @click="emit('redo')"
          >
            ↷ Redo{{ redoCount > 0 ? ` (${redoCount})` : '' }}
          </button>
        </div>
        <button
          type="button"
          class="btn btn-sm"
          data-testid="reset-boxes-btn"
          title="Đưa tất cả box về trạng thái ban đầu trước khi sửa"
          :disabled="!dirty"
          @click="emit('reset-boxes')"
        >
          Đặt lại gốc
        </button>
      </div>
    </div>
  </div>
</template>

<style scoped>
.editor-toolbar {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 12px 14px;
  margin-bottom: 14px;
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.toolbar-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
}

.mode-group,
.class-picker,
.toolbar-right,
.history-group {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  min-width: 0;
}

.class-picker select {
  min-width: 130px;
  max-width: 100%;
}

.history-group {
  gap: 4px;
}

.class-dot {
  display: inline-block;
  width: 10px;
  height: 10px;
  border-radius: 3px;
  flex-shrink: 0;
}

@media (max-width: 640px) {
  .editor-toolbar {
    padding: 10px 12px;
  }

  .mode-group,
  .class-picker,
  .toolbar-right {
    width: 100%;
  }

  .mode-group > .btn {
    flex: 1 1 auto;
  }

  .class-picker select {
    flex: 1 1 140px;
  }
}
</style>

