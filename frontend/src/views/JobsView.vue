<script setup lang="ts">
import { onMounted, ref, watch } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import { apiClient } from '@/api/client'
import JobProgressPanel from '@/components/JobProgressPanel.vue'
import type { Dataset, Job } from '@/types/api'

const route = useRoute()

const datasets = ref<Dataset[]>([])
const selectedDatasetDetail = ref<Dataset | null>(null)
const jobs = ref<Job[]>([])
const activeJob = ref<Job | null>(null)

const selectedDatasetId = ref('')
const maxActions = ref(1)
const budgetMs = ref(50000)
const auditSeed = ref(42)
const auditRatio = ref(0.05)

const loading = ref(false)
const creating = ref(false)
const errorMessage = ref<string | null>(null)

async function loadInitial(): Promise<void> {
  loading.value = true
  errorMessage.value = null
  try {
    const [dsList, jobList] = await Promise.all([apiClient.listDatasets(), apiClient.listJobs()])
    datasets.value = dsList
    jobs.value = jobList

    const queryDatasetId = typeof route.query.dataset_id === 'string' ? route.query.dataset_id : ''
    if (queryDatasetId && dsList.some((d) => d.id === queryDatasetId)) {
      selectedDatasetId.value = queryDatasetId
    } else if (dsList.length > 0 && !selectedDatasetId.value) {
      selectedDatasetId.value = dsList[0].id
    }

    if (!activeJob.value && jobList.length > 0) {
      activeJob.value = jobList[0]
    }
  } catch (err) {
    errorMessage.value = err instanceof Error ? err.message : 'Không thể tải danh sách Jobs.'
  } finally {
    loading.value = false
  }
}

async function handleCreateJob(): Promise<void> {
  errorMessage.value = null
  if (!selectedDatasetId.value) {
    errorMessage.value = 'Vui lòng chọn dataset trước khi tạo Job.'
    return
  }
  creating.value = true
  try {
    const created = await apiClient.createJob({
      dataset_id: selectedDatasetId.value,
      max_actions: Number(maxActions.value),
      budget_ms: Number(budgetMs.value),
      audit_seed: Number(auditSeed.value),
      audit_ratio: Number(auditRatio.value),
    })
    jobs.value = [created, ...jobs.value]
    activeJob.value = created
  } catch (err) {
    errorMessage.value = err instanceof Error ? err.message : 'Tạo Job thất bại.'
  } finally {
    creating.value = false
  }
}

function handleJobUpdated(updated: Job): void {
  activeJob.value = updated
  jobs.value = jobs.value.map((j) => (j.id === updated.id ? updated : j))
}

async function loadDatasetDetail(datasetId: string): Promise<void> {
  if (!datasetId) {
    selectedDatasetDetail.value = null
    return
  }
  try {
    selectedDatasetDetail.value = await apiClient.getDataset(datasetId)
  } catch {
    selectedDatasetDetail.value = null
  }
}

watch(selectedDatasetId, (next) => {
  void loadDatasetDetail(next)
})

onMounted(() => {
  void loadInitial()
})
</script>

