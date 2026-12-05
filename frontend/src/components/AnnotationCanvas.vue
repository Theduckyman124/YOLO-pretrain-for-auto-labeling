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
  yolo_baseline: '#2563eb',
  sahi: '#7c3aed',
  dino: '#0891b2',
  cvat_import: '#059669',
  human: '#047857',
}

const DIFF_COLORS: Record<DiffStatus, string> = {
  kept: '#2563eb',
  added: '#16a34a',
  modified: '#d97706',
  removed: '#dc2626',
}

function resolveColor(box: BoxXYXY): string {
  if (props.highlightDiff && box.diff_status) {
    return DIFF_COLORS[box.diff_status]
  }
  return PROVENANCE_COLORS[box.provenance] ?? '#2563eb'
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
    <div v-if="title" class="canvas-title">
      <strong>{{ title }}</strong>
      <span class="mono muted">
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
            :stroke-width="selectedBoxId === item.box.id ? 3.5 : 2"
            :stroke-dasharray="item.dashed ? '6 4' : undefined"
            :fill="item.color"
            :fill-opacity="selectedBoxId === item.box.id ? 0.22 : 0.08"
          />
          <rect
            :x="item.rect.x"
            :y="Math.max(0, item.rect.y - 18)"
            :width="Math.min(activeWidth - item.rect.x, Math.max(84, item.label.length * 6.5))"
            height="18"
            :fill="item.color"
            rx="2"
          />
          <text
            :x="item.rect.x + 4"
            :y="Math.max(13, item.rect.y - 5)"
            fill="#ffffff"
            font-size="11"
            font-family="monospace"
            font-weight="600"
          >
            {{ item.label }}
          </text>
        </g>
      </svg>
    </div>
  </div>
</template>

<style scoped>
.canvas-wrapper {
  border: 1px solid var(--border);
  border-radius: var(--radius);
  background: #0f172a;
  overflow: hidden;
}

.canvas-title {
  background: var(--surface-muted);
  color: var(--text);
  padding: 6px 10px;
  font-size: 12px;
  display: flex;
  justify-content: space-between;
  border-bottom: 1px solid var(--border);
}

.stage {
  position: relative;
  width: 100%;
  line-height: 0;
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
}
</style>
