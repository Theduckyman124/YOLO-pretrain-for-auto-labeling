import { ref } from 'vue'
import type {
  ActionEvent,
  AnnotationVersion,
  BenchmarkRecord,
  BoxProvenance,
  BoxXYXY,
  ClassMap,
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
  DatasetSplit,
  DatasetUploadPayload,
  DiffStatus,
  DownloadedFile,
  HealthResponse,
  ImageAnnotationsResponse,
  ImageItem,
  InvalidFileItem,
  Job,
  JobItemCheckpoint,
  JobItemError,
  JobStatus,
  LabelStatus,
  MemoryStat,
  MetricsSummary,
  OrchestratorAction,
  PipelineState,
  QualityStatus,
  ReviewEventResponse,
  ReviewSubmitPayload,
  RiskBucket,
  ToolStatus,
  VersionType,
} from '@/types/api'
import { getApiBaseUrl, requestBlob, requestJson } from '@/api/http'
import { mockApiClient } from '@/mocks/mockClient'

// ---------------------------------------------------------------------------
// Raw FastAPI DTO shapes from contracts/api_contract.md & backend/app/schemas
// ---------------------------------------------------------------------------
interface RawHealthResponse {
  status: 'ok' | 'degraded'
  database?: string
  db?: string
  database_detail?: string | null
  timestamp?: string
}

interface RawValidationEntry {
  filename?: string
  file_name?: string
  reason?: string
  sha256?: string
}

interface RawDatasetRead {
  id: string
  name: string
  description?: string | null
  split: DatasetSplit
  class_map: ClassMap
  storage_path?: string | null
  total_files: number
  valid_images: number
  corrupt_files: number
  duplicate_files: number
  validation_report?: {
    corrupt_files?: RawValidationEntry[]
    duplicate_files?: RawValidationEntry[]
  }
  created_at: string
  updated_at?: string
}

interface RawDatasetUploadResponse {
  dataset_id: string
  uploaded_files: number
  valid_images_added: number
  corrupt_files_added: number
  duplicate_files_skipped: number
  dataset_totals: {
    total_files: number
    valid_images: number
    corrupt_files: number
    duplicate_files: number
  }
  corrupt_details: RawValidationEntry[]
  duplicate_details: RawValidationEntry[]
}

interface RawJobRead {
  id: string
  dataset_id: string
  status: JobStatus
  max_actions: number
  budget_ms: number
  audit_seed: number
  audit_ratio: number
  model_version?: string | null
  total_count: number
  processed_count: number
  failed_count: number
  elapsed_ms: number
  progress_pct: number
  error_message?: string | null
  started_at?: string | null
  finished_at?: string | null
  created_at: string
  updated_at: string
}

interface RawJobItemRead {
  id: string
  job_id: string
  image_id: string
  state: PipelineState
  actions_used: number
  budget_used_ms: number
  retry_count: number
  error_message: string | null
  updated_at?: string
}

interface RawImageRead {
  id: string
  dataset_id: string
  external_image_id: number
  filename: string
  width: number | null
  height: number | null
  sha256: string
  source_group?: string | null
  split: DatasetSplit
  is_valid: boolean
  invalid_reason?: string | null
  status: PipelineState
  quality_status?: QualityStatus
  risk_bucket: RiskBucket | null
  risk_reasons: Array<string | Record<string, unknown>>
  audit_selected: boolean
  created_at: string
  updated_at: string
}

interface RawBoxRead {
  id: string
  version_id: string
  class_id: number
  class_name: string
  x1: number
  y1: number
  x2: number
  y2: number
  confidence: number | null
  provenance: string
  diff_status: string | null
  attributes?: Record<string, unknown>
}

interface RawAnnotationVersionRead {
  id: string
  image_id: string
  job_id: string | null
  parent_version_id: string | null
  version_number: number
  version_tag: string
  status: LabelStatus
  source: string
  model_version: string | null
  is_baseline: boolean
  diff_summary: Record<string, unknown> | null
  created_at: string
  boxes: RawBoxRead[]
}

interface RawActionEventRead {
  id: string
  job_id: string | null
  image_id: string
  step_index: number
  state: PipelineState
  risk_bucket: RiskBucket | null
  action: OrchestratorAction
  tool_status: ToolStatus
  utility_score: number | null
  reason: string
  latency_ms: number
  input_version_id: string | null
  output_version_id: string | null
  payload?: Record<string, unknown>
  created_at: string
}

interface RawReviewRead {
  id: string
  review_id: string
  idempotency_key?: string | null
  dataset_id: string
  image_id: string
  base_version_id: string | null
  reviewed_version_id?: string | null
  result_version_id: string | null
  source: string
  reviewer: string
  complete: boolean
  added_boxes: number
  modified_boxes: number
  removed_boxes: number
  edit_rate: number | null
  delta_f1: number | null
  new_fp_rate: number | null
  memory_updated: boolean
  memory_skip_reason: string | null
  feedback_id?: string | null
  error_label_y?: number | null
  idempotent_replay: boolean
  created_at: string
}

interface RawCvatImportResponse {
  dataset_id: string
  import_batch_key: string
  confirm_full_image?: boolean
  matched_images: number
  verified_created: number
  draft_created?: number
  feedbacks_created?: number
  idempotent_replays: number
  memory_updates: number
  error_count: number
  errors: Array<Record<string, unknown>>
  reviews: Array<{
    image_id: string
    edit_rate: number | null
    memory_updated: boolean
    idempotent_replay: boolean
    error_label_y?: number | null
  }>
}

