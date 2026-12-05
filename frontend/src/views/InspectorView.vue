<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import { apiClient } from '@/api/client'
import AnnotationCanvas from '@/components/AnnotationCanvas.vue'
import BoxListPanel from '@/components/BoxListPanel.vue'
import VersionDiffToggle, { type ViewMode } from '@/components/VersionDiffToggle.vue'
import type {
  AnnotationVersion,
  BoxXYXY,
  Dataset,
  ImageItem,
  RiskBucket,
} from '@/types/api'

const route = useRoute()

const datasets = ref<Dataset[]>([])
const selectedDatasetId = ref('')
const images = ref<ImageItem[]>([])
const riskFilter = ref<'ALL' | RiskBucket>('ALL')

const selectedImageId = ref('')
const activeImage = ref<ImageItem | null>(null)
const versions = ref<AnnotationVersion[]>([])
const selectedVersionId = ref('')
const viewMode = ref<ViewMode>('diff_overlay')
const selectedBoxId = ref<string | null>(null)
const sliderPos = ref<number>(50)

const loading = ref(false)
const errorMessage = ref<string | null>(null)

const RISK_OPTIONS: Array<'ALL' | RiskBucket> = [
  'ALL',
  'SMALL_DENSE',
  'MISSING_SUSPECTED',
  'AMBIGUOUS',
  'LOW_RISK',
]

const filteredImages = computed(() => {
  if (riskFilter.value === 'ALL') {
    return images.value
  }
  return images.value.filter((img) => img.risk_bucket === riskFilter.value)
})

const baselineVersion = computed<AnnotationVersion | null>(() => {
  return (
    versions.value.find((v) => v.version_tag === 'v0' || v.version_type === 'baseline') ??
    versions.value[0] ??
    null
  )
})

const activeVersion = computed<AnnotationVersion | null>(() => {
  return versions.value.find((v) => v.id === selectedVersionId.value) ?? versions.value[0] ?? null
})

const removedBaselineBoxes = computed<BoxXYXY[]>(() => {
  if (!baselineVersion.value || !activeVersion.value) {
    return []
  }
  if (baselineVersion.value.id === activeVersion.value.id) {
    return []
  }
  return baselineVersion.value.boxes.filter((b) => b.diff_status === 'removed')
})

function handleSelectBox(id: string): void {
  selectedBoxId.value = id ? id : null
}

async function loadImageAnnotations(imageId: string): Promise<void> {
  if (!imageId) return
  loading.value = true
  errorMessage.value = null
  selectedBoxId.value = null
  try {
    const data = await apiClient.getImageAnnotations(imageId)
    activeImage.value = data.image
    versions.value = data.versions
    const latest = data.versions[data.versions.length - 1]
    selectedVersionId.value = latest ? latest.id : ''
    if (data.versions.length < 2) {
      viewMode.value = 'single'
    }
  } catch (err) {
    errorMessage.value = err instanceof Error ? err.message : 'Không thể tải annotations cho ảnh.'
  } finally {
    loading.value = false
  }
}

async function loadImagesForDataset(datasetId: string, preferredImageId?: string): Promise<void> {
  if (!datasetId) return
  loading.value = true
  errorMessage.value = null
  try {
    const list = await apiClient.listDatasetImages(datasetId)
    images.value = list
    if (list.length > 0) {
      const target =
        preferredImageId && list.some((i) => i.id === preferredImageId)
          ? preferredImageId
          : list[0].id
      selectedImageId.value = target
      await loadImageAnnotations(target)
    } else {
      activeImage.value = null
      versions.value = []
      selectedImageId.value = ''
    }
  } catch (err) {
    errorMessage.value = err instanceof Error ? err.message : 'Không thể tải danh sách ảnh.'
  } finally {
    loading.value = false
  }
}

