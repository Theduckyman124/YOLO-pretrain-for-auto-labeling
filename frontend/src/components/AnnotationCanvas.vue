<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import type { BoxXYXY, DiffStatus } from '@/types/api'
import { getClassColor, getClassTextColor } from '@/utils/classColors'
import { formatConfidence, scaleBoxToDisplay, type ScaledRect } from '@/utils/geometry'

const MIN_ZOOM = 1
const MAX_ZOOM = 6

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

const stageRef = ref<HTMLDivElement | null>(null)
const imgRef = ref<HTMLImageElement | null>(null)
const showLabels = ref(true)
const isFullscreen = ref(false)

const zoom = ref<number>(1)
const panX = ref<number>(0)
const panY = ref<number>(0)
const isPanning = ref(false)
const panStart = ref<{ x: number; y: number; originX: number; originY: number } | null>(null)
const didDrag = ref(false)

const renderedWidth = ref<number>(props.displayWidthOverride || props.naturalWidth)
const renderedHeight = ref<number>(props.displayHeightOverride || props.naturalHeight)
let resizeObserver: ResizeObserver | null = null

const effectiveNaturalWidth = computed(() => props.naturalWidth || imgRef.value?.naturalWidth || 1)
const effectiveNaturalHeight = computed(
  () => props.naturalHeight || imgRef.value?.naturalHeight || 1,
)

const activeWidth = computed(() =>
  props.displayWidthOverride > 0 ? props.displayWidthOverride : renderedWidth.value,
)
const activeHeight = computed(() =>
  props.displayHeightOverride > 0 ? props.displayHeightOverride : renderedHeight.value,
)

const zoomPct = computed(() => Math.round(zoom.value * 100))
const isZoomed = computed(() => zoom.value !== 1 || panX.value !== 0 || panY.value !== 0)

const transformStyle = computed(() => ({
  transform: `translate(${panX.value}px, ${panY.value}px) scale(${zoom.value})`,
  transformOrigin: '0 0',
}))

function clampZoom(next: number): number {
  return Math.max(MIN_ZOOM, Math.min(MAX_ZOOM, Number(next.toFixed(2))))
}

function clampPan(nextX: number, nextY: number, z: number): { x: number; y: number } {
  if (z <= 1) return { x: 0, y: 0 }
  const w = stageRef.value?.clientWidth || activeWidth.value
  const h = stageRef.value?.clientHeight || activeHeight.value
  const minX = -Math.round(w * (z - 1))
  const minY = -Math.round(h * (z - 1))
  return {
    x: Math.max(minX, Math.min(0, Math.round(nextX))),
    y: Math.max(minY, Math.min(0, Math.round(nextY))),
  }
}

function applyZoomAtPoint(nextZoomRaw: number, focalX: number, focalY: number): void {
  const nextZoom = clampZoom(nextZoomRaw)
  if (nextZoom === zoom.value) return
  if (nextZoom <= 1) {
    zoom.value = 1
    panX.value = 0
    panY.value = 0
    return
  }
  const ratio = nextZoom / zoom.value
  const rawX = focalX - (focalX - panX.value) * ratio
  const rawY = focalY - (focalY - panY.value) * ratio
  const clamped = clampPan(rawX, rawY, nextZoom)
  panX.value = clamped.x
  panY.value = clamped.y
  zoom.value = nextZoom
}

function zoomAtCenter(deltaFactor: number): void {
  const stage = stageRef.value
  const cx = stage ? stage.clientWidth / 2 : activeWidth.value / 2
  const cy = stage ? stage.clientHeight / 2 : activeHeight.value / 2
  applyZoomAtPoint(zoom.value * deltaFactor, cx, cy)
}

function zoomIn(): void {
  zoomAtCenter(1.25)
}

function zoomOut(): void {
  zoomAtCenter(0.8)
}

function resetView(): void {
  zoom.value = 1
  panX.value = 0
  panY.value = 0
}

function onStageWheel(event: WheelEvent): void {
  if (props.compact) return
  const stage = stageRef.value
  if (!stage) return
  const rect = stage.getBoundingClientRect()
  const mx = event.clientX - rect.left
  const my = event.clientY - rect.top
  const factor = event.deltaY < 0 ? 1.18 : 1 / 1.18
  applyZoomAtPoint(zoom.value * factor, mx, my)
}

function onStageMouseDown(event: MouseEvent): void {
  if (props.compact || event.button !== 0 || zoom.value <= 1) return
  isPanning.value = true
  didDrag.value = false
  panStart.value = {
    x: event.clientX,
    y: event.clientY,
    originX: panX.value,
    originY: panY.value,
  }
}