interface RawMemoryStatRead {
  id: string
  risk_bucket: RiskBucket
  action: OrchestratorAction
  n: number
  k: number
  delta_f1: number
  fp_rate: number
  avg_cost_ms: number
  stat_source: 'cold_prior' | 'val_calibration' | 'observed'
}

interface RawBenchmarkRead {
  id: string
  dataset_id?: string | null
  job_id?: string | null
  name: string
  method: string
  split?: DatasetSplit
  model_version: string
  checkpoint_path: string | null
  image_count: number
  precision: number | null
  recall: number | null
  f1: number | null
  delta_f1: number | null
  new_fp_rate: number | null
  edit_rate: number | null
  avg_latency_ms: number | null
  unavailable_tools: string[]
  details: Record<string, unknown>
  created_at?: string
}

interface RawDatasetMetricsResponse {
  dataset_id: string
  split: DatasetSplit
  valid_images: number
  corrupt_files: number
  duplicate_files: number
  audit_selected_count: number
  status_counts: Record<string, number>
  risk_bucket_counts: Record<string, number>
  verified_reviews_count: number
  avg_edit_rate: number | null
  box_edits_summary: {
    added: number
    modified: number
    removed: number
  }
  avg_latency_ms: number | null
  ground_truth_status: 'available' | 'no_ground_truth'
  benchmarks: RawBenchmarkRead[]
}

// ---------------------------------------------------------------------------
// Normalization mappers (Backend FastAPI DTOs -> Frontend view models)
// ---------------------------------------------------------------------------
function mapInvalidFiles(
  corruptList: RawValidationEntry[] = [],
  duplicateList: RawValidationEntry[] = [],
): InvalidFileItem[] {
  const corrupt: InvalidFileItem[] = corruptList.map((item) => {
    const reason = item.reason ?? 'Ảnh lỗi định dạng hoặc hỏng'
    const isUnsupported = reason.toLowerCase().includes('unsupported_extension')
    return {
      file_name: item.filename ?? item.file_name ?? 'unknown',
      reason,
      category: isUnsupported ? 'unsupported_format' : 'corrupt',
      sha256: item.sha256,
    }
  })
  const duplicates: InvalidFileItem[] = duplicateList.map((item) => ({
    file_name: item.filename ?? item.file_name ?? 'unknown',
    reason: item.reason ?? 'Trùng SHA-256 với ảnh đã tải lên trong dataset',
    category: 'duplicate_sha256',
    sha256: item.sha256,
  }))
  return [...corrupt, ...duplicates]
}

function mapDataset(raw: RawDatasetRead, upload?: RawDatasetUploadResponse): Dataset {
  const totals = upload?.dataset_totals
  const corruptDetails = upload?.corrupt_details ?? raw.validation_report?.corrupt_files ?? []
  const dupDetails = upload?.duplicate_details ?? raw.validation_report?.duplicate_files ?? []
  return {
    id: raw.id,
    name: raw.name,
    split: raw.split,
    class_map: raw.class_map,
    total_files_received: totals?.total_files ?? raw.total_files,
    valid_image_count: totals?.valid_images ?? raw.valid_images,
    corrupt_count: totals?.corrupt_files ?? raw.corrupt_files,
    duplicate_count: totals?.duplicate_files ?? raw.duplicate_files,
    invalid_files: mapInvalidFiles(corruptDetails, dupDetails),
    created_at: raw.created_at,
  }
}

function mapJob(raw: RawJobRead, itemErrors: JobItemError[] = []): Job {
  return {
    id: raw.id,
    dataset_id: raw.dataset_id,
    status: raw.status,
    max_actions: raw.max_actions,
    budget_ms: raw.budget_ms,
    audit_seed: raw.audit_seed,
    audit_ratio: raw.audit_ratio,
    model_version: raw.model_version ?? null,
    total_count: raw.total_count,
    processed_count: raw.processed_count,
    failed_count: raw.failed_count,
    progress_pct: Math.round(raw.progress_pct),
    elapsed_ms: raw.elapsed_ms,
    error_message: raw.error_message ?? null,
    item_errors: itemErrors,
    started_at: raw.started_at ?? null,
    finished_at: raw.finished_at ?? null,
    created_at: raw.created_at,
    updated_at: raw.updated_at,
  }
}

function normalizeProvenance(raw: string): BoxProvenance {
  const s = raw.toLowerCase()
  if (s.includes('sahi')) return 'sahi'
  if (s.includes('dino')) return 'dino'
  if (s.includes('cvat')) return 'cvat_import'
  if (s.includes('human') || s.includes('web_review') || s.includes('web_draft')) return 'human'
  return 'yolo_baseline'
}

function normalizeVersionType(raw: RawAnnotationVersionRead): VersionType {
  if (raw.is_baseline || raw.version_number === 0) return 'baseline'
  if (raw.status === 'VERIFIED') return 'verified'
  if (raw.source.includes('repair')) return 'candidate'
  return 'provisional'
}

function normalizeDiffStatus(raw: string | null | undefined): DiffStatus | undefined {
  if (raw === 'added' || raw === 'modified' || raw === 'kept' || raw === 'removed') {
    return raw
  }
  return undefined
}

