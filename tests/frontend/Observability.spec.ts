import { beforeEach, describe, expect, it } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'
import { createMemoryHistory, createRouter } from 'vue-router'
import { apiClient, setMockMode } from '@/api/client'
import MetricsBenchmarkTable from '@/components/MetricsBenchmarkTable.vue'
import { mockApiClient } from '@/mocks/mockClient'
import { routes } from '@/router'
import type { MetricsSummary } from '@/types/api'
import ObservabilityView from '@/views/ObservabilityView.vue'

describe('A2-05: M24 Benchmark, Agent Trace & MemoryStat Dashboard', () => {
  beforeEach(() => {
    setMockMode(true)
    mockApiClient.reset()
  })

  it('renders M24 benchmark KPIs, honest "Chưa có GT" label, unavailable tool badge, MemoryStat, and Agent Trace', async () => {
    const router = createRouter({ history: createMemoryHistory(), routes })
    await router.push('/observability')
    await router.isReady()

    const wrapper = mount(ObservabilityView, {
      global: { plugins: [router] },
    })
    await flushPromises()

    expect(wrapper.find('[data-testid="observability-view"]').exists()).toBe(true)

    // KPI 1: Time Saved
    const timeCard = wrapper.find('[data-testid="kpi-time-saved"]')
    expect(timeCard.text()).toContain('64.2%')
    expect(timeCard.text()).toContain('42s/ảnh')
    expect(timeCard.text()).toContain('15s/ảnh')

    // KPI 2: Transparent "Chưa có GT" when ground truth is absent
    expect(wrapper.find('[data-testid="no-gt-badge"]').text()).toBe('Chưa có GT')

    // KPI 3: Correction Rate (Edit Rate)
    expect(wrapper.find('[data-testid="kpi-correction-rate"]').text()).toContain('33%')

    // Unavailable tool flag (DINO on MX150 2GB VRAM)
    expect(wrapper.find('[data-testid="unavailable-tool-badge"]').text()).toContain(
      'Unavailable: DINO',
    )

    // MemoryStat table
    const memRow = wrapper.find('[data-testid="memory-row-SMALL_DENSE-SAHI"]')
    expect(memRow.exists()).toBe(true)
    expect(memRow.text()).toContain('cold_prior')

    // Agent Trace table
    expect(wrapper.find('[data-testid="trace-row-act-1"]').text()).toContain('SAHI')
    expect(wrapper.find('[data-testid="trace-row-act-2"]').text()).toContain('fallback_review')
  })

  it('renders numeric Precision, Recall, F1 and delta_f1 when has_ground_truth is true', () => {
    const gtMetrics: MetricsSummary = {
      dataset_id: 'ds-gt-val',
      has_ground_truth: true,
      status_label: 'Đánh giá trên tập val BDD100K có Ground Truth độc lập',
      processed_images: 50,
      failed_images: 0,
      verified_images: 12,
      precision: 0.86,
      recall: 0.81,
      f1: 0.834,
      baseline_precision: 0.84,
      baseline_recall: 0.72,
      baseline_f1: 0.772,
      delta_f1: 0.062,
      new_fp_rate: 0.04,
      correction_rate: 0.22,
      edit_rate: 0.22,
      time_saved_pct: 71.4,
      manual_sec_per_image: 42.0,
      pilot_sec_per_image: 12.0,
      boxes_added: 6,
      boxes_modified: 4,
      boxes_removed: 1,
      avg_latency_ms: 580,
      checkpoint: 'yolov8s-bdd100k-colab.pt',
      unavailable_tools: [],
    }

    const wrapper = mount(MetricsBenchmarkTable, {
      props: { metrics: gtMetrics },
    })

    expect(wrapper.find('[data-testid="no-gt-badge"]').exists()).toBe(false)
    const prf1Card = wrapper.find('[data-testid="kpi-prf1"]')
    expect(prf1Card.text()).toContain('86.0% / 81.0%')
    expect(prf1Card.text()).toContain('83.4%')
    expect(prf1Card.text()).toContain('+6.2%')
    expect(wrapper.find('[data-testid="unavailable-tool-badge"]').exists()).toBe(false)
  })

  it('reflects live observed MemoryStat update on ObservabilityView after VERIFIED review', async () => {
    const ann = await apiClient.getImageAnnotations('img-bdd-001')
    const latest = ann.versions[ann.versions.length - 1]

    await apiClient.submitReview('img-bdd-001', {
      review_id: 'rev-obs-live-001',
      base_version_id: latest.id,
      boxes: latest.boxes,
      complete: true,
      source: 'web_ui',
      reviewer: 'qa-lead',
    })

    const router = createRouter({ history: createMemoryHistory(), routes })
    await router.push('/observability')
    await router.isReady()

    const wrapper = mount(ObservabilityView, {
      global: { plugins: [router] },
    })
    await flushPromises()

    const memRow = wrapper.find('[data-testid="memory-row-SMALL_DENSE-SAHI"]')
    expect(memRow.text()).toContain('observed (VERIFIED)')
    expect(memRow.text()).toContain('5')
  })

  it('submits a Ground Truth benchmark via BenchmarkHistoryPanel and updates ObservabilityView', async () => {
    const router = createRouter({ history: createMemoryHistory(), routes })
    await router.push('/observability')
    await router.isReady()

    const wrapper = mount(ObservabilityView, {
      global: { plugins: [router] },
    })
    await flushPromises()

    expect(wrapper.find('[data-testid="no-gt-badge"]').exists()).toBe(true)

    await wrapper.find('[data-testid="toggle-benchmark-form-btn"]').trigger('click')
    await flushPromises()
    expect(wrapper.find('[data-testid="benchmark-create-form"]').exists()).toBe(true)

    await wrapper.find('[data-testid="benchmark-create-form"]').trigger('submit')
    await flushPromises()

    expect(wrapper.find('[data-testid="benchmark-history-panel"]').text()).toContain(
      'BDD100K Val Benchmark',
    )
    expect(wrapper.find('[data-testid="no-gt-badge"]').exists()).toBe(false)
    expect(wrapper.find('[data-testid="kpi-prf1"]').text()).toContain('86.0% / 81.0%')
  })
})