function onStageMouseMove(event: MouseEvent): void {
  if (!isPanning.value || !panStart.value) return
  const dx = event.clientX - panStart.value.x
  const dy = event.clientY - panStart.value.y
  if (Math.abs(dx) > 3 || Math.abs(dy) > 3) {
    didDrag.value = true
  }
  const clamped = clampPan(panStart.value.originX + dx, panStart.value.originY + dy, zoom.value)
  panX.value = clamped.x
  panY.value = clamped.y
}

function onStageMouseUp(): void {
  isPanning.value = false
  panStart.value = null
}

function onStageDoubleClick(event: MouseEvent): void {
  if (props.compact) return
  if (zoom.value > 1.05) {
    resetView()
    return
  }
  const stage = stageRef.value
  if (!stage) return
  const rect = stage.getBoundingClientRect()
  applyZoomAtPoint(2.5, event.clientX - rect.left, event.clientY - rect.top)
}

function handleBoxClick(boxId: string): void {
  if (didDrag.value) {
    didDrag.value = false
    return
  }
  emit('select-box', boxId)
}

function toggleFullscreen(): void {
  isFullscreen.value = !isFullscreen.value
  window.setTimeout(() => syncRenderedSize(), 60)
}

function onKeyDown(event: KeyboardEvent): void {
  if (event.key === 'Escape' && isFullscreen.value) {
    isFullscreen.value = false
    window.setTimeout(() => syncRenderedSize(), 60)
  }
}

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

const DIFF_COLORS: Record<DiffStatus, string> = {
  kept: '#38bdf8',
  added: '#22c55e',
  modified: '#fbbf24',
  removed: '#f87171',
}

function resolveColor(box: BoxXYXY): { color: string; textColor: string } {
  if (props.highlightDiff && box.diff_status) {
    return { color: DIFF_COLORS[box.diff_status], textColor: '#09090b' }
  }
  return {
    color: getClassColor(box.class_id),
    textColor: getClassTextColor(box.class_id),
  }
}

interface RenderedBox {
  box: BoxXYXY
  rect: ScaledRect
  color: string
  textColor: string
  label: string
  dashed: boolean
}

interface ClassLegendEntry {
  classId: number
  className: string
  color: string
  count: number
}

const classLegend = computed<ClassLegendEntry[]>(() => {
  const map = new Map<number, ClassLegendEntry>()
  for (const box of props.boxes) {
    const existing = map.get(box.class_id)
    if (existing) {
      existing.count += 1
    } else {
      map.set(box.class_id, {
        classId: box.class_id,
        className: box.class_name,
        color: getClassColor(box.class_id),
        count: 1,
      })
    }
  }
  return Array.from(map.values()).sort((a, b) => a.classId - b.classId)
})

function projectToScreen(box: BoxXYXY): ScaledRect {
  const base = scaleBoxToDisplay(
    box,
    effectiveNaturalWidth.value,
    effectiveNaturalHeight.value,
    activeWidth.value,
    activeHeight.value,
  )
  if (props.compact) return base
  const z = zoom.value
  return {
    x: Number((base.x * z + panX.value).toFixed(2)),
    y: Number((base.y * z + panY.value).toFixed(2)),
    width: Number((base.width * z).toFixed(2)),
    height: Number((base.height * z).toFixed(2)),
  }
}

const renderedBoxes = computed<RenderedBox[]>(() => {
  const active = props.boxes.map((box) => {
    const style = resolveColor(box)
    return {
      box,
      rect: projectToScreen(box),
      color: style.color,
      textColor: style.textColor,
      label: `${box.class_name} ${formatConfidence(box.confidence)} [${box.provenance}]`,
      dashed: box.diff_status === 'removed',
    }
  })

  if (!props.highlightDiff || props.removedBaselineBoxes.length === 0) {
    return active
  }

  const removed = props.removedBaselineBoxes.map((box) => ({
    box: { ...box, diff_status: 'removed' as const },
    rect: projectToScreen(box),
    color: DIFF_COLORS.removed,
    textColor: '#09090b',
    label: `REMOVED: ${box.class_name} [${box.provenance}]`,
    dashed: true,
  }))

  return [...removed, ...active]
})

watch(
  () => props.imageUrl,
  () => {
    resetView()
  },
)

onMounted(() => {
  syncRenderedSize()
  window.addEventListener('keydown', onKeyDown)
  if (typeof ResizeObserver !== 'undefined' && imgRef.value) {
    resizeObserver = new ResizeObserver(() => {
      syncRenderedSize()
    })
    resizeObserver.observe(imgRef.value)
  }
})

