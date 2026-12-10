/**
 * Active Learning for Critic API Client (/al/*) — T07, T11, T15.
 *
 * Defaults to REAL FastAPI Backend (`isMockMode === false`).
 * When `isMockMode === true`, serves synthetic fixtures from `alFixtures.ts`
 * (never counted as real acceptance evidence).
 *
 * Vue NEVER computes Critic scores or sets VERIFIED client-side.
 */

import { isMockMode } from '@/api/client'
import { ApiClientError, requestJson } from '@/api/http'
import {
  AL_DEFAULT_CONFIG_HASH,
  MOCK_AL_BENCHMARKS,
  MOCK_AL_QUEUE_BY_ROUND,
  MOCK_AL_ROUNDS,
  MOCK_CRITIC_LOGS,
  MOCK_CRITIC_VERSIONS,
} from '@/mocks/alFixtures'
import type {
  ALBenchmarksResponse,
  ALQueueFilterQuery,
  ALQueueItemRead,
  ALRoundCreatePayload,
  ALRoundListQuery,
  ALRoundRead,
  ALTrainRequest,
  ALTrainResponse,
  CriticActivationLogRead,
  CriticRollbackRequest,
  CriticRollbackResponse,
  CriticVersionRead,
  CriticVersionsListResponse,
} from '@/types/activeLearning'

function clone<T>(value: T): T {
  return JSON.parse(JSON.stringify(value)) as T
}

export interface ActiveLearningApiClient {
  createRound(payload: ALRoundCreatePayload): Promise<ALRoundRead>
  listRounds(query?: ALRoundListQuery): Promise<ALRoundRead[]>
  getRound(roundId: string): Promise<ALRoundRead>
  getRoundQueue(roundId: string, filters?: ALQueueFilterQuery): Promise<ALQueueItemRead[]>
  retryRound(roundId: string, runSync?: boolean): Promise<ALRoundRead>
  claimSelection(roundId: string, imageId: string): Promise<ALQueueItemRead>
  triggerTrain(payload?: ALTrainRequest): Promise<ALTrainResponse>
  listCriticVersions(): Promise<CriticVersionsListResponse>
  rollbackCriticVersion(
    versionId: string,
    payload: CriticRollbackRequest,
  ): Promise<CriticRollbackResponse>
  getBenchmarks(datasetId?: string): Promise<ALBenchmarksResponse>
}

// ---------------------------------------------------------------------------
// Real FastAPI Backend Client (9 endpoints in backend/app/api/active_learning.py)
// ---------------------------------------------------------------------------
const realActiveLearningClient: ActiveLearningApiClient = {
  createRound: (payload: ALRoundCreatePayload) =>
    requestJson<ALRoundRead>('/al/rounds', {
      method: 'POST',
      body: JSON.stringify({
        dataset_id: payload.dataset_id,
        budget_b: payload.budget_b,
        seed: payload.seed,
        critic_version: payload.critic_version ?? null,
        run_sync: payload.run_sync ?? false,
      }),
    }),

  listRounds: (query: ALRoundListQuery = {}) => {
    const params = new URLSearchParams()
    if (query.dataset_id) params.set('dataset_id', query.dataset_id)
    if (query.status) params.set('status', query.status)
    if (typeof query.limit === 'number') params.set('limit', String(query.limit))
    if (typeof query.offset === 'number') params.set('offset', String(query.offset))
    const qs = params.toString()
    return requestJson<ALRoundRead[]>(`/al/rounds${qs ? `?${qs}` : ''}`)
  },

  getRound: (roundId: string) =>
    requestJson<ALRoundRead>(`/al/rounds/${encodeURIComponent(roundId)}`),

  getRoundQueue: (roundId: string, filters: ALQueueFilterQuery = {}) => {
    const params = new URLSearchParams()
    if (filters.selection_source) params.set('selection_source', filters.selection_source)
    if (filters.review_status) params.set('review_status', filters.review_status)
    const qs = params.toString()
    return requestJson<ALQueueItemRead[]>(
      `/al/rounds/${encodeURIComponent(roundId)}/queue${qs ? `?${qs}` : ''}`,
    )
  },

  retryRound: (roundId: string, runSync = false) => {
    const qs = runSync ? '?run_sync=true' : ''
    return requestJson<ALRoundRead>(
      `/al/rounds/${encodeURIComponent(roundId)}/retry${qs}`,
      { method: 'POST' },
    )
  },

  claimSelection: (roundId: string, imageId: string) =>
    requestJson<ALQueueItemRead>(
      `/al/rounds/${encodeURIComponent(roundId)}/selections/${encodeURIComponent(imageId)}/claim`,
      { method: 'POST' },
    ),

  triggerTrain: (payload: ALTrainRequest = {}) =>
    requestJson<ALTrainResponse>(
      '/al/train',
      {
        method: 'POST',
        body: JSON.stringify({
          dataset_id: payload.dataset_id ?? null,
          cal_budget_b: payload.cal_budget_b ?? 10,
          cal_seed: payload.cal_seed ?? 42,
          actor: payload.actor ?? 'web_ui',
          candidate_version_id: payload.candidate_version_id ?? null,
          run_sync: payload.run_sync ?? false,
        }),
      },
      60000,
    ),

  listCriticVersions: () => requestJson<CriticVersionsListResponse>('/al/critic-versions'),

  rollbackCriticVersion: (versionId: string, payload: CriticRollbackRequest) =>
    requestJson<CriticRollbackResponse>(
      `/al/critic-versions/${encodeURIComponent(versionId)}/rollback`,
      {
        method: 'POST',
        body: JSON.stringify({
          actor: payload.actor,
          reason: payload.reason,
        }),
      },
    ),

  getBenchmarks: (datasetId?: string) => {
    const qs = datasetId ? `?dataset_id=${encodeURIComponent(datasetId)}` : ''
    return requestJson<ALBenchmarksResponse>(`/al/benchmarks${qs}`)
  },
}

