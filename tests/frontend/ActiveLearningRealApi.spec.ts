import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { activeLearningApi } from '@/api/activeLearning'
import { apiClient, setMockMode } from '@/api/client'
import { ApiClientError } from '@/api/http'

function mockJsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  })
}

describe('T11 & T15: Real FastAPI Active Learning Adapter (9 /al/* endpoints + v2 Review/CVAT)', () => {
  beforeEach(() => {
    setMockMode(false)
  })

  afterEach(() => {
    vi.restoreAllMocks()
    setMockMode(true)
  })

  it('calls POST/GET /al/rounds, /queue, /retry, and /selections/{id}/claim with exact contract paths', async () => {
    const dsId = '22222222-2222-4222-8222-222222222222'
    const roundId = '11111111-1111-4111-8111-111111111111'
    const imgId = '44444444-4444-4444-8444-444444444401'

    const sampleRound = {
      id: roundId,
      dataset_id: dsId,
      round_index: 1,
      budget_b: 10,
      seed: 42,
      critic_version: 'heuristic_v0',
      config_hash: 'abc123',
      status: 'READY',
      pool_size: 50,
      selected_count: 10,
      top_risk_count: 8,
      audit_count: 2,
      verified_count: 0,
      error_count: 0,
      yield_rate: null,
      pool_manifest: {},
      metrics_summary: {},
      error_message: null,
      started_at: '2026-12-10T03:00:00Z',
      finished_at: '2026-12-10T03:00:02Z',
      created_at: '2026-12-10T03:00:00Z',
      updated_at: '2026-12-10T03:00:02Z',
    }

    const sampleItem = {
      selection_id: '33333333-3333-4333-8333-333333333301',
      round_id: roundId,
      image_id: imgId,
      external_image_id: 1,
      filename: 'scene_01.jpg',
      width: 1280,
      height: 720,
      split: 'train',
      v0_id: '55555555-5555-4555-8555-555555555501',
      latest_version_id: '55555555-5555-4555-8555-555555555501',
      verified_version_id: null,
      rank: 1,
      selection_source: 'top_risk',
      score: 45,
      score_type: 'ranking_score',
      risk_flags: { E: 0, L: 1, M: 1, D: 0, Q: 0 },
      reasons: ['confidence thấp', 'box nhỏ'],
      missing_signals: [],
      review_status: 'PENDING',
      image_status: 'REVIEW_REQUIRED',
      quality_status: 'NEEDS_REVIEW',
      critic_version: 'heuristic_v0',
      error_label_y: null,
    }

    const fetchSpy = vi
      .spyOn(globalThis, 'fetch')
      .mockResolvedValueOnce(mockJsonResponse(sampleRound, 202))
      .mockResolvedValueOnce(mockJsonResponse([sampleRound], 200))
      .mockResolvedValueOnce(mockJsonResponse(sampleRound, 200))
      .mockResolvedValueOnce(mockJsonResponse([sampleItem], 200))
      .mockResolvedValueOnce(mockJsonResponse(sampleRound, 202))
      .mockResolvedValueOnce(
        mockJsonResponse({ ...sampleItem, review_status: 'IN_REVIEW', image_status: 'IN_REVIEW' }, 200),
      )

    const created = await activeLearningApi.createRound({
      dataset_id: dsId,
      budget_b: 10,
      seed: 42,
    })
    expect(created.id).toBe(roundId)

    const listed = await activeLearningApi.listRounds({ dataset_id: dsId })
    expect(listed).toHaveLength(1)

    const fetched = await activeLearningApi.getRound(roundId)
    expect(fetched.selected_count).toBe(10)

    const queue = await activeLearningApi.getRoundQueue(roundId, { selection_source: 'top_risk' })
    expect(queue).toHaveLength(1)
    expect(queue[0].score_type).toBe('ranking_score')

    const retried = await activeLearningApi.retryRound(roundId)
    expect(retried.status).toBe('READY')

    const claimed = await activeLearningApi.claimSelection(roundId, imgId)
    expect(claimed.review_status).toBe('IN_REVIEW')

    expect(fetchSpy).toHaveBeenCalledTimes(6)
    expect(String(fetchSpy.mock.calls[0][0])).toContain('/al/rounds')
    expect(String(fetchSpy.mock.calls[3][0])).toContain(
      `/al/rounds/${roundId}/queue?selection_source=top_risk`,
    )
    expect(String(fetchSpy.mock.calls[4][0])).toContain(`/al/rounds/${roundId}/retry`)
    expect(String(fetchSpy.mock.calls[5][0])).toContain(
      `/al/rounds/${roundId}/selections/${imgId}/claim`,
    )
  })

  it('calls POST /al/train, GET /al/critic-versions, POST /rollback, and GET /al/benchmarks', async () => {
    const fetchSpy = vi
      .spyOn(globalThis, 'fetch')
      .mockResolvedValueOnce(
        mockJsonResponse(
          {
            status: 'FALLBACK_KEPT_ACTIVE',
            active_version_id: 'heuristic_v0',
            candidate_version_id: null,
            data_gate_passed: false,
            activation_gate_passed: false,
            activated: false,
            reason: 'Insufficient train/cal verified feedbacks',
            train_count: 12,
            cal_count: 4,
            cal_metrics: {},
          },
          202,
        ),
      )
      .mockResolvedValueOnce(
        mockJsonResponse({
          active_version_id: 'heuristic_v0',
          versions: [
            {
              version_id: 'heuristic_v0',
              model_type: 'heuristic',
              artifact_path: null,
              artifact_hash: null,
              feature_version: 'al_feat_v1',
              config_hash: 'cfg123',
              train_manifest: {},
              cal_manifest: {},
              cal_metrics: {},
              gate_passed: true,
              gate_reason: 'Seeded',
              parent_version_id: null,
              is_active: true,
              created_at: '2026-12-10T03:00:00Z',
            },
          ],
          activation_logs: [],
        }),
      )
      .mockResolvedValueOnce(
        mockJsonResponse({
          status: 'ROLLED_BACK',
          previous_active_version_id: 'lr_v1',
          active_version_id: 'heuristic_v0',
          log: {
            id: 'log-1',
            action: 'ROLLBACK',
            from_version_id: 'lr_v1',
            to_version_id: 'heuristic_v0',
            actor: 'admin',
            reason: 'Cal yield regression',
            metrics_snapshot: {},
            created_at: '2026-12-10T03:10:00Z',
          },
        }),
      )
      .mockResolvedValueOnce(
        mockJsonResponse({
          status: 'NOT_TESTED_MISSING_GT',
          message: 'Thiếu dữ liệu GT thật trên tập test frozen',
          reports: [],
        }),
      )

    const trainRes = await activeLearningApi.triggerTrain({
      cal_budget_b: 10,
      cal_seed: 42,
      actor: 'admin',
      run_sync: true,
    })
    expect(trainRes.status).toBe('FALLBACK_KEPT_ACTIVE')
    expect(trainRes.activated).toBe(false)

    const versions = await activeLearningApi.listCriticVersions()
    expect(versions.active_version_id).toBe('heuristic_v0')

    const rb = await activeLearningApi.rollbackCriticVersion('heuristic_v0', {
      actor: 'admin',
      reason: 'Cal yield regression',
    })
    expect(rb.status).toBe('ROLLED_BACK')
    expect(rb.active_version_id).toBe('heuristic_v0')

    const bench = await activeLearningApi.getBenchmarks()
    expect(bench.status).toBe('NOT_TESTED_MISSING_GT')
    expect(bench.reports).toHaveLength(0)

    expect(fetchSpy).toHaveBeenCalledTimes(4)
    expect(String(fetchSpy.mock.calls[0][0])).toContain('/al/train')
    expect(String(fetchSpy.mock.calls[1][0])).toContain('/al/critic-versions')
    expect(String(fetchSpy.mock.calls[2][0])).toContain('/al/critic-versions/heuristic_v0/rollback')
    expect(String(fetchSpy.mock.calls[3][0])).toContain('/al/benchmarks')
  })

  it('sends v2 reviewed_version_id, idempotency_key, round_id on submitReview and confirm_full_image on CVAT import + parses 409', async () => {
    const dsId = '22222222-2222-4222-8222-222222222222'
    const imgId = '44444444-4444-4444-8444-444444444401'
    const roundId = '11111111-1111-4111-8111-111111111111'

    const fetchSpy = vi
      .spyOn(globalThis, 'fetch')
      .mockResolvedValueOnce(
        mockJsonResponse(
          {
            id: 'rev-1',
            review_id: '66666666-6666-4666-8666-666666666601',
            idempotency_key: 'idem-001',
            dataset_id: dsId,
            image_id: imgId,
            base_version_id: 'ver-0',
            reviewed_version_id: 'ver-0',
            result_version_id: 'ver-verified',
            source: 'web_ui',
            reviewer: 'qa',
            complete: true,
            added_boxes: 1,
            modified_boxes: 0,
            removed_boxes: 0,
            edit_rate: 0.5,
            delta_f1: 0.1,
            new_fp_rate: 0,
            memory_updated: true,
            memory_skip_reason: null,
            feedback_id: 'fb-001',
            error_label_y: 1,
            idempotent_replay: false,
            created_at: '2026-12-10T03:00:00Z',
          },
          201,
        ),
      )
      .mockResolvedValueOnce(
        mockJsonResponse({
          dataset_id: dsId,
          import_batch_key: 'cvat-batch-1',
          confirm_full_image: false,
          matched_images: 1,
          verified_created: 0,
          draft_created: 1,
          feedbacks_created: 0,
          idempotent_replays: 0,
          memory_updates: 0,
          error_count: 0,
          errors: [],
          reviews: [],
        }),
      )
      .mockResolvedValueOnce(
        mockJsonResponse(
          {
            error_code: 'HTTP_409',
            message: 'Stale reviewed_version_id',
            details: {},
          },
          409,
        ),
      )

    const reviewRes = await apiClient.submitReview(imgId, {
      review_id: '66666666-6666-4666-8666-666666666601',
      idempotency_key: 'idem-001',
      base_version_id: 'ver-0',
      reviewed_version_id: 'ver-0',
      round_id: roundId,
      complete: true,
      source: 'web_ui',
      reviewer: 'qa',
      boxes: [],
    })
    expect(reviewRes.feedback_id).toBe('fb-001')
    expect(reviewRes.error_label_y).toBe(1)

    const sentBody = JSON.parse(String(fetchSpy.mock.calls[0][1]?.body)) as Record<string, unknown>
    expect(sentBody.reviewed_version_id).toBe('ver-0')
    expect(sentBody.idempotency_key).toBe('idem-001')
    expect(sentBody.round_id).toBe(roundId)

    const cvatDraft = await apiClient.importCvatReview(
      dsId,
      new File(['{}'], 'cvat.json', { type: 'application/json' }),
      'cvat-batch-1',
      { confirmFullImage: false, strictValidation: true, roundId },
    )
    expect(cvatDraft.verified_versions_created).toBe(0)
    expect(cvatDraft.confirm_full_image).toBe(false)

    const form = fetchSpy.mock.calls[1][1]?.body as FormData
    expect(form.get('confirm_full_image')).toBe('false')
    expect(form.get('strict_validation')).toBe('true')
    expect(form.get('round_id')).toBe(roundId)

    await expect(
      apiClient.submitReview(imgId, {
        review_id: '66666666-6666-4666-8666-666666666602',
        base_version_id: 'stale-ver',
        reviewed_version_id: 'stale-ver',
        complete: true,
        source: 'web_ui',
        reviewer: 'qa',
        boxes: [],
      }),
    ).rejects.toMatchObject({ status: 409 } satisfies Partial<ApiClientError>)
  })
})

