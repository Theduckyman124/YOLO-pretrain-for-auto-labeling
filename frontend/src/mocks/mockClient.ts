import type {
  ActionEvent,
  AnnotationVersion,
  BenchmarkRecord,
  BoxXYXY,
  CocoAnnotation,
  CocoDatasetJson,
  CocoExportScope,
  CreateAnnotationVersionPayload,
  CreateBenchmarkPayload,
  CreateJobPayload,
  CvatClassesFormat,
  CvatImportError,
  CvatImportOptions,
  CvatImportResult,
  CvatLabelDefinition,
  Dataset,
  DatasetUploadPayload,
  DownloadedFile,
  HealthResponse,
  ImageAnnotationsResponse,
  ImageItem,
  InvalidFileItem,
  Job,
  JobItemCheckpoint,
  MemoryStat,
  MetricsSummary,
  PipelineState,
  QualityStatus,
  ReviewEventResponse,
  ReviewSubmitPayload,
  RiskBucket,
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

const RISK_CYCLE: RiskBucket[] = ['SMALL_DENSE', 'MISSING_SUSPECTED', 'AMBIGUOUS', 'LOW_RISK']

function clone<T>(value: T): T {
  return JSON.parse(JSON.stringify(value)) as T
}

function safeCreateObjectUrl(file: File): string {
  if (typeof URL !== 'undefined' && typeof URL.createObjectURL === 'function') {
    try {
      return URL.createObjectURL(file)
    } catch {
      return MOCK_IMAGES[0].image_url
    }
  }
  return MOCK_IMAGES[0].image_url
}

async function readFileAsText(file: File): Promise<string> {
  if (typeof file.text === 'function') {
    return file.text()
  }
  return new Promise<string>((resolve, reject) => {
    const reader = new FileReader()
    reader.onload = () => resolve(typeof reader.result === 'string' ? reader.result : '')
    reader.onerror = () => reject(reader.error ?? new Error('Không thể đọc file import'))
    reader.readAsText(file)
  })
}

function buildMockAnnotationsForUploadedImage(
  image: ImageItem,
  idx: number,
): AnnotationVersion[] {
  const now = new Date().toISOString()
  const v0Id = `ver-${image.id}-v0`
  const v1Id = `ver-${image.id}-v1`

  const v0: AnnotationVersion = {
    id: v0Id,
    image_id: image.id,
    version_tag: 'v0',
    version_type: 'baseline',
    label_status: 'PROVISIONAL',
    is_immutable: true,
    parent_version_id: null,
    model_version: 'yolo-colab-best.pt (mock)',
    provenance: 'yolo_baseline',
    diff_summary: null,
    created_at: now,
    boxes: [
      {
        id: `${image.id}-b1`,
        x1: 220 + (idx % 3) * 30,
        y1: 360,
        x2: 510 + (idx % 3) * 30,
        y2: 590,
        class_id: 2,
        class_name: 'car',
        confidence: 0.89,
        provenance: 'yolo_baseline',
        diff_status: 'kept',
      },
      {
        id: `${image.id}-b2`,
        x1: 720,
        y1: 390,
        x2: 940,
        y2: 560,
        class_id: 2,
        class_name: 'car',
        confidence: 0.78,
        provenance: 'yolo_baseline',
        diff_status: 'modified',
      },
    ],
  }

  if (image.risk_bucket === 'LOW_RISK') {
    return [v0]
  }

  const v1: AnnotationVersion = {
    id: v1Id,
    image_id: image.id,
    version_tag: 'v1',
    version_type: 'candidate',
    label_status: 'PROVISIONAL',
    is_immutable: false,
    parent_version_id: v0Id,
    model_version: 'yolo-colab-best.pt+sahi (mock)',
    provenance: 'sahi',
    diff_summary: {
      base_version_tag: 'v0',
      added: 1,
      modified: 1,
      kept: 1,
      removed: 0,
    },
    created_at: now,
    boxes: [
      v0.boxes[0],
      {
        ...v0.boxes[1],
        id: `${image.id}-b2-refined`,
        x1: 712,
        y1: 382,
        x2: 952,
        y2: 568,
        confidence: 0.88,
        provenance: 'sahi',
        diff_status: 'modified',
      },
      {
        id: `${image.id}-b3-sahi`,
        x1: 580,
        y1: 370,
        x2: 625,
        y2: 455,
        class_id: 0,
        class_name: 'pedestrian',
        confidence: 0.73,
        provenance: 'sahi',
        diff_status: 'added',
      },
    ],
  }

  return [v0, v1]
}

export class MockApiClient {
  private datasets: Dataset[] = clone(MOCK_DATASETS)
  private jobs: Job[] = clone(MOCK_JOBS)
  private images: ImageItem[] = clone(MOCK_IMAGES)
  private versionsByImage: Record<string, AnnotationVersion[]> = clone(MOCK_VERSIONS_BY_IMAGE)
  private actionEvents: ActionEvent[] = clone(MOCK_ACTION_EVENTS)
  private memoryStats: MemoryStat[] = clone(MOCK_MEMORY_STATS)
  private metricsSummary: MetricsSummary = clone(MOCK_METRICS_SUMMARY)
  private benchmarks: BenchmarkRecord[] = []
  private processedReviewIds = new Map<string, ReviewEventResponse>()
  private processedCvatBatches = new Map<string, CvatImportResult>()
  private pollCounts = new Map<string, number>()

  reset(): void {
    this.datasets = clone(MOCK_DATASETS)
    this.jobs = clone(MOCK_JOBS)
    this.images = clone(MOCK_IMAGES)
    this.versionsByImage = clone(MOCK_VERSIONS_BY_IMAGE)
    this.actionEvents = clone(MOCK_ACTION_EVENTS)
    this.memoryStats = clone(MOCK_MEMORY_STATS)
    this.metricsSummary = clone(MOCK_METRICS_SUMMARY)
    this.benchmarks = []
    this.processedReviewIds.clear()
    this.processedCvatBatches.clear()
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

  async getDefaultClassMap(): Promise<Record<string, string>> {
    return clone(BDD100K_CLASS_MAP)
  }

  async listDatasets(): Promise<Dataset[]> {
    return clone(this.datasets)
  }

  async getDataset(datasetId: string): Promise<Dataset> {
    const found = this.datasets.find((d) => d.id === datasetId)
    if (!found) {
      throw new ApiClientError(404, 'DATASET_NOT_FOUND', `Không tìm thấy batch ảnh ${datasetId}`)
    }
    return clone(found)
  }

  async uploadDataset(payload: DatasetUploadPayload): Promise<Dataset> {
    if (!payload.name.trim()) {
      throw new ApiClientError(400, 'VALIDATION_ERROR', 'Tên batch ảnh không được để trống.')
    }
    if (payload.files.length === 0) {
      throw new ApiClientError(400, 'EMPTY_UPLOAD', 'Vui lòng chọn ít nhất 1 ảnh hoặc file ZIP.')
    }

    const datasetId = `batch-mock-${Date.now()}`
    const invalidFiles: InvalidFileItem[] = []
    const seenKeys = new Set<string>()
    const createdImages: ImageItem[] = []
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

      const idx = createdImages.length
      const risk = RISK_CYCLE[idx % RISK_CYCLE.length]
      const imgId = `img-${datasetId}-${idx + 1}`
      const imgItem: ImageItem = {
        id: imgId,
        dataset_id: datasetId,
        file_name: file.name,
        width: 1280,
        height: 720,
        sha256: `mock-sha-${idx + 1}`,
        state: risk === 'MISSING_SUSPECTED' ? 'REVIEW_REQUIRED' : 'PROVISIONAL',
        risk_bucket: risk,
        audit_selected: risk === 'LOW_RISK',
        latest_version_tag: risk === 'LOW_RISK' ? 'v0' : 'v1',
        label_status: 'PROVISIONAL',
        image_url: safeCreateObjectUrl(file),
        critic: {
          risk_bucket: risk,
          flags:
            risk === 'SMALL_DENSE'
              ? ['small_objects', 'high_density']
              : risk === 'MISSING_SUSPECTED'
                ? ['low_brightness', 'sparse_prediction']
                : risk === 'AMBIGUOUS'
                  ? ['low_confidence', 'class_overlap']
                  : ['audit_sampled_by_seed'],
          reasons: [
            risk === 'LOW_RISK'
              ? 'Nhãn v0 có độ tin cậy cao — giữ nguyên v0 và gắn audit mẫu theo seed.'
              : `Critic phát hiện dấu hiệu ${risk} trên ảnh ${file.name} — đã đề xuất kiểm chứng bổ sung.`,
          ],
          box_count: risk === 'LOW_RISK' ? 2 : 3,
          min_confidence: risk === 'LOW_RISK' ? 0.89 : 0.73,
        },
      }
      createdImages.push(imgItem)
      this.versionsByImage[imgId] = buildMockAnnotationsForUploadedImage(imgItem, idx)
    }

    if (createdImages.length > 0) {
      this.images = [...createdImages, ...this.images]
    }

    const dataset: Dataset = {
      id: datasetId,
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
      throw new ApiClientError(404, 'DATASET_NOT_FOUND', `Không tìm thấy batch ảnh ${payload.dataset_id}`)
    }
    if (payload.max_actions < 0 || payload.budget_ms <= 0) {
      throw new ApiClientError(
        422,
        'INVALID_JOB_BUDGET',
        'max_actions phải >= 0 và budget_ms phải > 0.',
      )
    }

    const now = new Date().toISOString()
    const total = Math.max(dataset.valid_image_count, 1)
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
      job.elapsed_ms = tick * 1450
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
    const result = matched.length > 0 ? matched : MOCK_IMAGES
    return clone(result)
  }

  async getImageAnnotations(imageId: string): Promise<ImageAnnotationsResponse> {
    const image = this.images.find((i) => i.id === imageId)
    if (!image) {
      throw new ApiClientError(404, 'IMAGE_NOT_FOUND', `Không tìm thấy ảnh ${imageId}`)
    }
    const versions = this.versionsByImage[imageId] ?? []
    return clone({ image, versions })
  }

  async getImageTrace(imageId: string): Promise<ActionEvent[]> {
    return clone(this.actionEvents.filter((a) => a.image_id === imageId))
  }

  async listActionEvents(datasetId: string): Promise<ActionEvent[]> {
    const imgIds = new Set((await this.listDatasetImages(datasetId)).map((i) => i.id))
    const matched = this.actionEvents.filter((e) => imgIds.has(e.image_id))
    return clone(matched.length > 0 ? matched : this.actionEvents)
  }

  async listReviewQueue(datasetId: string): Promise<ImageItem[]> {
    return this.listDatasetImages(datasetId)
  }

  async submitReview(imageId: string, payload: ReviewSubmitPayload): Promise<ReviewEventResponse> {
    if (!payload.review_id.trim()) {
      throw new ApiClientError(422, 'MISSING_REVIEW_ID', 'review_id là bắt buộc để đảm bảo idempotency.')
    }

    const existing = this.processedReviewIds.get(payload.review_id)
    if (existing) {
      return clone({
        ...existing,
        memory_updated: false,
        idempotent_replay: true,
      })
    }

    const image = this.images.find((i) => i.id === imageId)
    if (!image) {
      throw new ApiClientError(404, 'IMAGE_NOT_FOUND', `Không tìm thấy ảnh ${imageId}`)
    }

    const dataset = this.datasets.find((d) => d.id === image.dataset_id)
    const versions = this.versionsByImage[imageId] ?? []
    const prevVersion = versions[versions.length - 1]
    const nextNum = versions.length
    const versionTag = `v${nextNum}`
    const labelStatus = payload.complete ? 'VERIFIED' : 'PROVISIONAL'
    const versionType = payload.complete ? 'verified' : 'provisional'
    const createdVersionId = `ver-${imageId}-${versionTag}-${Date.now()}`

    const prevBoxes = prevVersion?.boxes ?? []
    const added = Math.max(0, payload.boxes.length - prevBoxes.length)
    const removed = Math.max(0, prevBoxes.length - payload.boxes.length)
    const modified = Math.min(payload.boxes.length, prevBoxes.length) > 0 ? 1 : 0

    const newVersion: AnnotationVersion = {
      id: createdVersionId,
      image_id: imageId,
      version_tag: versionTag,
      version_type: versionType,
      label_status: labelStatus,
      is_immutable: payload.complete,
      parent_version_id: payload.base_version_id || (prevVersion?.id ?? null),
      model_version: null,
      provenance: payload.source === 'cvat_import' ? 'cvat_import' : 'human',
      boxes: clone(
        payload.boxes.map((b) => ({
          ...b,
          confidence: payload.complete ? null : b.confidence,
          provenance: payload.source === 'cvat_import' ? 'cvat_import' : 'human',
        })),
      ),
      diff_summary: prevVersion
        ? {
            base_version_tag: prevVersion.version_tag,
            added,
            modified,
            kept: Math.max(0, payload.boxes.length - added - modified),
            removed,
          }
        : null,
      created_at: new Date().toISOString(),
    }

    this.versionsByImage[imageId] = [...versions, newVersion]
    image.latest_version_tag = versionTag
    if (payload.complete) {
      image.label_status = 'VERIFIED'
      image.state = 'VERIFIED'
    }

    let memoryUpdated = false
    if (payload.complete && dataset?.split !== 'test') {
      memoryUpdated = true
      const action = image.risk_bucket === 'MISSING_SUSPECTED' ? 'DINO' : 'SAHI'
      const stat = this.memoryStats.find(
        (m) => m.risk_bucket === image.risk_bucket && m.action === action,
      )
      if (stat) {
        stat.n += 1
        stat.k += 1
        stat.source = 'observed'
      } else {
        this.memoryStats.push({
          risk_bucket: image.risk_bucket,
          action,
          n: 1,
          k: 1,
          delta_f1: 0.06,
          fp_rate: 0.08,
          avg_cost_ms: 950,
          source: 'observed',
        })
      }

      this.metricsSummary.verified_images += 1
      this.metricsSummary.boxes_added += added
      this.metricsSummary.boxes_modified += modified
      this.metricsSummary.boxes_removed += removed
      const totalChanges =
        this.metricsSummary.boxes_added +
        this.metricsSummary.boxes_modified +
        this.metricsSummary.boxes_removed
      const denom = Math.max(1, this.metricsSummary.verified_images * 4)
      const rate = Number(Math.min(1, totalChanges / denom).toFixed(2))
      this.metricsSummary.correction_rate = rate
      this.metricsSummary.edit_rate = rate
      this.metricsSummary.pilot_sec_per_image = Number(
        Math.max(6, 10 + rate * 20).toFixed(1),
      )
      this.metricsSummary.time_saved_pct = Number(
        Math.max(
          0,
          ((this.metricsSummary.manual_sec_per_image - this.metricsSummary.pilot_sec_per_image) /
            this.metricsSummary.manual_sec_per_image) *
            100,
        ).toFixed(1),
      )
    }

    const response: ReviewEventResponse = {
      review_id: payload.review_id,
      image_id: imageId,
      complete: payload.complete,
      created_version_id: createdVersionId,
      version_tag: versionTag,
      label_status: labelStatus,
      memory_updated: memoryUpdated,
      idempotent_replay: false,
    }

    this.processedReviewIds.set(payload.review_id, clone(response))
    return response
  }

  async exportCoco(
    datasetId: string,
    scope: CocoExportScope,
    qualityStatus?: QualityStatus,
  ): Promise<CocoDatasetJson> {
    const dataset = this.datasets.find((d) => d.id === datasetId) ?? this.datasets[0]
    const classMap = dataset?.class_map ?? BDD100K_CLASS_MAP
    const dsImages = await this.listDatasetImages(datasetId)

    const filteredImages = dsImages.filter((img) => {
      if (scope === 'verified' && img.label_status !== 'VERIFIED') return false
      if (scope === 'provisional' && img.label_status !== 'PROVISIONAL') return false
      if (qualityStatus && img.quality_status && img.quality_status !== qualityStatus) return false
      return true
    })

    const cocoImages = filteredImages.map((img, idx) => ({
      id: idx + 1,
      file_name: img.file_name,
      width: img.width,
      height: img.height,
      m24_image_id: img.id,
    }))

    const categories = Object.entries(classMap).map(([id, name]) => ({
      id: Number(id),
      name,
      supercategory: 'bdd100k',
    }))

    const annotations: CocoAnnotation[] = []
    let annId = 1

    filteredImages.forEach((img, idx) => {
      const cocoImgId = idx + 1
      const versions = this.versionsByImage[img.id] ?? []
      const targetVer =
        scope === 'verified'
          ? [...versions].reverse().find((v) => v.label_status === 'VERIFIED')
          : versions[versions.length - 1]
      if (!targetVer) return

      for (const box of targetVer.boxes) {
        const w = Math.max(1, Number((box.x2 - box.x1).toFixed(2)))
        const h = Math.max(1, Number((box.y2 - box.y1).toFixed(2)))
        annotations.push({
          id: annId++,
          image_id: cocoImgId,
          category_id: box.class_id,
          bbox: [Number(box.x1.toFixed(2)), Number(box.y1.toFixed(2)), w, h],
          area: Number((w * h).toFixed(2)),
          iscrowd: 0,
          score: box.confidence ?? undefined,
          attributes: {
            provenance: box.provenance,
            version_tag: targetVer.version_tag,
            label_status: targetVer.label_status,
          },
        })
      }
    })

    return {
      info: {
        description: `M24 YOLO Pre-Annotation Export for CVAT (${scope})`,
        version: '1.0',
        date_created: new Date().toISOString(),
        dataset_id: datasetId,
        scope,
      },
      images: cocoImages,
      categories,
      annotations,
    }
  }

  async exportCvatLabels(datasetId: string): Promise<CvatLabelDefinition[]> {
    const dataset = this.datasets.find((d) => d.id === datasetId) ?? this.datasets[0]
    const classMap = dataset?.class_map ?? BDD100K_CLASS_MAP
    const palette = [
      '#e6194b',
      '#3cb44b',
      '#4363d8',
      '#f58231',
      '#911eb4',
      '#42d4f4',
      '#f032e6',
      '#bfef45',
      '#fabed4',
      '#469990',
    ]
    return Object.entries(classMap)
      .sort(([a], [b]) => Number(a) - Number(b))
      .map(([, name], idx) => ({
        name,
        color: palette[idx % palette.length],
        type: 'rectangle',
        attributes: [],
      }))
  }

  async exportClasses(
    datasetId: string,
    format: CvatClassesFormat = 'cvat_json',
  ): Promise<DownloadedFile> {
    const dataset = this.datasets.find((d) => d.id === datasetId) ?? this.datasets[0]
    const classMap = dataset?.class_map ?? BDD100K_CLASS_MAP
    if (format === 'txt') {
      const content =
        Object.entries(classMap)
          .sort(([a], [b]) => Number(a) - Number(b))
          .map(([, name]) => name)
          .join('\n') + '\n'
      return {
        blob: new Blob([content], { type: 'text/plain;charset=utf-8' }),
        filename: `m24_${dataset?.name ?? datasetId}_classes.txt`,
        contentType: 'text/plain; charset=utf-8',
      }
    }
    if (format === 'map') {
      return {
        blob: new Blob([JSON.stringify(classMap, null, 2)], { type: 'application/json' }),
        filename: `m24_${dataset?.name ?? datasetId}_class_map.json`,
        contentType: 'application/json',
      }
    }
    const labels = await this.exportCvatLabels(datasetId)
    return {
      blob: new Blob([JSON.stringify(labels, null, 2)], { type: 'application/json' }),
      filename: `m24_${dataset?.name ?? datasetId}_cvat_labels.json`,
      contentType: 'application/json',
    }
  }

  async exportCvatBundle(
    datasetId: string,
    scope: CocoExportScope,
    qualityStatus?: QualityStatus,
  ): Promise<DownloadedFile> {
    const coco = await this.exportCoco(datasetId, scope, qualityStatus)
    const suffix = qualityStatus ? `_${qualityStatus.toLowerCase()}` : ''
    return {
      blob: new Blob([JSON.stringify(coco, null, 2)], { type: 'application/zip' }),
      filename: `m24_${datasetId}_${scope}${suffix}_cvat.zip`,
      contentType: 'application/zip',
    }
  }

  async importCvatReview(
    datasetId: string,
    file: File,
    reviewBatchId: string,
    reviewerOrOptions?: string | CvatImportOptions,
  ): Promise<CvatImportResult> {
    const opts: CvatImportOptions =
      typeof reviewerOrOptions === 'string'
        ? { reviewer: reviewerOrOptions }
        : (reviewerOrOptions ?? {})
    const confirmFullImage = opts.confirmFullImage ?? true
    const reviewer = opts.reviewer ?? 'cvat-reviewer'
    const batchKey = `${reviewBatchId}:${confirmFullImage ? 'verified' : 'draft'}`
    const existing = this.processedCvatBatches.get(batchKey)
    if (existing) {
      return clone({ ...existing, memory_updated: false, idempotent_replay: true })
    }

    const rawText = await readFileAsText(file)
    let parsed: Partial<CocoDatasetJson>
    try {
      parsed = JSON.parse(rawText) as Partial<CocoDatasetJson>
    } catch {
      throw new ApiClientError(400, 'INVALID_COCO_JSON', 'File import CVAT không phải JSON hợp lệ.')
    }

    if (!Array.isArray(parsed.images) || !Array.isArray(parsed.annotations)) {
      throw new ApiClientError(
        422,
        'INVALID_COCO_SCHEMA',
        'File COCO phải chứa đủ mảng "images" và "annotations" chuẩn CVAT COCO 1.0.',
      )
    }

    const dataset = this.datasets.find((d) => d.id === datasetId) ?? this.datasets[0]
    const classMap = dataset?.class_map ?? BDD100K_CLASS_MAP
    const dsImages = await this.listDatasetImages(datasetId)
    const errors: CvatImportError[] = []

    const cocoIdToImage = new Map<number, ImageItem>()
    for (const cImg of parsed.images) {
      const matched =
        dsImages.find((i) => i.id === cImg.m24_image_id) ??
        dsImages.find((i) => i.file_name === cImg.file_name)
      if (!matched) {
        errors.push({
          item: `image#${cImg.id} (${cImg.file_name})`,
          reason: 'Không tìm thấy image_id hoặc file_name khớp trong batch hiện tại.',
        })
      } else {
        cocoIdToImage.set(cImg.id, matched)
      }
    }

    const boxesByImageId = new Map<string, BoxXYXY[]>()
    for (const ann of parsed.annotations) {
      const img = cocoIdToImage.get(ann.image_id)
      if (!img) {
        errors.push({
          item: `annotation#${ann.id}`,
          reason: `image_id=${ann.image_id} không khớp ảnh hợp lệ nào.`,
        })
        continue
      }
      const className = classMap[String(ann.category_id)]
      if (!className) {
        errors.push({
          item: `annotation#${ann.id}`,
          reason: `category_id=${ann.category_id} không tồn tại trong class_map BDD100K.`,
        })
        continue
      }
      const [x, y, w, h] = ann.bbox
      const list = boxesByImageId.get(img.id) ?? []
      list.push({
        id: `cvat-${ann.id}`,
        x1: Number(x.toFixed(1)),
        y1: Number(y.toFixed(1)),
        x2: Number((x + w).toFixed(1)),
        y2: Number((y + h).toFixed(1)),
        class_id: ann.category_id,
        class_name: className,
        confidence: null,
        provenance: 'cvat_import',
        diff_status: 'kept',
      })
      boxesByImageId.set(img.id, list)
    }

    let verifiedCreated = 0
    let draftCreated = 0
    let totalBoxes = 0
    let addedTotal = 0
    let modifiedTotal = 0
    let removedTotal = 0
    let memoryUpdatedAny = false

    for (const img of cocoIdToImage.values()) {
      const boxes = boxesByImageId.get(img.id) ?? []
      totalBoxes += boxes.length
      const prevBoxes = (this.versionsByImage[img.id] ?? []).at(-1)?.boxes ?? []
      addedTotal += Math.max(0, boxes.length - prevBoxes.length)
      removedTotal += Math.max(0, prevBoxes.length - boxes.length)
      if (boxes.length > 0 && prevBoxes.length > 0) {
        modifiedTotal += 1
      }

      const res = await this.submitReview(img.id, {
        review_id: `${batchKey}-${img.id}`,
        base_version_id: (this.versionsByImage[img.id] ?? []).at(-1)?.id ?? '',
        reviewed_version_id: (this.versionsByImage[img.id] ?? []).at(-1)?.id ?? '',
        round_id: opts.roundId ?? null,
        boxes,
        complete: confirmFullImage,
        source: 'cvat_import',
        reviewer,
      })
      if (confirmFullImage) {
        verifiedCreated += 1
      } else {
        draftCreated += 1
      }
      if (res.memory_updated) {
        memoryUpdatedAny = true
      }
    }

    const totalChanges = addedTotal + modifiedTotal + removedTotal
    const correctionRate = Number(
      Math.min(1, totalChanges / Math.max(1, totalBoxes)).toFixed(2),
    )

    const result: CvatImportResult = {
      review_batch_id: reviewBatchId,
      dataset_id: datasetId,
      confirm_full_image: confirmFullImage,
      imported_images: cocoIdToImage.size,
      verified_versions_created: verifiedCreated,
      draft_versions_created: draftCreated,
      feedbacks_created: confirmFullImage ? verifiedCreated : 0,
      total_boxes_imported: totalBoxes,
      boxes_added: addedTotal,
      boxes_modified: modifiedTotal,
      boxes_removed: removedTotal,
      correction_rate: correctionRate,
      memory_updated: memoryUpdatedAny,
      idempotent_replay: false,
      errors,
    }

    this.processedCvatBatches.set(batchKey, clone(result))
    return result
  }

  async getMemoryStats(): Promise<MemoryStat[]> {
    return clone(this.memoryStats)
  }

  async getDatasetMetrics(datasetId: string): Promise<MetricsSummary> {
    return clone({ ...this.metricsSummary, dataset_id: datasetId })
  }

  async listJobItems(jobId: string, state?: PipelineState): Promise<JobItemCheckpoint[]> {
    const job = this.jobs.find((j) => j.id === jobId)
    if (!job) {
      throw new ApiClientError(404, 'JOB_NOT_FOUND', `Không tìm thấy job ${jobId}`)
    }
    const imgs = await this.listDatasetImages(job.dataset_id)
    const items: JobItemCheckpoint[] = imgs.map((img, idx) => ({
      id: `ji-${jobId}-${idx + 1}`,
      job_id: jobId,
      image_id: img.id,
      state: img.state,
      actions_used: img.risk_bucket === 'LOW_RISK' ? 0 : 1,
      budget_used_ms: img.risk_bucket === 'LOW_RISK' ? 120 : 1420,
      retry_count: 0,
      error_message: null,
      updated_at: job.updated_at,
    }))
    return clone(state ? items.filter((i) => i.state === state) : items)
  }

  async createAnnotationVersion(
    imageId: string,
    payload: CreateAnnotationVersionPayload,
  ): Promise<AnnotationVersion> {
    const versions = this.versionsByImage[imageId] ?? []
    const nextNum = versions.length
    const ver: AnnotationVersion = {
      id: `ver-${imageId}-v${nextNum}-${Date.now()}`,
      image_id: imageId,
      version_tag: `v${nextNum}`,
      version_type: payload.is_baseline ? 'baseline' : 'provisional',
      label_status: payload.status ?? 'PROVISIONAL',
      is_immutable: Boolean(payload.is_baseline),
      parent_version_id: payload.parent_version_id ?? null,
      model_version: payload.model_version ?? 'best-mvp.pt',
      provenance: 'yolo_baseline',
      boxes: clone(payload.boxes),
      diff_summary: null,
      created_at: new Date().toISOString(),
    }
    this.versionsByImage[imageId] = [...versions, ver]
    return clone(ver)
  }

  async listBenchmarks(datasetId?: string): Promise<BenchmarkRecord[]> {
    const list = datasetId
      ? this.benchmarks.filter((b) => b.dataset_id === datasetId)
      : this.benchmarks
    return clone(list)
  }

  async createBenchmark(payload: CreateBenchmarkPayload): Promise<BenchmarkRecord> {
    const rec: BenchmarkRecord = {
      id: `bench-${Date.now()}`,
      dataset_id: payload.dataset_id ?? null,
      job_id: payload.job_id ?? null,
      name: payload.name.trim(),
      method: payload.method.trim(),
      split: payload.split,
      model_version: payload.model_version.trim(),
      checkpoint_path: payload.checkpoint_path ?? null,
      image_count: payload.image_count,
      precision: payload.precision ?? null,
      recall: payload.recall ?? null,
      f1: payload.f1 ?? null,
      delta_f1: payload.delta_f1 ?? null,
      new_fp_rate: payload.new_fp_rate ?? null,
      edit_rate: payload.edit_rate ?? null,
      avg_latency_ms: payload.avg_latency_ms ?? null,
      unavailable_tools: payload.unavailable_tools ?? [],
      details: payload.details ?? {},
      created_at: new Date().toISOString(),
    }
    this.benchmarks.unshift(rec)
    if (rec.precision !== null && rec.recall !== null && rec.f1 !== null) {
      this.metricsSummary.has_ground_truth = true
      this.metricsSummary.status_label = `Có Ground Truth (${rec.name} • ${rec.method})`
      this.metricsSummary.precision = rec.precision
      this.metricsSummary.recall = rec.recall
      this.metricsSummary.f1 = rec.f1
      this.metricsSummary.delta_f1 = rec.delta_f1
      this.metricsSummary.new_fp_rate = rec.new_fp_rate
      this.metricsSummary.checkpoint = rec.model_version
      this.metricsSummary.unavailable_tools = rec.unavailable_tools
    }
    return clone(rec)
  }
}

export const mockApiClient = new MockApiClient()