function mapAnnotationVersion(raw: RawAnnotationVersionRead): AnnotationVersion {
  const ds = raw.diff_summary
  const hasDiff =
    ds &&
    typeof ds === 'object' &&
    ('added' in ds || 'modified' in ds || 'kept' in ds || 'removed' in ds)

  return {
    id: raw.id,
    image_id: raw.image_id,
    version_tag: raw.version_tag,
    version_type: normalizeVersionType(raw),
    label_status: raw.status,
    is_immutable: raw.is_baseline || raw.status === 'VERIFIED',
    parent_version_id: raw.parent_version_id,
    model_version: raw.model_version,
    provenance: normalizeProvenance(raw.source),
    boxes: raw.boxes.map((b) => ({
      id: b.id,
      x1: b.x1,
      y1: b.y1,
      x2: b.x2,
      y2: b.y2,
      class_id: b.class_id,
      class_name: b.class_name,
      confidence: b.confidence,
      provenance: normalizeProvenance(b.provenance),
      diff_status: normalizeDiffStatus(b.diff_status),
    })),
    diff_summary: hasDiff
      ? {
        base_version_tag:
          typeof ds.base_version_tag === 'string' ? ds.base_version_tag : 'v0',
        added: Number(ds.added ?? 0),
        modified: Number(ds.modified ?? 0),
        kept: Number(ds.kept ?? 0),
        removed: Number(ds.removed ?? 0),
      }
      : null,
    created_at: raw.created_at,
  }
}

function formatRiskReasons(rawReasons: Array<string | Record<string, unknown>>): string[] {
  return rawReasons.map((r) => {
    if (typeof r === 'string') return r
    if (typeof r.reason === 'string') return r.reason
    if (typeof r.message === 'string') return r.message
    return JSON.stringify(r)
  })
}

function mapImage(raw: RawImageRead, versions?: AnnotationVersion[]): ImageItem {
  const risk: RiskBucket = raw.risk_bucket ?? 'LOW_RISK'
  const latestVer = versions && versions.length > 0 ? versions[versions.length - 1] : null
  const labelStatus: LabelStatus =
    latestVer?.label_status ?? (raw.status === 'VERIFIED' ? 'VERIFIED' : 'PROVISIONAL')
  const latestTag = latestVer?.version_tag ?? (raw.status === 'VERIFIED' ? 'verified' : 'v0')
  const reasons = formatRiskReasons(raw.risk_reasons ?? [])

  return {
    id: raw.id,
    dataset_id: raw.dataset_id,
    file_name: raw.filename,
    width: raw.width ?? 1280,
    height: raw.height ?? 720,
    sha256: raw.sha256,
    state: raw.status,
    quality_status:
      raw.quality_status ??
      (raw.status === 'FAILED' || !raw.is_valid
        ? 'FAIL'
        : raw.status === 'REVIEW_REQUIRED' || raw.status === 'IN_REVIEW'
          ? 'NEEDS_REVIEW'
          : raw.status === 'PROVISIONAL' || raw.status === 'VERIFIED'
            ? 'PASS'
            : 'PENDING'),
    risk_bucket: risk,
    audit_selected: raw.audit_selected,
    latest_version_tag: latestTag,
    label_status: labelStatus,
    image_url: `${getApiBaseUrl()}/images/${encodeURIComponent(raw.id)}/file`,
    critic: {
      risk_bucket: risk,
      flags: raw.audit_selected ? ['audit_selected'] : [],
      reasons:
        reasons.length > 0
          ? reasons
          : [`Trạng thái ${raw.status} • Risk bucket ${risk}`],
      box_count: latestVer?.boxes.length ?? 0,
      min_confidence: null,
    },
  }
}

function mapActionEvent(raw: RawActionEventRead): ActionEvent {
  return {
    id: raw.id,
    job_id: raw.job_id ?? '',
    image_id: raw.image_id,
    step: raw.step_index,
    state: raw.state,
    risk_bucket: raw.risk_bucket ?? 'LOW_RISK',
    chosen_action: raw.action,
    utility: raw.utility_score,
    reason: raw.reason,
    status: raw.tool_status,
    budget_used_ms: raw.latency_ms,
    latency_ms: raw.latency_ms,
    input_version: raw.input_version_id ? raw.input_version_id.slice(0, 8) : '—',
    output_version: raw.output_version_id ? raw.output_version_id.slice(0, 8) : null,
    created_at: raw.created_at,
  }
}

function sanitizeBoxesForBackend(boxes: BoxXYXY[]) {
  return boxes
    .map((b) => {
      const x1 = Math.max(0, Number(b.x1))
      const y1 = Math.max(0, Number(b.y1))
      const x2 = Math.max(x1 + 1, Number(b.x2))
      const y2 = Math.max(y1 + 1, Number(b.y2))
      return {
        class_id: Math.max(0, Math.round(Number(b.class_id))),
        class_name: b.class_name || `class_${b.class_id}`,
        x1,
        y1,
        x2,
        y2,
        confidence: b.confidence,
        provenance: b.provenance || 'human',
        attributes: {},
      }
    })
    .filter((b) => !Number.isNaN(b.x1) && !Number.isNaN(b.y1))
}

