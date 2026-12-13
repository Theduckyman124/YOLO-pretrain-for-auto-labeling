<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { apiClient } from '@/api/client'
import { BDD100K_CLASS_MAP } from '@/mocks/fixtures'
import type { ClassMap, Dataset, DatasetSplit, Job } from '@/types/api'

interface QueuedFile {
  id: string
  file: File
  isZip: boolean
  previewUrl: string | null
}

const props = withDefaults(
  defineProps<{
    autoStartJob?: boolean
  }>(),
  {
    autoStartJob: false,
  },
)

const emit = defineEmits<{
  (e: 'uploaded', dataset: Dataset): void
  (e: 'job-started', payload: { dataset: Dataset; job: Job }): void
}>()

const IMAGE_EXT = /\.(jpg|jpeg|png|bmp|webp)$/i

function buildDefaultBatchName(): string {
  const now = new Date()
  const pad = (n: number) => String(n).padStart(2, '0')
  return `Auto-Label ${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())} ${pad(now.getHours())}:${pad(now.getMinutes())}`
}

const name = ref(buildDefaultBatchName())
const split = ref<DatasetSplit>('train')
const maxActions = ref(1)
const budgetMs = ref(50000)
const auditSeed = ref(42)
const auditRatio = ref(0.05)

const queuedFiles = ref<QueuedFile[]>([])
const classMapText = ref(JSON.stringify(BDD100K_CLASS_MAP, null, 2))
const showAdvanced = ref(false)
const isDragging = ref(false)
const submitting = ref(false)
const errorMessage = ref<string | null>(null)
const lastResult = ref<Dataset | null>(null)

const selectedFiles = computed(() => queuedFiles.value.map((q) => q.file))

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

const validRatioPct = computed(() => {
  if (!lastResult.value) return 0
  const sum =
    lastResult.value.valid_image_count +
    lastResult.value.corrupt_count +
    lastResult.value.duplicate_count
  return sum > 0 ? Math.round((lastResult.value.valid_image_count / sum) * 100) : 0
})

function createPreview(file: File): string | null {
  if (!IMAGE_EXT.test(file.name) || file.size === 0) return null
  if (typeof URL !== 'undefined' && typeof URL.createObjectURL === 'function') {
    try {
      return URL.createObjectURL(file)
    } catch {
      return null
    }
  }
  return null
}

function revokePreview(url: string | null): void {
  if (url && typeof URL !== 'undefined' && typeof URL.revokeObjectURL === 'function') {
    try {
      URL.revokeObjectURL(url)
    } catch {
      // Ignore cleanup errors in non-browser test environments
    }
  }
}

function addFiles(files: File[], replace = false): void {
  if (replace) {
    clearAllFiles()
  }
  const incoming: QueuedFile[] = files.map((file, idx) => ({
    id: `${file.name}-${file.size}-${Date.now()}-${idx}`,
    file,
    isZip: file.name.toLowerCase().endsWith('.zip'),
    previewUrl: createPreview(file),
  }))
  queuedFiles.value = [...queuedFiles.value, ...incoming]
  errorMessage.value = null
}

function removeFile(id: string): void {
  const target = queuedFiles.value.find((q) => q.id === id)
  if (target) {
    revokePreview(target.previewUrl)
  }
  queuedFiles.value = queuedFiles.value.filter((q) => q.id !== id)
}

function clearAllFiles(): void {
  for (const item of queuedFiles.value) {
    revokePreview(item.previewUrl)
  }
  queuedFiles.value = []
}

function onFileChange(event: Event): void {
  const input = event.target as HTMLInputElement
  const files = input.files ? Array.from(input.files) : []
  if (files.length > 0) {
    addFiles(files, false)
  }
}

function onFolderChange(event: Event): void {
  const input = event.target as HTMLInputElement
  const files = input.files ? Array.from(input.files) : []
  if (files.length > 0) {
    addFiles(files, false)
  }
}

function onDrop(event: DragEvent): void {
  isDragging.value = false
  if (event.dataTransfer?.files && event.dataTransfer.files.length > 0) {
    addFiles(Array.from(event.dataTransfer.files), false)
  }
}

function formatSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
}

