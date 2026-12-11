/**
 * Shared TypeScript API Contract Types for M24 Auto-Labeling MVP.
 *
 * Synced 1-to-1 against:
 *  - contracts/api_contract.md (agent-3 FastAPI Backend — 22 endpoints)
 *  - contracts/class_map.json (10 BDD100K classes matching best-mvp.pt)
 *  - backend/app/schemas/common.py (Pydantic v2 DTOs & Enums)
 */

export type RiskBucket =
  | 'SMALL_DENSE'
  | 'MISSING_SUSPECTED'
  | 'AMBIGUOUS'
  | 'LOW_RISK'

export type PipelineState =
  | 'CREATED'
  | 'VALIDATED'
  | 'DETECTING'
  | 'CRITIQUING'
  | 'ROUTING'
  | 'REPAIRING'
  | 'PROVISIONAL'
  | 'REVIEW_REQUIRED'
  | 'IN_REVIEW'
  | 'VERIFIED'
  | 'FAILED'
  | 'CANCELLED'

export type QualityStatus = 'PASS' | 'NEEDS_REVIEW' | 'FAIL' | 'PENDING'

export type JobStatus =
  | 'CREATED'
  | 'VALIDATED'
  | 'QUEUED'
  | 'RUNNING'
  | 'COMPLETED'
  | 'COMPLETED_WITH_ERRORS'
  | 'PARTIAL_FAILED'
  | 'CANCELLED'
  | 'FAILED'

export type LabelStatus = 'PROVISIONAL' | 'VERIFIED'

export type VersionType = 'baseline' | 'candidate' | 'provisional' | 'verified'

export type BoxProvenance =
  | 'yolo_baseline'
  | 'sahi'
  | 'dino'
  | 'cvat_import'
  | 'human'

export type DiffStatus = 'kept' | 'added' | 'modified' | 'removed'

export type OrchestratorAction =
  | 'VALIDATE'
  | 'DETECT'
  | 'CRITIC'
  | 'SAHI'
  | 'DINO'
  | 'REVIEW'
  | 'STOP'
  | 'AUDIT'
  | 'EXPORT'
  | 'IMPORT_REVIEW'

export type ToolStatus =
  | 'ok'
  | 'unavailable'
  | 'timeout'
  | 'oom'
  | 'error'
  | 'skipped'
  | 'budget_exceeded'
  | 'fallback_review'

export type DatasetSplit = 'train' | 'val' | 'calibration' | 'test' | 'unassigned'

export type ClassMap = Record<string, string>

export interface ApiErrorEnvelope {
  error_code?: string
  code: string
  message: string
  details?: Record<string, unknown> | string[]
}

export interface HealthResponse {
  status: 'ok' | 'degraded'
  db: string
  database?: string
  database_detail?: string | null
  mode?: string
  version?: string
  timestamp?: string
}

export interface InvalidFileItem {
  file_name: string
  reason: string
  category: 'corrupt' | 'unsupported_format' | 'duplicate_sha256' | 'path_traversal'
  sha256?: string
}

export interface Dataset {
  id: string
  name: string
  split: DatasetSplit
  class_map: ClassMap
  total_files_received: number
  valid_image_count: number
  corrupt_count: number
  duplicate_count: number
  invalid_files: InvalidFileItem[]
  created_at: string
}

export interface DatasetUploadPayload {
  name: string
  split: DatasetSplit
  files: File[]
  class_map?: ClassMap
  source_group?: string
}

export interface CreateJobPayload {
  dataset_id: string
  max_actions: number
  budget_ms: number
  audit_seed: number
  audit_ratio: number
  model_version?: string
}

export interface JobItemError {
  image_id: string
  file_name: string
  state: PipelineState
  error_code: string
  message: string
}

export interface JobItemCheckpoint {
  id: string
  job_id: string
  image_id: string
  state: PipelineState
  actions_used: number
  budget_used_ms: number
  retry_count: number
  error_message: string | null
  updated_at: string
}

export interface Job {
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
  progress_pct: number
  elapsed_ms: number
  error_message?: string | null
  item_errors: JobItemError[]
  started_at?: string | null
  finished_at?: string | null
  created_at: string
  updated_at: string
}

export interface BoxXYXY {
  id: string
  x1: number
  y1: number
  x2: number
  y2: number
  class_id: number
  class_name: string
  confidence: number | null
  provenance: BoxProvenance
  diff_status?: DiffStatus
}

export interface CriticReport {
  risk_bucket: RiskBucket
  flags: string[]
  reasons: string[]
  small_box_ratio?: number
  box_count: number
  min_confidence?: number | null
}

export interface VersionDiffSummary {
  base_version_tag: string
  added: number
  modified: number
  kept: number
  removed: number
}

export interface AnnotationVersion {
  id: string
  image_id: string
  version_tag: string
  version_type: VersionType
  label_status: LabelStatus
  is_immutable: boolean
  parent_version_id: string | null
  model_version: string | null
  provenance: BoxProvenance
  boxes: BoxXYXY[]
  diff_summary: VersionDiffSummary | null
  created_at: string
}

export interface ImageItem {
  id: string
  dataset_id: string
  file_name: string
  width: number
  height: number
  sha256: string
  state: PipelineState
  quality_status?: QualityStatus
  risk_bucket: RiskBucket
  audit_selected: boolean
  latest_version_tag: string
  label_status: LabelStatus
  image_url: string
  critic: CriticReport
}