async function loadDatasets(): Promise<void> {
  loading.value = true
  errorMessage.value = null
  try {
    const list = await apiClient.listDatasets()
    datasets.value = list
    const q = typeof route.query.dataset_id === 'string' ? route.query.dataset_id : ''
    const qImg = typeof route.query.image_id === 'string' ? route.query.image_id : ''
    if (q && list.some((d) => d.id === q)) {
      selectedDatasetId.value = q
    } else if (list.length > 0) {
      selectedDatasetId.value = list[0].id
    }
    if (selectedDatasetId.value) {
      await loadImagesForDataset(selectedDatasetId.value, qImg)
    }
  } catch (err) {
    errorMessage.value = err instanceof Error ? err.message : 'Không thể tải danh sách batch ảnh.'
  } finally {
    loading.value = false
  }
}

watch(selectedDatasetId, (next, prev) => {
  if (next && next !== prev) {
    void loadImagesForDataset(next)
  }
})

watch(selectedImageId, (next, prev) => {
  if (next && next !== prev) {
    void loadImageAnnotations(next)
  }
})

watch(riskFilter, () => {
  if (
    filteredImages.value.length > 0 &&
    !filteredImages.value.some((img) => img.id === selectedImageId.value)
  ) {
    selectedImageId.value = filteredImages.value[0].id
  }
})

onMounted(() => {
  void loadDatasets()
})
</script>