async function runUpload(startJobAfterUpload: boolean): Promise<void> {
  errorMessage.value = null

  if (!name.value.trim()) {
    errorMessage.value = 'Vui lòng nhập tên batch ảnh.'
    return
  }
  if (selectedFiles.value.length === 0) {
    errorMessage.value = 'Vui lòng chọn ảnh hoặc file ZIP trước khi tải lên.'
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

    if (startJobAfterUpload && dataset.valid_image_count > 0) {
      const job = await apiClient.createJob({
        dataset_id: dataset.id,
        max_actions: Number(maxActions.value),
        budget_ms: Number(budgetMs.value),
        audit_seed: Number(auditSeed.value),
        audit_ratio: Number(auditRatio.value),
      })
      emit('job-started', { dataset, job })
    }
  } catch (err) {
    errorMessage.value = err instanceof Error ? err.message : 'Lỗi không xác định khi tải ảnh lên.'
  } finally {
    submitting.value = false
  }
}

async function handleSubmit(): Promise<void> {
  await runUpload(props.autoStartJob)
}

onMounted(() => {
  void apiClient
    .getDefaultClassMap()
    .then((map) => {
      if (map && Object.keys(map).length > 0) {
        classMapText.value = JSON.stringify(map, null, 2)
      }
    })
    .catch(() => {
      // Keep local contracts/class_map.json fallback when offline
    })
})

onUnmounted(() => {
  clearAllFiles()
})
</script>

