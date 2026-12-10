import { beforeEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'
import { createMemoryHistory, createRouter } from 'vue-router'
import { apiClient, setMockMode } from '@/api/client'
import CocoImportExport from '@/components/CocoImportExport.vue'
import { mockApiClient } from '@/mocks/mockClient'
import { routes } from '@/router'
import ReviewQueueView from '@/views/ReviewQueueView.vue'

describe('A2-04: Review Queue, Box Editor, Idempotency & CVAT COCO Round-Trip', () => {
  beforeEach(() => {
    setMockMode(true)
    mockApiClient.reset()
  })

  it('enforces draft vs complete=true review and review_id idempotency on MemoryStat', async () => {
    const router = createRouter({ history: createMemoryHistory(), routes })
    await router.push('/review-queue')
    await router.isReady()

    const wrapper = mount(ReviewQueueView, {
      global: { plugins: [router] },
    })
    await flushPromises()

    // First image starts PROVISIONAL
    expect(wrapper.find('[data-testid="review-image-status"]').text()).toBe('PROVISIONAL')

    // 1. Draft save (complete=false) must NOT mark VERIFIED and must NOT update MemoryStat
    await wrapper.find('[data-testid="review-draft-btn"]').trigger('click')
    await flushPromises()

    expect(wrapper.find('[data-testid="review-image-status"]').text()).toBe('PROVISIONAL')
    expect(wrapper.find('[data-testid="review-result-banner"]').text()).toContain('PROVISIONAL')
    expect(wrapper.find('[data-testid="review-result-banner"]').text()).toContain(
      'Chưa cập nhật MemoryStat',
    )

    const memAfterDraft = await apiClient.getMemoryStats()
    const sahiStatAfterDraft = memAfterDraft.find(
      (m) => m.risk_bucket === 'SMALL_DENSE' && m.action === 'SAHI',
    )
    expect(sahiStatAfterDraft?.n).toBe(4)
    expect(sahiStatAfterDraft?.source).toBe('cold_prior')

    // 2. Regenerate review_id and submit complete=true -> transitions to VERIFIED + updates MemoryStat
    const newIdBtn = wrapper.findAll('button').find((btn) => btn.text().trim() === 'New ID')
    expect(newIdBtn).toBeDefined()
    await newIdBtn!.trigger('click')
    await wrapper.find('[data-testid="review-complete-btn"]').trigger('click')
    await flushPromises()

    expect(wrapper.find('[data-testid="review-image-status"]').text()).toBe('VERIFIED')
    expect(wrapper.find('[data-testid="review-result-banner"]').text()).toContain('VERIFIED')
    expect(wrapper.find('[data-testid="review-result-banner"]').text()).toContain(
      'MemoryStat đã cập nhật (+1)',
    )

    const memAfterComplete = await apiClient.getMemoryStats()
    const sahiStatAfterComplete = memAfterComplete.find(
      (m) => m.risk_bucket === 'SMALL_DENSE' && m.action === 'SAHI',
    )
    expect(sahiStatAfterComplete?.n).toBe(5)
    expect(sahiStatAfterComplete?.source).toBe('observed')

    // 3. Re-submitting with the SAME review_id must be idempotent (no duplicate MemoryStat increment)
    await wrapper.find('[data-testid="review-complete-btn"]').trigger('click')
    await flushPromises()

    expect(wrapper.find('[data-testid="review-result-banner"]').text()).toContain(
      'Idempotent replay',
    )

    const memAfterReplay = await apiClient.getMemoryStats()
    const sahiStatAfterReplay = memAfterReplay.find(
      (m) => m.risk_bucket === 'SMALL_DENSE' && m.action === 'SAHI',
    )
    expect(sahiStatAfterReplay?.n).toBe(5)
  })

  it('selects and deletes a bounding box in the interactive editor', async () => {
    const router = createRouter({ history: createMemoryHistory(), routes })
    await router.push('/review-queue')
    await router.isReady()

    const wrapper = mount(ReviewQueueView, {
      global: { plugins: [router] },
    })
    await flushPromises()

    const initialBoxes = wrapper.findAll('svg g')
    expect(initialBoxes.length).toBeGreaterThan(1)

    await initialBoxes[0].trigger('click')
    await flushPromises()
    expect(wrapper.find('[data-testid="selected-box-editor"]').exists()).toBe(true)

    await wrapper.find('[data-testid="delete-box-btn"]').trigger('click')
    await flushPromises()
    expect(wrapper.findAll('svg g')).toHaveLength(initialBoxes.length - 1)
  })

  it('exports valid COCO 1.0 JSON for CVAT, imports reviewed COCO back as VERIFIED, and rejects malformed JSON', async () => {
    const wrapper = mount(CocoImportExport, {
      props: { datasetId: 'ds-bdd100k-demo-30' },
    })

    // Export COCO 1.0
    await wrapper.find('[data-testid="export-coco-btn"]').trigger('click')
    await flushPromises()

    const exportSummary = wrapper.find('[data-testid="export-coco-summary"]')
    expect(exportSummary.exists()).toBe(true)
    expect(exportSummary.text()).toContain('annotations (xywh)')
    expect(exportSummary.text()).toContain('10 lớp BDD100K')

    // Build realistic CVAT COCO JSON from exported dataset and upload to import-review
    const exportedCoco = await apiClient.exportCoco('ds-bdd100k-demo-30', 'provisional')
    expect(exportedCoco.images.length).toBeGreaterThan(0)
    expect(exportedCoco.annotations[0].bbox).toHaveLength(4)

    const validFile = new File([JSON.stringify(exportedCoco)], 'instances_default.json', {
      type: 'application/json',
    })
    const input = wrapper.find('#cvat-import-input')
    Object.defineProperty(input.element, 'files', {
      value: [validFile],
      configurable: true,
    })
    await input.trigger('change')

    // v2 N05: by default confirm_full_image=false -> saves PROVISIONAL draft only (never auto-VERIFIED)
    await wrapper.find('[data-testid="import-coco-btn"]').trigger('click')
    await vi.waitFor(() => {
      expect(wrapper.find('[data-testid="import-coco-summary"]').exists()).toBe(true)
    })
    expect(wrapper.find('[data-testid="import-coco-summary"]').text()).toContain(
      'bản nháp PROVISIONAL',
    )

    // Explicitly tick confirm_full_image=true -> creates VERIFIED & updates MemoryStat
    await wrapper.find('[data-testid="cvat-confirm-full-image"]').setValue(true)
    await wrapper.find('[data-testid="import-coco-btn"]').trigger('click')
    await vi.waitFor(() => {
      expect(wrapper.find('[data-testid="import-coco-summary"]').text()).toContain('bản VERIFIED')
    })

    const importSummary = wrapper.find('[data-testid="import-coco-summary"]')
    expect(importSummary.text()).toContain('bản VERIFIED')
    expect(importSummary.text()).toContain('Correction rate')
    expect(importSummary.text()).toContain('MemoryStat đã cập nhật')
    expect(wrapper.emitted('imported')).toHaveLength(2)

    // Reject malformed JSON file
    const badFile = new File(['{ broken-json'], 'broken.json', { type: 'application/json' })
    Object.defineProperty(input.element, 'files', {
      value: [badFile],
      configurable: true,
    })
    await input.trigger('change')
    await wrapper.find('[data-testid="import-coco-btn"]').trigger('click')
    await vi.waitFor(() => {
      expect(wrapper.find('[data-testid="coco-error"]').exists()).toBe(true)
    })

    const err = wrapper.find('[data-testid="coco-error"]')
    expect(err.text()).toContain('JSON hợp lệ')
  })

  it('blocks MemoryStat update when verifying an image on split=test', async () => {
    const testDataset = await apiClient.uploadDataset({
      name: 'BDD100K Test Holdout',
      split: 'test',
      files: [new File(['img-bytes'], 'holdout_001.jpg', { type: 'image/jpeg' })],
    })
    const testImages = await apiClient.listDatasetImages(testDataset.id)
    const target = testImages[0]
    const ann = await apiClient.getImageAnnotations(target.id)

    const res = await apiClient.submitReview(target.id, {
      review_id: 'rev-test-split-001',
      base_version_id: ann.versions[ann.versions.length - 1].id,
      boxes: ann.versions[ann.versions.length - 1].boxes,
      complete: true,
      source: 'web_ui',
      reviewer: 'qa-auditor',
    })

    expect(res.label_status).toBe('VERIFIED')
    expect(res.memory_updated).toBe(false)
  })

  it('exports CVAT ZIP bundle, CVAT Raw Labels JSON, and classes.txt from CocoImportExport UI', async () => {
    const wrapper = mount(CocoImportExport, {
      props: { datasetId: 'ds-bdd100k-demo-30' },
    })

    await wrapper.find('[data-testid="export-cvat-bundle-btn"]').trigger('click')
    await flushPromises()
    expect(wrapper.find('[data-testid="export-extra-summary"]').text()).toContain('_cvat.zip')

    await wrapper.find('[data-testid="export-cvat-labels-btn"]').trigger('click')
    await flushPromises()
    expect(wrapper.find('[data-testid="cvat-labels-preview"]').text()).toContain('10')

    await wrapper.find('[data-testid="classes-format-select"]').setValue('txt')
    await wrapper.find('[data-testid="export-classes-btn"]').trigger('click')
    await flushPromises()
    expect(wrapper.find('[data-testid="export-extra-summary"]').text()).toContain('classes.txt')
  })
})