// ---------------------------------------------------------------------------
// Stateful Fixture Client for Offline Parallel Dev / Unit Tests (T07 / T08)
// ---------------------------------------------------------------------------
class MockActiveLearningClient implements ActiveLearningApiClient {
  private rounds: ALRoundRead[] = clone(MOCK_AL_ROUNDS)
  private queueByRound: Record<string, ALQueueItemRead[]> = clone(MOCK_AL_QUEUE_BY_ROUND)
  private versions: CriticVersionRead[] = clone(MOCK_CRITIC_VERSIONS)
  private logs: CriticActivationLogRead[] = clone(MOCK_CRITIC_LOGS)
  private benchmarks: ALBenchmarksResponse = clone(MOCK_AL_BENCHMARKS)

  reset(): void {
    this.rounds = clone(MOCK_AL_ROUNDS)
    this.queueByRound = clone(MOCK_AL_QUEUE_BY_ROUND)
    this.versions = clone(MOCK_CRITIC_VERSIONS)
    this.logs = clone(MOCK_CRITIC_LOGS)
    this.benchmarks = clone(MOCK_AL_BENCHMARKS)
  }

  setBenchmarks(next: ALBenchmarksResponse): void {
    this.benchmarks = clone(next)
  }

  seedVersions(versions: CriticVersionRead[], logs?: CriticActivationLogRead[]): void {
    this.versions = clone(versions)
    if (logs) {
      this.logs = clone(logs)
    }
  }

  async createRound(payload: ALRoundCreatePayload): Promise<ALRoundRead> {
    if (payload.budget_b < 0) {
      throw new ApiClientError(422, 'INVALID_BUDGET', 'Ngân sách B phải >= 0.')
    }
    const now = new Date().toISOString()
    const nextIndex =
      this.rounds.filter((r) => r.dataset_id === payload.dataset_id).length + 1
    const activeVersion =
      payload.critic_version ||
      this.versions.find((v) => v.is_active)?.version_id ||
      'heuristic_v0'

    const baseItems = clone(MOCK_AL_QUEUE_BY_ROUND['al-round-fixture-001'] ?? [])
    const k = Math.min(payload.budget_b, baseItems.length)
    const id = `al-round-fixture-${String(nextIndex).padStart(3, '0')}-${Date.now()}`
    const selected: ALQueueItemRead[] = baseItems.slice(0, k).map((it, idx) => ({
      ...it,
      selection_id: `${id}-sel-${idx + 1}`,
      round_id: id,
      rank: idx + 1,
      selection_source: k >= 2 && idx === k - 1 ? 'audit' : 'top_risk',
      review_status: 'PENDING',
      verified_version_id: null,
      error_label_y: null,
      critic_version: activeVersion,
    }))

    const topCount = selected.filter((i) => i.selection_source === 'top_risk').length
    const auditCount = selected.filter((i) => i.selection_source === 'audit').length

    const created: ALRoundRead = {
      id,
      dataset_id: payload.dataset_id,
      round_index: nextIndex,
      budget_b: payload.budget_b,
      seed: payload.seed,
      critic_version: activeVersion,
      config_hash: AL_DEFAULT_CONFIG_HASH,
      status: 'READY',
      pool_size: baseItems.length,
      selected_count: selected.length,
      top_risk_count: topCount,
      audit_count: auditCount,
      verified_count: 0,
      error_count: 0,
      yield_rate: null,
      pool_manifest: { is_fixture: true, excluded_splits: ['test'], count: baseItems.length },
      metrics_summary: { is_fixture: true, score_type: 'ranking_score' },
      error_message: null,
      started_at: now,
      finished_at: now,
      created_at: now,
      updated_at: now,
    }

    this.rounds.unshift(created)
    this.queueByRound[id] = selected
    return clone(created)
  }

