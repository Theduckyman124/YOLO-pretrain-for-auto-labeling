<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import { apiClient } from '@/api/client'
import BoxEditorToolbar, { type EditorMode } from '@/components/BoxEditorToolbar.vue'
import CocoImportExport from '@/components/CocoImportExport.vue'
import ReviewSubmitBar from '@/components/ReviewSubmitBar.vue'
import { BDD100K_CLASS_MAP } from '@/mocks/fixtures'
import type {
  AnnotationVersion,
  BoxXYXY,
  ClassMap,
  Dataset,
  ImageItem,
  ReviewEventResponse,
  RiskBucket,
} from '@/types/api'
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
const baseVersion = ref<AnnotationVersion | null>(null)
const draftBoxes = ref<BoxXYXY[]>([])
const originalBoxesSnapshot = ref<string>('[]')

const editorMode = ref<EditorMode>('select')
const activeClassId = ref<number>(2)
const selectedBoxId = ref<string | null>(null)
const reviewId = ref<string>(createUuid())

const submitting = ref(false)
const lastReviewResponse = ref<ReviewEventResponse | null>(null)
const errorMessage = ref<string | null>(null)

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

const isDirty = computed(() => JSON.stringify(draftBoxes.value) !== originalBoxesSnapshot.value)

const previewDraftRect = computed(() => {
  if (!drawingOrigin.value || !drawingCurrent.value) return null
  const x1 = Math.min(drawingOrigin.value.x, drawingCurrent.value.x)
  const y1 = Math.min(drawingOrigin.value.y, drawingCurrent.value.y)
  const x2 = Math.max(drawingOrigin.value.x, drawingCurrent.value.x)
  const y2 = Math.max(drawingOrigin.value.y, drawingCurrent.value.y)
  return projectEditorBox({ x1, y1, x2, y2 })
})

function pointerToImageCoords(event: MouseEvent): { x: number; y: number } | null {
  const svg = svgRef.value
  const img = activeImage.value
  if (!svg || !img) return null
  const rect = svg.getBoundingClientRect()
  if (rect.width <= 0 || rect.height <= 0) return null
  const dispX = (event.clientX - rect.left - editorPanX.value) / editorZoom.value
  const dispY = (event.clientY - rect.top - editorPanY.value) / editorZoom.value
  const x = (dispX / rect.width) * img.width
  const y = (dispY / rect.height) * img.height
  return {
    x: Math.max(0, Math.min(img.width, Math.round(x))),
    y: Math.max(0, Math.min(img.height, Math.round(y))),
  }
}

function onSvgMouseDown(event: MouseEvent): void {
  if (editorMode.value === 'draw') {
    const pt = pointerToImageCoords(event)
    if (!pt) return
    drawingOrigin.value = pt
    drawingCurrent.value = pt
    return
  }
  if (event.button === 0 && editorZoom.value > 1) {
    isPanning.value = true
    panStart.value = {
      x: event.clientX,
      y: event.clientY,
      originX: editorPanX.value,
      originY: editorPanY.value,
    }
  }
}

function onSvgMouseMove(event: MouseEvent): void {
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
  const pt = pointerToImageCoords(event)
  if (pt) {
    drawingCurrent.value = pt
  }
}