function mapDatasetMetrics(raw: RawDatasetMetricsResponse): MetricsSummary {
  const latestBench = raw.benchmarks.length > 0 ? raw.benchmarks[0] : null
  const baselineBench =
    raw.benchmarks.find((b) => b.method.toLowerCase().includes('baseline')) ?? null
  const hasGt = raw.ground_truth_status === 'available' && latestBench !== null

  const processed =
    (raw.status_counts.PROVISIONAL ?? 0) +
    (raw.status_counts.REVIEW_REQUIRED ?? 0) +
    (raw.status_counts.VERIFIED ?? 0)
  const failed = raw.status_counts.FAILED ?? 0

  const manualSec = 42.0
  const editRate = raw.avg_edit_rate
  const pilotSec =
    editRate !== null ? Number(Math.max(5, 8 + editRate * 24).toFixed(1)) : 0
  const timeSavedPct =
    editRate !== null
      ? Number(Math.max(0, ((manualSec - pilotSec) / manualSec) * 100).toFixed(1))
      : null

  return {
    dataset_id: raw.dataset_id,
    has_ground_truth: hasGt,
    status_label: hasGt
      ? `Có Ground Truth (${latestBench.name} • ${latestBench.method})`
      : 'Chưa có Ground Truth độc lập (chỉ đo thực tế từ vận hành & CVAT/Review)',
    processed_images: processed || raw.valid_images,
    failed_images: failed,
    verified_images: raw.verified_reviews_count,
    precision: hasGt ? latestBench.precision : null,
    recall: hasGt ? latestBench.recall : null,
    f1: hasGt ? latestBench.f1 : null,
    baseline_precision: baselineBench?.precision ?? null,
    baseline_recall: baselineBench?.recall ?? null,
    baseline_f1: baselineBench?.f1 ?? null,
    delta_f1: hasGt ? latestBench.delta_f1 : null,
    new_fp_rate: hasGt ? latestBench.new_fp_rate : null,
    correction_rate: editRate,
    edit_rate: editRate,
    time_saved_pct: timeSavedPct,
    manual_sec_per_image: manualSec,
    pilot_sec_per_image: pilotSec,
    boxes_added: raw.box_edits_summary?.added ?? 0,
    boxes_modified: raw.box_edits_summary?.modified ?? 0,
    boxes_removed: raw.box_edits_summary?.removed ?? 0,
    avg_latency_ms: Math.round(raw.avg_latency_ms ?? latestBench?.avg_latency_ms ?? 0),
    checkpoint: latestBench?.model_version ?? 'best-mvp.pt',
    unavailable_tools: latestBench?.unavailable_tools ?? [],
  }
}

function mapBenchmarkRecord(raw: RawBenchmarkRead): BenchmarkRecord {
  return {
    id: raw.id,
    dataset_id: raw.dataset_id ?? null,
    job_id: raw.job_id ?? null,
    name: raw.name,
    method: raw.method,
    split: raw.split ?? 'val',
    model_version: raw.model_version,
    checkpoint_path: raw.checkpoint_path ?? null,
    image_count: raw.image_count,
    precision: raw.precision,
    recall: raw.recall,
    f1: raw.f1,
    delta_f1: raw.delta_f1,
    new_fp_rate: raw.new_fp_rate,
    edit_rate: raw.edit_rate,
    avg_latency_ms: raw.avg_latency_ms,
    unavailable_tools: Array.isArray(raw.unavailable_tools) ? raw.unavailable_tools.map(String) : [],
    details: raw.details ?? {},
    created_at: raw.created_at ?? new Date().toISOString(),
  }
}

// ---------------------------------------------------------------------------
// Public API Client Interface & Mode Toggle
// ---------------------------------------------------------------------------
export interface M24ApiClient {
  getHealth(): Promise<HealthResponse>
  getDefaultClassMap(): Promise<ClassMap>
  listDatasets(): Promise<Dataset[]>
  getDataset(datasetId: string): Promise<Dataset>
  uploadDataset(payload: DatasetUploadPayload): Promise<Dataset>
  listJobs(): Promise<Job[]>
  createJob(payload: CreateJobPayload): Promise<Job>
  getJob(jobId: string): Promise<Job>
  listJobItems(jobId: string, state?: PipelineState): Promise<JobItemCheckpoint[]>
  cancelJob(jobId: string): Promise<Job>
  retryJob(jobId: string): Promise<Job>
  listDatasetImages(datasetId: string): Promise<ImageItem[]>
  getImageAnnotations(imageId: string): Promise<ImageAnnotationsResponse>
  createAnnotationVersion(
    imageId: string,
    payload: CreateAnnotationVersionPayload,
  ): Promise<AnnotationVersion>
  getImageTrace(imageId: string): Promise<ActionEvent[]>
  listActionEvents(datasetId: string): Promise<ActionEvent[]>
  listReviewQueue(datasetId: string): Promise<ImageItem[]>
  submitReview(imageId: string, payload: ReviewSubmitPayload): Promise<ReviewEventResponse>
  exportCoco(
    datasetId: string,
    scope: CocoExportScope,
    qualityStatus?: QualityStatus,
  ): Promise<CocoDatasetJson>
  exportCvatLabels(datasetId: string): Promise<CvatLabelDefinition[]>
  exportClasses(datasetId: string, format?: CvatClassesFormat): Promise<DownloadedFile>
  exportCvatBundle(
    datasetId: string,
    scope: CocoExportScope,
    qualityStatus?: QualityStatus,
  ): Promise<DownloadedFile>
  importCvatReview(
    datasetId: string,
    file: File,
    reviewBatchId: string,
    reviewerOrOptions?: string | CvatImportOptions,
  ): Promise<CvatImportResult>
  getMemoryStats(): Promise<MemoryStat[]>
  getDatasetMetrics(datasetId: string): Promise<MetricsSummary>
  listBenchmarks(datasetId?: string): Promise<BenchmarkRecord[]>
  createBenchmark(payload: CreateBenchmarkPayload): Promise<BenchmarkRecord>
}

function parseInitialMockFlag(): boolean {
  const raw = (import.meta.env.VITE_USE_MOCK as string | undefined) ?? 'false'
  return raw.trim().toLowerCase() === 'true'
}

/**
 * Defaults to REAL FastAPI Backend (VITE_USE_MOCK=false per contracts/api_contract.md).
 * Can still be toggled to Mock D1 offline via sidebar button or VITE_USE_MOCK=true.
 */