<template>
  <section class="card" data-testid="dataset-uploader">
    <div class="card-header">
      <div>
        <h3 style="margin-bottom: 3px">Chọn ảnh cần Model tự động gán nhãn</h3>
        <span class="muted" style="font-size: 12.5px">
          Kéo thả 1 hoặc nhiều ảnh (<code>.jpg</code>, <code>.png</code>, <code>.webp</code>), chọn cả thư mục hoặc nạp file <code>.zip</code>.
        </span>
      </div>
      <div style="display: flex; gap: 8px; flex-wrap: wrap">
        <label class="btn btn-sm folder-btn">
          Chọn thư mục ảnh
          <input
            type="file"
            webkitdirectory
            multiple
            class="dropzone-input"
            :disabled="submitting"
            @change="onFolderChange"
          />
        </label>
        <button type="button" class="btn btn-sm" @click="showAdvanced = !showAdvanced">
          {{ showAdvanced ? 'Ẩn cấu hình nâng cao' : 'Cấu hình nâng cao' }}
        </button>
      </div>
    </div>

    <div v-if="errorMessage" class="alert-error" role="alert" data-testid="upload-error">
      {{ errorMessage }}
    </div>

    <form @submit.prevent="handleSubmit">
      <div
        class="dropzone"
        :class="{ dragging: isDragging, 'has-files': queuedFiles.length > 0 }"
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
          <div class="upload-icon-well" aria-hidden="true">
            <svg width="26" height="26" viewBox="0 0 24 24" fill="none">
              <path
                d="M12 16V4m0 0-4 4m4-4 4 4M4 17v2a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-2"
                stroke="currentColor"
                stroke-width="2"
                stroke-linecap="round"
                stroke-linejoin="round"
              />
            </svg>
          </div>
          <span class="dropzone-title">
            {{
              queuedFiles.length > 0
                ? `Đã chọn ${queuedFiles.length} file — bấm để thêm ảnh hoặc kéo thả tiếp`
                : 'Kéo thả ảnh / file ZIP vào đây hoặc bấm để chọn từ máy'
            }}
          </span>
          <span class="dropzone-sub">
            Hệ thống tự kiểm tra ảnh hỏng, lọc ảnh trùng SHA-256 và chặn ZIP path traversal trước khi đưa vào YOLO
          </span>
        </label>
      </div>

      <div v-if="queuedFiles.length > 0" class="preview-section" data-testid="selected-images-preview">
        <div class="preview-bar">
          <strong>Danh sách ảnh chuẩn bị gán nhãn ({{ queuedFiles.length }} file)</strong>
          <button type="button" class="btn btn-sm" :disabled="submitting" @click="clearAllFiles">
            Xóa tất cả
          </button>
        </div>

        <div class="preview-grid">
          <div v-for="item in queuedFiles.slice(0, 12)" :key="item.id" class="preview-card">
            <div class="preview-thumb-box">
              <img
                v-if="item.previewUrl"
                :src="item.previewUrl"
                :alt="item.file.name"
                class="preview-thumb"
              />
              <div v-else class="preview-placeholder mono">
                {{ item.isZip ? 'ZIP ARCHIVE' : (item.file.name.split('.').pop()?.toUpperCase() || 'FILE') }}
              </div>
              <button
                type="button"
                class="remove-btn"
                title="Bỏ file này"
                :disabled="submitting"
                @click="removeFile(item.id)"
              >
                ×
              </button>
            </div>
            <div class="preview-caption">
              <span class="mono preview-name" :title="item.file.name">{{ item.file.name }}</span>
              <span class="muted" style="font-size: 11px">{{ formatSize(item.file.size) }}</span>
            </div>
          </div>

          <div v-if="queuedFiles.length > 12" class="preview-more">
            <strong>+{{ queuedFiles.length - 12 }}</strong>
            <span>ảnh khác đã sẵn sàng</span>
          </div>
        </div>
      </div>

      <div class="action-bar">
        <div class="field field-batch-name">
          <label for="dataset-name">Tên đợt gán nhãn (Batch)</label>
          <input
            id="dataset-name"
            v-model="name"
            type="text"
            placeholder="Ví dụ: Giao thông Quận 1 — 50 ảnh"
            :disabled="submitting"
          />
        </div>

        <div class="field field-num-sm">
          <label for="upload-max-actions">max_actions</label>
          <input
            id="upload-max-actions"
            v-model.number="maxActions"
            type="number"
            min="0"
            max="10"
            :disabled="submitting"
          />
        </div>

        <div class="field field-num-md">
          <label for="upload-budget-ms">budget_ms</label>
          <input
            id="upload-budget-ms"
            v-model.number="budgetMs"
            type="number"
            min="1000"
            step="1000"
            :disabled="submitting"
          />
        </div>

        <div class="submit-actions">
          <button
            type="submit"
            class="btn btn-primary submit-btn-main"
            data-testid="upload-submit-btn"
            :disabled="submitting"
          >
            {{
              submitting
                ? 'Đang gửi ảnh vào Model...'
                : autoStartJob
                  ? 'Upload & Chạy Model Auto-Label'
                  : 'Upload & Kiểm tra ảnh'
            }}
          </button>
          <button
            v-if="autoStartJob"
            type="button"
            class="btn submit-btn-alt"
            data-testid="upload-validate-only-btn"
            :disabled="submitting"
            @click="runUpload(false)"
          >
            Chỉ kiểm tra ảnh
          </button>
        </div>
      </div>

      <div v-if="showAdvanced" class="advanced-box">
        <div class="form-row">
          <div class="field field-split">
            <label for="dataset-split">Split (theo chuẩn Backend)</label>
            <select id="dataset-split" v-model="split" :disabled="submitting">
              <option value="train">train (mặc định)</option>
              <option value="val">val</option>
              <option value="calibration">calibration</option>
              <option value="test">test (chặn cập nhật MemoryStat)</option>
              <option value="unassigned">unassigned</option>
            </select>
          </div>
          <div class="field field-num-sm">
            <label for="upload-audit-seed">audit_seed</label>
            <input id="upload-audit-seed" v-model.number="auditSeed" type="number" :disabled="submitting" />
          </div>
          <div class="field field-num-md">
            <label for="upload-audit-ratio">audit_ratio (0–1)</label>
            <input
              id="upload-audit-ratio"
              v-model.number="auditRatio"
              type="number"
              min="0"
              max="1"
              step="0.05"
              :disabled="submitting"
            />
          </div>
        </div>

        <div v-if="split === 'test'" class="alert-info">
          <strong>Ràng buộc R09:</strong> Ảnh đánh dấu split <code>test</code> sẽ bị Backend chặn cập nhật
          <code>MemoryStat</code>.
        </div>

        <div class="field">
          <label for="class-map-json">class_map (JSON — khớp nhãn weights đã train trên Colab)</label>
          <textarea
            id="class-map-json"
            v-model="classMapText"
            rows="5"
            class="mono"
            :disabled="submitting"
          />
          <span v-if="parsedClassMap.error" style="color: var(--danger); font-size: 12.5px">
            {{ parsedClassMap.error }}
          </span>
        </div>
      </div>
    </form>

    <div v-if="lastResult" class="upload-summary" data-testid="upload-summary">
      <div class="card-header" style="margin-bottom: 10px">
        <div style="display: flex; align-items: center; gap: 10px; flex-wrap: wrap">
          <h4 style="margin: 0; font-size: 14px">Kết quả tiếp nhận ảnh</h4>
          <code class="mono">{{ lastResult.id }}</code>
          <span class="muted" style="font-size: 12px">Tỷ lệ ảnh hợp lệ: {{ validRatioPct }}%</span>
        </div>
        <div class="summary-pills">
          <span class="badge badge-verified">Hợp lệ: {{ lastResult.valid_image_count }}</span>
          <span class="badge badge-danger">Ảnh lỗi / không hỗ trợ: {{ lastResult.corrupt_count }}</span>
          <span class="badge badge-provisional">Trùng SHA-256: {{ lastResult.duplicate_count }}</span>
        </div>
      </div>

      <div class="health-bar">
        <div class="health-bar-fill" :style="{ width: `${validRatioPct}%` }" />
      </div>

      <div v-if="lastResult.invalid_files.length > 0" class="table-wrap" style="margin-top: 12px">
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
.folder-btn {
  position: relative;
  overflow: hidden;
  cursor: pointer;
}

