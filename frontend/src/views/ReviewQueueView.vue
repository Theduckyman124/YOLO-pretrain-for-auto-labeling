<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import {
  activeLearningApi,
  formatActiveLearningError,
  type FormattedApiError,
} from '@/api/activeLearning'
import { apiClient } from '@/api/client'
import BoxEditorToolbar, { type EditorMode } from '@/components/BoxEditorToolbar.vue'
import CocoImportExport from '@/components/CocoImportExport.vue'
import ReviewSubmitBar from '@/components/ReviewSubmitBar.vue'
import { BDD100K_CLASS_MAP } from '@/mocks/fixtures'
import type { ALQueueItemRead } from '@/types/activeLearning'
import type {
  AnnotationVersion,
  BoxXYXY,
  ClassMap,
  Dataset,
  ImageItem,
  ReviewEventResponse,
  RiskBucket,
} from '@/types/api'
import { getClassColor, getClassTextColor } from '@/utils/classColors'
import { formatConfidence, scaleBoxToDisplay } from '@/utils/geometry'

function createUuid(): string {
  if (typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function') {
    return crypto.randomUUID()
  }
  return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, (c) => {
    const r = (Math.random() * 16) | 0
    const v = c === 'x' ? r : (r & 0x3) | 0x8
    return v.toString(16)
  })
}

const route = useRoute()
const datasets = ref<Dataset[]>([])
const selectedDatasetId = ref('')
const queue = ref<ImageItem[]>([])
const statusFilter = ref<'ALL' | 'NEEDS_REVIEW' | 'PROVISIONAL' | 'VERIFIED'>('ALL')
const riskFilter = ref<'ALL' | RiskBucket>('ALL')

const activeImage = ref<ImageItem | null>(null)
const allVersions = ref<AnnotationVersion[]>([])
const baseVersion = ref<AnnotationVersion | null>(null)
const draftBoxes = ref<BoxXYXY[]>([])
const originalBoxesSnapshot = ref<string>('[]')

// v2 Active Learning round context & v0 immutable comparison overlay (T08 / T11)
const activeRoundId = ref<string>('')
const alRoundQueue = ref<ALQueueItemRead[]>([])
const showV0Overlay = ref(false)

const editorMode = ref<EditorMode>('select')
const activeClassId = ref<number>(2)
const selectedBoxId = ref<string | null>(null)
const reviewId = ref<string>(createUuid())

const submitting = ref(false)
const lastReviewResponse = ref<ReviewEventResponse | null>(null)
const errorMessage = ref<string | null>(null)
const reviewApiError = ref<FormattedApiError | null>(null)

const baselineV0 = computed<AnnotationVersion | null>(
  () =>
    allVersions.value.find((v) => v.version_type === 'baseline' || v.version_tag === 'v0') ?? null,
)

const activeAlContext = computed<ALQueueItemRead | null>(() => {
  if (!activeImage.value || alRoundQueue.value.length === 0) return null
  return alRoundQueue.value.find((q) => q.image_id === activeImage.value?.id) ?? null
})

// Interactive mouse drag state for drawing a new box on SVG + Zoom/Pan
const stageRef = ref<HTMLDivElement | null>(null)
const imgRef = ref<HTMLImageElement | null>(null)
const svgRef = ref<SVGSVGElement | null>(null)
const drawingOrigin = ref<{ x: number; y: number } | null>(null)
const drawingCurrent = ref<{ x: number; y: number } | null>(null)

const stageWidth = ref<number>(0)
const stageHeight = ref<number>(0)
let stageObserver: ResizeObserver | null = null

const editorZoom = ref<number>(1)
const editorPanX = ref<number>(0)
const editorPanY = ref<number>(0)
const isPanning = ref(false)
const panStart = ref<{ x: number; y: number; originX: number; originY: number } | null>(null)
const showEditorLabels = ref(true)

const editorWidth = computed(() => stageWidth.value || activeImage.value?.width || 1280)
const editorHeight = computed(() => stageHeight.value || activeImage.value?.height || 720)

const editorTransformStyle = computed(() => ({
  transform: `translate(${editorPanX.value}px, ${editorPanY.value}px) scale(${editorZoom.value})`,
  transformOrigin: '0 0',
}))

function syncStageSize(): void {
  const el = imgRef.value
  if (el && el.clientWidth > 0 && el.clientHeight > 0) {
    stageWidth.value = el.clientWidth
    stageHeight.value = el.clientHeight
  } else if (activeImage.value) {
    stageWidth.value = activeImage.value.width
    stageHeight.value = activeImage.value.height
  }
}

function projectEditorBox(box: { x1: number; y1: number; x2: number; y2: number }) {
  const img = activeImage.value
  if (!img) return { x: 0, y: 0, width: 0, height: 0 }
  const base = scaleBoxToDisplay(box, img.width, img.height, editorWidth.value, editorHeight.value)
  const z = editorZoom.value
  return {
    x: Number((base.x * z + editorPanX.value).toFixed(2)),
    y: Number((base.y * z + editorPanY.value).toFixed(2)),
    width: Number((base.width * z).toFixed(2)),
    height: Number((base.height * z).toFixed(2)),
  }
}

function clampEditorPan(nextX: number, nextY: number, z: number): { x: number; y: number } {
  if (z <= 1) return { x: 0, y: 0 }
  const w = stageRef.value?.clientWidth || editorWidth.value
  const h = stageRef.value?.clientHeight || editorHeight.value
  const minX = -Math.round(w * (z - 1))
  const minY = -Math.round(h * (z - 1))
  return {
    x: Math.max(minX, Math.min(0, Math.round(nextX))),
    y: Math.max(minY, Math.min(0, Math.round(nextY))),
  }
}

function applyEditorZoom(nextRaw: number, focalX: number, focalY: number): void {
  const next = Math.max(1, Math.min(6, Number(nextRaw.toFixed(2))))
  if (next === editorZoom.value) return
  if (next <= 1) {
    editorZoom.value = 1
    editorPanX.value = 0
    editorPanY.value = 0
    return
  }
  const ratio = next / editorZoom.value
  const rawX = focalX - (focalX - editorPanX.value) * ratio
  const rawY = focalY - (focalY - editorPanY.value) * ratio
  const clamped = clampEditorPan(rawX, rawY, next)
  editorPanX.value = clamped.x
  editorPanY.value = clamped.y
  editorZoom.value = next
}

function editorZoomCenter(factor: number): void {
  const el = stageRef.value
  const cx = el ? el.clientWidth / 2 : 400
  const cy = el ? el.clientHeight / 2 : 250
  applyEditorZoom(editorZoom.value * factor, cx, cy)
}

function resetEditorZoom(): void {
  editorZoom.value = 1
  editorPanX.value = 0
  editorPanY.value = 0
}

function onEditorWheel(event: WheelEvent): void {
  const el = stageRef.value
  if (!el) return
  const rect = el.getBoundingClientRect()
  const factor = event.deltaY < 0 ? 1.18 : 1 / 1.18
  applyEditorZoom(editorZoom.value * factor, event.clientX - rect.left, event.clientY - rect.top)
}

