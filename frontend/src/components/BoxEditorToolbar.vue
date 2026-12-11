<script setup lang="ts">
import type { BoxXYXY, ClassMap } from '@/types/api'
import { getClassColor } from '@/utils/classColors'

export type EditorMode = 'select' | 'draw'

const props = defineProps<{
  mode: EditorMode
  activeClassId: number
  classMap: ClassMap
  selectedBox: BoxXYXY | null
  boxCount: number
  dirty: boolean
}>()

const emit = defineEmits<{
  (e: 'update:mode', mode: EditorMode): void
  (e: 'update:activeClassId', classId: number): void
  (e: 'update-box', box: BoxXYXY): void
  (e: 'delete-box', boxId: string): void
  (e: 'reset-boxes'): void
}>()

function onClassChangeForSelected(event: Event): void {
  if (!props.selectedBox) return
  const nextId = Number((event.target as HTMLSelectElement).value)
  const nextName = props.classMap[String(nextId)] ?? `class_${nextId}`
  emit('update-box', {
    ...props.selectedBox,
    class_id: nextId,
    class_name: nextName,
    provenance: 'human',
    diff_status: 'modified',
  })
}

function onCoordChange(field: 'x1' | 'y1' | 'x2' | 'y2', event: Event): void {
  if (!props.selectedBox) return
  const val = Number((event.target as HTMLInputElement).value)
  if (Number.isNaN(val)) return
  emit('update-box', {
    ...props.selectedBox,
    [field]: val,
    provenance: 'human',
    diff_status: 'modified',
  })
}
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
        <button type="button" class="btn btn-sm" :disabled="!dirty" @click="emit('reset-boxes')">
          Hoàn tác
        </button>
      </div>
    </div>

    <div v-if="selectedBox" class="selected-editor" data-testid="selected-box-editor">
      <span class="muted" style="font-size: 12px; font-weight: 600">Đang chỉnh box <code>{{ selectedBox.id }}</code>:</span>
      <i class="class-dot" :style="{ background: getClassColor(selectedBox.class_id) }" />

      <select
        aria-label="Đổi lớp box đang chọn"
        :value="selectedBox.class_id"
        @change="onClassChangeForSelected"
      >
        <option v-for="(label, cid) in classMap" :key="cid" :value="Number(cid)">
          #{{ cid }} {{ label }}
        </option>
      </select>

      <label class="coord-input">
        <span>x1</span>
        <input type="number" :value="selectedBox.x1" @change="onCoordChange('x1', $event)" />
      </label>
      <label class="coord-input">
        <span>y1</span>
        <input type="number" :value="selectedBox.y1" @change="onCoordChange('y1', $event)" />
      </label>
      <label class="coord-input">
        <span>x2</span>
        <input type="number" :value="selectedBox.x2" @change="onCoordChange('x2', $event)" />
      </label>
      <label class="coord-input">
        <span>y2</span>
        <input type="number" :value="selectedBox.y2" @change="onCoordChange('y2', $event)" />
      </label>

      <button
        type="button"
        class="btn btn-sm btn-danger"
        data-testid="delete-box-btn"
        @click="emit('delete-box', selectedBox.id)"
      >
        Xóa box (Del)
      </button>
      <span class="muted" style="font-size: 11.5px; margin-left: auto">
        Kéo thân box để di chuyển • Kéo 8 điểm neo để co giãn • Phím mũi tên tinh chỉnh
      </span>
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
.toolbar-right {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
}

.selected-editor {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  padding-top: 10px;
  border-top: 1px solid var(--border);
}

.coord-input {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 11.5px;
  color: var(--text-muted);
}

.coord-input input {
  width: 72px;
  padding: 4px 7px;
  font-family: 'JetBrains Mono', monospace;
  font-size: 12px;
}

.class-dot {
  display: inline-block;
  width: 10px;
  height: 10px;
  border-radius: 3px;
  flex-shrink: 0;
}
</style>

