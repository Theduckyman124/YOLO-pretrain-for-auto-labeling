import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'
import { createMemoryHistory, createRouter } from 'vue-router'
import { apiClient, setMockMode } from '@/api/client'
import { mockApiClient } from '@/mocks/mockClient'
import AppLayout from '@/components/AppLayout.vue'
import DatasetUploader from '@/components/DatasetUploader.vue'
import JobProgressPanel from '@/components/JobProgressPanel.vue'
import UploadLabelView from '@/views/UploadLabelView.vue'
import { routes } from '@/router'
import type { Job } from '@/types/api'

describe('A2-01 / A2-02: Layout Mock Banner, Dataset Upload & Job Polling', () => {
  beforeEach(() => {
    setMockMode(true)
    mockApiClient.reset()
  })

  afterEach(() => {
    vi.useRealTimers()
    vi.restoreAllMocks()
  })

  it('displays MOCK MODE warning banner in AppLayout and allows toggling off', async () => {
    const router = createRouter({ history: createMemoryHistory(), routes })
    await router.push('/upload')
    await router.isReady()

    const wrapper = mount(AppLayout, {
      global: { plugins: [router] },
      slots: { default: '<div>content</div>' },
    })
    await flushPromises()

    expect(wrapper.find('[data-testid="mock-mode-banner"]').exists()).toBe(true)
    expect(wrapper.text()).toContain('MOCK MODE — KHÔNG DÙNG NGHIỆM THU')

    await wrapper.find('[data-testid="toggle-mock-btn"]').trigger('click')
    await flushPromises()
    expect(wrapper.find('[data-testid="mock-mode-banner"]').exists()).toBe(false)

    expect(document.documentElement.getAttribute('data-theme')).toBe('light')
    await wrapper.find('[data-testid="toggle-theme-btn"]').trigger('click')
    expect(document.documentElement.getAttribute('data-theme')).toBe('dark')
    wrapper.unmount()
  })

  it('toggles collapsible sidebar on desktop and off-canvas drawer on compact viewports', async () => {
    window.localStorage.removeItem('m24-sidebar-collapsed')
    const router = createRouter({ history: createMemoryHistory(), routes })
    await router.push('/upload')
    await router.isReady()

    // Desktop viewport (> 1024px)
    const desktopWrapper = mount(AppLayout, {
      global: { plugins: [router] },
      slots: { default: '<div>content</div>' },
    })
    await flushPromises()

    const toggleBtn = desktopWrapper.find('[data-testid="sidebar-toggle-btn"]')
    expect(toggleBtn.exists()).toBe(true)
    expect(desktopWrapper.find('aside.sidebar').classes()).not.toContain('collapsed')
    expect(toggleBtn.attributes('aria-expanded')).toBe('true')

    await toggleBtn.trigger('click')
    expect(desktopWrapper.find('aside.sidebar').classes()).toContain('collapsed')
    expect(toggleBtn.attributes('aria-expanded')).toBe('false')
    expect(window.localStorage.getItem('m24-sidebar-collapsed')).toBe('1')

    await toggleBtn.trigger('click')
    expect(desktopWrapper.find('aside.sidebar').classes()).not.toContain('collapsed')
    expect(window.localStorage.getItem('m24-sidebar-collapsed')).toBe('0')
    desktopWrapper.unmount()

    // Compact / mobile viewport (<= 1024px)
    const originalMatchMedia = window.matchMedia
    Object.defineProperty(window, 'matchMedia', {
      writable: true,
      configurable: true,
      value: vi.fn().mockImplementation((query: string) => ({
        matches: query.includes('max-width: 1024px'),
        media: query,
        onchange: null,
        addListener: vi.fn(),
        removeListener: vi.fn(),
        addEventListener: vi.fn(),
        removeEventListener: vi.fn(),
        dispatchEvent: vi.fn(),
      })),
    })

    try {
      const mobileWrapper = mount(AppLayout, {
        global: { plugins: [router] },
        slots: { default: '<div>mobile content</div>' },
      })
      await flushPromises()

      expect(mobileWrapper.find('aside.sidebar').classes()).not.toContain('open')
      expect(mobileWrapper.find('[data-testid="sidebar-backdrop"]').exists()).toBe(false)

      await mobileWrapper.find('[data-testid="sidebar-toggle-btn"]').trigger('click')
      expect(mobileWrapper.find('aside.sidebar').classes()).toContain('open')
      expect(mobileWrapper.find('[data-testid="sidebar-backdrop"]').exists()).toBe(true)

      await mobileWrapper.find('[data-testid="sidebar-backdrop"]').trigger('click')
      expect(mobileWrapper.find('aside.sidebar').classes()).not.toContain('open')

      await mobileWrapper.find('[data-testid="sidebar-toggle-btn"]').trigger('click')
      expect(mobileWrapper.find('aside.sidebar').classes()).toContain('open')

      // Route change auto-closes mobile drawer
      await router.push('/jobs')
      await flushPromises()
      expect(mobileWrapper.find('aside.sidebar').classes()).not.toContain('open')

      mobileWrapper.unmount()
    } finally {
      Object.defineProperty(window, 'matchMedia', {
        writable: true,
        configurable: true,
        value: originalMatchMedia,
      })
    }
  })

  it('validates missing files before submitting dataset upload', async () => {
    const wrapper = mount(DatasetUploader)
    await wrapper.find('form').trigger('submit')
    await flushPromises()

    const err = wrapper.find('[data-testid="upload-error"]')
    expect(err.exists()).toBe(true)
    expect(err.text()).toContain('Vui lòng chọn ảnh hoặc file ZIP')
  })

  it('uploads images on UploadLabelView, auto-starts labeling job, and displays labeled results', async () => {
    vi.useFakeTimers()
    const router = createRouter({ history: createMemoryHistory(), routes })
    await router.push('/upload')
    await router.isReady()

    const wrapper = mount(UploadLabelView, {
      global: { plugins: [router] },
    })

    const input = wrapper.find('#dataset-files')
    const img1 = new File(['img-bytes-1'], 'street_cam_01.jpg', { type: 'image/jpeg' })
    const img2 = new File(['img-bytes-2'], 'street_cam_02.png', { type: 'image/png' })
    Object.defineProperty(input.element, 'files', {
      value: [img1, img2],
      configurable: true,
    })
    await input.trigger('change')
    await flushPromises()

    expect(wrapper.find('[data-testid="selected-images-preview"]').exists()).toBe(true)
    expect(wrapper.text()).toContain('street_cam_01.jpg')

    await wrapper.find('form').trigger('submit')
    await flushPromises()

    // Job panel appears immediately and polls to completion
    expect(wrapper.find('[data-testid="job-progress-panel"]').exists()).toBe(true)
    await vi.advanceTimersByTimeAsync(5000)
    await flushPromises()

    expect(wrapper.find('[data-testid="job-status-badge"]').text()).toBe('COMPLETED')
    expect(wrapper.find('[data-testid="auto-label-results"]').exists()).toBe(true)
    expect(wrapper.find('[data-testid="open-inspector-results-btn"]').exists()).toBe(true)

    wrapper.unmount()
  })

  it('uploads mixed valid, corrupt, and duplicate images and renders validation summary', async () => {
    const wrapper = mount(DatasetUploader)
    const input = wrapper.find('input[type="file"]')

    const validFile = new File(['valid-image-bytes'], 'bdd_001.jpg', { type: 'image/jpeg' })
    const corruptFile = new File([], 'corrupt_002.jpg', { type: 'image/jpeg' })
    const dupFile = new File(['valid-image-bytes'], 'dup_003.jpg', { type: 'image/jpeg' })

    Object.defineProperty(input.element, 'files', {
      value: [validFile, corruptFile, dupFile],
      configurable: true,
    })
    await input.trigger('change')
    await wrapper.find('form').trigger('submit')
    await flushPromises()

    expect(wrapper.find('[data-testid="upload-error"]').exists()).toBe(false)
    const summary = wrapper.find('[data-testid="upload-summary"]')
    expect(summary.exists()).toBe(true)
    expect(summary.text()).toContain('Hợp lệ: 1')
    expect(summary.text()).toContain('Ảnh lỗi / không hỗ trợ: 1')
    expect(summary.text()).toContain('Trùng SHA-256: 1')
    expect(wrapper.emitted('uploaded')).toHaveLength(1)
  })

  it('rejects ZIP path traversal filename and displays error banner', async () => {
    const wrapper = mount(DatasetUploader)
    const input = wrapper.find('input[type="file"]')
    const evilZip = new File(['zip-bytes'], '../../traversal_evil.zip', { type: 'application/zip' })

    Object.defineProperty(input.element, 'files', {
      value: [evilZip],
      configurable: true,
    })
    await input.trigger('change')
    await wrapper.find('form').trigger('submit')
    await flushPromises()

    const err = wrapper.find('[data-testid="upload-error"]')
    expect(err.exists()).toBe(true)
    expect(err.text()).toContain('path traversal')
  })

  it('polls active job progress until COMPLETED and stops polling on unmount', async () => {
    vi.useFakeTimers()

    const createdJob = await apiClient.createJob({
      dataset_id: 'ds-bdd100k-demo-30',
      max_actions: 2,
      budget_ms: 45000,
      audit_seed: 42,
      audit_ratio: 0.1,
    })

    const getJobSpy = vi.spyOn(apiClient, 'getJob')
    const wrapper = mount(JobProgressPanel, {
      props: {
        job: createdJob,
        pollIntervalMs: 500,
      },
    })

    expect(wrapper.find('[data-testid="job-status-badge"]').text()).toBe('QUEUED')

    // Tick 1 -> RUNNING
    await vi.advanceTimersByTimeAsync(500)
    await flushPromises()
    expect(getJobSpy).toHaveBeenCalledTimes(1)
    expect(wrapper.find('[data-testid="job-status-badge"]').text()).toBe('RUNNING')

    // Tick 2 -> RUNNING, Tick 3 -> COMPLETED
    await vi.advanceTimersByTimeAsync(1000)
    await flushPromises()
    expect(wrapper.find('[data-testid="job-status-badge"]').text()).toBe('COMPLETED')
    expect(wrapper.find('[data-testid="job-progress-pct"]').text()).toBe('100%')

    // Verify no further polling after terminal COMPLETED state
    const countAtCompletion = getJobSpy.mock.calls.length
    await vi.advanceTimersByTimeAsync(2000)
    await flushPromises()
    expect(getJobSpy).toHaveBeenCalledTimes(countAtCompletion)

    wrapper.unmount()
  })

  it('cleans up polling timer on unmount and supports cancel/retry actions', async () => {
    vi.useFakeTimers()

    const runningJob: Job = {
      id: 'job-20261205-001',
      dataset_id: 'ds-bdd100k-demo-30',
      status: 'PARTIAL_FAILED',
      max_actions: 2,
      budget_ms: 45000,
      audit_seed: 42,
      audit_ratio: 0.1,
      total_count: 30,
      processed_count: 29,
      failed_count: 1,
      progress_pct: 100,
      elapsed_ms: 18420,
      item_errors: [
        {
          image_id: 'img-bdd-027',
          file_name: 'bdd_night_rain_027.jpg',
          state: 'FAILED',
          error_code: 'IMAGE_DECODE_ERROR',
          message: 'Lỗi giải mã kênh màu',
        },
      ],
      created_at: '2026-12-05T09:20:00+07:00',
      updated_at: '2026-12-05T09:20:19+07:00',
    }

    const getJobSpy = vi.spyOn(apiClient, 'getJob')
    const wrapper = mount(JobProgressPanel, {
      props: { job: runningJob, pollIntervalMs: 500 },
    })

    // Shows isolated error table and Retry button
    expect(wrapper.find('[data-testid="job-errors-table"]').exists()).toBe(true)
    await wrapper.find('[data-testid="job-retry-btn"]').trigger('click')
    await flushPromises()
    expect(wrapper.find('[data-testid="job-status-badge"]').text()).toBe('RUNNING')

    // Cancel active job
    await wrapper.find('[data-testid="job-cancel-btn"]').trigger('click')
    await flushPromises()
    expect(wrapper.find('[data-testid="job-status-badge"]').text()).toBe('CANCELLED')

    const callsAfterCancel = getJobSpy.mock.calls.length
    wrapper.unmount()
    await vi.advanceTimersByTimeAsync(2000)
    expect(getJobSpy).toHaveBeenCalledTimes(callsAfterCancel)
  })

  it('ticks elapsed time realtime with loading spinners while RUNNING and stops on completion', async () => {
    vi.useFakeTimers()

    const runningJob: Job = {
      id: 'job-realtime-tick-001',
      dataset_id: 'ds-bdd100k-demo-30',
      status: 'RUNNING',
      max_actions: 1,
      budget_ms: 50000,
      audit_seed: 42,
      audit_ratio: 0.05,
      total_count: 10,
      processed_count: 0,
      failed_count: 0,
      progress_pct: 0,
      elapsed_ms: 0,
      item_errors: [],
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
    }

    vi.spyOn(apiClient, 'getJob').mockResolvedValue(runningJob)

    const wrapper = mount(JobProgressPanel, {
      props: { job: runningJob, pollIntervalMs: 5000 },
    })

    expect(wrapper.find('[data-testid="job-loading-spinner"]').exists()).toBe(true)
    expect(wrapper.find('[data-testid="budget-loading-spinner"]').exists()).toBe(true)
    expect(wrapper.find('[data-testid="job-elapsed-ms"]').text()).toContain('0 / 50000 ms')

    // Advance 1200ms -> realtime stopwatch increments smoothly before first image finishes
    await vi.advanceTimersByTimeAsync(1200)
    await flushPromises()
    const elapsedText = wrapper.find('[data-testid="job-elapsed-ms"]').text()
    const numericMs = Number(elapsedText.split('/')[0].trim())
    expect(numericMs).toBeGreaterThanOrEqual(1100)

    // Complete job -> hides spinners and snaps to authoritative elapsed_ms
    await wrapper.setProps({
      job: { ...runningJob, status: 'COMPLETED', progress_pct: 100, elapsed_ms: 4321 },
    })
    await flushPromises()
    expect(wrapper.find('[data-testid="budget-loading-spinner"]').exists()).toBe(false)
    expect(wrapper.find('[data-testid="job-elapsed-ms"]').text()).toContain('4321 / 50000 ms')

    wrapper.unmount()
  })
})