const activeClassMap = computed<ClassMap>(() => {
  const ds = datasets.value.find((d) => d.id === selectedDatasetId.value)
  return ds?.class_map ?? BDD100K_CLASS_MAP
})

const filteredQueue = computed(() => {
  return queue.value.filter((img) => {
    if (statusFilter.value === 'NEEDS_REVIEW' && img.state !== 'REVIEW_REQUIRED' && !img.audit_selected) {
      return false
    }
    if (statusFilter.value === 'PROVISIONAL' && img.label_status !== 'PROVISIONAL') {
      return false
    }
    if (statusFilter.value === 'VERIFIED' && img.label_status !== 'VERIFIED') {
      return false
    }
    if (riskFilter.value !== 'ALL' && img.risk_bucket !== riskFilter.value) {
      return false
    }
    return true
  })
})

const selectedBox = computed<BoxXYXY | null>(
  () => draftBoxes.value.find((b) => b.id === selectedBoxId.value) ?? null,
)

const orderedDraftBoxes = computed<BoxXYXY[]>(() => {
  if (!selectedBoxId.value) return draftBoxes.value
  const others: BoxXYXY[] = []
  let active: BoxXYXY | null = null
  for (const box of draftBoxes.value) {
    if (box.id === selectedBoxId.value) {
      active = box
    } else {
      others.push(box)
    }
  }
  return active ? [...others, active] : draftBoxes.value
})