<template>
  <div>
    <header class="page-header">
      <div>
        <h1>Jobs &amp; Async Worker</h1>
        <p>Khởi chạy và theo dõi tiến độ gán nhãn bất đồng bộ trong ngân sách <code>max_actions</code> và <code>budget_ms</code>.</p>
      </div>
      <div class="page-actions">
        <RouterLink to="/upload" class="btn">Upload ảnh mới</RouterLink>
        <RouterLink to="/inspector" class="btn btn-primary">Mở Inspector</RouterLink>
      </div>
    </header>

    <section class="card" data-testid="create-job-card">
      <h3>Cấu hình Job Auto-Labeling mới</h3>

      <div v-if="errorMessage" class="alert-error" role="alert" data-testid="jobs-error">
        {{ errorMessage }}
      </div>

      <form class="job-create-form" @submit.prevent="handleCreateJob">
        <div class="field field-job-dataset">
          <label for="job-dataset">Batch ảnh đã tải lên</label>
          <select id="job-dataset" v-model="selectedDatasetId" :disabled="creating || loading">
            <option v-for="ds in datasets" :key="ds.id" :value="ds.id">
              {{ ds.name }} ({{ ds.valid_image_count }} ảnh • {{ ds.split }})
            </option>
          </select>
        </div>

        <div class="field field-job-num">
          <label for="job-max-actions">max_actions</label>
          <input
            id="job-max-actions"
            v-model.number="maxActions"
            type="number"
            min="0"
            max="10"
            :disabled="creating"
          />
        </div>

        <div class="field field-job-num">
          <label for="job-budget-ms">budget_ms</label>
          <input
            id="job-budget-ms"
            v-model.number="budgetMs"
            type="number"
            min="1000"
            step="1000"
            :disabled="creating"
          />
        </div>

        <div class="field field-job-num">
          <label for="job-audit-seed">audit_seed</label>
          <input
            id="job-audit-seed"
            v-model.number="auditSeed"
            type="number"
            :disabled="creating"
          />
        </div>

        <div class="field field-job-num">
          <label for="job-audit-ratio">audit_ratio (0–1)</label>
          <input
            id="job-audit-ratio"
            v-model.number="auditRatio"
            type="number"
            min="0"
            max="1"
            step="0.05"
            :disabled="creating"
          />
        </div>

        <button
          type="submit"
          class="btn btn-primary job-submit-btn"
          data-testid="create-job-btn"
          :disabled="creating || !selectedDatasetId"
        >
          {{ creating ? 'Đang tạo Job...' : 'Khởi chạy Job' }}
        </button>
      </form>

      <div v-if="selectedDatasetDetail" class="dataset-meta-strip" data-testid="dataset-detail-strip">
        <span class="badge badge-info">{{ selectedDatasetDetail.split }}</span>
        <span class="badge badge-verified">Hợp lệ: {{ selectedDatasetDetail.valid_image_count }}</span>
        <span class="badge badge-danger">Lỗi: {{ selectedDatasetDetail.corrupt_count }}</span>
        <span class="badge badge-provisional">Trùng SHA-256: {{ selectedDatasetDetail.duplicate_count }}</span>
        <span class="muted mono dataset-meta-id">
          {{ Object.keys(selectedDatasetDetail.class_map).length }} lớp • ID: {{ selectedDatasetDetail.id.slice(0, 12) }}
        </span>
      </div>
    </section>

    <JobProgressPanel v-if="activeJob" :job="activeJob" @updated="handleJobUpdated" />

    <section class="card">
      <div class="card-header">
        <h3 style="margin: 0">Lịch sử Jobs ({{ jobs.length }})</h3>
      </div>

      <div v-if="!loading && jobs.length === 0" class="muted">Chưa có job nào.</div>
      <div v-else class="table-wrap">
        <table class="data-table">
          <thead>
            <tr>
              <th>Job ID</th>
              <th>Dataset</th>
              <th>Trạng thái</th>
              <th>Tiến độ</th>
              <th>Ngân sách</th>
              <th style="text-align: right">Thao tác</th>
            </tr>
          </thead>
          <tbody>
            <tr
              v-for="j in jobs"
              :key="j.id"
              :class="{ 'row-active': activeJob?.id === j.id }"
            >
              <td class="mono" style="font-weight: 600">{{ j.id }}</td>
              <td class="mono muted">{{ j.dataset_id }}</td>
              <td>
                <span
                  class="badge"
                  :class="
                    j.status === 'COMPLETED'
                      ? 'badge-verified'
                      : j.status === 'FAILED'
                        ? 'badge-danger'
                        : ['COMPLETED_WITH_ERRORS', 'PARTIAL_FAILED', 'CANCELLED'].includes(j.status)
                          ? 'badge-provisional'
                          : 'badge-info'
                  "
                >
                  {{ j.status }}
                </span>
              </td>
              <td>
                <strong>{{ j.processed_count }}/{{ j.total_count }}</strong>
                <span class="muted"> ({{ j.progress_pct }}%)</span>
                <span v-if="j.failed_count > 0" class="badge badge-danger" style="margin-left: 6px">
                  {{ j.failed_count }} lỗi
                </span>
              </td>
              <td class="mono">{{ j.max_actions }} lượt • {{ j.budget_ms }} ms</td>
              <td style="text-align: right">
                <button type="button" class="btn btn-sm" @click="activeJob = j">
                  {{ activeJob?.id === j.id ? 'Đang xem' : 'Theo dõi' }}
                </button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>
  </div>
</template>

<style scoped>
.job-create-form {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  align-items: flex-end;
}

.field-job-dataset {
  flex: 1 1 260px;
}

.field-job-num {
  flex: 0 1 130px;
  min-width: 110px;
}

.job-submit-btn {
  padding: 8px 18px;
}

.row-active {
  background: var(--primary-soft) !important;
}

.dataset-meta-strip {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  margin-top: 12px;
  padding-top: 12px;
  border-top: 1px solid var(--border);
}

.dataset-meta-id {
  font-size: 11.5px;
  margin-left: auto;
}

@media (max-width: 640px) {
  .field-job-dataset {
    flex: 1 1 100%;
  }

  .field-job-num {
    flex: 1 1 calc(50% - 6px);
    min-width: 0;
  }

  .job-submit-btn {
    width: 100%;
  }

  .dataset-meta-id {
    margin-left: 0;
    width: 100%;
  }
}
</style>
