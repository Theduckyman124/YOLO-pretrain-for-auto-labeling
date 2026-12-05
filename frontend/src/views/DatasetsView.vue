<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { RouterLink } from 'vue-router'
import { apiClient } from '@/api/client'
import DatasetUploader from '@/components/DatasetUploader.vue'
import type { Dataset } from '@/types/api'

const datasets = ref<Dataset[]>([])
const loading = ref(false)
const errorMessage = ref<string | null>(null)
const expandedClassMapId = ref<string | null>(null)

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
    <DatasetUploader @uploaded="handleUploaded" />

    <section class="card">
      <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px">
        <h3 style="margin: 0">Danh sách Datasets đã đăng ký</h3>
        <button type="button" class="btn" :disabled="loading" @click="loadDatasets">
          {{ loading ? 'Đang tải...' : 'Tải lại' }}
        </button>
      </div>

      <div v-if="errorMessage" class="alert-error" role="alert">
        {{ errorMessage }}
      </div>

      <div v-if="!loading && datasets.length === 0" class="muted">
        Chưa có dataset nào. Hãy tải lên bộ ảnh BDD100K ở form trên.
      </div>

      <table v-else class="data-table">
        <thead>
          <tr>
            <th>Dataset ID</th>
            <th>Tên</th>
            <th>Split</th>
            <th>Ảnh hợp lệ / Lỗi / Trùng</th>
            <th>Class Map</th>
            <th>Thao tác</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="ds in datasets" :key="ds.id">
            <td class="mono">{{ ds.id }}</td>
            <td>{{ ds.name }}</td>
            <td><span class="badge badge-neutral">{{ ds.split }}</span></td>
            <td>
              <span class="badge badge-verified">{{ ds.valid_image_count }} hợp lệ</span>
              <span v-if="ds.corrupt_count > 0" class="badge badge-danger" style="margin-left: 4px">
                {{ ds.corrupt_count }} lỗi
              </span>
              <span v-if="ds.duplicate_count > 0" class="badge badge-provisional" style="margin-left: 4px">
                {{ ds.duplicate_count }} trùng
              </span>
            </td>
            <td>
              <button type="button" class="btn" @click="toggleClassMap(ds.id)">
                {{ Object.keys(ds.class_map).length }} lớp
              </button>
              <pre v-if="expandedClassMapId === ds.id" class="mono class-map-preview">{{
                JSON.stringify(ds.class_map, null, 2)
              }}</pre>
            </td>
            <td>
              <div style="display: flex; gap: 6px; flex-wrap: wrap">
                <RouterLink :to="`/jobs?dataset_id=${encodeURIComponent(ds.id)}`" class="btn btn-primary">
                  Tạo Job
                </RouterLink>
                <RouterLink :to="`/inspector?dataset_id=${encodeURIComponent(ds.id)}`" class="btn">
                  Inspector
                </RouterLink>
              </div>
            </td>
          </tr>
        </tbody>
      </table>
    </section>
  </div>
</template>

<style scoped>
.class-map-preview {
  margin: 6px 0 0;
  padding: 6px;
  font-size: 11px;
  background: var(--surface-muted);
  border-radius: 4px;
  max-height: 150px;
  overflow: auto;
}
</style>