const editorClassLegend = computed(() => {
  const map = new Map<number, { classId: number; className: string; color: string; count: number }>()
  for (const box of draftBoxes.value) {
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

const isDirty = computed(() => JSON.stringify(draftBoxes.value) !== originalBoxesSnapshot.value)

const MAX_HISTORY = 80
const undoStack = ref<string[]>([])
const redoStack = ref<string[]>([])
const canUndo = computed(() => undoStack.value.length > 0)
const canRedo = computed(() => redoStack.value.length > 0)

function clearHistory(): void {
  undoStack.value = []
  redoStack.value = []
}

function pushHistorySnapshot(snapshot?: string): void {
  const snap = snapshot ?? JSON.stringify(draftBoxes.value)
  if (undoStack.value[undoStack.value.length - 1] === snap) return
  const next = [...undoStack.value, snap]
  undoStack.value = next.length > MAX_HISTORY ? next.slice(next.length - MAX_HISTORY) : next
  redoStack.value = []
}

function restoreBoxesSnapshot(snapshot: string): void {
  dragAction.value = null
  drawingOrigin.value = null
  drawingCurrent.value = null
  isPanning.value = false
  panStart.value = null
  detachWindowDragListeners()
  const restored = JSON.parse(snapshot) as BoxXYXY[]
  draftBoxes.value = restored
  if (selectedBoxId.value && !restored.some((b) => b.id === selectedBoxId.value)) {
    selectedBoxId.value = null
  }
}

function handleUndo(): void {
  if (undoStack.value.length === 0) return
  const current = JSON.stringify(draftBoxes.value)
  const prev = undoStack.value[undoStack.value.length - 1]
  undoStack.value = undoStack.value.slice(0, -1)
  redoStack.value = [...redoStack.value, current]
  restoreBoxesSnapshot(prev)
}

function handleRedo(): void {
  if (redoStack.value.length === 0) return
  const current = JSON.stringify(draftBoxes.value)
  const next = redoStack.value[redoStack.value.length - 1]
  redoStack.value = redoStack.value.slice(0, -1)
  undoStack.value = [...undoStack.value, current]
  restoreBoxesSnapshot(next)
}

const previewDraftRect = computed(() => {
  if (!drawingOrigin.value || !drawingCurrent.value) return null
  const x1 = Math.min(drawingOrigin.value.x, drawingCurrent.value.x)
  const y1 = Math.min(drawingOrigin.value.y, drawingCurrent.value.y)
  const x2 = Math.max(drawingOrigin.value.x, drawingCurrent.value.x)
  const y2 = Math.max(drawingOrigin.value.y, drawingCurrent.value.y)
  return projectEditorBox({ x1, y1, x2, y2 })
})

const MIN_BOX_SIZE = 6

type ResizeHandleKey = 'nw' | 'n' | 'ne' | 'e' | 'se' | 's' | 'sw' | 'w'

interface BoxDragState {
  type: 'move' | 'resize'
  boxId: string
  handle?: ResizeHandleKey
  startPt: { x: number; y: number }
  initial: { x1: number; y1: number; x2: number; y2: number }
  beforeSnapshot: string
  moved: boolean
}

const dragAction = ref<BoxDragState | null>(null)

interface ResizeHandleSpec {
  key: ResizeHandleKey
  x: number
  y: number
  cursor: string
}

const selectedResizeHandles = computed<ResizeHandleSpec[]>(() => {
  if (editorMode.value !== 'select' || !selectedBox.value) return []
  const rect = projectEditorBox(selectedBox.value)
  const midX = rect.x + rect.width / 2
  const midY = rect.y + rect.height / 2
  const right = rect.x + rect.width
  const bottom = rect.y + rect.height
  return [
    { key: 'nw', x: rect.x, y: rect.y, cursor: 'nwse-resize' },
    { key: 'n', x: midX, y: rect.y, cursor: 'ns-resize' },
    { key: 'ne', x: right, y: rect.y, cursor: 'nesw-resize' },
    { key: 'e', x: right, y: midY, cursor: 'ew-resize' },
    { key: 'se', x: right, y: bottom, cursor: 'nwse-resize' },
    { key: 's', x: midX, y: bottom, cursor: 'ns-resize' },
    { key: 'sw', x: rect.x, y: bottom, cursor: 'nesw-resize' },
    { key: 'w', x: rect.x, y: midY, cursor: 'ew-resize' },
  ]
})

function pointerToImageCoords(
  event: MouseEvent,
  clamp = true,
): { x: number; y: number } | null {
  const svg = svgRef.value
  const img = activeImage.value
  if (!svg || !img) return null
  const rect = svg.getBoundingClientRect()
  if (rect.width <= 0 || rect.height <= 0) return null
  const dispX = (event.clientX - rect.left - editorPanX.value) / editorZoom.value
  const dispY = (event.clientY - rect.top - editorPanY.value) / editorZoom.value
  const x = Math.round((dispX / rect.width) * img.width)
  const y = Math.round((dispY / rect.height) * img.height)
  if (!clamp) {
    return { x, y }
  }
  return {
    x: Math.max(0, Math.min(img.width, x)),
    y: Math.max(0, Math.min(img.height, y)),
  }
}

function applyBoxDrag(pt: { x: number; y: number }): void {
  const action = dragAction.value
  const img = activeImage.value
  if (!action || !img) return

  const dx = pt.x - action.startPt.x
  const dy = pt.y - action.startPt.y
  if (dx === 0 && dy === 0 && !action.moved) return
  action.moved = true

  let { x1, y1, x2, y2 } = action.initial

  if (action.type === 'move') {
    const w = x2 - x1
    const h = y2 - y1
    const nextX1 = Math.max(0, Math.min(img.width - w, Math.round(x1 + dx)))
    const nextY1 = Math.max(0, Math.min(img.height - h, Math.round(y1 + dy)))
    x1 = nextX1
    y1 = nextY1
    x2 = nextX1 + w
    y2 = nextY1 + h
  } else if (action.type === 'resize' && action.handle) {
    const h = action.handle
    if (h.includes('w')) {
      x1 = Math.max(0, Math.min(x2 - MIN_BOX_SIZE, Math.round(action.initial.x1 + dx)))
    }
    if (h.includes('e')) {
      x2 = Math.min(img.width, Math.max(x1 + MIN_BOX_SIZE, Math.round(action.initial.x2 + dx)))
    }
    if (h.includes('n')) {
      y1 = Math.max(0, Math.min(y2 - MIN_BOX_SIZE, Math.round(action.initial.y1 + dy)))
    }
    if (h.includes('s')) {
      y2 = Math.min(img.height, Math.max(y1 + MIN_BOX_SIZE, Math.round(action.initial.y2 + dy)))
    }
  }

  draftBoxes.value = draftBoxes.value.map((b) =>
    b.id === action.boxId
      ? {
          ...b,
          x1,
          y1,
          x2,
          y2,
          provenance: 'human',
          diff_status: b.diff_status === 'added' ? 'added' : 'modified',
        }
      : b,
  )
}

function attachWindowDragListeners(): void {
  window.addEventListener('mousemove', onWindowMouseMove)
  window.addEventListener('mouseup', onWindowMouseUp)
}

function detachWindowDragListeners(): void {
  window.removeEventListener('mousemove', onWindowMouseMove)
  window.removeEventListener('mouseup', onWindowMouseUp)
}

function handlePointerMove(event: MouseEvent): void {
  if (dragAction.value) {
    const pt = pointerToImageCoords(event, false)
    if (pt) {
      applyBoxDrag(pt)
    }
    return
  }
  if (isPanning.value && panStart.value) {
    const clamped = clampEditorPan(
      panStart.value.originX + (event.clientX - panStart.value.x),
      panStart.value.originY + (event.clientY - panStart.value.y),
      editorZoom.value,
    )
    editorPanX.value = clamped.x
    editorPanY.value = clamped.y
    return
  }
  if (!drawingOrigin.value) return
  const pt = pointerToImageCoords(event, true)
  if (pt) {
    drawingCurrent.value = pt
  }
}

function finishPointerInteraction(): void {
  if (dragAction.value) {
    const finished = dragAction.value
    dragAction.value = null
    detachWindowDragListeners()
    if (finished.moved) {
      pushHistorySnapshot(finished.beforeSnapshot)
    }
    return
  }
  if (isPanning.value) {
    isPanning.value = false
    panStart.value = null
    detachWindowDragListeners()
    return
  }
  if (!drawingOrigin.value || !drawingCurrent.value) {
    detachWindowDragListeners()
    return
  }
  const x1 = Math.min(drawingOrigin.value.x, drawingCurrent.value.x)
  const y1 = Math.min(drawingOrigin.value.y, drawingCurrent.value.y)
  const x2 = Math.max(drawingOrigin.value.x, drawingCurrent.value.x)
  const y2 = Math.max(drawingOrigin.value.y, drawingCurrent.value.y)
  drawingOrigin.value = null
  drawingCurrent.value = null
  detachWindowDragListeners()

  if (x2 - x1 < 8 || y2 - y1 < 8) return
  pushHistorySnapshot()
  const className = activeClassMap.value[String(activeClassId.value)] ?? `class_${activeClassId.value}`
  const created: BoxXYXY = {
    id: `human-${Date.now()}`,
    x1,
    y1,
    x2,
    y2,
    class_id: activeClassId.value,
    class_name: className,
    confidence: null,
    provenance: 'human',
    diff_status: 'added',
  }
  draftBoxes.value = [...draftBoxes.value, created]
  selectedBoxId.value = created.id
}

function onWindowMouseMove(event: MouseEvent): void {
  handlePointerMove(event)
}

function onWindowMouseUp(): void {
  finishPointerInteraction()
}

function onBoxMouseDown(event: MouseEvent, box: BoxXYXY): void {
  if (editorMode.value !== 'select' || event.button !== 0) return
  selectedBoxId.value = box.id
  const pt = pointerToImageCoords(event, false)
  if (!pt) return
  dragAction.value = {
    type: 'move',
    boxId: box.id,
    startPt: pt,
    initial: { x1: box.x1, y1: box.y1, x2: box.x2, y2: box.y2 },
    beforeSnapshot: JSON.stringify(draftBoxes.value),
    moved: false,
  }
  attachWindowDragListeners()
}

function onResizeHandleMouseDown(event: MouseEvent, handle: ResizeHandleKey): void {
  if (editorMode.value !== 'select' || event.button !== 0 || !selectedBox.value) return
  const pt = pointerToImageCoords(event, false)
  if (!pt) return
  const box = selectedBox.value
  dragAction.value = {
    type: 'resize',
    boxId: box.id,
    handle,
    startPt: pt,
    initial: { x1: box.x1, y1: box.y1, x2: box.x2, y2: box.y2 },
    beforeSnapshot: JSON.stringify(draftBoxes.value),
    moved: false,
  }
  attachWindowDragListeners()
}

function onSvgMouseDown(event: MouseEvent): void {
  if (editorMode.value === 'draw') {
    const pt = pointerToImageCoords(event, true)
    if (!pt) return
    drawingOrigin.value = pt
    drawingCurrent.value = pt
    attachWindowDragListeners()
    return
  }
  // Clicked empty background in select mode -> deselect box, and pan if zoomed in
  selectedBoxId.value = null
  if (event.button === 0 && editorZoom.value > 1) {
    isPanning.value = true
    panStart.value = {
      x: event.clientX,
      y: event.clientY,
      originX: editorPanX.value,
      originY: editorPanY.value,
    }
    attachWindowDragListeners()
  }
}

function onSvgMouseMove(event: MouseEvent): void {
  handlePointerMove(event)
}

function onSvgMouseUp(): void {
  finishPointerInteraction()
}

function findBoxAtPointer(event: MouseEvent): BoxXYXY | null {
  const svg = svgRef.value
  if (!svg || draftBoxes.value.length === 0) return null
  const rect = svg.getBoundingClientRect()
  if (rect.width <= 0 || rect.height <= 0) return null

  const sx = ((event.clientX - rect.left) / rect.width) * editorWidth.value
  const sy = ((event.clientY - rect.top) / rect.height) * editorHeight.value
  const pad = 6

  interface HitCandidate {
    box: BoxXYXY
    exact: boolean
    area: number
    order: number
  }

  const hits: HitCandidate[] = []
  orderedDraftBoxes.value.forEach((box, idx) => {
    const b = projectEditorBox(box)
    const inExactBody = sx >= b.x && sx <= b.x + b.width && sy >= b.y && sy <= b.y + b.height
    const labelText = `${box.class_name} ${formatConfidence(box.confidence)}`
    const labelW = Math.max(58, labelText.length * 6.5 + 10)
    const labelY = Math.max(0, b.y - 19)
    const inLabel =
      showEditorLabels.value &&
      sx >= b.x &&
      sx <= b.x + labelW &&
      sy >= labelY &&
      sy <= labelY + 18
    const inPaddedBody =
      sx >= b.x - pad &&
      sx <= b.x + b.width + pad &&
      sy >= b.y - pad &&
      sy <= b.y + b.height + pad

    if (inExactBody || inLabel || inPaddedBody) {
      hits.push({
        box,
        exact: inExactBody || inLabel,
        area: Math.max(1, b.width * b.height),
        order: idx,
      })
    }
  })

  if (hits.length === 0) return null
  hits.sort((a, b) => {
    if (a.exact !== b.exact) return a.exact ? -1 : 1
    if (a.area !== b.area) return a.area - b.area
    return b.order - a.order
  })
  return hits[0].box
}

function activateBoxForEdit(boxId: string): void {
  dragAction.value = null
  drawingOrigin.value = null
  drawingCurrent.value = null
  isPanning.value = false
  panStart.value = null
  detachWindowDragListeners()
  editorMode.value = 'select'
  selectedBoxId.value = boxId
}

function onSvgDoubleClick(event: MouseEvent): void {
  const hit = findBoxAtPointer(event)
  if (!hit) return
  activateBoxForEdit(hit.id)
}

function onBoxDoubleClick(event: MouseEvent, box: BoxXYXY): void {
  const hit = findBoxAtPointer(event)
  activateBoxForEdit(hit?.id ?? box.id)
}

function onEditorKeyDown(event: KeyboardEvent): void {
  const target = event.target as HTMLElement | null
  if (
    target &&
    (target.tagName === 'INPUT' ||
      target.tagName === 'TEXTAREA' ||
      target.tagName === 'SELECT' ||
      target.isContentEditable)
  ) {
    return
  }

  if ((event.ctrlKey || event.metaKey) && !event.altKey && activeImage.value) {
    const keyLower = event.key.toLowerCase()
    if (keyLower === 'z' && !event.shiftKey) {
      event.preventDefault()
      handleUndo()
      return
    }
    if ((keyLower === 'y' && !event.shiftKey) || (keyLower === 'z' && event.shiftKey)) {
      event.preventDefault()
      handleRedo()
      return
    }
  }

  if (event.key === 'Escape') {
    if (dragAction.value) {
      const action = dragAction.value
      draftBoxes.value = JSON.parse(action.beforeSnapshot) as BoxXYXY[]
      dragAction.value = null
      detachWindowDragListeners()
      return
    }
    if (drawingOrigin.value || isPanning.value) {
      drawingOrigin.value = null
      drawingCurrent.value = null
      isPanning.value = false
      panStart.value = null
      detachWindowDragListeners()
      return
    }
    if (editorMode.value === 'draw') {
      editorMode.value = 'select'
      return
    }
    selectedBoxId.value = null
    return
  }

  if (!selectedBox.value || !activeImage.value) return

  if (event.key === 'Delete' || event.key === 'Backspace') {
    event.preventDefault()
    handleDeleteBox(selectedBox.value.id)
    return
  }

  const step = event.shiftKey ? 5 : 1
  let dx = 0
  let dy = 0
  if (event.key === 'ArrowLeft') dx = -step
  else if (event.key === 'ArrowRight') dx = step
  else if (event.key === 'ArrowUp') dy = -step
  else if (event.key === 'ArrowDown') dy = step
  else return

  event.preventDefault()
  const box = selectedBox.value
  const img = activeImage.value
  const w = box.x2 - box.x1
  const h = box.y2 - box.y1
  const nextX1 = Math.max(0, Math.min(img.width - w, Math.round(box.x1 + dx)))
  const nextY1 = Math.max(0, Math.min(img.height - h, Math.round(box.y1 + dy)))
  handleUpdateBox({
    ...box,
    x1: nextX1,
    y1: nextY1,
    x2: nextX1 + w,
    y2: nextY1 + h,
    provenance: 'human',
    diff_status: box.diff_status === 'added' ? 'added' : 'modified',
  })
}

function handleUpdateBox(updated: BoxXYXY): void {
  pushHistorySnapshot()
  draftBoxes.value = draftBoxes.value.map((b) => (b.id === updated.id ? updated : b))
}

function formatHudCoord(value: number): number {
  return Math.round(value * 10) / 10
}

function onSelectedBoxClassChange(event: Event): void {
  if (!selectedBox.value) return
  const nextId = Number((event.target as HTMLSelectElement).value)
  const nextName = activeClassMap.value[String(nextId)] ?? `class_${nextId}`
  handleUpdateBox({
    ...selectedBox.value,
    class_id: nextId,
    class_name: nextName,
    provenance: 'human',
    diff_status: selectedBox.value.diff_status === 'added' ? 'added' : 'modified',
  })
}

function onSelectedBoxCoordChange(field: 'x1' | 'y1' | 'x2' | 'y2', event: Event): void {
  if (!selectedBox.value) return
  const val = Number((event.target as HTMLInputElement).value)
  if (Number.isNaN(val)) return
  handleUpdateBox({
    ...selectedBox.value,
    [field]: val,
    provenance: 'human',
    diff_status: selectedBox.value.diff_status === 'added' ? 'added' : 'modified',
  })
}

function handleDeleteBox(boxId: string): void {
  if (!draftBoxes.value.some((b) => b.id === boxId)) return
  pushHistorySnapshot()
  draftBoxes.value = draftBoxes.value.filter((b) => b.id !== boxId)
  if (selectedBoxId.value === boxId) {
    selectedBoxId.value = null
  }
}

function handleResetBoxes(): void {
  if (isDirty.value) {
    pushHistorySnapshot()
  }
  draftBoxes.value = JSON.parse(originalBoxesSnapshot.value) as BoxXYXY[]
  selectedBoxId.value = null
}

async function loadAlRoundContext(roundId: string): Promise<void> {
  if (!roundId) {
    alRoundQueue.value = []
    return
  }
  try {
    alRoundQueue.value = await activeLearningApi.getRoundQueue(roundId)
  } catch {
    alRoundQueue.value = []
  }
}

async function selectImage(imageId: string): Promise<void> {
  errorMessage.value = null
  reviewApiError.value = null
  lastReviewResponse.value = null
  selectedBoxId.value = null
  reviewId.value = createUuid()
  resetEditorZoom()
  try {
    const res = await apiClient.getImageAnnotations(imageId)
    activeImage.value = res.image
    allVersions.value = res.versions
    const latest = res.versions[res.versions.length - 1] ?? null
    baseVersion.value = latest
    draftBoxes.value = latest ? (JSON.parse(JSON.stringify(latest.boxes)) as BoxXYXY[]) : []
    originalBoxesSnapshot.value = JSON.stringify(draftBoxes.value)
    clearHistory()
  } catch (err) {
    reviewApiError.value = formatActiveLearningError(err, 'Không thể tải ảnh để review.')
    errorMessage.value = reviewApiError.value.message
  }
}

function loadVersionIntoDraft(version: AnnotationVersion): void {
  // Always keep reviewed_version_id locked to latest version to honor Backend optimistic concurrency,
  // while letting the reviewer inspect/copy boxes from v0/candidate without mutating v0.
  pushHistorySnapshot()
  draftBoxes.value = JSON.parse(JSON.stringify(version.boxes)) as BoxXYXY[]
  selectedBoxId.value = null
}

async function loadQueue(datasetId: string, preferredImageId?: string): Promise<void> {
  if (!datasetId) return
  errorMessage.value = null
  reviewApiError.value = null
  try {
    const items = await apiClient.listReviewQueue(datasetId)
    queue.value = items
    if (preferredImageId) {
      // Directly open requested image even if it is an AL audit (PASS) image not in v1 NEEDS_REVIEW filter
      await selectImage(preferredImageId)
      if (activeImage.value && !items.some((i) => i.id === activeImage.value?.id)) {
        queue.value = [activeImage.value, ...items]
      }
      return
    }
    if (items.length > 0) {
      const preferred =
        activeImage.value && items.some((i) => i.id === activeImage.value?.id)
          ? activeImage.value.id
          : items[0].id
      await selectImage(preferred)
    } else {
      activeImage.value = null
      allVersions.value = []
      baseVersion.value = null
      draftBoxes.value = []
      clearHistory()
    }
  } catch (err) {
    reviewApiError.value = formatActiveLearningError(err, 'Không thể tải hàng đợi review.')
    errorMessage.value = reviewApiError.value.message
  }
}

async function handleSubmitReview(payload: {
  complete: boolean
  reviewer: string
  notes: string
}): Promise<void> {
  if (!activeImage.value || !baseVersion.value) return
  submitting.value = true
  errorMessage.value = null
  reviewApiError.value = null
  try {
    const res = await apiClient.submitReview(activeImage.value.id, {
      review_id: reviewId.value,
      idempotency_key: reviewId.value,
      base_version_id: baseVersion.value.id,
      reviewed_version_id: baseVersion.value.id,
      round_id: activeRoundId.value || null,
      boxes: draftBoxes.value,
      complete: payload.complete,
      source: 'web_ui',
      reviewer: payload.reviewer,
      notes: payload.notes || undefined,
    })
    lastReviewResponse.value = res
    // Refresh authoritative status from backend (never force VERIFIED on client!)
    const updatedQueue = await apiClient.listReviewQueue(selectedDatasetId.value)
    const refreshed = await apiClient.getImageAnnotations(activeImage.value.id)
    activeImage.value = refreshed.image
    allVersions.value = refreshed.versions
    const latest = refreshed.versions[refreshed.versions.length - 1] ?? null
    baseVersion.value = latest
    originalBoxesSnapshot.value = JSON.stringify(draftBoxes.value)
    queue.value = updatedQueue.some((i) => i.id === refreshed.image.id)
      ? updatedQueue
      : [refreshed.image, ...updatedQueue]
    if (activeRoundId.value) {
      await loadAlRoundContext(activeRoundId.value)
    }
  } catch (err) {
    reviewApiError.value = formatActiveLearningError(err, 'Gửi review thất bại.')
    errorMessage.value = reviewApiError.value.message
  } finally {
    submitting.value = false
  }
}

async function handleReloadLatestVersion(): Promise<void> {
  if (!activeImage.value) return
  await selectImage(activeImage.value.id)
  if (activeRoundId.value) {
    await loadAlRoundContext(activeRoundId.value)
  }
}

async function handleCvatImported(): Promise<void> {
  await loadQueue(selectedDatasetId.value, activeImage.value?.id)
  if (activeRoundId.value) {
    await loadAlRoundContext(activeRoundId.value)
  }
}

async function init(): Promise<void> {
  try {
    const list = await apiClient.listDatasets()
    datasets.value = list
    const qDataset = typeof route.query.dataset_id === 'string' ? route.query.dataset_id : ''
    const qImage = typeof route.query.image_id === 'string' ? route.query.image_id : ''
    const qRound = typeof route.query.round_id === 'string' ? route.query.round_id : ''
    activeRoundId.value = qRound
    if (qRound) {
      await loadAlRoundContext(qRound)
    }
    if (qDataset && list.some((d) => d.id === qDataset)) {
      selectedDatasetId.value = qDataset
      await loadQueue(qDataset, qImage || undefined)
    } else if (list.length > 0) {
      selectedDatasetId.value = list[0].id
      await loadQueue(list[0].id, qImage || undefined)
    }
  } catch (err) {
    reviewApiError.value = formatActiveLearningError(err, 'Không thể tải danh sách batch.')
    errorMessage.value = reviewApiError.value.message
  }
}

watch(selectedDatasetId, (next, prev) => {
  if (next && prev && next !== prev) {
    void loadQueue(next)
  }
})

watch(imgRef, (el) => {
  stageObserver?.disconnect()
  stageObserver = null
  if (el && typeof ResizeObserver !== 'undefined') {
    stageObserver = new ResizeObserver(() => syncStageSize())
    stageObserver.observe(el)
    syncStageSize()
  }
})

onMounted(() => {
  void init()
  window.addEventListener('keydown', onEditorKeyDown)
})

onUnmounted(() => {
  stageObserver?.disconnect()
  stageObserver = null
  detachWindowDragListeners()
  window.removeEventListener('keydown', onEditorKeyDown)
})
</script>

<template>
  <div data-testid="review-queue-view">
    <header class="page-header">
      <div>
        <h1>Review &amp; CVAT Correction</h1>
        <p>Xuất nhãn COCO 1.0 sang CVAT rồi import ngược lại, hoặc sửa bounding box trực tiếp để xác nhận <code>VERIFIED</code>.</p>
      </div>
      <div class="page-actions">
        <div class="field review-dataset-field">
          <label for="review-dataset-select">Batch ảnh</label>
          <select id="review-dataset-select" v-model="selectedDatasetId">
            <option v-for="ds in datasets" :key="ds.id" :value="ds.id">
              {{ ds.name }} ({{ ds.valid_image_count }} ảnh)
            </option>
          </select>
        </div>
      </div>
    </header>

    <CocoImportExport
      :dataset-id="selectedDatasetId"
      :round-id="activeRoundId || null"
      @imported="handleCvatImported"
    />

    <div class="review-layout">
      <aside class="card queue-col" style="margin-bottom: 0">
        <h3 style="margin-bottom: 10px">Hàng đợi kiểm duyệt ({{ filteredQueue.length }})</h3>

        <div class="queue-filters">
          <select v-model="statusFilter" aria-label="Lọc trạng thái duyệt">
            <option value="ALL">Tất cả trạng thái</option>
            <option value="NEEDS_REVIEW">Cần duyệt / Audit</option>
            <option value="PROVISIONAL">PROVISIONAL</option>
            <option value="VERIFIED">VERIFIED</option>
          </select>
          <select v-model="riskFilter" aria-label="Lọc Risk Bucket">
            <option value="ALL">Mọi Risk Bucket</option>
            <option value="SMALL_DENSE">SMALL_DENSE</option>
            <option value="MISSING_SUSPECTED">MISSING_SUSPECTED</option>
            <option value="AMBIGUOUS">AMBIGUOUS</option>
            <option value="LOW_RISK">LOW_RISK</option>
          </select>
        </div>

        <div v-if="filteredQueue.length === 0" class="queue-empty">
          Chưa có ảnh nào trong hàng đợi.
        </div>

        <div v-else class="queue-list">
          <button
            v-for="img in filteredQueue"
            :key="img.id"
            type="button"
            class="queue-item"
            :class="{ active: activeImage?.id === img.id }"
            :data-testid="`queue-item-${img.id}`"
            @click="selectImage(img.id)"
          >
            <div class="queue-item-top">
              <span class="mono queue-name">{{ img.file_name }}</span>
              <span
                class="badge"
                :class="img.label_status === 'VERIFIED' ? 'badge-verified' : 'badge-provisional'"
              >
                {{ img.label_status }}
              </span>
            </div>
            <div class="queue-item-sub">
              <span class="badge" :class="`badge-risk-${img.risk_bucket}`">{{ img.risk_bucket }}</span>
              <span
                v-if="img.quality_status"
                class="badge"
                :class="
                  img.quality_status === 'PASS'
                    ? 'badge-verified'
                    : img.quality_status === 'FAIL'
                      ? 'badge-danger'
                      : 'badge-provisional'
                "
              >
                {{ img.quality_status }}
              </span>
              <span class="mono muted">{{ img.latest_version_tag }}</span>
            </div>
          </button>
        </div>
      </aside>

      <div v-if="activeImage" class="editor-col">
        <section
          v-if="activeAlContext"
          class="card al-context-card"
          style="margin-bottom: 0"
          data-testid="al-review-context"
        >
          <div class="al-context-top">
            <div style="display: flex; align-items: center; gap: 8px; flex-wrap: wrap">
              <span class="badge badge-info mono">AL Round {{ activeAlContext.round_id.slice(0, 8) }}</span>
              <span
                class="badge"
                :class="activeAlContext.selection_source === 'top_risk' ? 'badge-danger' : 'badge-info'"
              >
                {{ activeAlContext.selection_source === 'top_risk' ? 'top_risk (Ưu tiên)' : 'audit (Ngẫu nhiên)' }}
              </span>
              <span class="badge badge-neutral mono">
                Điểm xếp hạng: {{ activeAlContext.score.toFixed(1) }}/100 ({{ activeAlContext.score_type }} — không phải xác suất)
              </span>
              <span class="badge badge-provisional">{{ activeAlContext.review_status }}</span>
            </div>
            <RouterLink
              :to="{ path: '/al/queue', query: { dataset_id: selectedDatasetId, round_id: activeAlContext.round_id } }"
              class="btn btn-sm"
            >
              ← Về hàng đợi vòng AL
            </RouterLink>
          </div>
          <div class="al-context-meta">
            <span>
              <strong>Lý do Critic:</strong>
              {{ activeAlContext.reasons.length > 0 ? activeAlContext.reasons.join(' • ') : '—' }}
            </span>
            <span v-if="activeAlContext.missing_signals.length > 0" class="badge badge-provisional">
              Thiếu tín hiệu: {{ activeAlContext.missing_signals.join(', ') }}
            </span>
          </div>
        </section>

        <section
          v-if="allVersions.length > 0"
          class="card version-strip"
          style="margin-bottom: 0; padding: 10px 14px"
          data-testid="review-version-strip"
        >
          <div class="version-strip-row">
            <span class="muted" style="font-size: 12px; font-weight: 500">Đối chiếu phiên bản:</span>
            <div class="version-pills">
              <span
                v-for="ver in allVersions"
                :key="ver.id"
                class="version-chip"
                :class="{ current: baseVersion?.id === ver.id }"
                :data-testid="`version-chip-${ver.version_tag}`"
              >
                <strong class="mono">{{ ver.version_tag }}</strong>
                <span
                  class="badge"
                  :class="ver.label_status === 'VERIFIED' ? 'badge-verified' : 'badge-provisional'"
                >
                  {{ ver.label_status }}
                </span>
                <span v-if="ver.version_type === 'baseline'" class="muted" style="font-size: 11px">
                  bất biến
                </span>
                <span class="mono muted" style="font-size: 11px">({{ ver.boxes.length }} box)</span>
                <button
                  v-if="ver.id !== baseVersion?.id"
                  type="button"
                  class="btn btn-sm"
                  style="padding: 1px 6px; font-size: 11px"
                  @click="loadVersionIntoDraft(ver)"
                >
                  Nạp box
                </button>
              </span>
            </div>

            <button
              v-if="baselineV0"
              type="button"
              class="btn btn-sm"
              :class="{ 'btn-primary': showV0Overlay }"
              data-testid="toggle-v0-overlay-btn"
              @click="showV0Overlay = !showV0Overlay"
            >
              {{ showV0Overlay ? 'Đang phủ v0 gốc (nét đứt)' : 'Đối chiếu lớp phủ v0' }}
            </button>
          </div>
        </section>

        <BoxEditorToolbar
          v-model:mode="editorMode"
          v-model:active-class-id="activeClassId"
          :class-map="activeClassMap"
          :box-count="draftBoxes.length"
          :dirty="isDirty"
          :can-undo="canUndo"
          :can-redo="canRedo"
          :undo-count="undoStack.length"
          :redo-count="redoStack.length"
          @reset-boxes="handleResetBoxes"
          @undo="handleUndo"
          @redo="handleRedo"
        />

        <div class="canvas-shell">
          <div class="canvas-top">
            <div class="canvas-top-meta">
              <span class="mono canvas-filename" :title="activeImage.file_name">
                {{ activeImage.file_name }}
              </span>
              <span
                class="badge"
                :class="activeImage.label_status === 'VERIFIED' ? 'badge-verified' : 'badge-provisional'"
                data-testid="review-image-status"
              >
                {{ activeImage.label_status }}
              </span>
            </div>

            <div
              v-if="selectedBox"
              class="hud-box-editor"
              data-testid="selected-box-editor"
              :title="`Box ID: ${selectedBox.id}`"
            >
              <i
                class="hud-class-dot"
                :style="{ background: getClassColor(selectedBox.class_id) }"
              />
              <select
                aria-label="Đổi lớp box đang chọn"
                class="hud-select"
                :value="selectedBox.class_id"
                @change="onSelectedBoxClassChange"
              >
                <option v-for="(label, cid) in activeClassMap" :key="cid" :value="Number(cid)">
                  #{{ cid }} {{ label }}
                </option>
              </select>

              <label class="hud-coord">
                <span>x1</span>
                <input
                  type="number"
                  step="any"
                  :value="formatHudCoord(selectedBox.x1)"
                  @change="onSelectedBoxCoordChange('x1', $event)"
                />
              </label>
              <label class="hud-coord">
                <span>y1</span>
                <input
                  type="number"
                  step="any"
                  :value="formatHudCoord(selectedBox.y1)"
                  @change="onSelectedBoxCoordChange('y1', $event)"
                />
              </label>
              <label class="hud-coord">
                <span>x2</span>
                <input
                  type="number"
                  step="any"
                  :value="formatHudCoord(selectedBox.x2)"
                  @change="onSelectedBoxCoordChange('x2', $event)"
                />
              </label>
              <label class="hud-coord">
                <span>y2</span>
                <input
                  type="number"
                  step="any"
                  :value="formatHudCoord(selectedBox.y2)"
                  @change="onSelectedBoxCoordChange('y2', $event)"
                />
              </label>

              <button
                type="button"
                class="hud-btn hud-btn-danger"
                data-testid="delete-box-btn"
                title="Xóa box đang chọn (Del)"
                @click="handleDeleteBox(selectedBox.id)"
              >
                Xóa
              </button>
            </div>

            <div class="editor-hud-controls">
              <div class="zoom-group" role="group" aria-label="Phóng to thu nhỏ trình chỉnh sửa">
                <button
                  type="button"
                  class="hud-btn"
                  title="Thu nhỏ"
                  :disabled="editorZoom <= 1"
                  @click="editorZoomCenter(0.8)"
                >
                  −
                </button>
                <button
                  type="button"
                  class="hud-btn mono"
                  title="Đặt lại 100%"
                  @click="resetEditorZoom"
                >
                  {{ Math.round(editorZoom * 100) }}%
                </button>
                <button
                  type="button"
                  class="hud-btn"
                  title="Phóng to"
                  :disabled="editorZoom >= 6"
                  @click="editorZoomCenter(1.25)"
                >
                  +
                </button>
                <button
                  type="button"
                  class="hud-btn"
                  :disabled="editorZoom === 1 && editorPanX === 0 && editorPanY === 0"
                  @click="resetEditorZoom"
                >
                  Fit
                </button>
              </div>
              <button
                type="button"
                class="hud-btn"
                :class="{ active: showEditorLabels }"
                @click="showEditorLabels = !showEditorLabels"
              >
                {{ showEditorLabels ? 'Ẩn nhãn' : 'Hiện nhãn' }}
              </button>
            </div>
          </div>

          <div
            ref="stageRef"
            class="editor-stage"
            :class="{
              'cursor-crosshair': editorMode === 'draw',
              'cursor-grab': editorMode !== 'draw' && editorZoom > 1 && !isPanning,
              'cursor-grabbing': isPanning,
            }"
            @wheel.prevent="onEditorWheel"
          >
            <div class="editor-transform" :style="editorTransformStyle">
              <img
                ref="imgRef"
                :src="activeImage.image_url"
                :alt="activeImage.file_name"
                class="stage-img"
                draggable="false"
                @load="syncStageSize"
              />
            </div>

            <svg
              ref="svgRef"
              class="stage-svg"
              :viewBox="`0 0 ${editorWidth} ${editorHeight}`"
              :width="editorWidth"
              :height="editorHeight"
              @mousedown="onSvgMouseDown"
              @mousemove="onSvgMouseMove"
              @mouseup="onSvgMouseUp"
              @dblclick="onSvgDoubleClick"
            >
              <g
                v-for="box in orderedDraftBoxes"
                :key="box.id"
                :data-testid="`editor-box-${box.id}`"
                :style="{
                  cursor: editorMode === 'select' ? 'move' : 'crosshair',
                  pointerEvents: editorMode === 'draw' ? 'none' : 'auto',
                }"
                @mousedown.stop.prevent="onBoxMouseDown($event, box)"
                @click.stop="selectedBoxId = box.id"
                @dblclick.stop="onBoxDoubleClick($event, box)"
              >
                <rect
                  :x="projectEditorBox(box).x"
                  :y="projectEditorBox(box).y"
                  :width="projectEditorBox(box).width"
                  :height="projectEditorBox(box).height"
                  :stroke="getClassColor(box.class_id)"
                  :stroke-width="selectedBoxId === box.id ? 2.75 : 1.75"
                  :fill="getClassColor(box.class_id)"
                  :fill-opacity="selectedBoxId === box.id ? 0.24 : 0.08"
                  rx="2"
                />
                <template v-if="showEditorLabels">
                  <rect
                    :x="projectEditorBox(box).x"
                    :y="Math.max(0, projectEditorBox(box).y - 19)"
                    :width="Math.max(58, (`${box.class_name} ${formatConfidence(box.confidence)}`).length * 6.5 + 10)"
                    height="18"
                    :fill="getClassColor(box.class_id)"
                    fill-opacity="0.95"
                    rx="3"
                  />
                  <text
                    :x="projectEditorBox(box).x + 5"
                    :y="Math.max(13, projectEditorBox(box).y - 6)"
                    :fill="getClassTextColor(box.class_id)"
                    font-size="11"
                    font-family="'JetBrains Mono', monospace"
                    font-weight="600"
                  >
                    {{ box.class_name }} {{ formatConfidence(box.confidence) }}
                  </text>
                </template>
              </g>

              <template v-if="showV0Overlay && baselineV0">
                <rect
                  v-for="v0Box in baselineV0.boxes"
                  :key="`v0-ref-${v0Box.id}`"
                  :data-testid="`v0-overlay-box-${v0Box.id}`"
                  :x="projectEditorBox(v0Box).x"
                  :y="projectEditorBox(v0Box).y"
                  :width="projectEditorBox(v0Box).width"
                  :height="projectEditorBox(v0Box).height"
                  stroke="#f59e0b"
                  stroke-width="1.8"
                  stroke-dasharray="5 3"
                  fill="none"
                  pointer-events="none"
                />
              </template>

              <template v-if="selectedResizeHandles.length > 0">
                <rect
                  v-for="handle in selectedResizeHandles"
                  :key="`handle-${handle.key}`"
                  :data-testid="`resize-handle-${handle.key}`"
                  :x="handle.x - 5"
                  :y="handle.y - 5"
                  width="10"
                  height="10"
                  rx="1.5"
                  fill="#ffffff"
                  stroke="#09090b"
                  stroke-width="1.5"
                  :style="{ cursor: handle.cursor }"
                  @mousedown.stop.prevent="onResizeHandleMouseDown($event, handle.key)"
                />
              </template>

              <rect
                v-if="previewDraftRect"
                :x="previewDraftRect.x"
                :y="previewDraftRect.y"
                :width="previewDraftRect.width"
                :height="previewDraftRect.height"
                :stroke="getClassColor(activeClassId)"
                stroke-width="2"
                stroke-dasharray="6 4"
                :fill="getClassColor(activeClassId)"
                fill-opacity="0.18"
              />
            </svg>
          </div>

          <div class="editor-legend" data-testid="editor-class-legend">
            <div class="editor-legend-group">
              <span
                v-for="entry in editorClassLegend"
                :key="entry.classId"
                class="editor-legend-item"
              >
                <i :style="{ background: entry.color }" />
                {{ entry.className }} ({{ entry.count }})
              </span>
              <span v-if="editorClassLegend.length === 0" class="editor-legend-hint">
                Chưa có box nào trên ảnh
              </span>
            </div>
            <span class="editor-legend-hint">Nhấp đúp vào box để sửa nhanh • Kéo thân box / 8 điểm neo • Cuộn để Zoom</span>
          </div>
        </div>

        <ReviewSubmitBar
          :review-id="reviewId"
          :reviewed-version-id="baseVersion?.id ?? null"
          :round-id="activeRoundId || null"
          :require-explicit-confirm="Boolean(activeRoundId)"
          :submitting="submitting"
          :last-response="lastReviewResponse"
          :error-message="errorMessage"
          :api-error="reviewApiError"
          @submit="handleSubmitReview"
          @regenerate-review-id="reviewId = createUuid()"
          @reload-latest="handleReloadLatestVersion"
        />
      </div>

      <div v-else class="card empty-editor" style="margin-bottom: 0">
        <h3>Chưa có ảnh để kiểm duyệt</h3>
        <p class="muted" style="margin: 0 0 14px; font-size: 13px">
          Tải ảnh lên và chạy auto-label để sinh bounding box, sau đó duyệt trực tiếp hoặc export sang CVAT tại đây.
        </p>
        <RouterLink to="/upload" class="btn btn-primary">Tải ảnh lên ngay</RouterLink>
      </div>
    </div>
  </div>
</template>

<style scoped>
.review-dataset-field {
  min-width: min(100%, 240px);
}

.review-layout {
  display: grid;
  grid-template-columns: 280px minmax(0, 1fr);
  gap: 16px;
  align-items: start;
}

@media (max-width: 1120px) {
  .review-layout {
    grid-template-columns: 1fr;
  }

  .queue-filters {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .queue-list {
    max-height: 230px;
  }
}

@media (max-width: 520px) {
  .queue-filters {
    grid-template-columns: 1fr;
  }
}

.queue-col {
  min-width: 0;
}

.queue-filters {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin-bottom: 12px;
}

.queue-filters select {
  width: 100%;
  min-width: 0;
}

.queue-empty {
  padding: 14px 10px;
  border: 1px dashed var(--border-strong);
  border-radius: var(--radius-sm);
  text-align: center;
  font-size: 12.5px;
  color: var(--text-muted);
}

.empty-editor {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  justify-content: center;
  min-height: 220px;
}

.queue-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
  max-height: 620px;
  overflow-y: auto;
}

.queue-item {
  text-align: left;
  padding: 9px 10px;
  border-radius: var(--radius-sm);
  border: 1px solid var(--border);
  background: var(--surface);
  display: flex;
  flex-direction: column;
  gap: 5px;
}

.queue-item:hover {
  border-color: var(--border-strong);
  background: var(--surface-hover);
}

.queue-item.active {
  border-color: var(--accent);
  background: var(--accent-soft);
}

.queue-item-top,
.queue-item-sub {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 6px;
}

.queue-name {
  font-size: 11.5px;
  color: var(--text);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  min-width: 0;
  flex: 1 1 auto;
}

.editor-col {
  display: flex;
  flex-direction: column;
  gap: 14px;
  min-width: 0;
  max-width: 100%;
}

.al-context-card {
  padding: 12px 14px;
  border-color: var(--accent-border);
  background: var(--accent-soft);
}

.al-context-top {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.al-context-meta {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
  margin-top: 8px;
  font-size: 12.5px;
  color: var(--text);
}

.version-strip-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  flex-wrap: wrap;
}

.version-pills {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.version-chip {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 3px 8px;
  border-radius: var(--radius-sm);
  border: 1px solid var(--border);
  background: var(--bg);
  font-size: 12px;
}

.version-chip.current {
  border-color: var(--accent);
}

.canvas-shell {
  border: 1px solid var(--border);
  border-radius: var(--radius);
  overflow: hidden;
  background: #121215;
  box-shadow: var(--shadow-sm);
}

.canvas-top {
  background: #18181b;
  color: #f4f4f5;
  padding: 7px 10px;
  min-height: 40px;
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 6px 10px;
  border-bottom: 1px solid #27272a;
  font-size: 11.5px;
}

.canvas-top-meta {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
  min-width: 0;
  flex-shrink: 1;
}

.canvas-filename {
  max-width: 180px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.hud-box-editor {
  display: flex;
  flex: 1 1 auto;
  justify-content: flex-start;
  align-items: center;
  flex-wrap: wrap;
  gap: 5px;
  min-width: 0;
}

.hud-class-dot {
  display: inline-block;
  width: 9px;
  height: 9px;
  border-radius: 3px;
  flex-shrink: 0;
}

.hud-select {
  height: 25px;
  max-width: 132px;
  padding: 1px 5px;
  border-radius: 5px;
  border: 1px solid #3f3f46;
  background: #27272a;
  color: #f4f4f5;
  font-size: 11px;
  font-weight: 500;
}

.hud-select:hover,
.hud-select:focus {
  border-color: #71717a;
}

.hud-coord {
  display: inline-flex;
  align-items: center;
  gap: 2px;
  font-size: 10.5px;
  color: #a1a1aa;
  white-space: nowrap;
}

.hud-coord input {
  width: 50px;
  height: 25px;
  padding: 1px 4px;
  border-radius: 4px;
  border: 1px solid #3f3f46;
  background: #121215;
  color: #f4f4f5;
  font-family: 'JetBrains Mono', monospace;
  font-size: 10.5px;
  text-align: right;
  appearance: textfield;
  -moz-appearance: textfield;
}

.hud-coord input::-webkit-inner-spin-button,
.hud-coord input::-webkit-outer-spin-button {
  -webkit-appearance: none;
  margin: 0;
}

.hud-coord input:focus {
  border-color: #60a5fa;
}

.editor-hud-controls {
  display: flex;
  align-items: center;
  gap: 5px;
  flex-wrap: wrap;
  flex-shrink: 0;
}

.zoom-group {
  display: inline-flex;
  align-items: center;
  gap: 2px;
  padding: 2px;
  border-radius: 6px;
  background: #121215;
  border: 1px solid #27272a;
}

.hud-btn {
  padding: 2px 7px;
  height: 25px;
  border-radius: 5px;
  border: 1px solid #3f3f46;
  background: #27272a;
  color: #e4e4e7;
  font-size: 11px;
  font-weight: 500;
  white-space: nowrap;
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

.hud-btn.hud-btn-danger {
  background: #dc2626;
  border-color: #dc2626;
  color: #ffffff;
  padding: 2px 8px;
}

.hud-btn.hud-btn-danger:hover:not(:disabled) {
  background: #b91c1c;
  border-color: #b91c1c;
  color: #ffffff;
}

.editor-stage {
  position: relative;
  width: 100%;
  overflow: hidden;
  line-height: 0;
}

.editor-transform {
  width: 100%;
}

.editor-stage.cursor-crosshair {
  cursor: crosshair;
}

.editor-stage.cursor-grab {
  cursor: grab;
}

.editor-stage.cursor-grabbing {
  cursor: grabbing;
}

.stage-img {
  width: 100%;
  height: auto;
  display: block;
  user-select: none;
}

.stage-svg {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
}

.editor-legend {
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

.editor-legend-group {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
}

.editor-legend-item {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}

.editor-legend-item i {
  display: inline-block;
  width: 10px;
  height: 10px;
  border-radius: 3px;
}

.editor-legend-hint {
  font-size: 11px;
  color: #71717a;
}

@media (max-width: 640px) {
  .version-chip {
    flex-wrap: wrap;
  }

  .canvas-top {
    padding: 7px 8px;
  }

  .editor-hud-controls {
    width: 100%;
    justify-content: space-between;
  }

  .hud-box-editor {
    width: 100%;
    padding-top: 4px;
    border-top: 1px solid #27272a;
  }

  .editor-legend {
    padding: 7px 10px;
  }
}
</style>