export const isMockMode = ref<boolean>(parseInitialMockFlag())

export function setMockMode(enabled: boolean): void {
  isMockMode.value = enabled
}

// ---------------------------------------------------------------------------
// Real FastAPI Backend Client (22 endpoints in contracts/api_contract.md)
// ---------------------------------------------------------------------------
const UPLOAD_CHUNK_MAX_FILES = 10
const UPLOAD_CHUNK_MAX_BYTES = 15 * 1024 * 1024 // Keep each request well under Cloudflare 100MB/100s limits
const UPLOAD_CHUNK_TIMEOUT_MS = 180000

function chunkUploadFiles(files: File[]): File[][] {
  if (files.length === 0) return []
  const chunks: File[][] = []
  let current: File[] = []
  let currentBytes = 0

  for (const file of files) {
    const fileSize = file.size || 0
    const wouldExceedCount = current.length >= UPLOAD_CHUNK_MAX_FILES
    const wouldExceedBytes = current.length > 0 && currentBytes + fileSize > UPLOAD_CHUNK_MAX_BYTES
    if (wouldExceedCount || wouldExceedBytes) {
      chunks.push(current)
      current = []
      currentBytes = 0
    }
    current.push(file)
    currentBytes += fileSize
  }
  if (current.length > 0) {
    chunks.push(current)
  }
  return chunks
}

