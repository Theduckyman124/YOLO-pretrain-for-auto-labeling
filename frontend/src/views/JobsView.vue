<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import { apiClient } from '@/api/client'
import JobProgressPanel from '@/components/JobProgressPanel.vue'
import type { Dataset, Job } from '@/types/api'

const route = useRoute()

const datasets = ref<Dataset[]>([])
const jobs = ref<Job[]>([])
const activeJob = ref<Job | null>(null)

const selectedDatasetId = ref('')
const maxActions = ref(2)
const budgetMs = ref(60000)
const auditSeed = ref(42)
const auditRatio = ref(0.1)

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

onMounted(() => {
  void loadInitial()
})
</script>

<template>
  <div>
    <section class="card" data-testid="create-job-card">
      <h3>Tạo Job Auto-Labeling bất đồng bộ (HTTP 202)</h3>

      <div v-if="errorMessage" class="alert-error" role="alert" data-testid="jobs-error">
        {{ errorMessage }}
      </div>

      <form class="form-row" @submit.prevent="handleCreateJob">
        <div class="field" style="flex: 1 1 240px">
          <label for="job-dataset">Dataset</label>
          <select id="job-dataset" v-model="selectedDatasetId" :disabled="creating || loading">
            <option v-for="ds in datasets" :key="ds.id" :value="ds.id">
              {{ ds.name }} ({{ ds.valid_image_count }} ảnh • {{ ds.split }})
            </option>
          </select>
        </div>

        <div class="field" style="width: 120px">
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

        <div class="field" style="width: 140px">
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

        <div class="field" style="width: 120px">
          <label for="job-audit-seed">audit_seed</label>
          <input
            id="job-audit-seed"
            v-model.number="auditSeed"
            type="number"
            :disabled="creating"
          />
        </div>

        <div class="field" style="width: 120px">
          <label for="job-audit-ratio">audit_ratio (0-1)</label>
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
          class="btn btn-primary"
          data-testid="create-job-btn"
          :disabled="creating || !selectedDatasetId"
        >
          {{ creating ? 'Đang tạo Job...' : 'Khởi chạy Job' }}
        </button>
      </form>
    </section>

    <JobProgressPanel v-if="activeJob" :job="activeJob" @updated="handleJobUpdated" />

    <section class="card">
      <h3>Lịch sử Jobs</h3>
      <div v-if="!loading && jobs.length === 0" class="muted">Chưa có job nào.</div>
      <table v-else class="data-table">
        <thead>
          <tr>
            <th>Job ID</th>
            <th>Dataset</th>
            <th>Trạng thái</th>
            <th>Tiến độ</th>
            <th>Ngân sách (max_actions / budget_ms)</th>
            <th>Xem</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="j in jobs" :key="j.id">
            <td class="mono">{{ j.id }}</td>
            <td class="mono">{{ j.dataset_id }}</td>
            <td><span class="badge badge-neutral">{{ j.status }}</span></td>
            <td>{{ j.processed_count }}/{{ j.total_count }} ({{ j.progress_pct }}%) • {{ j.failed_count }} lỗi</td>
            <td class="mono">{{ j.max_actions }} / {{ j.budget_ms }} ms</td>
            <td>
              <button type="button" class="btn" @click="activeJob = j">Theo dõi</button>
            </td>
          </tr>
        </tbody>
      </table>
    </section>
  </div>
</template>
