<script setup lang="ts">
import { computed, ref } from 'vue'
import { apiClient } from '@/api/client'
import { BDD100K_CLASS_MAP } from '@/mocks/fixtures'
import type { ClassMap, Dataset, DatasetSplit } from '@/types/api'

const emit = defineEmits<{
  (e: 'uploaded', dataset: Dataset): void
}>()

const name = ref('BDD100K Batch')
const split = ref<DatasetSplit>('demo')
const selectedFiles = ref<File[]>([])
const classMapText = ref(JSON.stringify(BDD100K_CLASS_MAP, null, 2))
const showClassMapEditor = ref(false)
const submitting = ref(false)
const errorMessage = ref<string | null>(null)
const lastResult = ref<Dataset | null>(null)

const parsedClassMap = computed<{ value: ClassMap | null; error: string | null }>(() => {
  try {
    const obj = JSON.parse(classMapText.value) as unknown
    if (!obj || typeof obj !== 'object' || Array.isArray(obj)) {
      return { value: null, error: 'class_map phải là JSON object dạng {"0": "pedestrian", ...}.' }
    }
    return { value: obj as ClassMap, error: null }
  } catch (err) {
    return {
      value: null,
      error: `JSON class_map không hợp lệ: ${err instanceof Error ? err.message : String(err)}`,
    }
  }
})

function onFileChange(event: Event): void {
  const input = event.target as HTMLInputElement
  selectedFiles.value = input.files ? Array.from(input.files) : []
  errorMessage.value = null
}

async function handleSubmit(): Promise<void> {
  errorMessage.value = null

  if (!name.value.trim()) {
    errorMessage.value = 'Vui lòng nhập tên dataset.'
    return
  }
  if (selectedFiles.value.length === 0) {
    errorMessage.value = 'Vui lòng chọn file ZIP hoặc danh sách ảnh trước khi tải lên.'
    return
  }
  if (parsedClassMap.value.error || !parsedClassMap.value.value) {
    errorMessage.value = parsedClassMap.value.error ?? 'class_map không hợp lệ.'
    return
  }

  submitting.value = true
  try {
    const dataset = await apiClient.uploadDataset({
      name: name.value.trim(),
      split: split.value,
      files: selectedFiles.value,
      class_map: parsedClassMap.value.value,
    })
    lastResult.value = dataset
    emit('uploaded', dataset)
  } catch (err) {
    errorMessage.value = err instanceof Error ? err.message : 'Lỗi không xác định khi tải dataset.'
  } finally {
    submitting.value = false
  }
}
</script>

<template>
  <section class="card" data-testid="dataset-uploader">
    <h3>Tải lên Dataset BDD100K (ZIP hoặc nhiều ảnh)</h3>

    <div v-if="errorMessage" class="alert-error" role="alert" data-testid="upload-error">
      {{ errorMessage }}
    </div>

    <form @submit.prevent="handleSubmit">
      <div class="form-row">
        <div class="field" style="flex: 1 1 240px">
          <label for="dataset-name">Tên Dataset</label>
          <input
            id="dataset-name"
            v-model="name"
            type="text"
            placeholder="Ví dụ: BDD100K Demo 30 ảnh"
            :disabled="submitting"
          />
        </div>

        <div class="field">
          <label for="dataset-split">Split</label>
          <select id="dataset-split" v-model="split" :disabled="submitting">
            <option value="demo">demo (≥30 ảnh)</option>
            <option value="train">train</option>
            <option value="val">val</option>
            <option value="test">test (chặn cập nhật MemoryStat)</option>
          </select>
        </div>

        <div class="field" style="flex: 1 1 260px">
          <label for="dataset-files">File ảnh hoặc archive .zip</label>
          <input
            id="dataset-files"
            type="file"
            multiple
            accept=".zip,.jpg,.jpeg,.png,.bmp,.webp"
            :disabled="submitting"
            @change="onFileChange"
          />
        </div>

        <button
          type="submit"
          class="btn btn-primary"
          data-testid="upload-submit-btn"
          :disabled="submitting"
        >
          {{ submitting ? 'Đang kiểm tra & tải lên...' : 'Upload Dataset' }}
        </button>
      </div>

      <div v-if="split === 'test'" class="alert-info">
        Lưu ý (R09): Dữ liệu thuộc split <code>test</code> sẽ chỉ dùng đánh giá độc lập, hệ thống
        Backend sẽ chặn cập nhật <code>MemoryStat</code> từ các ảnh này.
      </div>

      <div class="class-map-toggle">
        <button type="button" class="btn" @click="showClassMapEditor = !showClassMapEditor">
          {{ showClassMapEditor ? 'Ẩn class_map JSON' : 'Xem / Chỉnh class_map JSON (BDD100K)' }}
        </button>
        <span v-if="selectedFiles.length > 0" class="muted">
          Đã chọn {{ selectedFiles.length }} file
        </span>
      </div>

      <div v-if="showClassMapEditor" class="field" style="margin-top: 10px">
        <label for="class-map-json">class_map (JSON)</label>
        <textarea
          id="class-map-json"
          v-model="classMapText"
          rows="7"
          class="mono"
          :disabled="submitting"
        />
        <span v-if="parsedClassMap.error" class="muted" style="color: var(--danger)">
          {{ parsedClassMap.error }}
        </span>
      </div>
    </form>

    <div v-if="lastResult" class="upload-summary" data-testid="upload-summary">
      <h4>Kết quả kiểm tra Upload ({{ lastResult.id }})</h4>
      <div class="summary-pills">
        <span class="badge badge-verified">Hợp lệ: {{ lastResult.valid_image_count }}</span>
        <span class="badge badge-danger">Ảnh lỗi / không hỗ trợ: {{ lastResult.corrupt_count }}</span>
        <span class="badge badge-provisional">Trùng SHA-256: {{ lastResult.duplicate_count }}</span>
      </div>

      <table v-if="lastResult.invalid_files.length > 0" class="data-table" style="margin-top: 10px">
        <thead>
          <tr>
            <th>File bị bỏ qua</th>
            <th>Loại lỗi</th>
            <th>Lý do chi tiết</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="item in lastResult.invalid_files" :key="item.file_name + item.reason">
            <td class="mono">{{ item.file_name }}</td>
            <td>
              <span class="badge badge-danger">{{ item.category }}</span>
            </td>
            <td>{{ item.reason }}</td>
          </tr>
        </tbody>
      </table>
    </div>
  </section>
</template>

<style scoped>
.class-map-toggle {
  display: flex;
  align-items: center;
  gap: 12px;
}

.upload-summary {
  margin-top: 14px;
  padding-top: 12px;
  border-top: 1px solid var(--border);
}

.upload-summary h4 {
  margin: 0 0 8px;
}

.summary-pills {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}
</style>
