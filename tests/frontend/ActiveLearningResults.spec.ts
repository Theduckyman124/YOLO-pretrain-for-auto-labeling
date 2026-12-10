import { beforeEach, describe, expect, it } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'
import { createMemoryHistory, createRouter } from 'vue-router'
import { mockActiveLearningClient } from '@/api/activeLearning'
import { setMockMode } from '@/api/client'
import { AL_DEFAULT_CONFIG_HASH } from '@/mocks/alFixtures'
import { mockApiClient } from '@/mocks/mockClient'
import { routes } from '@/router'
import ActiveLearningResultsView from '@/views/ActiveLearningResultsView.vue'

describe('T15: Active Learning Results, Critic Versions, Retrain Gate, Rollback & Benchmark View', () => {
  beforeEach(() => {
    setMockMode(true)
    mockApiClient.reset()
    mockActiveLearningClient.reset()
  })

  it('displays round summary, honest missing-GT benchmark state, and fallback outcome on retrain', async () => {
    const router = createRouter({ history: createMemoryHistory(), routes })
    await router.push('/al/results')
    await router.isReady()

    const wrapper = mount(ActiveLearningResultsView, {
      global: { plugins: [router] },
    })
    await flushPromises()

    // Rounds summary table shows round #1 metrics
    expect(wrapper.find('[data-testid="al-rounds-summary-table"]').text()).toContain('heuristic_v0')
    expect(wrapper.find('[data-testid="al-kpi-rounds"]').text()).toBe('1')
    expect(wrapper.find('[data-testid="al-kpi-yield"]').text()).toBe('100.0%')

    // Missing GT benchmark displays honest status (never fabricates metrics)
    expect(wrapper.find('[data-testid="al-benchmark-status"]').text()).toBe('NOT_TESTED_MISSING_GT')
    expect(wrapper.find('[data-testid="al-benchmark-missing-gt"]').text()).toContain(
      'Chưa kiểm tra',
    )

    // Trigger retrain when fixture lacks 100/30 verified feedbacks -> keeps heuristic_v0 + logs REJECT_GATE
    await wrapper.find('[data-testid="critic-version-panel"] form').trigger('submit')
    await flushPromises()

    expect(wrapper.find('[data-testid="al-train-outcome"]').text()).toContain(
      'FALLBACK_KEPT_ACTIVE',
    )
    expect(wrapper.find('[data-testid="panel-active-critic"]').text()).toContain('heuristic_v0')
    expect(wrapper.find('[data-testid="critic-logs-table"]').text()).toContain('REJECT_GATE')
  })

  it('supports rollback confirmation to previous Critic version and renders populated benchmark table with N/A handling', async () => {
    mockActiveLearningClient.seedVersions([
      {
        version_id: 'lr_v1',
        model_type: 'logistic_regression',
        artifact_path: 'storage/critic/lr_v1.json',
        artifact_hash: 'd8fd448c20baf4bb0e7d24aa5d02b37395f29f9b027694f9d5e6c3f624cbc796',
        feature_version: 'al_feat_v1',
        config_hash: AL_DEFAULT_CONFIG_HASH,
        train_manifest: { count: 100 },
        cal_manifest: { count: 30 },
        cal_metrics: { pr_auc: 0.88, yield_at_b: 0.8 },
        gate_passed: true,
        gate_reason: 'Passed Data & Cal Gates',
        parent_version_id: 'heuristic_v0',
        is_active: true,
        created_at: '2026-12-10T02:00:00Z',
      },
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
        gate_reason: 'Seeded baseline',
        parent_version_id: null,
        is_active: false,
        created_at: '2026-12-09T08:00:00Z',
      },
    ])

    mockActiveLearningClient.setBenchmarks({
      status: 'COMPLETED',
      reports: [
        {
          id: 'bench-al-1',
          dataset_id: 'ds-bdd100k-demo-30',
          name: 'Frozen Test Benchmark (Synthetic)',
          method: 'al_offline_benchmark',
          split: 'test',
          model_version: 'lr_v1',
          image_count: 12,
          details: {
            budget_b: 6,
            pool_size: 12,
            is_fixture: true,
            methods: [
              {
                method: 'random_5seed',
                critic_version: null,
                yield_at_b: 0.6,
                yield_at_b_std: 0.0816,
                recall_at_b: 0.6,
                recall_at_b_std: 0.0816,
                selected_count: 6,
                errors_found: 3.6,
              },
              {
                method: 'heuristic_audit',
                critic_version: 'heuristic_v0',
                yield_at_b: 0.8333,
                yield_at_b_std: null,
                recall_at_b: 'N/A',
                recall_at_b_std: null,
                selected_count: 6,
                errors_found: 5,
              },
            ],
          },
          created_at: '2026-12-10T02:10:00Z',
        },
      ],
    })

    const router = createRouter({ history: createMemoryHistory(), routes })
    await router.push('/al/results')
    await router.isReady()

    const wrapper = mount(ActiveLearningResultsView, {
      global: { plugins: [router] },
    })
    await flushPromises()

    // Active starts at lr_v1; benchmark table renders mean ± std and N/A
    expect(wrapper.find('[data-testid="panel-active-critic"]').text()).toContain('lr_v1')
    const benchText = wrapper.find('[data-testid="al-benchmark-table"]').text()
    expect(benchText).toContain('60.0% ± 8.2%')
    expect(benchText).toContain('83.3%')
    expect(benchText).toContain('N/A')

    // Click rollback to heuristic_v0, fill reason, confirm
    await wrapper.find('[data-testid="rollback-btn-heuristic_v0"]').trigger('click')
    await flushPromises()
    expect(wrapper.find('[data-testid="rollback-confirm-box"]').exists()).toBe(true)

    await wrapper.find('[data-testid="rollback-reason-input"]').setValue('Revert to baseline heuristic')
    await wrapper.find('[data-testid="confirm-rollback-btn"]').trigger('click')
    await flushPromises()

    expect(wrapper.find('[data-testid="panel-active-critic"]').text()).toContain('heuristic_v0')
    expect(wrapper.find('[data-testid="critic-logs-table"]').text()).toContain('ROLLBACK')
  })
})

