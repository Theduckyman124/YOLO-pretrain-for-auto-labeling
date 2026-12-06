<script setup lang="ts">
import { ref } from 'vue'
import { apiClient } from '@/api/client'
import type { CocoDatasetJson, CocoExportScope, CvatImportResult } from '@/types/api'

const props = defineProps<{
  datasetId: string
}>()

const emit = defineEmits<{
  (e: 'imported', result: CvatImportResult): void
}>()

const exportScope = ref<CocoExportScope>('provisional')
const exporting = ref(false)
const lastExport = ref<CocoDatasetJson | null>(null)
const showCvatGuide = ref(false)

const importing = ref(false)
const importFile = ref<File | null>(null)
const reviewBatchId = ref(`cvat-${Date.now()}`)
const importResult = ref<CvatImportResult | null>(null)
const errorMessage = ref<string | null>(null)

function triggerJsonDownload(filename: string, data: unknown): void {
  if (typeof URL === 'undefined' || typeof URL.createObjectURL !== 'function') return
  const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = filename
  document.body.appendChild(link)
  link.click()
  document.body.removeChild(link)
  URL.revokeObjectURL(url)
}

async function handleExport(): Promise<void> {
  if (!props.datasetId) return
  exporting.value = true
  errorMessage.value = null
  try {
    const coco = await apiClient.exportCoco(props.datasetId, exportScope.value)
    lastExport.value = coco
    triggerJsonDownload(`m24_${props.datasetId}_${exportScope.value}_coco.json`, coco)
  } catch (err) {
    errorMessage.value = err instanceof Error ? err.message : 'Export COCO thất bại.'
  } finally {
    exporting.value = false
  }
}

function onImportFileChange(event: Event): void {
  const input = event.target as HTMLInputElement
  importFile.value = input.files?.[0] ?? null
  reviewBatchId.value = `cvat-${Date.now()}`
  errorMessage.value = null
}

async function handleImport(): Promise<void> {
  if (!props.datasetId || !importFile.value) {
    errorMessage.value = 'Vui lòng chọn file COCO 1.0 JSON đã chỉnh sửa từ CVAT.'
    return
  }
  importing.value = true
  errorMessage.value = null
  try {
    const res = await apiClient.importCvatReview(
      props.datasetId,
      importFile.value,
      reviewBatchId.value,
    )
    importResult.value = res
    emit('imported', res)
  } catch (err) {
    errorMessage.value = err instanceof Error ? err.message : 'Import review từ CVAT thất bại.'
  } finally {
    importing.value = false
  }
}
</script>

<template>
  <section class="card cvat-card" data-testid="coco-import-export">
    <div class="card-header">
      <div>
        <h3 style="margin-bottom: 3px">Vòng lặp Convert &amp; CVAT Import / Human Correction</h3>
        <span class="muted" style="font-size: 12.5px">
          Đúng luồng đề bài M24: <code>Inference → Convert COCO 1.0 → CVAT Human Correction → Import Review (VERIFIED)</code>.
        </span>
      </div>
      <button type="button" class="btn btn-sm" @click="showCvatGuide = !showCvatGuide">
        {{ showCvatGuide ? 'Ẩn hướng dẫn CVAT' : 'Hướng dẫn 3 bước CVAT' }}
      </button>
    </div>

    <div v-if="showCvatGuide" class="alert-info" style="margin-bottom: 14px">
      <strong>Quy trình chuẩn CVAT (COCO 1.0):</strong>
      <ol style="margin: 6px 0 0; padding-left: 18px">
        <li>Chọn <code>provisional</code> bên trái và bấm <strong>Export COCO 1.0 JSON cho CVAT</strong> để tải file <code>.json</code>.</li>
        <li>Trên CVAT: mở Task chứa bộ ảnh BDD100K → <em>Actions → Upload annotations → COCO 1.0</em> → người gán nhãn sửa/thêm/xóa box.</li>
        <li>Trên CVAT: <em>Actions → Export task dataset → COCO 1.0</em>, rồi tải file <code>instances_default.json</code> vào ô <strong>Import Review từ CVAT</strong> bên phải để tạo bản <code>VERIFIED</code> &amp; cập nhật Benchmark.</li>
      </ol>
    </div>

    <div v-if="errorMessage" class="alert-error" role="alert" data-testid="coco-error">
      {{ errorMessage }}
    </div>

    <div class="grid-2">
      <div class="subpanel">
        <h4>1. Convert &amp; Export COCO 1.0 cho CVAT</h4>
        <div class="form-row" style="margin-bottom: 10px">
          <div class="field" style="flex: 1 1 160px">
            <label for="coco-scope-select">Phạm vi xuất nhãn</label>
            <select id="coco-scope-select" v-model="exportScope" :disabled="exporting">
              <option value="provisional">provisional (nhãn máy đề xuất → sửa trên CVAT)</option>
              <option value="verified">verified (chỉ nhãn đã con người xác minh)</option>
              <option value="all">all (toàn bộ ảnh mới nhất)</option>
            </select>
          </div>
          <button
            type="button"
            class="btn btn-primary"
            data-testid="export-coco-btn"
            :disabled="exporting || !datasetId"
            @click="handleExport"
          >
            {{ exporting ? 'Đang chuyển đổi...' : 'Export COCO 1.0 JSON' }}
          </button>
        </div>

        <div v-if="lastExport" class="export-meta" data-testid="export-coco-summary">
          <span class="badge badge-verified">{{ lastExport.images.length }} ảnh</span>
          <span class="badge badge-info">{{ lastExport.annotations.length }} annotations (xywh)</span>
          <span class="badge badge-neutral">{{ lastExport.categories.length }} lớp BDD100K</span>
        </div>
      </div>

      <div class="subpanel">
        <h4>2. Import Review từ CVAT (<code>POST /import-review</code>)</h4>
        <div class="form-row" style="margin-bottom: 10px">
          <div class="field" style="flex: 1 1 180px">
            <label for="cvat-import-input">File COCO JSON từ CVAT</label>
            <input
              id="cvat-import-input"
              type="file"
              accept=".json,application/json"
              :disabled="importing"
              @change="onImportFileChange"
            />
          </div>
          <button
            type="button"
            class="btn btn-primary"
            data-testid="import-coco-btn"
            :disabled="importing || !importFile"
            @click="handleImport"
          >
            {{ importing ? 'Đang đối chiếu...' : 'Import Review (VERIFIED)' }}
          </button>
        </div>

        <div v-if="importResult" class="export-meta" data-testid="import-coco-summary">
          <span class="badge badge-verified">
            {{ importResult.verified_versions_created }} bản VERIFIED
          </span>
          <span class="badge badge-info">
            {{ importResult.total_boxes_imported }} box • Correction rate: {{ Math.round(importResult.correction_rate * 100) }}%
          </span>
          <span v-if="importResult.memory_updated" class="badge badge-verified">
            MemoryStat đã cập nhật
          </span>
          <span v-else-if="importResult.idempotent_replay" class="badge badge-provisional">
            Idempotent replay
          </span>
          <span v-if="importResult.errors.length > 0" class="badge badge-danger">
            {{ importResult.errors.length }} cảnh báo lệch ID
          </span>
        </div>
      </div>
    </div>
  </section>
</template>

<style scoped>
.cvat-card {
  border-color: var(--border);
}

.subpanel {
  background: var(--bg);
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  padding: 14px;
}

.subpanel h4 {
  margin: 0 0 10px;
  font-size: 13.5px;
}

.export-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}
</style>

