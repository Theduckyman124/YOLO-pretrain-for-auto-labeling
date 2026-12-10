import { beforeEach, describe, expect, it } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'
import { createMemoryHistory, createRouter } from 'vue-router'
import { mockActiveLearningClient } from '@/api/activeLearning'
import { setMockMode } from '@/api/client'
import { mockApiClient } from '@/mocks/mockClient'
import { routes } from '@/router'
import ActiveLearningQueueView from '@/views/ActiveLearningQueueView.vue'

describe('T07: Active Learning Priority Queue View (Fixture & Empty/Filter States)', () => {
  beforeEach(() => {
    setMockMode(true)
    mockApiClient.reset()
    mockActiveLearningClient.reset()
  })

  it('displays ranking score 0-100 with non-probability disclaimer, reasons, missing signals, top_risk/audit badges, and filters', async () => {
    const router = createRouter({ history: createMemoryHistory(), routes })
    await router.push('/al/queue')
    await router.isReady()

    const wrapper = mount(ActiveLearningQueueView, {
      global: { plugins: [router] },
    })
    await flushPromises()

    // Fixture mode notice must be explicit
    expect(wrapper.find('[data-testid="al-fixture-notice"]').text()).toContain(
      'FIXTURE MODE — KHÔNG DÙNG NGHIỆM THU',
    )

    // Non-probability ranking score disclaimer must be visible (N01/N04)
    expect(wrapper.find('[data-testid="ranking-score-disclaimer"]').text()).toContain(
      'KHÔNG phải xác suất lỗi đã hiệu chỉnh',
    )

    // Displays round summary counts and queue rows
    expect(wrapper.find('[data-testid="al-selected-count"]').text()).toBe('3')
    expect(wrapper.find('[data-testid="al-queue-row-img-bdd-001"]').text()).toContain('45.0')
    expect(wrapper.find('[data-testid="al-queue-row-img-bdd-001"]').text()).toContain('confidence thấp')
    expect(wrapper.find('[data-testid="source-badge-img-bdd-001"]').text()).toContain('top_risk')
    expect(wrapper.find('[data-testid="source-badge-img-bdd-003"]').text()).toContain('audit')

    // Missing signals warning rendered explicitly
    expect(wrapper.find('[data-testid="missing-signals-img-bdd-002"]').text()).toContain(
      'missing_confidence',
    )

    // Filter by audit shows only audit item
    await wrapper.find('[data-testid="al-filter-source"]').setValue('audit')
    await flushPromises()
    expect(wrapper.findAll('[data-testid^="al-queue-row-"]')).toHaveLength(1)
    expect(wrapper.find('[data-testid="al-queue-row-img-bdd-003"]').exists()).toBe(true)

    // Filter by top_risk shows top_risk items only
    await wrapper.find('[data-testid="al-filter-source"]').setValue('top_risk')
    await flushPromises()
    expect(wrapper.findAll('[data-testid^="al-queue-row-"]')).toHaveLength(2)
  })

  it('handles B=0 empty selection state gracefully when creating a new round', async () => {
    const router = createRouter({ history: createMemoryHistory(), routes })
    await router.push('/al/queue')
    await router.isReady()

    const wrapper = mount(ActiveLearningQueueView, {
      global: { plugins: [router] },
    })
    await flushPromises()

    await wrapper.find('[data-testid="al-budget-input"]').setValue(0)
    await wrapper.find('[data-testid="al-round-creator"] form').trigger('submit')
    await flushPromises()

    expect(wrapper.find('[data-testid="al-selected-count"]').text()).toBe('0')
    expect(wrapper.find('[data-testid="al-yield-rate"]').text()).toBe('N/A')
    expect(wrapper.find('[data-testid="al-queue-empty"]').text()).toContain('B = 0')
  })

  it('claims PENDING image and navigates to /review-queue with round_id context', async () => {
    const router = createRouter({ history: createMemoryHistory(), routes })
    await router.push('/al/queue')
    await router.isReady()

    const wrapper = mount(ActiveLearningQueueView, {
      global: { plugins: [router] },
    })
    await flushPromises()

    await wrapper.find('[data-testid="open-al-review-img-bdd-001"]').trigger('click')
    await flushPromises()

    expect(router.currentRoute.value.path).toBe('/review-queue')
    expect(router.currentRoute.value.query.image_id).toBe('img-bdd-001')
    expect(router.currentRoute.value.query.round_id).toBe('al-round-fixture-001')
  })
})