const realApiClient: M24ApiClient = {
  getHealth: async () => {
    const raw = await requestJson<RawHealthResponse>('/health')
    return {
      status: raw.status,
      db: raw.database ?? raw.db ?? 'unknown',
      database: raw.database,
      database_detail: raw.database_detail,
      timestamp: raw.timestamp,
    }
  },

  getDefaultClassMap: () => requestJson<ClassMap>('/class-map/default'),

  listDatasets: async () => {
    const list = await requestJson<RawDatasetRead[]>('/datasets?limit=100&offset=0')
    return list.map((d) => mapDataset(d))
  },

  getDataset: async (datasetId: string) => {
    const raw = await requestJson<RawDatasetRead>(`/datasets/${encodeURIComponent(datasetId)}`)
    return mapDataset(raw)
  },

  uploadDataset: async (payload: DatasetUploadPayload) => {
    // Step 1: Create Dataset metadata (POST /datasets -> 201)
    const created = await requestJson<RawDatasetRead>('/datasets', {
      method: 'POST',
      body: JSON.stringify({
        name: payload.name.trim(),
        description: null,
        split: payload.split,
        class_map: payload.class_map,
        storage_path: null,
      }),
    })

      // Step 2: Upload images / ZIP in small chunks so large batches never hit Cloudflare or browser timeouts
      const chunks = chunkUploadFiles(payload.files)
      let mergedUpload: RawDatasetUploadResponse | undefined
      const allCorrupt: RawValidationEntry[] = []
      const allDuplicates: RawValidationEntry[] = []
      let totalUploaded = 0
      let totalValidAdded = 0
      let totalCorruptAdded = 0
      let totalDupSkipped = 0

      for (const chunk of chunks) {
        const form = new FormData()
        for (const file of chunk) {
          form.append('files', file, file.name)
        }
        if (payload.source_group) {
          form.append('source_group', payload.source_group)
        }
        const res = await requestJson<RawDatasetUploadResponse>(
          `/datasets/${encodeURIComponent(created.id)}/upload`,
          { method: 'POST', body: form },
          UPLOAD_CHUNK_TIMEOUT_MS,
        )
        totalUploaded += res.uploaded_files
        totalValidAdded += res.valid_images_added
        totalCorruptAdded += res.corrupt_files_added
        totalDupSkipped += res.duplicate_files_skipped
        if (Array.isArray(res.corrupt_details)) allCorrupt.push(...res.corrupt_details)
        if (Array.isArray(res.duplicate_details)) allDuplicates.push(...res.duplicate_details)
        mergedUpload = {
          ...res,
          uploaded_files: totalUploaded,
          valid_images_added: totalValidAdded,
          corrupt_files_added: totalCorruptAdded,
          duplicate_files_skipped: totalDupSkipped,
          corrupt_details: allCorrupt,
          duplicate_details: allDuplicates,
        }
      }

      return mapDataset(created, mergedUpload)
    },

    listJobs: async () => {
      const list = await requestJson<RawJobRead[]>('/jobs?limit=100&offset=0')
      return list.map((j) => mapJob(j))
    },

      createJob: async (payload: CreateJobPayload) => {
        const raw = await requestJson<RawJobRead>('/jobs', {
          method: 'POST',
          body: JSON.stringify({
            dataset_id: payload.dataset_id,
            max_actions: payload.max_actions,
            budget_ms: payload.budget_ms,
            audit_seed: payload.audit_seed,
            audit_ratio: payload.audit_ratio,
            model_version: payload.model_version ?? 'best-mvp.pt',
          }),
        })
        return mapJob(raw)
      },

        getJob: async (jobId: string) => {
          const raw = await requestJson<RawJobRead>(`/jobs/${encodeURIComponent(jobId)}`)
          let itemErrors: JobItemError[] = []
          if (raw.failed_count > 0) {
            try {
              const failedItems = await requestJson<RawJobItemRead[]>(
                `/jobs/${encodeURIComponent(jobId)}/items?state=FAILED`,
              )
              itemErrors = failedItems.map((it) => ({
                image_id: it.image_id,
                file_name: it.image_id.slice(0, 8),
                state: it.state,
                error_code: 'ITEM_FAILED',
                message: it.error_message ?? 'Xử lý ảnh thất bại (đã cô lập).',
              }))
            } catch {
              // Keep job status even if item error lookup fails
            }
          }
          return mapJob(raw, itemErrors)
        },

          cancelJob: async (jobId: string) => {
            const raw = await requestJson<RawJobRead>(`/jobs/${encodeURIComponent(jobId)}/cancel`, {
              method: 'POST',
            })
            return mapJob(raw)
          },

            listJobItems: async (jobId: string, state?: PipelineState) => {
              const qs = state ? `?state=${encodeURIComponent(state)}` : ''
              const items = await requestJson<RawJobItemRead[]>(
                `/jobs/${encodeURIComponent(jobId)}/items${qs}`,
              )
              return items.map((it) => ({
                id: it.id,
                job_id: it.job_id,
                image_id: it.image_id,
                state: it.state,
                actions_used: it.actions_used,
                budget_used_ms: it.budget_used_ms,
                retry_count: it.retry_count,
                error_message: it.error_message,
                updated_at: it.updated_at ?? new Date().toISOString(),
              }))
            },

              retryJob: async (jobId: string) => {
                const raw = await requestJson<RawJobRead>(`/jobs/${encodeURIComponent(jobId)}/retry`, {
                  method: 'POST',
                })
                return mapJob(raw)
              },

                listDatasetImages: async (datasetId: string) => {
                  const list = await requestJson<RawImageRead[]>(
                    `/datasets/${encodeURIComponent(datasetId)}/images?valid_only=true&limit=200&offset=0`,
                  )
                  return list.map((img) => mapImage(img))
                },

                  getImageAnnotations: async (imageId: string) => {
                    const [rawImg, rawVersions] = await Promise.all([
                      requestJson<RawImageRead>(`/images/${encodeURIComponent(imageId)}`),
                      requestJson<RawAnnotationVersionRead[]>(
                        `/images/${encodeURIComponent(imageId)}/annotations`,
                      ),
                    ])
                    const versions = rawVersions.map(mapAnnotationVersion)
                    const image = mapImage(rawImg, versions)
                    return { image, versions }
                  },

                    createAnnotationVersion: async (imageId: string, payload: CreateAnnotationVersionPayload) => {
                      const raw = await requestJson<RawAnnotationVersionRead>(
                        `/images/${encodeURIComponent(imageId)}/annotations`,
                        {
                          method: 'POST',
                          body: JSON.stringify({
                            job_id: payload.job_id ?? null,
                            parent_version_id: payload.parent_version_id ?? null,
                            status: payload.status ?? 'PROVISIONAL',
                            source: payload.source ?? 'yolo_baseline',
                            model_version: payload.model_version ?? 'best-mvp.pt',
                            is_baseline: payload.is_baseline ?? false,
                            diff_summary: payload.diff_summary ?? {},
                            boxes: sanitizeBoxesForBackend(payload.boxes),
                          }),
                        },
                      )
                      return mapAnnotationVersion(raw)
                    },

                      getImageTrace: async (imageId: string) => {
                        const raw = await requestJson<RawActionEventRead[]>(
                          `/images/${encodeURIComponent(imageId)}/trace`,
                        )
                        return raw.map(mapActionEvent)
                      },

                        listActionEvents: async (datasetId: string) => {
                          const images = await requestJson<RawImageRead[]>(
                            `/datasets/${encodeURIComponent(datasetId)}/images?valid_only=true&limit=30&offset=0`,
                          )
                          const perImage = await Promise.all(
                            images.map((img) =>
                              requestJson<RawActionEventRead[]>(
                                `/images/${encodeURIComponent(img.id)}/trace`,
                              ).catch(() => [] as RawActionEventRead[]),
                            ),
                          )
                          return perImage
                            .flat()
                            .map(mapActionEvent)
                            .sort((a, b) => b.created_at.localeCompare(a.created_at))
                        },

                          listReviewQueue: async (datasetId: string) => {
                            const list = await requestJson<RawImageRead[]>(
                              `/datasets/${encodeURIComponent(datasetId)}/review-queue?limit=200&offset=0`,
                            )
                            return list.map((img) => mapImage(img))
                          },

                            submitReview: async (imageId: string, payload: ReviewSubmitPayload) => {
                              const reviewedVersionId = payload.reviewed_version_id ?? (payload.base_version_id || null)
                              const idempotencyKey = payload.idempotency_key ?? payload.review_id
                              const raw = await requestJson<RawReviewRead>(
                                `/images/${encodeURIComponent(imageId)}/reviews`,
                                {
                                  method: 'POST',
                                  body: JSON.stringify({
                                    review_id: payload.review_id,
                                    idempotency_key: idempotencyKey,
                                    reviewed_version_id: reviewedVersionId,
                                    base_version_id: payload.base_version_id || null,
                                    round_id: payload.round_id ?? null,
                                    source: payload.source,
                                    reviewer: payload.reviewer,
                                    complete: payload.complete,
                                    boxes: sanitizeBoxesForBackend(payload.boxes),
                                    notes: payload.notes ?? null,
                                  }),
                                },
                              )
                              return {
                                review_id: raw.review_id,
                                idempotency_key: raw.idempotency_key ?? idempotencyKey,
                                image_id: raw.image_id,
                                reviewed_version_id: raw.reviewed_version_id ?? reviewedVersionId,
                                complete: raw.complete,
                                created_version_id: raw.result_version_id ?? '',
                                version_tag: raw.complete ? 'VERIFIED' : 'PROVISIONAL',
                                label_status: raw.complete ? 'VERIFIED' : 'PROVISIONAL',
                                memory_updated: raw.memory_updated,
                                memory_skip_reason: raw.memory_skip_reason,
                                feedback_id: raw.feedback_id ?? null,
                                error_label_y: typeof raw.error_label_y === 'number' ? raw.error_label_y : null,
                                idempotent_replay: raw.idempotent_replay,
                              }
                            },

                              exportCoco: (datasetId: string, scope: CocoExportScope, qualityStatus?: QualityStatus) => {
                                const params = new URLSearchParams({ scope })
                                if (qualityStatus) params.set('quality_status', qualityStatus)
                                return requestJson<CocoDatasetJson>(
                                  `/datasets/${encodeURIComponent(datasetId)}/export/coco?${params.toString()}`,
                                )
                              },

                                exportCvatLabels: (datasetId: string) =>
                                  requestJson<CvatLabelDefinition[]>(
                                    `/datasets/${encodeURIComponent(datasetId)}/export/cvat-labels`,
                                  ),

                                  exportClasses: (datasetId: string, format: CvatClassesFormat = 'cvat_json') => {
                                    const params = new URLSearchParams({ format, download: 'true' })
                                    const ext = format === 'txt' ? 'classes.txt' : format === 'map' ? 'class_map.json' : 'cvat_labels.json'
                                    return requestBlob(
                                      `/datasets/${encodeURIComponent(datasetId)}/export/classes?${params.toString()}`,
                                      `m24_${datasetId}_${ext}`,
                                    )
                                  },

                                    exportCvatBundle: (
                                      datasetId: string,
                                      scope: CocoExportScope,
                                      qualityStatus?: QualityStatus,
                                    ) => {
                                      const params = new URLSearchParams({ scope })
                                      if (qualityStatus) params.set('quality_status', qualityStatus)
                                      const suffix = qualityStatus ? `_${qualityStatus.toLowerCase()}` : ''
                                      return requestBlob(
                                        `/datasets/${encodeURIComponent(datasetId)}/export/cvat-bundle?${params.toString()}`,
                                        `m24_${datasetId}_${scope}${suffix}_cvat.zip`,
                                      )
                                    },

                                      importCvatReview: async (
                                        datasetId: string,
                                        file: File,
                                        reviewBatchId: string,
                                        reviewerOrOptions: string | CvatImportOptions = 'cvat_reviewer',
                                      ) => {
                                        const opts: CvatImportOptions =
                                          typeof reviewerOrOptions === 'string'
                                            ? { reviewer: reviewerOrOptions }
                                            : reviewerOrOptions
                                        const reviewer = opts.reviewer ?? 'cvat_reviewer'
                                        const form = new FormData()
                                        form.append('file', file, file.name)
                                        form.append('reviewer', reviewer)
                                        if (reviewBatchId) {
                                          form.append('import_batch_id', reviewBatchId)
                                        }
                                        if (typeof opts.confirmFullImage === 'boolean') {
                                          form.append('confirm_full_image', String(opts.confirmFullImage))
                                        }
                                        if (typeof opts.strictValidation === 'boolean') {
                                          form.append('strict_validation', String(opts.strictValidation))
                                        }
                                        if (opts.roundId) {
                                          form.append('round_id', opts.roundId)
                                        }
                                        const raw = await requestJson<RawCvatImportResponse>(
                                          `/datasets/${encodeURIComponent(datasetId)}/import-review`,
                                          { method: 'POST', body: form },
                                          60000,
                                        )
                                        const editRates = raw.reviews
                                          .map((r) => r.edit_rate)
                                          .filter((v): v is number => typeof v === 'number')
                                        const avgCorrection =
                                          editRates.length > 0
                                            ? Number((editRates.reduce((a, b) => a + b, 0) / editRates.length).toFixed(2))
                                            : 0

                                        const mappedErrors: CvatImportError[] = (raw.errors ?? []).map((e, idx) => ({
                                          item: String(e.type ?? `item#${idx + 1}`),
                                          reason: JSON.stringify(e),
                                        }))

                                        return {
                                          review_batch_id: raw.import_batch_key,
                                          dataset_id: raw.dataset_id,
                                          confirm_full_image: raw.confirm_full_image ?? opts.confirmFullImage,
                                          imported_images: raw.matched_images,
                                          verified_versions_created: raw.verified_created,
                                          draft_versions_created: raw.draft_created ?? 0,
                                          feedbacks_created: raw.feedbacks_created ?? 0,
                                          total_boxes_imported: raw.reviews.length,
                                          boxes_added: 0,
                                          boxes_modified: 0,
                                          boxes_removed: 0,
                                          correction_rate: avgCorrection,
                                          memory_updated: raw.memory_updates > 0,
                                          idempotent_replay: raw.idempotent_replays > 0 && raw.verified_created === 0,
                                          errors: mappedErrors,
                                        }
                                      },

                                        getMemoryStats: async () => {
                                          const list = await requestJson<RawMemoryStatRead[]>('/memory')
                                          return list.map((m) => ({
                                            risk_bucket: m.risk_bucket,
                                            action: m.action,
                                            n: m.n,
                                            k: m.k,
                                            delta_f1: m.delta_f1,
                                            fp_rate: m.fp_rate,
                                            avg_cost_ms: Math.round(m.avg_cost_ms),
                                            source: m.stat_source,
                                          }))
                                        },

                                          getDatasetMetrics: async (datasetId: string) => {
                                            const raw = await requestJson<RawDatasetMetricsResponse>(
                                              `/datasets/${encodeURIComponent(datasetId)}/metrics`,
                                            )
                                            return mapDatasetMetrics(raw)
                                          },

                                            listBenchmarks: async (datasetId?: string) => {
                                              const qs = datasetId ? `?dataset_id=${encodeURIComponent(datasetId)}` : ''
                                              const list = await requestJson<RawBenchmarkRead[]>(`/benchmarks${qs}`)
                                              return list.map(mapBenchmarkRecord)
                                            },

                                              createBenchmark: async (payload: CreateBenchmarkPayload) => {
                                                const raw = await requestJson<RawBenchmarkRead>('/benchmarks', {
                                                  method: 'POST',
                                                  body: JSON.stringify({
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
                                                  }),
                                                })
                                                return mapBenchmarkRecord(raw)
                                              },
}