onUnmounted(() => {
  window.removeEventListener('keydown', onKeyDown)
  resizeObserver?.disconnect()
  resizeObserver = null
})
</script>

<template>
  <div v-if="isFullscreen" class="fs-backdrop" @click="toggleFullscreen" />
  <div
    class="canvas-wrapper"
    :class="{ fullscreen: isFullscreen }"
    data-testid="annotation-canvas"
  >
    <div v-if="!compact" class="canvas-chrome">
      <div class="chrome-left">
        <span class="chrome-dot" />
        <strong v-if="title">{{ title }}</strong>
        <span class="mono chrome-meta">
          {{ effectiveNaturalWidth }}×{{ effectiveNaturalHeight }}px • {{ boxes.length }} box
        </span>
      </div>

      <div class="chrome-right">
        <div class="zoom-controls" role="group" aria-label="Điều khiển phóng to thu nhỏ">
          <button
            type="button"
            class="hud-btn icon-btn"
            title="Thu nhỏ"
            data-testid="zoom-out-btn"
            :disabled="zoom <= MIN_ZOOM"
            @click="zoomOut"
          >
            −
          </button>
          <button
            type="button"
            class="hud-btn mono zoom-readout"
            title="Đặt lại 100%"
            data-testid="zoom-level"
            @click="resetView"
          >
            {{ zoomPct }}%
          </button>
          <button
            type="button"
            class="hud-btn icon-btn"
            title="Phóng to"
            data-testid="zoom-in-btn"
            :disabled="zoom >= MAX_ZOOM"
            @click="zoomIn"
          >
            +
          </button>
          <button
            type="button"
            class="hud-btn"
            title="Vừa khung hình (100%)"
            data-testid="zoom-reset-btn"
            :disabled="!isZoomed"
            @click="resetView"
          >
            Fit
          </button>
        </div>

        <button
          type="button"
          class="hud-btn"
          :class="{ active: showLabels }"
          data-testid="toggle-labels-btn"
          @click="showLabels = !showLabels"
        >
          {{ showLabels ? 'Ẩn nhãn' : 'Hiện nhãn' }}
        </button>

        <button
          type="button"
          class="hud-btn"
          :class="{ active: isFullscreen }"
          data-testid="fullscreen-btn"
          @click="toggleFullscreen"
        >
          {{ isFullscreen ? 'Thu gọn (Esc)' : 'Toàn màn hình' }}
        </button>
      </div>
    </div>

    <div
      class="stage"
      :class="{
        pannable: !compact && zoom > 1,
        panning: isPanning,
      }"
      @wheel.prevent="onStageWheel"
      @mousedown="onStageMouseDown"
      @mousemove="onStageMouseMove"
      @mouseup="onStageMouseUp"
      @mouseleave="onStageMouseUp"
      @dblclick="onStageDoubleClick"
    >
      <div ref="stageRef" class="stage-frame">
        <div class="stage-transform" :style="compact ? undefined : transformStyle">
          <img
            ref="imgRef"
            :src="imageUrl"
            :alt="imageName"
            class="stage-image"
            draggable="false"
            @load="syncRenderedSize"
          />
        </div>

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
            @click.stop="handleBoxClick(item.box.id)"
          >
            <rect
              :x="item.rect.x"
              :y="item.rect.y"
              :width="item.rect.width"
              :height="item.rect.height"
              :stroke="item.color"
              :stroke-width="selectedBoxId === item.box.id ? 2.5 : 1.75"
              :stroke-dasharray="item.dashed ? '6 4' : undefined"
              :fill="item.color"
              :fill-opacity="selectedBoxId === item.box.id ? 0.22 : 0.07"
              rx="2"
            />
            <template v-if="showLabels">
              <rect
                :x="item.rect.x"
                :y="Math.max(0, item.rect.y - 19)"
                :width="Math.max(64, item.label.length * 6.4 + 10)"
                height="18"
                :fill="item.color"
                fill-opacity="0.95"
                rx="3"
              />
              <text
                :x="item.rect.x + 5"
                :y="Math.max(13, item.rect.y - 6)"
                :fill="item.textColor"
                font-size="11"
                font-family="'JetBrains Mono', monospace"
                font-weight="600"
              >
                {{ item.label }}
              </text>
            </template>
          </g>
        </svg>
      </div>
    </div>

    <div v-if="!compact" class="canvas-legend">
      <div class="legend-group">
        <template v-if="highlightDiff">
          <span class="legend-item"><i style="background: #22c55e" /> Added</span>
          <span class="legend-item"><i style="background: #fbbf24" /> Modified</span>
          <span class="legend-item"><i style="background: #38bdf8" /> Kept</span>
          <span class="legend-item"><i style="background: #f87171" /> Removed (v0)</span>
        </template>
        <template v-else>
          <span
            v-for="entry in classLegend"
            :key="entry.classId"
            class="legend-item"
            :data-testid="`class-legend-${entry.classId}`"
          >
            <i :style="{ background: entry.color }" />
            {{ entry.className }} ({{ entry.count }})
          </span>
          <span v-if="classLegend.length === 0" class="legend-hint">Chưa có box nào trên ảnh</span>
        </template>
      </div>
      <span class="legend-hint">Cuộn chuột để Zoom • Kéo ảnh khi phóng to • Nhấp đúp để Zoom/Fit</span>
    </div>
  </div>
