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
    <div class="page-hero">
      <div>
        <div class="hero-eyebrow">STEP 01 • CREATED → VALIDATED</div>
        <h1>Quản lý Datasets BDD100K</h1>
        <p>
          Tiếp nhận bộ ảnh giao thông BDD100K, kiểm tra định dạng, khử trùng lặp SHA-256, chống ZIP traversal và khóa <code>class_map</code> chuẩn.
        </p>
      </div>
      <div style="display: flex; gap: 8px; flex-wrap: wrap">
        <RouterLink to="/jobs" class="btn btn-primary">Sang trang Jobs →</RouterLink>
        <RouterLink to="/inspector" class="btn">Mở Inspector</RouterLink>
      </div>
    </div>

    <div class="kpi-grid">
      <div class="kpi-card">
        <div class="kpi-meta">
          <span class="kpi-label">Datasets đã đăng ký</span>
          <span class="kpi-value">{{ datasets.length }}</span>
          <span class="kpi-sub">Sẵn sàng khởi chạy Job</span>
        </div>
        <div class="kpi-icon" style="color: var(--primary-hover)">
          <svg width="19" height="19" viewBox="0 0 24 24" fill="none">
            <path d="M4 7c0-1.66 3.58-3 8-3s8 1.34 8 3-3.58 3-8 3-8-1.34-8-3Z" stroke="currentColor" stroke-width="1.8" />
            <path d="M4 12c0 1.66 3.58 3 8 3s8-1.34 8-3M4 7v10c0 1.66 3.58 3 8 3s8-1.34 8-3V7" stroke="currentColor" stroke-width="1.8" />
          </svg>
        </div>
      </div>

      <div class="kpi-card">
        <div class="kpi-meta">
          <span class="kpi-label">Tổng ảnh hợp lệ</span>
          <span class="kpi-value" style="color: var(--ok)">{{ totalValidImages }}</span>
          <span class="kpi-sub">Đã qua kiểm định định dạng</span>
        </div>
        <div class="kpi-icon" style="color: var(--ok)">
          <svg width="19" height="19" viewBox="0 0 24 24" fill="none">
            <path d="M20 6 9 17l-5-5" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" />
          </svg>
        </div>
      </div>

      <div class="kpi-card">
        <div class="kpi-meta">
          <span class="kpi-label">Ảnh hỏng / trùng bị cô lập</span>
          <span class="kpi-value" style="color: var(--warn)">{{ totalSkippedFiles }}</span>
          <span class="kpi-sub">An toàn — không sập pipeline</span>
        </div>
        <div class="kpi-icon" style="color: var(--warn)">
          <svg width="19" height="19" viewBox="0 0 24 24" fill="none">
            <path d="M12 9v4m0 4h.01M10.29 3.86 1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0Z" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" />
          </svg>
        </div>
      </div>
    </div>

    <DatasetUploader @uploaded="handleUploaded" />

    <section class="card">
      <div class="card-header">
        <h3 style="margin: 0">Danh sách Datasets ({{ datasets.length }})</h3>
        <button type="button" class="btn btn-sm" :disabled="loading" @click="loadDatasets">
          {{ loading ? 'Đang tải...' : 'Làm mới' }}
        </button>
      </div>

      <div v-if="errorMessage" class="alert-error" role="alert">
        {{ errorMessage }}
      </div>

      <div v-if="!loading && datasets.length === 0" class="muted" style="padding: 16px 0">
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
  max-width: 360px;
}

.class-chip {
  font-size: 11.5px;
  background: var(--surface-muted);
  border: 1px solid var(--border);
  border-radius: 6px;
  padding: 2px 8px;
  color: var(--text-secondary);
}
</style>