<template>
  <div data-testid="inspector-view">
    <div class="page-hero">
      <div>
        <div class="hero-eyebrow">OPTICAL WORKBENCH • BEFORE / AFTER INSPECTOR</div>
        <h1>Annotation Inspector</h1>
        <p>
          Soi tọa độ <code>xyxy</code> theo tỷ lệ thực, đối chiếu <code>v0</code> (YOLO gốc bất biến),
          <code>v1</code> (SAHI / DINO repair) và bản <code>VERIFIED</code>.
        </p>
      </div>
      <RouterLink
        :to="{
          path: '/review-queue',
          query: selectedDatasetId
            ? { dataset_id: selectedDatasetId, image_id: selectedImageId || undefined }
            : undefined,
        }"
        class="btn btn-primary"
      >
        Review &amp; Export CVAT →
      </RouterLink>
    </div>

    <section class="card" style="padding: 16px">
      <div class="form-row" style="margin-bottom: 12px">
        <div class="field" style="flex: 1 1 240px">
          <label for="inspector-dataset">Batch ảnh đã tải lên</label>
          <select id="inspector-dataset" v-model="selectedDatasetId" :disabled="loading">
            <option v-for="ds in datasets" :key="ds.id" :value="ds.id">
              {{ ds.name }} ({{ ds.valid_image_count }} ảnh)
            </option>
          </select>
        </div>

        <div class="field" style="flex: 1.4 1 320px">
          <label for="inspector-image">Ảnh đang kiểm tra ({{ filteredImages.length }})</label>
          <select id="inspector-image" v-model="selectedImageId" :disabled="loading">
            <option v-for="img in filteredImages" :key="img.id" :value="img.id">
              {{ img.file_name }} — [{{ img.risk_bucket }}] ({{ img.label_status }})
            </option>
          </select>
        </div>
      </div>

      <div class="risk-pills" role="group" aria-label="Lọc theo Risk Bucket">
        <span class="muted" style="font-size: 11.5px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em">
          Risk Bucket:
        </span>
        <button
          v-for="opt in RISK_OPTIONS"
          :key="opt"
          type="button"
          class="pill-btn"
          :class="{ active: riskFilter === opt }"
          @click="riskFilter = opt"
        >
          {{ opt === 'ALL' ? `Tất cả (${images.length})` : opt }}
        </button>
      </div>

      <div v-if="filteredImages.length > 0" class="filmstrip" aria-label="Image filmstrip">
        <button
          v-for="img in filteredImages"
          :key="img.id"
          type="button"
          class="thumb-card"
          :class="{ active: selectedImageId === img.id }"
          @click="selectedImageId = img.id"
        >
          <img :src="img.image_url" :alt="img.file_name" class="thumb-img" />
          <div class="thumb-meta">
            <span class="mono thumb-name">{{ img.file_name }}</span>
            <div class="thumb-badges">
              <span class="badge" :class="`badge-risk-${img.risk_bucket}`">{{ img.risk_bucket }}</span>
              <span
                class="status-indicator"
                :class="img.label_status === 'VERIFIED' ? 'verified' : 'provisional'"
                :title="img.label_status"
              />
            </div>
          </div>
        </button>
      </div>
    </section>

    <div v-if="errorMessage" class="alert-error" role="alert">
      {{ errorMessage }}
    </div>

    <div v-if="activeImage">
      <VersionDiffToggle
        v-model:selected-version-id="selectedVersionId"
        v-model:view-mode="viewMode"
        :versions="versions"
      />

      <div class="inspector-grid">
        <div>
          <div v-if="viewMode === 'side_by_side' && baselineVersion && activeVersion" class="grid-2">
            <AnnotationCanvas
              :image-url="activeImage.image_url"
              :image-name="activeImage.file_name"
              :natural-width="activeImage.width"
              :natural-height="activeImage.height"
              :boxes="baselineVersion.boxes"
              :selected-box-id="selectedBoxId"
              :title="`BEFORE — ${baselineVersion.version_tag} (${baselineVersion.label_status}, bất biến)`"
              @select-box="handleSelectBox"
            />
            <AnnotationCanvas
              :image-url="activeImage.image_url"
              :image-name="activeImage.file_name"
              :natural-width="activeImage.width"
              :natural-height="activeImage.height"
              :boxes="activeVersion.boxes"
              :selected-box-id="selectedBoxId"
              :highlight-diff="true"
              :title="`AFTER — ${activeVersion.version_tag} (${activeVersion.label_status})`"
              @select-box="handleSelectBox"
            />
          </div>

          <div
            v-else-if="viewMode === 'curtain_slider' && baselineVersion && activeVersion"
            class="curtain-shell"
            data-testid="curtain-slider"
          >
            <div class="curtain-header">
              <span>
                <strong>BEFORE ({{ baselineVersion.version_tag }})</strong> vs
                <strong>AFTER ({{ activeVersion.version_tag }})</strong>
              </span>
              <div class="slider-control">
                <label for="curtain-range" class="mono">{{ sliderPos }}%</label>
                <input
                  id="curtain-range"
                  v-model.number="sliderPos"
                  type="range"
                  min="5"
                  max="95"
                />
              </div>
            </div>

            <div class="curtain-stage">
              <div class="curtain-layer">
                <AnnotationCanvas
                  :image-url="activeImage.image_url"
                  :image-name="activeImage.file_name"
                  :natural-width="activeImage.width"
                  :natural-height="activeImage.height"
                  :boxes="activeVersion.boxes"
                  :selected-box-id="selectedBoxId"
                  :highlight-diff="true"
                  :compact="true"
                  @select-box="handleSelectBox"
                />
              </div>
              <div
                class="curtain-layer curtain-before"
                :style="{ clipPath: `inset(0 ${100 - sliderPos}% 0 0)` }"
              >
                <AnnotationCanvas
                  :image-url="activeImage.image_url"
                  :image-name="activeImage.file_name"
                  :natural-width="activeImage.width"
                  :natural-height="activeImage.height"
                  :boxes="baselineVersion.boxes"
                  :selected-box-id="selectedBoxId"
                  :compact="true"
                  @select-box="handleSelectBox"
                />
              </div>
              <div class="curtain-divider" :style="{ left: `${sliderPos}%` }">
                <span class="curtain-knob">⇄</span>
              </div>
            </div>
          </div>

          <AnnotationCanvas
            v-else-if="activeVersion"
            :image-url="activeImage.image_url"
            :image-name="activeImage.file_name"
            :natural-width="activeImage.width"
            :natural-height="activeImage.height"
            :boxes="activeVersion.boxes"
            :removed-baseline-boxes="viewMode === 'diff_overlay' ? removedBaselineBoxes : []"
            :selected-box-id="selectedBoxId"
            :highlight-diff="viewMode === 'diff_overlay'"
            :title="`${activeImage.file_name} • ${activeVersion.version_tag} (${activeVersion.label_status})`"
            @select-box="handleSelectBox"
          />
        </div>

        <BoxListPanel
          :critic="activeImage.critic"
          :audit-selected="activeImage.audit_selected"
          :active-version="activeVersion"
          :selected-box-id="selectedBoxId"
          @select-box="handleSelectBox"
        />
      </div>
    </div>
  </div>
