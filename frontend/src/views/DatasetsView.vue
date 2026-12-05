<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { RouterLink } from 'vue-router'
import { apiClient } from '@/api/client'
import DatasetUploader from '@/components/DatasetUploader.vue'
import type { Dataset } from '@/types/api'

const datasets = ref<Dataset[]>([])
const loading = ref(false)
const errorMessage = ref<string | null>(null)
const expandedClassMapId = ref<string | null>(null)

const totalValidImages = computed(() =>
  datasets.value.reduce((acc, d) => acc + d.valid_image_count, 0),
)
const totalSkippedFiles = computed(() =>
  datasets.value.reduce((acc, d) => acc + d.corrupt_count + d.duplicate_count, 0),
)

async function loadDatasets(): Promise<void> {
  loading.value = true
  errorMessage.value = null
  try {
    datasets.value = await apiClient.listDatasets()
  } catch (err) {
    errorMessage.value = err instanceof Error ? err.message : 'Không thể tải danh sách datasets.'
  } finally {
    loading.value = false
  }
}

function handleUploaded(dataset: Dataset): void {
  datasets.value = [dataset, ...datasets.value.filter((d) => d.id !== dataset.id)]
}

function toggleClassMap(id: string): void {
  expandedClassMapId.value = expandedClassMapId.value === id ? null : id
}

onMounted(() => {
  void loadDatasets()
})
</script>

<template>
  <div>
    <div class="page-title-bar">
      <div>
        <h1>Quản lý Datasets BDD100K</h1>
        <p>Bước 1 (`CREATED → VALIDATED`): tiếp nhận ảnh, khử trùng lặp SHA-256 và khóa class map chuẩn.</p>
      </div>
      <RouterLink to="/jobs" class="btn btn-primary">Sang trang Jobs →</RouterLink>
    </div>

    <div class="kpi-grid">
      <div class="kpi-card">
        <span class="kpi-label">Datasets đã đăng ký</span>
        <span class="kpi-value">{{ datasets.length }}</span>
        <span class="kpi-sub">Sẵn sàng khởi chạy Job</span>
      </div>
      <div class="kpi-card">
        <span class="kpi-label">Tổng ảnh hợp lệ</span>
        <span class="kpi-value" style="color: var(--ok)">{{ totalValidImages }}</span>
        <span class="kpi-sub">Đã qua kiểm tra định dạng</span>
      </div>
      <div class="kpi-card">
        <span class="kpi-label">File hỏng / trùng bị cô lập</span>
        <span class="kpi-value" style="color: var(--warn)">{{ totalSkippedFiles }}</span>
        <span class="kpi-sub">Không làm sập pipeline</span>
      </div>
    </div>

    <DatasetUploader @uploaded="handleUploaded" />

    <section class="card">
      <div class="card-header">
        <h3 style="margin: 0">Danh sách Datasets</h3>
        <button type="button" class="btn btn-sm" :disabled="loading" @click="loadDatasets">
          {{ loading ? 'Đang tải...' : 'Làm mới danh sách' }}
        </button>
      </div>

      <div v-if="errorMessage" class="alert-error" role="alert">
        {{ errorMessage }}
      </div>

      <div v-if="!loading && datasets.length === 0" class="muted" style="padding: 12px 0">
        Chưa có dataset nào. Hãy tải lên bộ ảnh BDD100K ở form phía trên.
      </div>

      <div v-else class="table-wrap">
        <table class="data-table">
          <thead>
            <tr>
              <th>Dataset</th>
              <th>Split</th>
              <th>Kiểm định ảnh</th>
              <th>Class Map</th>
              <th style="text-align: right">Thao tác</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="ds in datasets" :key="ds.id">
              <td>
                <div style="font-weight: 600">{{ ds.name }}</div>
                <div class="mono muted" style="font-size: 11.5px">{{ ds.id }}</div>
              </td>
              <td><span class="badge badge-info">{{ ds.split }}</span></td>
              <td>
                <div style="display: flex; flex-wrap: wrap; gap: 5px">
                  <span class="badge badge-verified">{{ ds.valid_image_count }} hợp lệ</span>
                  <span v-if="ds.corrupt_count > 0" class="badge badge-danger">
                    {{ ds.corrupt_count }} lỗi
                  </span>
                  <span v-if="ds.duplicate_count > 0" class="badge badge-provisional">
                    {{ ds.duplicate_count }} trùng
                  </span>
                </div>
              </td>
              <td>
                <button type="button" class="btn btn-sm" @click="toggleClassMap(ds.id)">
                  {{ Object.keys(ds.class_map).length }} lớp {{ expandedClassMapId === ds.id ? '▲' : '▼' }}
                </button>
                <div v-if="expandedClassMapId === ds.id" class="class-chip-grid">
                  <span v-for="(label, cid) in ds.class_map" :key="cid" class="class-chip">
                    <strong class="mono">#{{ cid }}</strong> {{ label }}
                  </span>
                </div>
              </td>
              <td style="text-align: right">
                <div style="display: inline-flex; gap: 6px; flex-wrap: wrap; justify-content: flex-end">
                  <RouterLink :to="`/jobs?dataset_id=${encodeURIComponent(ds.id)}`" class="btn btn-sm btn-primary">
                    Tạo Job
                  </RouterLink>
                  <RouterLink :to="`/inspector?dataset_id=${encodeURIComponent(ds.id)}`" class="btn btn-sm">
                    Inspector
                  </RouterLink>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>
  </div>
</template>

<style scoped>
.class-chip-grid {
  display: flex;
  flex-wrap: wrap;
  gap: 5px;
  margin-top: 8px;
  max-width: 340px;
}

.class-chip {
  font-size: 11.5px;
  background: var(--bg-subtle);
  border: 1px solid var(--border);
  border-radius: 6px;
  padding: 2px 7px;
  color: var(--text-secondary);
}
</style>