export interface ImageAnnotationsResponse {
  image: ImageItem
  versions: AnnotationVersion[]
}

export interface ActionEvent {
  id: string
  job_id: string
  image_id: string
  step: number
  state: PipelineState
  risk_bucket: RiskBucket
  chosen_action: OrchestratorAction
  utility: number | null
  reason: string
  status: ToolStatus
  budget_used_ms: number
  latency_ms: number
  input_version: string
  output_version: string | null
  created_at: string
}

export interface ReviewSubmitPayload {
  review_id: string
  idempotency_key?: string
  base_version_id: string
  reviewed_version_id?: string
  round_id?: string | null
  boxes: BoxXYXY[]
  complete: boolean
  source: 'web_ui' | 'cvat_import'
  reviewer: string
  notes?: string
}

export interface ReviewEventResponse {
  review_id: string
  idempotency_key?: string | null
  image_id: string
  reviewed_version_id?: string | null
  complete: boolean
  created_version_id: string
  version_tag: string
  label_status: LabelStatus
  memory_updated: boolean
  memory_skip_reason?: string | null
  feedback_id?: string | null
  error_label_y?: number | null
  idempotent_replay: boolean
}

export interface MemoryStat {
  risk_bucket: RiskBucket
  action: OrchestratorAction
  n: number
  k: number
  delta_f1: number
  fp_rate: number
  avg_cost_ms: number
  source: 'cold_prior' | 'val_calibration' | 'observed'
}

export interface MetricsSummary {
  dataset_id: string
  has_ground_truth: boolean
  status_label: string
  processed_images: number
  failed_images: number
  verified_images: number
  precision: number | null
  recall: number | null
  f1: number | null
  baseline_precision: number | null
  baseline_recall: number | null
  baseline_f1: number | null
  delta_f1: number | null
  new_fp_rate: number | null
  correction_rate: number | null
  edit_rate: number | null
  time_saved_pct: number | null
  manual_sec_per_image: number
  pilot_sec_per_image: number
  boxes_added: number
  boxes_modified: number
  boxes_removed: number
  avg_latency_ms: number
  checkpoint: string
  unavailable_tools: string[]
}

export type CocoExportScope = 'provisional' | 'verified' | 'all'

export type CvatClassesFormat = 'cvat_json' | 'txt' | 'map'

export interface CvatLabelDefinition {
  name: string
  color: string
  type: string
  attributes: unknown[]
}

export interface DownloadedFile {
  blob: Blob
  filename: string
  contentType: string
}

export interface CocoImage {
  id: number
  file_name: string
  width: number
  height: number
  m24_image_id?: string
  m24_image_uuid?: string
}

export interface CocoCategory {
  id: number
  name: string
  supercategory?: string
}

export interface CocoAnnotation {
  id: number
  image_id: number
  category_id: number
  bbox: [number, number, number, number]
  area: number
  iscrowd: 0 | 1
  score?: number | null
  attributes?: {
    provenance?: BoxProvenance
    version_tag?: string
    label_status?: LabelStatus
    status?: LabelStatus
  }
}

export interface CocoDatasetJson {
  info: {
    description: string
    version: string
    date_created: string
    dataset_id: string
    scope: CocoExportScope
  }
  images: CocoImage[]
  categories: CocoCategory[]
  annotations: CocoAnnotation[]
}

export interface CvatImportError {
  item: string
  reason: string
}

export interface CvatImportOptions {
  reviewer?: string
  confirmFullImage?: boolean
  strictValidation?: boolean
  roundId?: string | null
}

export interface CvatImportResult {
  review_batch_id: string
  dataset_id: string
  confirm_full_image?: boolean
  imported_images: number
  verified_versions_created: number
  draft_versions_created?: number
  feedbacks_created?: number
  total_boxes_imported: number
  boxes_added: number
  boxes_modified: number
  boxes_removed: number
  correction_rate: number
  memory_updated: boolean
  idempotent_replay: boolean
  errors: CvatImportError[]
}

export interface CreateAnnotationVersionPayload {
  job_id?: string | null
  parent_version_id?: string | null
  status?: LabelStatus
  source?:
    | 'yolo_baseline'
    | 'sahi_repair'
    | 'dino_repair'
    | 'merged_repair'
    | 'web_draft'
    | 'web_review'
    | 'cvat_import'
    | 'ground_truth'
  model_version?: string | null
  is_baseline?: boolean
  diff_summary?: Record<string, unknown>
  boxes: BoxXYXY[]
}

export interface CreateBenchmarkPayload {
  dataset_id?: string | null
  job_id?: string | null
  name: string
  method: string
  split: DatasetSplit
  model_version: string
  checkpoint_path?: string | null
  image_count: number
  precision?: number | null
  recall?: number | null
  f1?: number | null
  delta_f1?: number | null
  new_fp_rate?: number | null
  edit_rate?: number | null
  avg_latency_ms?: number | null
  unavailable_tools?: string[]
  details?: Record<string, unknown>
}

export interface BenchmarkRecord {
  id: string
  dataset_id: string | null
  job_id: string | null
  name: string
  method: string
  split: DatasetSplit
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
  created_at: string
}