.dropzone {
  position: relative;
  border: 1.5px dashed var(--border-strong);
  border-radius: var(--radius);
  background: var(--bg);
  padding: 24px 20px;
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  text-align: center;
  transition: border-color 0.14s ease, background-color 0.14s ease;
}

.dropzone:hover,
.dropzone.dragging {
  border-color: var(--accent);
  background: var(--accent-soft);
}

.dropzone.has-files {
  border-style: solid;
  border-color: var(--border-strong);
  padding: 16px 20px;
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
  gap: 8px;
  width: 100%;
}

.upload-icon-well {
  width: 40px;
  height: 40px;
  border-radius: var(--radius);
  background: var(--surface);
  border: 1px solid var(--border);
  color: var(--text-secondary);
  display: grid;
  place-items: center;
}

.dropzone-title {
  font-weight: 600;
  font-size: 14.5px;
  color: var(--text);
}

.dropzone-sub {
  font-size: 12px;
  color: var(--text-muted);
}

.preview-section {
  margin-top: 16px;
  padding: 14px;
  border-radius: var(--radius-sm);
  border: 1px solid var(--border);
  background: var(--bg-elevated);
}

.preview-bar {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 10px;
  margin-bottom: 12px;
  font-size: 13px;
}

.preview-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(min(100%, 135px), 1fr));
  gap: 10px;
}

.preview-card {
  border: 1px solid var(--border);
  border-radius: 9px;
  overflow: hidden;
  background: var(--surface-solid);
}

.preview-thumb-box {
  position: relative;
  width: 100%;
  aspect-ratio: 16 / 10;
  background: #121215;
  display: grid;
  place-items: center;
}

.preview-thumb {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
}

.preview-placeholder {
  font-size: 11px;
  font-weight: 700;
  color: #38bdf8;
  letter-spacing: 0.04em;
}

.remove-btn {
  position: absolute;
  top: 5px;
  right: 5px;
  width: 22px;
  height: 22px;
  border-radius: 50%;
  border: 1px solid rgba(255, 255, 255, 0.25);
  background: rgba(15, 23, 42, 0.82);
  color: #ffffff;
  font-size: 14px;
  line-height: 1;
  display: grid;
  place-items: center;
}

.remove-btn:hover {
  background: #dc2626;
  border-color: #dc2626;
}

.preview-caption {
  padding: 6px 8px;
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.preview-name {
  font-size: 11px;
  color: var(--text);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.preview-more {
  border: 1px dashed var(--border-strong);
  border-radius: 9px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 3px;
  padding: 12px;
  color: var(--text-muted);
  font-size: 12px;
}

.preview-more strong {
  font-size: 18px;
  color: var(--primary-hover);
}

.action-bar {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-end;
  gap: 12px;
  margin-top: 16px;
}

.field-batch-name {
  flex: 1 1 240px;
}

.field-split {
  flex: 1 1 220px;
  max-width: 260px;
}

.field-num-sm {
  flex: 0 1 120px;
  min-width: 100px;
}

.field-num-md {
  flex: 0 1 140px;
  min-width: 115px;
}

.submit-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.submit-btn-main {
  padding: 9px 18px;
}

.submit-btn-alt {
  padding: 9px 14px;
}

@media (max-width: 640px) {
  .dropzone {
    padding: 18px 14px;
  }

  .field-batch-name,
  .field-split {
    flex: 1 1 100%;
    max-width: 100%;
  }

  .field-num-sm,
  .field-num-md {
    flex: 1 1 calc(50% - 6px);
    min-width: 0;
  }

  .submit-actions {
    width: 100%;
  }

  .submit-btn-main,
  .submit-btn-alt {
    flex: 1 1 100%;
    width: 100%;
  }
}

.advanced-box {
  margin-top: 16px;
  padding: 14px;
  border-radius: var(--radius-sm);
  border: 1px solid var(--border);
  background: var(--surface-muted);
}

.upload-summary {
  margin-top: 18px;
  padding-top: 16px;
  border-top: 1px solid var(--border);
}

.summary-pills {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.health-bar {
  height: 6px;
  border-radius: 999px;
  background: var(--surface-muted);
  overflow: hidden;
}

.health-bar-fill {
  height: 100%;
  background: var(--ok);
  transition: width 0.25s ease;
}
</style>
