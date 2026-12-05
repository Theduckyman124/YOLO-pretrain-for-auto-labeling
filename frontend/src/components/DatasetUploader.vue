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
const isDragging = ref(false)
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

function onDrop(event: DragEvent): void {
  isDragging.value = false
  if (event.dataTransfer?.files && event.dataTransfer.files.length > 0) {
    selectedFiles.value = Array.from(event.dataTransfer.files)
    errorMessage.value = null
  }
}

function formatSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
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
    <div class="card-header">
      <div>
        <h3 style="margin-bottom: 2px">Tải lên Dataset BDD100K</h3>
        <span class="muted" style="font-size: 12.5px">
          Hỗ trợ archive <code>.zip</code> hoặc chọn nhiều ảnh; tự lọc file hỏng, trùng SHA-256 và chặn ZIP path traversal.
        </span>
      </div>
      <button type="button" class="btn btn-sm" @click="showClassMapEditor = !showClassMapEditor">
        {{ showClassMapEditor ? 'Ẩn class_map JSON' : 'Cấu hình class_map (10 lớp)' }}
      </button>
    </div>

    <div v-if="errorMessage" class="alert-error" role="alert" data-testid="upload-error">
      {{ errorMessage }}
    </div>

    <form @submit.prevent="handleSubmit">
      <div class="upload-layout">
        <div
          class="dropzone"
          :class="{ dragging: isDragging, 'has-files': selectedFiles.length > 0 }"
          @dragover.prevent="isDragging = true"
          @dragleave.prevent="isDragging = false"
          @drop.prevent="onDrop"
        >
          <input
            id="dataset-files"
            type="file"
            multiple
            accept=".zip,.jpg,.jpeg,.png,.bmp,.webp"
            class="dropzone-input"
            :disabled="submitting"
            @change="onFileChange"
          />
          <label for="dataset-files" class="dropzone-label">
            <svg width="28" height="28" viewBox="0 0 24 24" fill="none" aria-hidden="true">
              <path
                d="M12 16V4m0 0-4 4m4-4 4 4M4 17v2a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-2"
                stroke="#4f46e5"
                stroke-width="1.8"
                stroke-linecap="round"
                stroke-linejoin="round"
              />
            </svg>
            <span class="dropzone-title">
              {{ selectedFiles.length > 0 ? `Đã chọn ${selectedFiles.length} file` : 'Kéo thả file ZIP / ảnh vào đây hoặc bấm để chọn' }}
            </span>
            <span class="dropzone-sub">
              Định dạng: .zip, .jpg, .jpeg, .png, .bmp, .webp
            </span>
          </label>

          <div v-if="selectedFiles.length > 0" class="file-chips">
            <span v-for="file in selectedFiles.slice(0, 6)" :key="file.name + file.size" class="file-chip mono">
              {{ file.name }} <small>({{ formatSize(file.size) }})</small>
            </span>
            <span v-if="selectedFiles.length > 6" class="file-chip">
              +{{ selectedFiles.length - 6 }} file khác
            </span>
          </div>
        </div>

        <div class="meta-col">
          <div class="field">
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
            <label for="dataset-split">Split dữ liệu</label>
            <select id="dataset-split" v-model="split" :disabled="submitting">
              <option value="demo">demo (≥30 ảnh kiểm thử E2E)</option>
              <option value="train">train</option>
              <option value="val">val</option>
              <option value="test">test (chặn cập nhật MemoryStat)</option>
            </select>
          </div>

          <button
            type="submit"
            class="btn btn-primary"
            style="width: 100%; padding: 9px 14px"
            data-testid="upload-submit-btn"
            :disabled="submitting"
          >
            {{ submitting ? 'Đang kiểm tra & tải lên...' : 'Upload & Kiểm tra Dataset' }}
          </button>
        </div>
      </div>

      <div v-if="split === 'test'" class="alert-info" style="margin-top: 12px; margin-bottom: 0">
        <strong>Ràng buộc R09:</strong> Dữ liệu thuộc split <code>test</code> chỉ dùng đánh giá độc lập;
        Backend tuyệt đối không cập nhật <code>MemoryStat</code> từ các ảnh này.
      </div>

      <div v-if="showClassMapEditor" class="field" style="margin-top: 14px">
        <label for="class-map-json">class_map (JSON — đồng bộ BDD100K)</label>
        <textarea
          id="class-map-json"
          v-model="classMapText"
          rows="6"
          class="mono"
          :disabled="submitting"
        />
        <span v-if="parsedClassMap.error" style="color: var(--danger); font-size: 12.5px">
          {{ parsedClassMap.error }}
        </span>
      </div>
    </form>

    <div v-if="lastResult" class="upload-summary" data-testid="upload-summary">
      <div class="card-header" style="margin-bottom: 10px">
        <h4 style="margin: 0; font-size: 14px">
          Kết quả Validate • <code class="mono">{{ lastResult.id }}</code>
        </h4>
        <div class="summary-pills">
          <span class="badge badge-verified">Hợp lệ: {{ lastResult.valid_image_count }}</span>
          <span class="badge badge-danger">Ảnh lỗi / không hỗ trợ: {{ lastResult.corrupt_count }}</span>
          <span class="badge badge-provisional">Trùng SHA-256: {{ lastResult.duplicate_count }}</span>
        </div>
      </div>

      <div v-if="lastResult.invalid_files.length > 0" class="table-wrap">
        <table class="data-table">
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
              <td><span class="badge badge-danger">{{ item.category }}</span></td>
              <td>{{ item.reason }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </section>
</template>

<style scoped>
.upload-layout {
  display: grid;
  grid-template-columns: minmax(0, 1.5fr) minmax(250px, 1fr);
  gap: 16px;
  align-items: stretch;
}

@media (max-width: 780px) {
  .upload-layout {
    grid-template-columns: 1fr;
  }
}

.dropzone {
  position: relative;
  border: 2px dashed var(--border-strong);
  border-radius: var(--radius);
  background: var(--bg-subtle);
  padding: 18px;
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  text-align: center;
  transition: all 0.16s ease;
}

.dropzone:hover,
.dropzone.dragging {
  border-color: var(--primary);
  background: var(--primary-soft);
}

.dropzone.has-files {
  border-style: solid;
  border-color: var(--primary-border);
  background: #fafbff;
}

.dropzone-input {
  position: absolute;
  width: 1px;
  height: 1px;
  opacity: 0;
  overflow: hidden;
}

.dropzone-label {
  cursor: pointer;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
  width: 100%;
}

.dropzone-title {
  font-weight: 600;
  font-size: 13.5px;
  color: var(--text);
}

.dropzone-sub {
  font-size: 12px;
  color: var(--text-muted);
}

.file-chips {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 6px;
  margin-top: 10px;
}

.file-chip {
  font-size: 11.5px;
  background: var(--surface);
  border: 1px solid var(--border-strong);
  padding: 2px 8px;
  border-radius: 999px;
  color: var(--text-secondary);
}

.meta-col {
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 12px;
}

.upload-summary {
  margin-top: 16px;
  padding-top: 14px;
  border-top: 1px solid var(--border);
}

.summary-pills {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}
</style>
