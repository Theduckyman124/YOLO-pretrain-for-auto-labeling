/**
 * TypeScript DTOs for M24 v2 — Active Learning for Critic (/al/*).
 *
 * Synced 1-to-1 against:
 *  - contracts/active_learning_contract.md
 *  - backend/app/schemas/active_learning.py
 *  - contracts/json_schemas/al_*.json
 */

import type { DatasetSplit, PipelineState, QualityStatus } from '@/types/api'

export type RoundStatus =
  | 'QUEUED'
  | 'SCORING'
  | 'SELECTING'
  | 'READY'
  | 'IN_PROGRESS'
  | 'COMPLETED'
  | 'COMPLETED_WITH_ERRORS'
  | 'FAILED'

export type SelectionSourceType = 'top_risk' | 'audit'

export type SelectionReviewStatus = 'PENDING' | 'IN_REVIEW' | 'VERIFIED' | 'CANCELLED'

export interface ALRoundCreatePayload {
  dataset_id: string
  budget_b: number
  seed: number
  critic_version?: string | null
  run_sync?: boolean
}

export interface ALRoundRead {
  id: string
  dataset_id: string
  round_index: number
  budget_b: number
  seed: number
  critic_version: string
  config_hash: string
  status: RoundStatus
  pool_size: number
  selected_count: number
  top_risk_count: number
  audit_count: number
  verified_count: number
  error_count: number
  yield_rate: number | null
  pool_manifest: Record<string, unknown>
  metrics_summary: Record<string, unknown>
  error_message: string | null
  started_at: string | null
  finished_at: string | null
  created_at: string
  updated_at: string
}

export interface ALQueueItemRead {
  selection_id: string
  round_id: string
  image_id: string
  external_image_id: number
  filename: string
  width: number | null
  height: number | null
  split: DatasetSplit
  v0_id: string
  latest_version_id: string | null
  verified_version_id: string | null
  rank: number
  selection_source: SelectionSourceType
  /** Ranking priority score in [0, 100] — NEVER a calibrated error probability. */
  score: number
  score_type: 'ranking_score'
  risk_flags: Record<string, number | boolean | string>
  reasons: string[]
  missing_signals: string[]
  review_status: SelectionReviewStatus
  image_status: PipelineState
  quality_status: QualityStatus
  critic_version: string
  error_label_y: number | null
}

export interface ALTrainRequest {
  dataset_id?: string | null
  cal_budget_b?: number
  cal_seed?: number
  actor?: string
  candidate_version_id?: string | null
  run_sync?: boolean
}

export interface ALTrainResponse {
  status: string
  active_version_id: string
  candidate_version_id: string | null
  data_gate_passed: boolean | null
  activation_gate_passed: boolean | null
  activated: boolean
  reason: string
  train_count: number
  cal_count: number
  cal_metrics: Record<string, unknown>
}

export interface CriticVersionRead {
  version_id: string
  model_type: string
  artifact_path: string | null
  artifact_hash: string | null
  feature_version: string
  config_hash: string
  train_manifest: Record<string, unknown>
  cal_manifest: Record<string, unknown>
  cal_metrics: Record<string, unknown>
  gate_passed: boolean
  gate_reason: string | null
  parent_version_id: string | null
  is_active: boolean
  created_at: string
}

export interface CriticActivationLogRead {
  id: string
  action: string
  from_version_id: string | null
  to_version_id: string | null
  actor: string
  reason: string
  metrics_snapshot: Record<string, unknown>
  created_at: string
}

export interface CriticVersionsListResponse {
  active_version_id: string
  versions: CriticVersionRead[]
  activation_logs: CriticActivationLogRead[]
}

export interface CriticRollbackRequest {
  actor: string
  reason: string
}

export interface CriticRollbackResponse {
  status: string
  previous_active_version_id: string | null
  active_version_id: string
  log: CriticActivationLogRead
}

export interface ALBenchmarkMethodRow {
  method: string
  critic_version: string | null
  yield_at_b: number | 'N/A' | null
  yield_at_b_std: number | null
  recall_at_b: number | 'N/A' | null
  recall_at_b_std: number | null
  selected_count: number | null
  errors_found: number | null
}

export interface ALBenchmarkReportRecord {
  id: string
  dataset_id: string | null
  name: string
  method: string
  split: DatasetSplit
  model_version: string
  image_count: number
  details: Record<string, unknown>
  created_at: string
}

export interface ALBenchmarksResponse {
  status: 'NOT_TESTED_MISSING_GT' | 'COMPLETED' | string
  message?: string
  reports: ALBenchmarkReportRecord[]
}

export interface ALRoundListQuery {
  dataset_id?: string
  status?: RoundStatus
  limit?: number
  offset?: number
}

export interface ALQueueFilterQuery {
  selection_source?: SelectionSourceType
  review_status?: SelectionReviewStatus
}