  async listRounds(query: ALRoundListQuery = {}): Promise<ALRoundRead[]> {
    let items = this.rounds
    if (query.dataset_id) {
      items = items.filter((r) => r.dataset_id === query.dataset_id)
    }
    if (query.status) {
      items = items.filter((r) => r.status === query.status)
    }
    const offset = query.offset ?? 0
    const limit = query.limit ?? 50
    return clone(items.slice(offset, offset + limit))
  }

  async getRound(roundId: string): Promise<ALRoundRead> {
    const found = this.rounds.find((r) => r.id === roundId)
    if (!found) {
      throw new ApiClientError(404, 'ROUND_NOT_FOUND', `LearningRound '${roundId}' not found`)
    }
    return clone(found)
  }

  async getRoundQueue(
    roundId: string,
    filters: ALQueueFilterQuery = {},
  ): Promise<ALQueueItemRead[]> {
    if (!this.rounds.some((r) => r.id === roundId)) {
      throw new ApiClientError(404, 'ROUND_NOT_FOUND', `LearningRound '${roundId}' not found`)
    }
    let items = this.queueByRound[roundId] ?? []
    if (filters.selection_source) {
      items = items.filter((i) => i.selection_source === filters.selection_source)
    }
    if (filters.review_status) {
      items = items.filter((i) => i.review_status === filters.review_status)
    }
    return clone(items)
  }

  async retryRound(roundId: string): Promise<ALRoundRead> {
    const found = this.rounds.find((r) => r.id === roundId)
    if (!found) {
      throw new ApiClientError(404, 'ROUND_NOT_FOUND', `LearningRound '${roundId}' not found`)
    }
    found.status = 'READY'
    found.error_message = null
    found.updated_at = new Date().toISOString()
    return clone(found)
  }

  async claimSelection(roundId: string, imageId: string): Promise<ALQueueItemRead> {
    const items = this.queueByRound[roundId] ?? []
    const item = items.find((i) => i.image_id === imageId)
    if (!item) {
      throw new ApiClientError(404, 'SELECTION_NOT_FOUND', 'Selection not found in round')
    }
    if (item.review_status === 'PENDING') {
      item.review_status = 'IN_REVIEW'
      item.image_status = 'IN_REVIEW'
    }
    return clone(item)
  }

  async triggerTrain(payload: ALTrainRequest = {}): Promise<ALTrainResponse> {
    const active = this.versions.find((v) => v.is_active)?.version_id ?? 'heuristic_v0'
    const now = new Date().toISOString()
    const reason =
      'Data Gate chưa đạt trên fixture (cần >= 100 ảnh train VERIFIED [>=20/lớp] & >= 30 ảnh cal [>=5/lớp]); giữ nguyên Critic hiện tại.'
    this.logs.unshift({
      id: `al-log-${Date.now()}`,
      action: 'REJECT_GATE',
      from_version_id: active,
      to_version_id: payload.candidate_version_id ?? null,
      actor: payload.actor ?? 'web_ui',
      reason,
      metrics_snapshot: { train_count: 1, cal_count: 0 },
      created_at: now,
    })
    return {
      status: 'FALLBACK_KEPT_ACTIVE',
      active_version_id: active,
      candidate_version_id: payload.candidate_version_id ?? null,
      data_gate_passed: false,
      activation_gate_passed: false,
      activated: false,
      reason,
      train_count: 1,
      cal_count: 0,
      cal_metrics: {},
    }
  }

  async listCriticVersions(): Promise<CriticVersionsListResponse> {
    const active = this.versions.find((v) => v.is_active)?.version_id ?? 'heuristic_v0'
    return {
      active_version_id: active,
      versions: clone(this.versions),
      activation_logs: clone(this.logs),
    }
  }

