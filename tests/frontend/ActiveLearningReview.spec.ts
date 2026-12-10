import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'
import { createMemoryHistory, createRouter } from 'vue-router'
import { mockActiveLearningClient } from '@/api/activeLearning'
import { apiClient, setMockMode } from '@/api/client'
import { ApiClientError } from '@/api/http'
import { mockApiClient } from '@/mocks/mockClient'
import { routes } from '@/router'
import ReviewQueueView from '@/views/ReviewQueueView.vue'

describe('T08 & T11: Active Learning Review Context, v0 Overlay, Full-Image Confirm & 409/422 Handling', () => {
  beforeEach(() => {
    setMockMode(true)
    mockApiClient.reset()
    mockActiveLearningClient.reset()
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('shows Active Learning context, toggles immutable v0 comparison overlay, and requires explicit full-image confirmation', async () => {
    const router = createRouter({ history: createMemoryHistory(), routes })
    await router.push({
      path: '/review-queue',
      query: {
        dataset_id: 'ds-bdd100k-demo-30',
        image_id: 'img-bdd-001',
        round_id: 'al-round-fixture-001',
      },
    })
    await router.isReady()

    const wrapper = mount(ReviewQueueView, {
      global: { plugins: [router] },
    })
    await flushPromises()

    // Active Learning context strip displays score, reasons, and source
    const alCtx = wrapper.find('[data-testid="al-review-context"]')
    expect(alCtx.exists()).toBe(true)
    expect(alCtx.text()).toContain('45.0/100')
    expect(alCtx.text()).toContain('không phải xác suất')
    expect(alCtx.text()).toContain('top_risk')

    // Version strip shows v0 immutable + candidate v1
    expect(wrapper.find('[data-testid="version-chip-v0"]').text()).toContain('bất biến')
    expect(wrapper.find('[data-testid="version-chip-v1"]').exists()).toBe(true)

    // Toggle v0 overlay draws dashed reference rects without altering editable draft box <g> count
    const draftGroupCountBefore = wrapper.findAll('svg g').length
    expect(wrapper.findAll('[data-testid^="v0-overlay-box-"]')).toHaveLength(0)

    await wrapper.find('[data-testid="toggle-v0-overlay-btn"]').trigger('click')
    await flushPromises()
    expect(wrapper.findAll('[data-testid^="v0-overlay-box-"]').length).toBeGreaterThan(0)
    expect(wrapper.findAll('svg g')).toHaveLength(draftGroupCountBefore)

    // In Active Learning context, complete=true button is disabled until full-image checkbox is checked
    const completeBtn = wrapper.find('[data-testid="review-complete-btn"]')
    expect((completeBtn.element as HTMLButtonElement).disabled).toBe(true)

    await wrapper.find('[data-testid="full-image-confirm-checkbox"]').setValue(true)
    await flushPromises()
    expect((completeBtn.element as HTMLButtonElement).disabled).toBe(false)

    await completeBtn.trigger('click')
    await flushPromises()
    expect(wrapper.find('[data-testid="review-image-status"]').text()).toBe('VERIFIED')
  })

  it('handles HTTP 409 Conflict (stale reviewed_version_id) with reload-latest action and HTTP 422 preserving draft boxes', async () => {
    const router = createRouter({ history: createMemoryHistory(), routes })
    await router.push({
      path: '/review-queue',
      query: {
        dataset_id: 'ds-bdd100k-demo-30',
        image_id: 'img-bdd-001',
        round_id: 'al-round-fixture-001',
      },
    })
    await router.isReady()

    const wrapper = mount(ReviewQueueView, {
      global: { plugins: [router] },
    })
    await flushPromises()

    // Check full-image confirm
    await wrapper.find('[data-testid="full-image-confirm-checkbox"]').setValue(true)

    // 1. Simulate 409 Conflict from backend on submitReview
    const submitSpy = vi
      .spyOn(apiClient, 'submitReview')
      .mockRejectedValueOnce(
        new ApiClientError(
          409,
          'STALE_VERSION',
          'reviewed_version_id is stale; a newer version exists.',
        ),
      )

    await wrapper.find('[data-testid="review-complete-btn"]').trigger('click')
    await flushPromises()

    expect(submitSpy).toHaveBeenCalledTimes(1)
    expect(wrapper.find('[data-testid="review-conflict-409"]').exists()).toBe(true)
    expect(wrapper.find('[data-testid="review-conflict-409"]').text()).toContain('409 Conflict')

    // Click reload latest version clears conflict alert and refreshes annotations
    await wrapper.find('[data-testid="reload-latest-version-btn"]').trigger('click')
    await flushPromises()
    expect(wrapper.find('[data-testid="review-conflict-409"]').exists()).toBe(false)

    // 2. Simulate 422 Validation error — draft boxes must be preserved intact
    const boxesBefore422 = wrapper.findAll('svg g').length
    submitSpy.mockRejectedValueOnce(
      new ApiClientError(422, 'BOX_OUT_OF_BOUNDS', 'Box x2 exceeds image width 1280'),
    )
    await wrapper.find('[data-testid="full-image-confirm-checkbox"]').setValue(true)
    await wrapper.find('[data-testid="review-complete-btn"]').trigger('click')
    await flushPromises()

    expect(wrapper.find('[data-testid="review-validation-422"]').exists()).toBe(true)
    expect(wrapper.find('[data-testid="review-validation-422"]').text()).toContain('422')
    expect(wrapper.findAll('svg g')).toHaveLength(boxesBefore422)
  })
})