function onSvgMouseUp(): void {
  if (isPanning.value) {
    isPanning.value = false
    panStart.value = null
    return
  }
  if (!drawingOrigin.value || !drawingCurrent.value) return
  const x1 = Math.min(drawingOrigin.value.x, drawingCurrent.value.x)
  const y1 = Math.min(drawingOrigin.value.y, drawingCurrent.value.y)
  const x2 = Math.max(drawingOrigin.value.x, drawingCurrent.value.x)
  const y2 = Math.max(drawingOrigin.value.y, drawingCurrent.value.y)
  drawingOrigin.value = null
  drawingCurrent.value = null

  if (x2 - x1 < 8 || y2 - y1 < 8) return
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

function handleUpdateBox(updated: BoxXYXY): void {
  draftBoxes.value = draftBoxes.value.map((b) => (b.id === updated.id ? updated : b))
}

function handleDeleteBox(boxId: string): void {
  draftBoxes.value = draftBoxes.value.filter((b) => b.id !== boxId)
  if (selectedBoxId.value === boxId) {
    selectedBoxId.value = null
  }
}

function handleResetBoxes(): void {
  draftBoxes.value = JSON.parse(originalBoxesSnapshot.value) as BoxXYXY[]
  selectedBoxId.value = null
}

async function selectImage(imageId: string): Promise<void> {
  errorMessage.value = null
  lastReviewResponse.value = null
  selectedBoxId.value = null
  reviewId.value = createUuid()
  resetEditorZoom()
  try {
    const res = await apiClient.getImageAnnotations(imageId)
    activeImage.value = res.image
    const latest = res.versions[res.versions.length - 1] ?? null
    baseVersion.value = latest
    draftBoxes.value = latest ? (JSON.parse(JSON.stringify(latest.boxes)) as BoxXYXY[]) : []
    originalBoxesSnapshot.value = JSON.stringify(draftBoxes.value)
  } catch (err) {
    errorMessage.value = err instanceof Error ? err.message : 'Không thể tải ảnh để review.'
  }
}

async function loadQueue(datasetId: string, preferredImageId?: string): Promise<void> {
  if (!datasetId) return
  errorMessage.value = null
  try {
    const items = await apiClient.listReviewQueue(datasetId)
    queue.value = items
    if (items.length > 0) {
      const preferred =
        preferredImageId && items.some((i) => i.id === preferredImageId)
          ? preferredImageId
          : activeImage.value && items.some((i) => i.id === activeImage.value?.id)
            ? activeImage.value.id
            : items[0].id
      await selectImage(preferred)
    } else {
      activeImage.value = null
      baseVersion.value = null
      draftBoxes.value = []
    }
  } catch (err) {
    errorMessage.value = err instanceof Error ? err.message : 'Không thể tải hàng đợi review.'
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
  try {
    const res = await apiClient.submitReview(activeImage.value.id, {
      review_id: reviewId.value,
      base_version_id: baseVersion.value.id,
      boxes: draftBoxes.value,
      complete: payload.complete,
      source: 'web_ui',
      reviewer: payload.reviewer,
      notes: payload.notes || undefined,
    })
    lastReviewResponse.value = res
    // Refresh authoritative status from backend (never force VERIFIED on client!)
    const updatedQueue = await apiClient.listReviewQueue(selectedDatasetId.value)
    queue.value = updatedQueue
    const refreshed = await apiClient.getImageAnnotations(activeImage.value.id)
    activeImage.value = refreshed.image
    const latest = refreshed.versions[refreshed.versions.length - 1] ?? null
    baseVersion.value = latest
    originalBoxesSnapshot.value = JSON.stringify(draftBoxes.value)
  } catch (err) {
    errorMessage.value = err instanceof Error ? err.message : 'Gửi review thất bại.'
  } finally {
    submitting.value = false
  }
}

async function handleCvatImported(): Promise<void> {
  await loadQueue(selectedDatasetId.value)
}

async function init(): Promise<void> {
  try {
    const list = await apiClient.listDatasets()
    datasets.value = list
    const qDataset = typeof route.query.dataset_id === 'string' ? route.query.dataset_id : ''
    const qImage = typeof route.query.image_id === 'string' ? route.query.image_id : ''
    if (qDataset && list.some((d) => d.id === qDataset)) {
      selectedDatasetId.value = qDataset
      await loadQueue(qDataset, qImage)
    } else if (list.length > 0) {
      selectedDatasetId.value = list[0].id
      await loadQueue(list[0].id, qImage)
    }
  } catch (err) {
    errorMessage.value = err instanceof Error ? err.message : 'Không thể tải danh sách batch.'
  }
}

watch(selectedDatasetId, (next, prev) => {
  if (next && next !== prev) {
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
})

onUnmounted(() => {
  stageObserver?.disconnect()
  stageObserver = null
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
        <div class="field" style="min-width: 240px">
          <label for="review-dataset-select">Batch ảnh</label>
          <select id="review-dataset-select" v-model="selectedDatasetId">
            <option v-for="ds in datasets" :key="ds.id" :value="ds.id">
              {{ ds.name }} ({{ ds.valid_image_count }} ảnh)
            </option>
          </select>
        </div>
      </div>
    </header>

    <CocoImportExport :dataset-id="selectedDatasetId" @imported="handleCvatImported" />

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
              <span class="mono muted">{{ img.latest_version_tag }}</span>
            </div>
          </button>
        </div>
      </aside>

      <div v-if="activeImage" class="editor-col">
        <BoxEditorToolbar
          v-model:mode="editorMode"
          v-model:active-class-id="activeClassId"
          :class-map="activeClassMap"
          :selected-box="selectedBox"
          :box-count="draftBoxes.length"
          :dirty="isDirty"
          @update-box="handleUpdateBox"
          @delete-box="handleDeleteBox"
          @reset-boxes="handleResetBoxes"
        />

        <div class="canvas-shell">
          <div class="canvas-top">
            <div style="display: flex; align-items: center; gap: 8px; flex-wrap: wrap">
              <span class="mono">{{ activeImage.file_name }}</span>
              <span
                class="badge"
                :class="activeImage.label_status === 'VERIFIED' ? 'badge-verified' : 'badge-provisional'"
                data-testid="review-image-status"
              >
                {{ activeImage.label_status }}
              </span>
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
              @mouseleave="onSvgMouseUp"
            >
              <g
                v-for="box in draftBoxes"
                :key="box.id"
                :data-testid="`editor-box-${box.id}`"
                style="cursor: pointer"
                @click.stop="selectedBoxId = box.id"
              >
                <rect
                  :x="projectEditorBox(box).x"
                  :y="projectEditorBox(box).y"
                  :width="projectEditorBox(box).width"
                  :height="projectEditorBox(box).height"
                  :stroke="selectedBoxId === box.id ? '#facc15' : box.provenance === 'human' ? '#22c55e' : '#38bdf8'"
                  :stroke-width="selectedBoxId === box.id ? 2.5 : 1.75"
                  :fill="selectedBoxId === box.id ? '#facc15' : '#38bdf8'"
                  :fill-opacity="selectedBoxId === box.id ? 0.22 : 0.08"
                  rx="2"
                />
                <template v-if="showEditorLabels">
                  <rect
                    :x="projectEditorBox(box).x"
                    :y="Math.max(0, projectEditorBox(box).y - 19)"
                    :width="Math.max(58, (`${box.class_name} ${formatConfidence(box.confidence)}`).length * 6.5 + 10)"
                    height="18"
                    :fill="selectedBoxId === box.id ? '#facc15' : box.provenance === 'human' ? '#22c55e' : '#38bdf8'"
                    fill-opacity="0.95"
                    rx="3"
                  />
                  <text
                    :x="projectEditorBox(box).x + 5"
                    :y="Math.max(13, projectEditorBox(box).y - 6)"
                    fill="#09090b"
                    font-size="11"
                    font-family="'JetBrains Mono', monospace"
                    font-weight="600"
                  >
                    {{ box.class_name }} {{ formatConfidence(box.confidence) }}
                  </text>
                </template>
              </g>

              <rect
                v-if="previewDraftRect"
                :x="previewDraftRect.x"
                :y="previewDraftRect.y"
                :width="previewDraftRect.width"
                :height="previewDraftRect.height"
                stroke="#22c55e"
                stroke-width="2"
                stroke-dasharray="6 4"
                fill="#22c55e"
                fill-opacity="0.18"
              />
            </svg>
          </div>
        </div>

        <ReviewSubmitBar
          :review-id="reviewId"
          :submitting="submitting"
          :last-response="lastReviewResponse"
          :error-message="errorMessage"
          @submit="handleSubmitReview"
          @regenerate-review-id="reviewId = createUuid()"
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
.review-layout {
  display: grid;
  grid-template-columns: 300px minmax(0, 1fr);
  gap: 16px;
  align-items: start;
}

@media (max-width: 980px) {
  .review-layout {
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
}

.editor-col {
  display: flex;
  flex-direction: column;
  gap: 14px;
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
  padding: 8px 12px;
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
  border-bottom: 1px solid #27272a;
  font-size: 12px;
}

.editor-hud-controls {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.zoom-group {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  padding: 2px;
  border-radius: 6px;
  background: #121215;
  border: 1px solid #27272a;
}

.hud-btn {
  padding: 3px 8px;
  border-radius: 5px;
  border: 1px solid #3f3f46;
  background: #27272a;
  color: #e4e4e7;
  font-size: 11px;
  font-weight: 500;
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
</style>