</template>

<style scoped>
.risk-pills {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 7px;
}

.pill-btn {
  padding: 4px 11px;
  border-radius: 999px;
  border: 1px solid var(--border-strong);
  background: var(--surface-muted);
  color: var(--text-secondary);
  font-size: 11.5px;
  font-weight: 600;
  font-family: 'JetBrains Mono', monospace;
}

.pill-btn:not(.active):hover {
  border-color: var(--primary);
  background: var(--btn-hover-bg);
  color: var(--btn-hover-text);
}

.pill-btn.active {
  background: linear-gradient(135deg, #6366f1, #0ea5e9);
  border-color: transparent;
  color: #ffffff;
  box-shadow: var(--glow-primary);
}

.pill-btn.active:hover {
  background: linear-gradient(135deg, #4f46e5, #0284c7);
  border-color: transparent;
  color: #ffffff;
}

.filmstrip {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(210px, 1fr));
  gap: 10px;
  margin-top: 14px;
  padding-top: 14px;
  border-top: 1px solid var(--border);
}

.thumb-card {
  text-align: left;
  padding: 6px;
  border-radius: 10px;
  border: 1px solid var(--border);
  background: var(--bg-elevated);
  display: flex;
  flex-direction: column;
  gap: 6px;
  overflow: hidden;
}

.thumb-card:hover {
  border-color: var(--primary);
  background: var(--surface-hover);
  transform: translateY(-2px);
}

.thumb-card.active {
  border-color: var(--primary);
  box-shadow: 0 0 0 2px rgba(99, 102, 241, 0.35);
}

.thumb-img {
  width: 100%;
  aspect-ratio: 16 / 9;
  object-fit: cover;
  border-radius: 6px;
  background: #020617;
}

.thumb-meta {
  display: flex;
  flex-direction: column;
  gap: 5px;
  padding: 0 2px;
}

.thumb-name {
  font-size: 11px;
  color: var(--text);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.thumb-badges {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 6px;
}

.status-indicator {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  flex-shrink: 0;
}

.status-indicator.verified {
  background: var(--ok);
  box-shadow: 0 0 8px var(--ok);
}

.status-indicator.provisional {
  background: var(--warn);
}

.inspector-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.6fr) minmax(340px, 1fr);
  gap: 18px;
  align-items: start;
}

.curtain-shell {
  border: 1px solid rgba(148, 163, 184, 0.22);
  border-radius: var(--radius);
  background: #040711;
  overflow: hidden;
  box-shadow: var(--shadow-md);
}

.curtain-header {
  background: #0a1020;
  color: #f1f5f9;
  padding: 10px 14px;
  font-size: 12.5px;
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 10px;
  border-bottom: 1px solid rgba(148, 163, 184, 0.16);
}

.slider-control {
  display: flex;
  align-items: center;
  gap: 8px;
}

.curtain-stage {
  position: relative;
  width: 100%;
  overflow: hidden;
}

.curtain-before {
  position: absolute;
  inset: 0;
  pointer-events: none;
}

.curtain-divider {
  position: absolute;
  top: 0;
  bottom: 0;
  width: 2px;
  background: #22d3ee;
  box-shadow: 0 0 12px #22d3ee;
  pointer-events: none;
}

.curtain-knob {
  position: absolute;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  width: 30px;
  height: 30px;
  border-radius: 50%;
  background: #0a1020;
  border: 2px solid #22d3ee;
  color: #22d3ee;
  display: grid;
  place-items: center;
  font-size: 13px;
  font-weight: 700;
}

@media (max-width: 1060px) {
  .inspector-grid {
    grid-template-columns: 1fr;
  }
}
</style>