</template>

<style scoped>
.fs-backdrop {
  position: fixed;
  inset: 0;
  z-index: 999;
  background: rgba(9, 9, 11, 0.72);
}

.canvas-wrapper {
  border: 1px solid var(--border);
  border-radius: var(--radius);
  background: #121215;
  overflow: hidden;
  box-shadow: var(--shadow-sm);
}

.canvas-wrapper.fullscreen {
  position: fixed;
  inset: 16px;
  z-index: 1000;
  display: flex;
  flex-direction: column;
  border-color: #3f3f46;
  box-shadow: 0 20px 50px rgba(0, 0, 0, 0.6);
}

.canvas-wrapper.fullscreen .stage {
  flex: 1;
  min-height: 0;
  display: flex;
  align-items: center;
  justify-content: center;
}

.canvas-wrapper.fullscreen .stage-frame {
  width: fit-content;
  max-width: 100%;
  margin: 0 auto;
}

.canvas-wrapper.fullscreen .stage-image {
  max-height: calc(100dvh - 140px);
  width: auto;
  max-width: 100%;
  height: auto;
}

.canvas-chrome {
  background: #18181b;
  color: #f4f4f5;
  padding: 8px 12px;
  font-size: 12px;
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
  border-bottom: 1px solid #27272a;
}

.chrome-left,
.chrome-right {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  min-width: 0;
}

.chrome-left strong {
  overflow-wrap: anywhere;
}

.zoom-controls {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  padding: 2px;
  border-radius: 6px;
  background: #121215;
  border: 1px solid #27272a;
}

.chrome-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: #34d399;
}

.chrome-meta {
  font-size: 11.5px;
  color: #a1a1aa;
}

.hud-btn {
  padding: 3px 9px;
  border-radius: 5px;
  border: 1px solid #3f3f46;
  background: #27272a;
  color: #e4e4e7;
  font-size: 11px;
  font-weight: 500;
}

.hud-btn.icon-btn {
  padding: 3px 8px;
  font-weight: 700;
  font-size: 13px;
  line-height: 1.1;
}

.hud-btn.zoom-readout {
  min-width: 48px;
  text-align: center;
  border-color: transparent;
  background: transparent;
}

.hud-btn:hover:not(:disabled) {
  background: #3f3f46;
  border-color: #52525b;
  color: #ffffff;
}

.hud-btn.active {
  background: #fafafa;
  border-color: #fafafa;
  color: #09090b;
}

.hud-btn.active:hover:not(:disabled) {
  background: #e4e4e7;
  color: #09090b;
}

.stage {
  position: relative;
  width: 100%;
  overflow: hidden;
  line-height: 0;
  background: #121215;
}

.stage.pannable {
  cursor: grab;
}

.stage.panning {
  cursor: grabbing;
}

.stage-frame {
  position: relative;
  width: 100%;
  overflow: hidden;
}

.stage-transform {
  width: 100%;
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
  transition: opacity 0.14s ease;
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
  background: #18181b;
  border-top: 1px solid #27272a;
  padding: 7px 12px;
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 10px;
  font-size: 11.5px;
  color: #d4d4d8;
}

.legend-group {
  display: flex;
  flex-wrap: wrap;
  gap: 14px;
}

.legend-hint {
  font-size: 11px;
  color: #71717a;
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

@media (max-width: 640px) {
  .canvas-wrapper.fullscreen {
    inset: 8px;
  }

  .canvas-wrapper.fullscreen .stage-image {
    max-height: calc(100dvh - 170px);
  }

  .canvas-chrome {
    padding: 7px 10px;
    gap: 6px;
  }

  .chrome-right {
    width: 100%;
    justify-content: space-between;
  }

  .hud-btn {
    padding: 3px 7px;
  }

  .canvas-legend {
    padding: 7px 10px;
    gap: 6px;
  }

  .legend-group {
    gap: 8px 10px;
  }
}
</style>
