/**
 * Synthetic Active Learning Fixtures for offline UI testing (T07 / T08).
 * Synced with contracts/json_schemas/al_fixtures.json.
 * NEVER used as real acceptance evidence (always tagged with is_fixture=true).
 */

import type {
  ALBenchmarksResponse,
  ALQueueItemRead,
  ALRoundRead,
  CriticActivationLogRead,
  CriticVersionRead,
} from '@/types/activeLearning'

export const AL_DEFAULT_CONFIG_HASH =
  '4d869c7455e067f712d7ae2245d0830f372125e5c595e37395c82f941bdaef7a'

export const MOCK_AL_ROUNDS: ALRoundRead[] = [
  {
    id: 'al-round-fixture-001',
    dataset_id: 'ds-bdd100k-demo-30',
    round_index: 1,
    budget_b: 10,
    seed: 42,
    critic_version: 'heuristic_v0',
    config_hash: AL_DEFAULT_CONFIG_HASH,
    status: 'READY',
    pool_size: 50,
    selected_count: 3,
    top_risk_count: 2,
    audit_count: 1,
    verified_count: 1,
    error_count: 1,
    yield_rate: 1.0,
    pool_manifest: {
      is_fixture: true,
      manifest_hash: 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa',
      excluded_splits: ['test'],
      count: 50,
    },
    metrics_summary: {
      is_fixture: true,
      score_type: 'ranking_score',
    },
    error_message: null,
    started_at: '2026-12-09T09:00:00Z',
    finished_at: '2026-12-09T09:00:02Z',
    created_at: '2026-12-09T09:00:00Z',
    updated_at: '2026-12-09T09:05:00Z',
  },
]

export const MOCK_AL_QUEUE_BY_ROUND: Record<string, ALQueueItemRead[]> = {
  'al-round-fixture-001': [
    {
      selection_id: 'al-sel-001',
      round_id: 'al-round-fixture-001',
      image_id: 'img-bdd-001',
      external_image_id: 1,
      filename: 'bdd_night_0001.jpg',
      width: 1280,
      height: 720,
      split: 'train',
      v0_id: 'ver-img001-v0',
      latest_version_id: 'ver-img001-v1',
      verified_version_id: null,
      rank: 1,
      selection_source: 'top_risk',
      score: 45,
      score_type: 'ranking_score',
      risk_flags: { E: 0, L: 1, M: 1, D: 0, Q: 0 },
      reasons: ['confidence thấp (< 0.45)', 'box nhỏ (< 1% diện tích ảnh)'],
      missing_signals: [],
      review_status: 'PENDING',
      image_status: 'REVIEW_REQUIRED',
      quality_status: 'NEEDS_REVIEW',
      critic_version: 'heuristic_v0',
      error_label_y: null,
    },
    {
      selection_id: 'al-sel-002',
      round_id: 'al-round-fixture-001',
      image_id: 'img-bdd-002',
      external_image_id: 2,
      filename: 'bdd_fog_0002.jpg',
      width: 1280,
      height: 720,
      split: 'train',
      v0_id: 'ver-img002-v0',
      latest_version_id: 'ver-img002-v0',
      verified_version_id: null,
      rank: 2,
      selection_source: 'top_risk',
      score: 30,
      score_type: 'ranking_score',
      risk_flags: { E: 1, L: 0, M: 0, D: 0, Q: 0 },
      reasons: ['ảnh không có box (E)'],
      missing_signals: ['missing_confidence'],
      review_status: 'IN_REVIEW',
      image_status: 'IN_REVIEW',
      quality_status: 'NEEDS_REVIEW',
      critic_version: 'heuristic_v0',
      error_label_y: null,
    },
    {
      selection_id: 'al-sel-003',
      round_id: 'al-round-fixture-001',
      image_id: 'img-bdd-003',
      external_image_id: 3,
      filename: 'bdd_day_0003.jpg',
      width: 1280,
      height: 720,
      split: 'train',
      v0_id: 'ver-img003-v0',
      latest_version_id: 'ver-img003-v0',
      verified_version_id: 'ver-img003-verified',
      rank: 3,
      selection_source: 'audit',
      score: 0,
      score_type: 'ranking_score',
      risk_flags: { E: 0, L: 0, M: 0, D: 0, Q: 0 },
      reasons: ['audit ngẫu nhiên theo seed=42'],
      missing_signals: [],
      review_status: 'VERIFIED',
      image_status: 'VERIFIED',
      quality_status: 'PASS',
      critic_version: 'heuristic_v0',
      error_label_y: 1,
    },
  ],
}

export const MOCK_CRITIC_VERSIONS: CriticVersionRead[] = [
  {
    version_id: 'heuristic_v0',
    model_type: 'heuristic',
    artifact_path: null,
    artifact_hash: null,
    feature_version: 'al_feat_v1',
    config_hash: AL_DEFAULT_CONFIG_HASH,
    train_manifest: {},
    cal_manifest: {},
    cal_metrics: {},
    gate_passed: true,
    gate_reason: 'Initial seeded heuristic Critic (S = min(100, 30E+25L+20M+15D+10Q))',
    parent_version_id: null,
    is_active: true,
    created_at: '2026-12-09T08:00:00Z',
  },
]

export const MOCK_CRITIC_LOGS: CriticActivationLogRead[] = [
  {
    id: 'al-log-001',
    action: 'ACTIVATE',
    from_version_id: null,
    to_version_id: 'heuristic_v0',
    actor: 'system',
    reason: 'Initial seeded heuristic Critic',
    metrics_snapshot: {},
    created_at: '2026-12-09T08:00:00Z',
  },
]

export const MOCK_AL_BENCHMARKS: ALBenchmarksResponse = {
  status: 'NOT_TESTED_MISSING_GT',
  message:
    'Chưa có báo cáo benchmark Active Learning trên tập test frozen (hoặc thiếu nhãn tham chiếu GT đã xác minh).',
  reports: [],
}

