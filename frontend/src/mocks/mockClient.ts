import type {
  ActionEvent,
  CreateJobPayload,
  Dataset,
  DatasetUploadPayload,
  HealthResponse,
  ImageAnnotationsResponse,
  ImageItem,
  InvalidFileItem,
  Job,
  MemoryStat,
  MetricsSummary,
} from '@/types/api'
import { ApiClientError } from '@/api/http'
import {
  BDD100K_CLASS_MAP,
  MOCK_ACTION_EVENTS,
  MOCK_DATASETS,
  MOCK_IMAGES,
  MOCK_JOBS,
  MOCK_MEMORY_STATS,
  MOCK_METRICS_SUMMARY,
  MOCK_VERSIONS_BY_IMAGE,
} from '@/mocks/fixtures'

const ALLOWED_IMAGE_EXT = /\.(jpg|jpeg|png|bmp|webp)$/i

function clone<T>(value: T): T {
  return JSON.parse(JSON.stringify(value)) as T
}

export class MockApiClient {
  private datasets: Dataset[] = clone(MOCK_DATASETS)
  private jobs: Job[] = clone(MOCK_JOBS)
  private images: ImageItem[] = clone(MOCK_IMAGES)
  private pollCounts = new Map<string, number>()

  reset(): void {
    this.datasets = clone(MOCK_DATASETS)
    this.jobs = clone(MOCK_JOBS)
    this.images = clone(MOCK_IMAGES)
    this.pollCounts.clear()
  }

  async getHealth(): Promise<HealthResponse> {
    return {
      status: 'ok',
      db: 'mock-memory',
      mode: 'MOCK',
      version: '0.1.0-mock',
    }
  }

  async listDatasets(): Promise<Dataset[]> {
    return clone(this.datasets)
  }

  async uploadDataset(payload: DatasetUploadPayload): Promise<Dataset> {
    if (!payload.name.trim()) {
      throw new ApiClientError(400, 'VALIDATION_ERROR', 'Tên dataset không được để trống.')
    }
    if (payload.files.length === 0) {
      throw new ApiClientError(400, 'EMPTY_UPLOAD', 'Vui lòng chọn ít nhất 1 file ảnh hoặc file ZIP.')
    }

    const invalidFiles: InvalidFileItem[] = []
    const seenKeys = new Set<string>()
    let validCount = 0
    let corruptCount = 0
    let duplicateCount = 0

    for (const file of payload.files) {
      const lower = file.name.toLowerCase()
      if (file.name.includes('..') || lower.includes('traversal')) {
        throw new ApiClientError(
          400,
          'ZIP_PATH_TRAVERSAL',
          `Từ chối file không an toàn (nghi ngờ ZIP path traversal): ${file.name}`,
        )
      }

      if (lower.endsWith('.zip')) {
        // Simulate extracting a 30-image demo ZIP containing 1 corrupt + 1 duplicate
        validCount += 30
        corruptCount += 1
        duplicateCount += 1
        invalidFiles.push(
          {
            file_name: `${file.name}:corrupt_sample.jpg`,
            reason: 'Ảnh bị lỗi định dạng hoặc kích thước 0 byte',
            category: 'corrupt',
          },
          {
            file_name: `${file.name}:dup_sample.jpg`,
            reason: 'Trùng SHA-256 trong cùng archive',
            category: 'duplicate_sha256',
          },
        )
        continue
      }

      if (!ALLOWED_IMAGE_EXT.test(file.name)) {
        corruptCount += 1
        invalidFiles.push({
          file_name: file.name,
          reason: 'Định dạng không hỗ trợ (chỉ nhận .jpg, .jpeg, .png, .bmp, .webp, .zip)',
          category: 'unsupported_format',
        })
        continue
      }

      if (file.size === 0 || lower.includes('corrupt')) {
        corruptCount += 1
        invalidFiles.push({
          file_name: file.name,
          reason: 'File ảnh hỏng hoặc dung lượng 0 byte',
          category: 'corrupt',
        })
        continue
      }

      const key = `${file.size}:${file.name.replace(/_copy(?=\.)/i, '')}`
      if (seenKeys.has(key) || lower.includes('dup')) {
        duplicateCount += 1
        invalidFiles.push({
          file_name: file.name,
          reason: 'Ảnh trùng SHA-256 với ảnh đã tải lên',
          category: 'duplicate_sha256',
        })
        continue
      }

      seenKeys.add(key)
      validCount += 1
    }

    const dataset: Dataset = {
      id: `ds-mock-${Date.now()}`,
      name: payload.name.trim(),
      split: payload.split,
      class_map: payload.class_map ?? clone(BDD100K_CLASS_MAP),
      total_files_received: payload.files.length,
      valid_image_count: validCount,
      corrupt_count: corruptCount,
      duplicate_count: duplicateCount,
      invalid_files: invalidFiles,
      created_at: new Date().toISOString(),
    }

    this.datasets.unshift(dataset)
    return clone(dataset)
  }

