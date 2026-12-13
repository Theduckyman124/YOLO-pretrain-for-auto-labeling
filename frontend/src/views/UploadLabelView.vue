<script setup lang="ts">
import { computed, ref } from 'vue'
import { RouterLink } from 'vue-router'
import { apiClient } from '@/api/client'
import DatasetUploader from '@/components/DatasetUploader.vue'
import JobProgressPanel from '@/components/JobProgressPanel.vue'
import type { Dataset, ImageItem, Job } from '@/types/api'

const activeDataset = ref<Dataset | null>(null)
const activeJob = ref<Job | null>(null)
const labeledImages = ref<ImageItem[]>([])
const loadingResults = ref(false)
const resultsError = ref<string | null>(null)

const isJobDone = computed(
  () =>
    activeJob.value?.status === 'COMPLETED' ||
    activeJob.value?.status === 'COMPLETED_WITH_ERRORS' ||
    activeJob.value?.status === 'PARTIAL_FAILED',
)

async function loadLabeledResults(datasetId: string): Promise<void> {
  loadingResults.value = true
  resultsError.value = null
  try {
    labeledImages.value = await apiClient.listDatasetImages(datasetId)
  } catch (err) {
    resultsError.value = err instanceof Error ? err.message : 'Không thể tải danh sách ảnh đã gán nhãn.'
  } finally {
    loadingResults.value = false
  }
}

function handleUploaded(dataset: Dataset): void {
  activeDataset.value = dataset
}

function handleJobStarted(payload: { dataset: Dataset; job: Job }): void {
  activeDataset.value = payload.dataset
  activeJob.value = payload.job
  labeledImages.value = []
}

function handleJobUpdated(updated: Job): void {
  activeJob.value = updated
  if (
    (updated.status === 'COMPLETED' ||
      updated.status === 'COMPLETED_WITH_ERRORS' ||
      updated.status === 'PARTIAL_FAILED') &&
    labeledImages.value.length === 0
  ) {
    void loadLabeledResults(updated.dataset_id)
  }
}
</script>

<template>
  <div data-testid="upload-label-view">
    <header class="page-header">
      <div>
        <h1>Upload Images &amp; Auto-Label</h1>
        <p>Tải ảnh hoặc file ZIP lên để chạy YOLO pretrained, phân loại rủi ro Critic và sửa nhãn tự động.</p>
      </div>
      <div class="page-actions">
        <RouterLink to="/jobs" class="btn">Lịch sử Jobs</RouterLink>
        <RouterLink to="/inspector" class="btn btn-primary">Mở Inspector</RouterLink>
      </div>
    </header>

    <DatasetUploader
      :auto-start-job="true"
      @uploaded="handleUploaded"
      @job-started="handleJobStarted"
    />

    <JobProgressPanel
      v-if="activeJob"
      :job="activeJob"
      @updated="handleJobUpdated"
    />

    <section
      v-if="activeDataset && isJobDone"
      class="card results-card"
      data-testid="auto-label-results"
    >
      <div class="card-header">
        <div>
          <h3 style="margin-bottom: 3px">
            Hoàn tất Auto-Label • {{ activeDataset.name }}
          </h3>
          <span class="muted" style="font-size: 12.5px">
            Nhấn vào từng ảnh để đối chiếu <code>v0</code> (YOLO gốc) vs <code>v1</code> (SAHI/DINO repair) trong Inspector.
          </span>
        </div>
        <RouterLink
          :to="`/inspector?dataset_id=${encodeURIComponent(activeDataset.id)}`"
          class="btn btn-primary"
          data-testid="open-inspector-results-btn"
        >
          Xem tất cả trong Inspector →
        </RouterLink>
      </div>

      <div v-if="resultsError" class="alert-error" role="alert">
        {{ resultsError }}
      </div>

      <div v-if="loadingResults" class="muted">Đang tải danh sách ảnh đã gán nhãn...</div>

      <div v-else-if="labeledImages.length > 0" class="results-grid">
        <RouterLink
          v-for="img in labeledImages.slice(0, 8)"
          :key="img.id"
          :to="`/inspector?dataset_id=${encodeURIComponent(activeDataset.id)}&image_id=${encodeURIComponent(img.id)}`"
          class="result-card"
        >
          <img :src="img.image_url" :alt="img.file_name" class="result-thumb" />
          <div class="result-meta">
            <span class="mono result-name">{{ img.file_name }}</span>
            <div class="result-badges">
              <span class="badge" :class="`badge-risk-${img.risk_bucket}`">
                {{ img.risk_bucket }}
              </span>
              <span class="badge badge-provisional">{{ img.latest_version_tag }}</span>
            </div>
          </div>
        </RouterLink>
      </div>
    </section>
  </div>
</template>

<style scoped>
.results-card {
  border-color: var(--ok-border);
}

.results-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(min(100%, 210px), 1fr));
  gap: 12px;
}

.result-card {
  border: 1px solid var(--border);
  border-radius: var(--radius);
  overflow: hidden;
  background: var(--surface);
  display: flex;
  flex-direction: column;
  transition: border-color 0.14s ease;
}

.result-card:hover {
  border-color: var(--text-muted);
}

.result-thumb {
  width: 100%;
  aspect-ratio: 16 / 9;
  object-fit: cover;
  background: #121215;
}

.result-meta {
  padding: 9px 10px;
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.result-name {
  font-size: 11.5px;
  color: var(--text);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.result-badges {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 6px;
}

@media (max-width: 560px) {
  .results-grid {
    grid-template-columns: repeat(auto-fill, minmax(min(100%, 155px), 1fr));
    gap: 10px;
  }
}
</style>

