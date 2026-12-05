<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue'
import type { BoxProvenance, BoxXYXY, DiffStatus } from '@/types/api'
import { formatConfidence, scaleBoxToDisplay, type ScaledRect } from '@/utils/geometry'

const props = withDefaults(
  defineProps<{
    imageUrl: string
    imageName: string
    naturalWidth: number
    naturalHeight: number
    boxes: BoxXYXY[]
    removedBaselineBoxes?: BoxXYXY[]
    selectedBoxId?: string | null
    highlightDiff?: boolean
    title?: string
    displayWidthOverride?: number
    displayHeightOverride?: number
  }>(),
  {
    removedBaselineBoxes: () => [],
    selectedBoxId: null,
    highlightDiff: false,
    title: '',
    displayWidthOverride: 0,
    displayHeightOverride: 0,
  },
)

const emit = defineEmits<{
  (e: 'select-box', boxId: string): void
}>()

const imgRef = ref<HTMLImageElement | null>(null)
const renderedWidth = ref<number>(props.displayWidthOverride || props.naturalWidth)
const renderedHeight = ref<number>(props.displayHeightOverride || props.naturalHeight)
let resizeObserver: ResizeObserver | null = null

const effectiveNaturalWidth = computed(() => props.naturalWidth || imgRef.value?.naturalWidth || 1)
const effectiveNaturalHeight = computed(() => props.naturalHeight || imgRef.value?.naturalHeight || 1)

const activeWidth = computed(() =>
  props.displayWidthOverride > 0 ? props.displayWidthOverride : renderedWidth.value,
)
const activeHeight = computed(() =>
  props.displayHeightOverride > 0 ? props.displayHeightOverride : renderedHeight.value,
)

function syncRenderedSize(): void {
  if (props.displayWidthOverride > 0 && props.displayHeightOverride > 0) {
    renderedWidth.value = props.displayWidthOverride
    renderedHeight.value = props.displayHeightOverride
    return
  }
  const el = imgRef.value
  if (el && el.clientWidth > 0 && el.clientHeight > 0) {
    renderedWidth.value = el.clientWidth
    renderedHeight.value = el.clientHeight
  } else {
    renderedWidth.value = props.naturalWidth
    renderedHeight.value = props.naturalHeight
  }
}

const PROVENANCE_COLORS: Record<BoxProvenance, string> = {
  yolo_baseline: '#38bdf8',
  sahi: '#a855f7',
  dino: '#06b6d4',
  cvat_import: '#10b981',
  human: '#22c55e',
}

const DIFF_COLORS: Record<DiffStatus, string> = {
  kept: '#38bdf8',
  added: '#22c55e',
  modified: '#f59e0b',
  removed: '#ef4444',
}

function resolveColor(box: BoxXYXY): string {
  if (props.highlightDiff && box.diff_status) {
    return DIFF_COLORS[box.diff_status]
  }
  return PROVENANCE_COLORS[box.provenance] ?? '#38bdf8'
}

interface RenderedBox {
  box: BoxXYXY
  rect: ScaledRect
  color: string
  label: string
  dashed: boolean
}

const renderedBoxes = computed<RenderedBox[]>(() => {
  const active = props.boxes.map((box) => ({
    box,
    rect: scaleBoxToDisplay(
      box,
      effectiveNaturalWidth.value,
      effectiveNaturalHeight.value,
      activeWidth.value,
      activeHeight.value,
    ),
    color: resolveColor(box),
    label: `${box.class_name} ${formatConfidence(box.confidence)} [${box.provenance}]`,
    dashed: box.diff_status === 'removed',
  }))

  if (!props.highlightDiff || props.removedBaselineBoxes.length === 0) {
    return active
  }

  const removed = props.removedBaselineBoxes.map((box) => ({
    box: { ...box, diff_status: 'removed' as const },
    rect: scaleBoxToDisplay(
      box,
      effectiveNaturalWidth.value,
      effectiveNaturalHeight.value,
      activeWidth.value,
      activeHeight.value,
    ),
    color: DIFF_COLORS.removed,
    label: `REMOVED: ${box.class_name} [${box.provenance}]`,
    dashed: true,
  }))

  return [...removed, ...active]
})

onMounted(() => {
  syncRenderedSize()
  if (typeof ResizeObserver !== 'undefined' && imgRef.value) {
    resizeObserver = new ResizeObserver(() => {
      syncRenderedSize()
    })
    resizeObserver.observe(imgRef.value)
  }
})

onUnmounted(() => {
  resizeObserver?.disconnect()
  resizeObserver = null
})
</script>