  async listJobs(): Promise<Job[]> {
    return clone(this.jobs)
  }

  async createJob(payload: CreateJobPayload): Promise<Job> {
    const dataset = this.datasets.find((d) => d.id === payload.dataset_id)
    if (!dataset) {
      throw new ApiClientError(404, 'DATASET_NOT_FOUND', `Không tìm thấy dataset ${payload.dataset_id}`)
    }
    if (payload.max_actions < 0 || payload.budget_ms <= 0) {
      throw new ApiClientError(
        422,
        'INVALID_JOB_BUDGET',
        'max_actions phải >= 0 và budget_ms phải > 0.',
      )
    }

    const now = new Date().toISOString()
    const total = Math.max(dataset.valid_image_count, 4)
    const job: Job = {
      id: `job-mock-${Date.now()}`,
      dataset_id: payload.dataset_id,
      status: 'QUEUED',
      max_actions: payload.max_actions,
      budget_ms: payload.budget_ms,
      audit_seed: payload.audit_seed,
      audit_ratio: payload.audit_ratio,
      total_count: total,
      processed_count: 0,
      failed_count: 0,
      progress_pct: 0,
      elapsed_ms: 0,
      item_errors: [],
      created_at: now,
      updated_at: now,
    }
    this.jobs.unshift(job)
    this.pollCounts.set(job.id, 0)
    return clone(job)
  }

  async getJob(jobId: string): Promise<Job> {
    const job = this.jobs.find((j) => j.id === jobId)
    if (!job) {
      throw new ApiClientError(404, 'JOB_NOT_FOUND', `Không tìm thấy job ${jobId}`)
    }

    if (job.status === 'QUEUED' || job.status === 'RUNNING') {
      const tick = (this.pollCounts.get(jobId) ?? 0) + 1
      this.pollCounts.set(jobId, tick)
      const step = Math.max(1, Math.ceil(job.total_count / 3))
      const nextDone = Math.min(job.total_count, tick * step)

      job.processed_count = nextDone
      job.elapsed_ms = tick * 1850
      job.progress_pct = Math.round((nextDone / job.total_count) * 100)
      job.updated_at = new Date().toISOString()

      if (nextDone >= job.total_count) {
        job.status = job.failed_count > 0 ? 'PARTIAL_FAILED' : 'COMPLETED'
      } else {
        job.status = 'RUNNING'
      }
    }

    return clone(job)
  }

  async cancelJob(jobId: string): Promise<Job> {
    const job = this.jobs.find((j) => j.id === jobId)
    if (!job) {
      throw new ApiClientError(404, 'JOB_NOT_FOUND', `Không tìm thấy job ${jobId}`)
    }
    if (job.status === 'QUEUED' || job.status === 'RUNNING') {
      job.status = 'CANCELLED'
      job.updated_at = new Date().toISOString()
    }
    return clone(job)
  }

  async retryJob(jobId: string): Promise<Job> {
    const job = this.jobs.find((j) => j.id === jobId)
    if (!job) {
      throw new ApiClientError(404, 'JOB_NOT_FOUND', `Không tìm thấy job ${jobId}`)
    }
    job.status = 'RUNNING'
    job.failed_count = 0
    job.item_errors = []
    job.processed_count = Math.max(0, job.total_count - 1)
    job.progress_pct = Math.round((job.processed_count / job.total_count) * 100)
    job.updated_at = new Date().toISOString()
    this.pollCounts.set(jobId, 2)
    return clone(job)
  }

  async listDatasetImages(datasetId: string): Promise<ImageItem[]> {
    const matched = this.images.filter((img) => img.dataset_id === datasetId)
    // For newly uploaded mock datasets, expose the 4 representative risk-bucket scenes
    const result = matched.length > 0 ? matched : this.images
    return clone(result)
  }

  async getImageAnnotations(imageId: string): Promise<ImageAnnotationsResponse> {
    const image = this.images.find((i) => i.id === imageId)
    if (!image) {
      throw new ApiClientError(404, 'IMAGE_NOT_FOUND', `Không tìm thấy ảnh ${imageId}`)
    }
    const versions = MOCK_VERSIONS_BY_IMAGE[imageId] ?? []
    return clone({ image, versions })
  }

  async getImageTrace(imageId: string): Promise<ActionEvent[]> {
    return clone(MOCK_ACTION_EVENTS.filter((a) => a.image_id === imageId))
  }

  async getMemoryStats(): Promise<MemoryStat[]> {
    return clone(MOCK_MEMORY_STATS)
  }

  async getDatasetMetrics(datasetId: string): Promise<MetricsSummary> {
    return clone({ ...MOCK_METRICS_SUMMARY, dataset_id: datasetId })
  }
}

export const mockApiClient = new MockApiClient()
