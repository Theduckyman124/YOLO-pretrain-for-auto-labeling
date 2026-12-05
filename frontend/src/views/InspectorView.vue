<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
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

async function loadImagesForDataset(datasetId: string): Promise<void> {
  if (!datasetId) return
  loading.value = true
  errorMessage.value = null
  try {
    const list = await apiClient.listDatasetImages(datasetId)
    images.value = list
    if (list.length > 0) {
      selectedImageId.value = list[0].id
      await loadImageAnnotations(list[0].id)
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
    if (q && list.some((d) => d.id === q)) {
      selectedDatasetId.value = q
    } else if (list.length > 0) {
      selectedDatasetId.value = list[0].id
    }
    if (selectedDatasetId.value) {
      await loadImagesForDataset(selectedDatasetId.value)
    }
  } catch (err) {
    errorMessage.value = err instanceof Error ? err.message : 'Không thể tải datasets.'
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
    <div class="page-title-bar">
      <div>
        <h1>Annotation Inspector — Before / After</h1>
        <p>Đối chiếu trực quan tọa độ <code>xyxy</code>, nguồn provenance và phân tách <code>v0</code> (bất biến) / <code>v1</code> / <code>VERIFIED</code>.</p>
      </div>
    </div>

    <section class="card" style="padding: 14px 16px">
      <div class="form-row" style="margin-bottom: 10px">
        <div class="field" style="flex: 1 1 240px">
          <label for="inspector-dataset">Dataset</label>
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
        <span class="muted" style="font-size: 12px; font-weight: 600">Lọc Risk Bucket:</span>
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
              @select-box="selectedBoxId = $event"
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
              @select-box="selectedBoxId = $event"
            />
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
            @select-box="selectedBoxId = $event"
          />
        </div>

        <BoxListPanel
          :critic="activeImage.critic"
          :audit-selected="activeImage.audit_selected"
          :active-version="activeVersion"
          :selected-box-id="selectedBoxId"
          @select-box="selectedBoxId = $event"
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
  gap: 6px;
}

.pill-btn {
  padding: 4px 10px;
  border-radius: 999px;
  border: 1px solid var(--border-strong);
  background: var(--bg-subtle);
  color: var(--text-secondary);
  font-size: 11.5px;
  font-weight: 600;
  font-family: 'JetBrains Mono', monospace;
}

.pill-btn:hover {
  border-color: var(--primary);
  color: var(--primary);
}

.pill-btn.active {
  background: var(--primary);
  border-color: var(--primary);
  color: #ffffff;
}

.inspector-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.6fr) minmax(340px, 1fr);
  gap: 16px;
  align-items: start;
}

@media (max-width: 1024px) {
  .inspector-grid {
    grid-template-columns: 1fr;
  }
}
</style>