export const apiClient: M24ApiClient = {
    getHealth: () => (isMockMode.value ? mockApiClient.getHealth() : realApiClient.getHealth()),
    getDefaultClassMap: () =>
      isMockMode.value ? mockApiClient.getDefaultClassMap() : realApiClient.getDefaultClassMap(),
    listDatasets: () =>
      isMockMode.value ? mockApiClient.listDatasets() : realApiClient.listDatasets(),
    getDataset: (datasetId) =>
      isMockMode.value ? mockApiClient.getDataset(datasetId) : realApiClient.getDataset(datasetId),
    uploadDataset: (payload) =>
      isMockMode.value
        ? mockApiClient.uploadDataset(payload)
        : realApiClient.uploadDataset(payload),
    listJobs: () => (isMockMode.value ? mockApiClient.listJobs() : realApiClient.listJobs()),
    createJob: (payload) =>
      isMockMode.value ? mockApiClient.createJob(payload) : realApiClient.createJob(payload),
    getJob: (jobId) => (isMockMode.value ? mockApiClient.getJob(jobId) : realApiClient.getJob(jobId)),
    listJobItems: (jobId, state) =>
      isMockMode.value
        ? mockApiClient.listJobItems(jobId, state)
        : realApiClient.listJobItems(jobId, state),
    cancelJob: (jobId) =>
      isMockMode.value ? mockApiClient.cancelJob(jobId) : realApiClient.cancelJob(jobId),
    retryJob: (jobId) =>
      isMockMode.value ? mockApiClient.retryJob(jobId) : realApiClient.retryJob(jobId),
    listDatasetImages: (datasetId) =>
      isMockMode.value
        ? mockApiClient.listDatasetImages(datasetId)
        : realApiClient.listDatasetImages(datasetId),
    getImageAnnotations: (imageId) =>
      isMockMode.value
        ? mockApiClient.getImageAnnotations(imageId)
        : realApiClient.getImageAnnotations(imageId),
    createAnnotationVersion: (imageId, payload) =>
      isMockMode.value
        ? mockApiClient.createAnnotationVersion(imageId, payload)
        : realApiClient.createAnnotationVersion(imageId, payload),
    getImageTrace: (imageId) =>
      isMockMode.value
        ? mockApiClient.getImageTrace(imageId)
        : realApiClient.getImageTrace(imageId),
    listActionEvents: (datasetId) =>
      isMockMode.value
        ? mockApiClient.listActionEvents(datasetId)
        : realApiClient.listActionEvents(datasetId),
    listReviewQueue: (datasetId) =>
      isMockMode.value
        ? mockApiClient.listReviewQueue(datasetId)
        : realApiClient.listReviewQueue(datasetId),
    submitReview: (imageId, payload) =>
      isMockMode.value
        ? mockApiClient.submitReview(imageId, payload)
        : realApiClient.submitReview(imageId, payload),
    exportCoco: (datasetId, scope, qualityStatus) =>
      isMockMode.value
        ? mockApiClient.exportCoco(datasetId, scope, qualityStatus)
        : realApiClient.exportCoco(datasetId, scope, qualityStatus),
    exportCvatLabels: (datasetId) =>
      isMockMode.value
        ? mockApiClient.exportCvatLabels(datasetId)
        : realApiClient.exportCvatLabels(datasetId),
    exportClasses: (datasetId, format) =>
      isMockMode.value
        ? mockApiClient.exportClasses(datasetId, format)
        : realApiClient.exportClasses(datasetId, format),
    exportCvatBundle: (datasetId, scope, qualityStatus) =>
      isMockMode.value
        ? mockApiClient.exportCvatBundle(datasetId, scope, qualityStatus)
        : realApiClient.exportCvatBundle(datasetId, scope, qualityStatus),
    importCvatReview: (datasetId, file, reviewBatchId, reviewerOrOptions) =>
      isMockMode.value
        ? mockApiClient.importCvatReview(datasetId, file, reviewBatchId, reviewerOrOptions)
        : realApiClient.importCvatReview(datasetId, file, reviewBatchId, reviewerOrOptions),
    getMemoryStats: () =>
      isMockMode.value ? mockApiClient.getMemoryStats() : realApiClient.getMemoryStats(),
    getDatasetMetrics: (datasetId) =>
      isMockMode.value
        ? mockApiClient.getDatasetMetrics(datasetId)
        : realApiClient.getDatasetMetrics(datasetId),
    listBenchmarks: (datasetId) =>
      isMockMode.value
        ? mockApiClient.listBenchmarks(datasetId)
        : realApiClient.listBenchmarks(datasetId),
    createBenchmark: (payload) =>
      isMockMode.value
        ? mockApiClient.createBenchmark(payload)
        : realApiClient.createBenchmark(payload),
  }