<template>
  <div class="canvas-wrapper" data-testid="annotation-canvas">
    <div v-if="title" class="canvas-chrome">
      <div class="chrome-left">
        <span class="chrome-dot" />
        <strong>{{ title }}</strong>
      </div>
      <span class="mono chrome-meta">
        {{ effectiveNaturalWidth }}×{{ effectiveNaturalHeight }}px • {{ boxes.length }} box
      </span>
    </div>

    <div class="stage">
      <img
        ref="imgRef"
        :src="imageUrl"
        :alt="imageName"
        class="stage-image"
        @load="syncRenderedSize"
      />

      <svg
        class="overlay-svg"
        :viewBox="`0 0 ${activeWidth} ${activeHeight}`"
        :width="activeWidth"
        :height="activeHeight"
        data-testid="annotation-svg"
      >
        <g
          v-for="item in renderedBoxes"
          :key="`${item.box.id}-${item.dashed ? 'rm' : 'ok'}`"
          class="box-group"
          :class="{ active: selectedBoxId === item.box.id }"
          :data-box-id="item.box.id"
          :data-diff-status="item.box.diff_status ?? 'kept'"
          @click="emit('select-box', item.box.id)"
        >
          <rect
            :x="item.rect.x"
            :y="item.rect.y"
            :width="item.rect.width"
            :height="item.rect.height"
            :stroke="item.color"
            :stroke-width="selectedBoxId === item.box.id ? 3.5 : 2.2"
            :stroke-dasharray="item.dashed ? '7 4' : undefined"
            :fill="item.color"
            :fill-opacity="selectedBoxId === item.box.id ? 0.24 : 0.08"
            rx="3"
          />
          <rect
            :x="item.rect.x"
            :y="Math.max(0, item.rect.y - 20)"
            :width="Math.min(activeWidth - item.rect.x, Math.max(92, item.label.length * 6.8))"
            height="20"
            :fill="item.color"
            fill-opacity="0.92"
            rx="3"
          />
          <text
            :x="item.rect.x + 5"
            :y="Math.max(14, item.rect.y - 6)"
            fill="#020617"
            font-size="11"
            font-family="'JetBrains Mono', monospace"
            font-weight="700"
          >
            {{ item.label }}
          </text>
        </g>
      </svg>
    </div>

    <div class="canvas-legend">
      <template v-if="highlightDiff">
        <span class="legend-item"><i style="background: #22c55e" /> Added</span>
        <span class="legend-item"><i style="background: #f59e0b" /> Modified</span>
        <span class="legend-item"><i style="background: #38bdf8" /> Kept</span>
        <span class="legend-item"><i style="background: #ef4444" /> Removed (v0)</span>
      </template>
      <template v-else>
        <span class="legend-item"><i style="background: #38bdf8" /> yolo_baseline</span>
        <span class="legend-item"><i style="background: #a855f7" /> sahi</span>
        <span class="legend-item"><i style="background: #06b6d4" /> dino</span>
        <span class="legend-item"><i style="background: #10b981" /> cvat_import / human</span>
      </template>
    </div>
  </div>
</template>

<style scoped>
.canvas-wrapper {
  border: 1px solid #1e293b;
  border-radius: var(--radius);
  background: var(--surface-dark);
  overflow: hidden;
  box-shadow: var(--shadow-md);
}

.canvas-chrome {
  background: var(--surface-dark-2);
  color: #e2e8f0;
  padding: 9px 14px;
  font-size: 12.5px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
  border-bottom: 1px solid rgba(148, 163, 184, 0.16);
}

.chrome-left {
  display: flex;
  align-items: center;
  gap: 8px;
}

.chrome-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #38bdf8;
}

.chrome-meta {
  font-size: 11.5px;
  color: #94a3b8;
}

.stage {
  position: relative;
  width: 100%;
  line-height: 0;
  background: #020617;
}

.stage-image {
  display: block;
  width: 100%;
  height: auto;
  user-select: none;
}

.overlay-svg {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  pointer-events: auto;
}

.box-group {
  cursor: pointer;
  transition: opacity 0.12s ease;
}

.box-group:hover rect:first-child {
  fill-opacity: 0.2;
}

.canvas-legend {
  background: var(--surface-dark-2);
  border-top: 1px solid rgba(148, 163, 184, 0.16);
  padding: 7px 14px;
  display: flex;
  flex-wrap: wrap;
  gap: 14px;
  font-size: 11.5px;
  color: #cbd5e1;
}

.legend-item {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}

.legend-item i {
  display: inline-block;
  width: 10px;
  height: 10px;
  border-radius: 3px;
}
</style>
