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
    compact?: boolean
  }>(),
  {
    removedBaselineBoxes: () => [],
    selectedBoxId: null,
    highlightDiff: false,
    title: '',
    displayWidthOverride: 0,
    displayHeightOverride: 0,
    compact: false,
  },
)

const emit = defineEmits<{
  (e: 'select-box', boxId: string): void
}>()

const imgRef = ref<HTMLImageElement | null>(null)
const showLabels = ref(true)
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
  sahi: '#c084fc',
  dino: '#22d3ee',
  cvat_import: '#34d399',
  human: '#4ade80',
}

const DIFF_COLORS: Record<DiffStatus, string> = {
  kept: '#38bdf8',
  added: '#22c55e',
  modified: '#fbbf24',
  removed: '#f87171',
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
    <div v-if="title && !compact" class="canvas-chrome">
      <div class="chrome-left">
        <span class="chrome-dot" />
        <strong>{{ title }}</strong>
      </div>
      <div class="chrome-right">
        <span class="mono chrome-meta">
          {{ effectiveNaturalWidth }}×{{ effectiveNaturalHeight }}px • {{ boxes.length }} box
        </span>
        <button
          type="button"
          class="hud-btn"
          :class="{ active: showLabels }"
          @click="showLabels = !showLabels"
        >
          {{ showLabels ? 'Ẩn nhãn' : 'Hiện nhãn' }}
        </button>
      </div>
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
          :class="{
            active: selectedBoxId === item.box.id,
            dimmed: selectedBoxId !== null && selectedBoxId !== item.box.id,
          }"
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
            :fill-opacity="selectedBoxId === item.box.id ? 0.26 : 0.09"
            rx="3"
          />
          <template v-if="showLabels">
            <rect
              :x="item.rect.x"
              :y="Math.max(0, item.rect.y - 21)"
              :width="Math.min(activeWidth - item.rect.x, Math.max(94, item.label.length * 6.9))"
              height="20"
              :fill="item.color"
              fill-opacity="0.94"
              rx="4"
            />
            <text
              :x="item.rect.x + 6"
              :y="Math.max(14, item.rect.y - 7)"
              fill="#020617"
              font-size="11"
              font-family="'JetBrains Mono', monospace"
              font-weight="700"
            >
              {{ item.label }}
            </text>
          </template>
        </g>
      </svg>
    </div>

    <div v-if="!compact" class="canvas-legend">
      <template v-if="highlightDiff">
        <span class="legend-item"><i style="background: #22c55e" /> Added</span>
        <span class="legend-item"><i style="background: #fbbf24" /> Modified</span>
        <span class="legend-item"><i style="background: #38bdf8" /> Kept</span>
        <span class="legend-item"><i style="background: #f87171" /> Removed (v0)</span>
      </template>
      <template v-else>
        <span class="legend-item"><i style="background: #38bdf8" /> yolo_baseline</span>
        <span class="legend-item"><i style="background: #c084fc" /> sahi</span>
        <span class="legend-item"><i style="background: #22d3ee" /> dino</span>
        <span class="legend-item"><i style="background: #34d399" /> cvat_import / human</span>
      </template>
    </div>
  </div>
</template>

<style scoped>
.canvas-wrapper {
  border: 1px solid rgba(148, 163, 184, 0.22);
  border-radius: var(--radius);
  background: #040711;
  overflow: hidden;
  box-shadow: var(--shadow-md);
}

.canvas-chrome {
  background: #0a1020;
  color: #f1f5f9;
  padding: 9px 14px;
  font-size: 12.5px;
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
  border-bottom: 1px solid rgba(148, 163, 184, 0.14);
}

.chrome-left,
.chrome-right {
  display: flex;
  align-items: center;
  gap: 9px;
}

.chrome-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #22d3ee;
  box-shadow: 0 0 10px #22d3ee;
}

.chrome-meta {
  font-size: 11.5px;
  color: #94a3b8;
}

.hud-btn {
  padding: 3px 9px;
  border-radius: 6px;
  border: 1px solid rgba(148, 163, 184, 0.3);
  background: rgba(30, 41, 59, 0.8);
  color: #e2e8f0;
  font-size: 11px;
  font-weight: 600;
}

.hud-btn:hover {
  background: rgba(51, 65, 85, 0.95);
  border-color: rgba(148, 163, 184, 0.55);
  color: #ffffff;
}

.hud-btn.active {
  background: rgba(79, 70, 229, 0.45);
  border-color: rgba(129, 140, 248, 0.7);
  color: #ffffff;
}

.hud-btn.active:hover {
  background: rgba(79, 70, 229, 0.65);
  color: #ffffff;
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
  transition: opacity 0.16s ease;
}

.box-group.dimmed {
  opacity: 0.35;
}

.box-group:hover {
  opacity: 1;
}

.box-group:hover rect:first-child {
  fill-opacity: 0.22;
}

.canvas-legend {
  background: #0a1020;
  border-top: 1px solid rgba(148, 163, 184, 0.14);
  padding: 8px 14px;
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