  async rollbackCriticVersion(
    versionId: string,
    payload: CriticRollbackRequest,
  ): Promise<CriticRollbackResponse> {
    const target = this.versions.find((v) => v.version_id === versionId)
    if (!target) {
      throw new ApiClientError(404, 'VERSION_NOT_FOUND', `CriticVersion '${versionId}' not found.`)
    }
    const prev = this.versions.find((v) => v.is_active)?.version_id ?? null
    for (const v of this.versions) {
      v.is_active = v.version_id === versionId
    }
    const log: CriticActivationLogRead = {
      id: `al-log-rb-${Date.now()}`,
      action: 'ROLLBACK',
      from_version_id: prev,
      to_version_id: versionId,
      actor: payload.actor,
      reason: payload.reason,
      metrics_snapshot: clone(target.cal_metrics),
      created_at: new Date().toISOString(),
    }
    this.logs.unshift(log)
    return {
      status: 'ROLLED_BACK',
      previous_active_version_id: prev,
      active_version_id: versionId,
      log,
    }
  }

  async getBenchmarks(): Promise<ALBenchmarksResponse> {
    return clone(this.benchmarks)
  }
}

export const mockActiveLearningClient = new MockActiveLearningClient()

export const activeLearningApi: ActiveLearningApiClient = {
  createRound: (payload) =>
    isMockMode.value
      ? mockActiveLearningClient.createRound(payload)
      : realActiveLearningClient.createRound(payload),
  listRounds: (query) =>
    isMockMode.value
      ? mockActiveLearningClient.listRounds(query)
      : realActiveLearningClient.listRounds(query),
  getRound: (roundId) =>
    isMockMode.value
      ? mockActiveLearningClient.getRound(roundId)
      : realActiveLearningClient.getRound(roundId),
  getRoundQueue: (roundId, filters) =>
    isMockMode.value
      ? mockActiveLearningClient.getRoundQueue(roundId, filters)
      : realActiveLearningClient.getRoundQueue(roundId, filters),
  retryRound: (roundId, runSync) =>
    isMockMode.value
      ? mockActiveLearningClient.retryRound(roundId)
      : realActiveLearningClient.retryRound(roundId, runSync),
  claimSelection: (roundId, imageId) =>
    isMockMode.value
      ? mockActiveLearningClient.claimSelection(roundId, imageId)
      : realActiveLearningClient.claimSelection(roundId, imageId),
  triggerTrain: (payload) =>
    isMockMode.value
      ? mockActiveLearningClient.triggerTrain(payload)
      : realActiveLearningClient.triggerTrain(payload),
  listCriticVersions: () =>
    isMockMode.value
      ? mockActiveLearningClient.listCriticVersions()
      : realActiveLearningClient.listCriticVersions(),
  rollbackCriticVersion: (versionId, payload) =>
    isMockMode.value
      ? mockActiveLearningClient.rollbackCriticVersion(versionId, payload)
      : realActiveLearningClient.rollbackCriticVersion(versionId, payload),
  getBenchmarks: (datasetId) =>
    isMockMode.value
      ? mockActiveLearningClient.getBenchmarks()
      : realActiveLearningClient.getBenchmarks(datasetId),
}

export interface FormattedApiError {
  kind: 'conflict_409' | 'validation_422' | 'network' | 'generic'
  status: number
  title: string
  message: string
}

export function formatActiveLearningError(err: unknown, fallback = 'Yêu cầu thất bại.'): FormattedApiError {
  if (err instanceof ApiClientError) {
    if (err.status === 409) {
      return {
        kind: 'conflict_409',
        status: 409,
        title: 'Xung đột phiên bản / khóa gửi (HTTP 409 Conflict)',
        message:
          err.message ||
          'Phiên bản nhãn đã bị cập nhật hoặc idempotency_key bị trùng với nội dung khác. Hãy tải lại phiên bản mới nhất.',
      }
    }
    if (err.status === 422) {
      return {
        kind: 'validation_422',
        status: 422,
        title: 'Dữ liệu không hợp lệ (HTTP 422 Unprocessable Entity)',
        message:
          err.message ||
          'Kiểm tra lại tọa độ box [0, W] x [0, H], lớp BDD100K, mapping CVAT hoặc điều kiện split != test.',
      }
    }
    if (err.status === 0 || err.status === 408) {
      return {
        kind: 'network',
        status: err.status,
        title: 'Lỗi kết nối / quá thời gian chờ',
        message: err.message || 'Không thể kết nối Backend FastAPI. Có thể thử lại an toàn.',
      }
    }
    return {
      kind: 'generic',
      status: err.status,
      title: `Lỗi API (HTTP ${err.status})`,
      message: err.message || fallback,
    }
  }
  return {
    kind: 'generic',
    status: 0,
    title: 'Lỗi xử lý',
    message: err instanceof Error ? err.message : fallback,
  }
}

