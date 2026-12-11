import { beforeEach, describe, expect, it } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'
import { createMemoryHistory, createRouter } from 'vue-router'
import { setMockMode } from '@/api/client'
import { mockApiClient } from '@/mocks/mockClient'
import AnnotationCanvas from '@/components/AnnotationCanvas.vue'
import InspectorView from '@/views/InspectorView.vue'
import { routes } from '@/router'
import { getClassColor } from '@/utils/classColors'
import { formatConfidence, scaleBoxToDisplay } from '@/utils/geometry'
import type { BoxXYXY } from '@/types/api'

describe('A2-03: Annotation Inspector Coordinate Scaling & Before/After Diff', () => {
  beforeEach(() => {
    setMockMode(true)
    mockApiClient.reset()
  })

  it('scales xyxy pixel coordinates accurately and clamps out-of-range values', () => {
    const scaled = scaleBoxToDisplay({ x1: 260, y1: 390, x2: 520, y2: 580 }, 1280, 720, 640, 360)
    expect(scaled).toEqual({
      x: 130,
      y: 195,
      width: 130,
      height: 95,
    })

    const clamped = scaleBoxToDisplay({ x1: -20, y1: 0, x2: 1400, y2: 800 }, 1280, 720, 640, 360)
    expect(clamped).toEqual({
      x: 0,
      y: 0,
      width: 640,
      height: 360,
    })

    expect(formatConfidence(0.914)).toBe('91%')
    expect(formatConfidence(null)).toBe('verified')
  })

  it('renders scaled SVG boxes with class, confidence, provenance and removed baseline overlay', async () => {
    const activeBoxes: BoxXYXY[] = [
      {
        id: 'b1',
        x1: 260,
        y1: 390,
        x2: 520,
        y2: 580,
        class_id: 2,
        class_name: 'car',
        confidence: 0.91,
        provenance: 'yolo_baseline',
        diff_status: 'kept',
      },
      {
        id: 'b5-sahi',
        x1: 580,
        y1: 360,
        x2: 620,
        y2: 440,
        class_id: 0,
        class_name: 'pedestrian',
        confidence: 0.74,
        provenance: 'sahi',
        diff_status: 'added',
      },
    ]

    const removedBoxes: BoxXYXY[] = [
      {
        id: 'b4',
        x1: 180,
        y1: 230,
        x2: 220,
        y2: 290,
        class_id: 8,
        class_name: 'traffic light',
        confidence: 0.36,
        provenance: 'yolo_baseline',
        diff_status: 'removed',
      },
    ]

    const wrapper = mount(AnnotationCanvas, {
      props: {
        imageUrl: 'data:image/svg+xml;utf8,<svg/>',
        imageName: 'bdd_test.jpg',
        naturalWidth: 1280,
        naturalHeight: 720,
        displayWidthOverride: 640,
        displayHeightOverride: 360,
        boxes: activeBoxes,
        removedBaselineBoxes: removedBoxes,
        highlightDiff: true,
      },
    })

    const groups = wrapper.findAll('g.box-group')
    expect(groups).toHaveLength(3)

    const b1Group = wrapper.find('g[data-box-id="b1"]')
    const b1Rect = b1Group.find('rect')
    expect(b1Rect.attributes('x')).toBe('130')
    expect(b1Rect.attributes('y')).toBe('195')
    expect(b1Rect.attributes('width')).toBe('130')
    expect(b1Rect.attributes('height')).toBe('95')
    expect(b1Group.text()).toContain('car 91% [yolo_baseline]')

    const removedGroup = wrapper.find('g[data-box-id="b4"]')
    expect(removedGroup.attributes('data-diff-status')).toBe('removed')
    expect(removedGroup.text()).toContain('REMOVED: traffic light')

    await b1Group.trigger('click')
    expect(wrapper.emitted('select-box')?.[0]).toEqual(['b1'])
  })

  it('toggles between immutable v0 baseline, v1 candidate diff overlay, and side-by-side Before/After', async () => {
    const router = createRouter({ history: createMemoryHistory(), routes })
    await router.push('/inspector')
    await router.isReady()

    const wrapper = mount(InspectorView, {
      global: { plugins: [router] },
    })
    await flushPromises()

    // First mock image is SMALL_DENSE with v0 (immutable) + v1 (candidate)
    expect(wrapper.find('[data-testid="critic-risk-badge"]').text()).toBe('SMALL_DENSE')
    expect(wrapper.find('[data-testid="diff-summary"]').text()).toContain('+2 added')
    expect(wrapper.find('[data-testid="active-version-status"]').text()).toBe('PROVISIONAL')

    // Switch to side-by-side mode -> 2 AnnotationCanvas instances (BEFORE v0 & AFTER v1)
    await wrapper.find('[data-testid="mode-side-btn"]').trigger('click')
    await flushPromises()
    const canvases = wrapper.findAll('[data-testid="annotation-canvas"]')
    expect(canvases).toHaveLength(2)
    expect(canvases[0].text()).toContain('BEFORE — v0')
    expect(canvases[1].text()).toContain('AFTER — v1')

    // Switch to interactive curtain split slider mode -> renders curtain slider with range control
    await wrapper.find('[data-testid="mode-slider-btn"]').trigger('click')
    await flushPromises()
    expect(wrapper.find('[data-testid="curtain-slider"]').exists()).toBe(true)

    // Switch explicitly back to v0 baseline in single mode
    await wrapper.find('[data-testid="mode-single-btn"]').trigger('click')
    await wrapper.find('[data-testid="version-btn-v0"]').trigger('click')
    await flushPromises()
    expect(wrapper.findAll('[data-testid="annotation-canvas"]')).toHaveLength(1)
    expect(wrapper.find('[data-testid="diff-summary"]').exists()).toBe(false)

    // Switch to image 3 (AMBIGUOUS, has VERIFIED v2 version)
    const imageSelect = wrapper.find('#inspector-image')
    await imageSelect.setValue('img-bdd-003')
    await flushPromises()
    expect(wrapper.find('[data-testid="critic-risk-badge"]').text()).toBe('AMBIGUOUS')
    expect(wrapper.find('[data-testid="active-version-status"]').text()).toBe('VERIFIED')
  })

  it('supports zoom in, zoom out, reset (Fit), crisp 1:1 SVG projection, and fullscreen toggle in AnnotationCanvas', async () => {
    const wrapper = mount(AnnotationCanvas, {
      props: {
        imageUrl: 'data:image/svg+xml;utf8,<svg/>',
        imageName: 'bdd_zoom.jpg',
        naturalWidth: 1280,
        naturalHeight: 720,
        displayWidthOverride: 640,
        displayHeightOverride: 360,
        boxes: [
          {
            id: 'z1',
            x1: 260,
            y1: 390,
            x2: 520,
            y2: 580,
            class_id: 2,
            class_name: 'car',
            confidence: 0.9,
            provenance: 'yolo_baseline',
          },
        ],
        title: 'bdd_zoom.jpg • v0',
      },
    })

    // SVG must sit outside .stage-transform so CSS scale() never blurs vector boxes/labels
    expect(wrapper.find('.stage-transform svg').exists()).toBe(false)
    expect(wrapper.find('[data-testid="annotation-svg"]').exists()).toBe(true)
    expect(wrapper.find('[data-testid="zoom-level"]').text()).toBe('100%')
    expect(wrapper.find('[data-testid="zoom-out-btn"]').attributes('disabled')).toBeDefined()
    expect(wrapper.find('g[data-box-id="z1"] rect').attributes('width')).toBe('130')

    await wrapper.find('[data-testid="zoom-in-btn"]').trigger('click')
    expect(wrapper.find('[data-testid="zoom-level"]').text()).toBe('125%')
    // Box geometry scales numerically in 1:1 SVG screen space while text stays crisp at 11px
    expect(wrapper.find('g[data-box-id="z1"] rect').attributes('width')).toBe('162.5')
    expect(wrapper.find('g[data-box-id="z1"] text').attributes('font-size')).toBe('11')

    await wrapper.find('[data-testid="zoom-in-btn"]').trigger('click')
    expect(wrapper.find('[data-testid="zoom-level"]').text()).toBe('156%')

    await wrapper.find('[data-testid="zoom-out-btn"]').trigger('click')
    expect(wrapper.find('[data-testid="zoom-level"]').text()).toBe('125%')

    await wrapper.find('[data-testid="zoom-reset-btn"]').trigger('click')
    expect(wrapper.find('[data-testid="zoom-level"]').text()).toBe('100%')
    expect(wrapper.find('[data-testid="zoom-out-btn"]').attributes('disabled')).toBeDefined()
    expect(wrapper.find('g[data-box-id="z1"] rect').attributes('width')).toBe('130')

    await wrapper.find('[data-testid="fullscreen-btn"]').trigger('click')
    expect(wrapper.find('[data-testid="annotation-canvas"]').classes()).toContain('fullscreen')

    window.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' }))
    await flushPromises()
    expect(wrapper.find('[data-testid="annotation-canvas"]').classes()).not.toContain('fullscreen')

    wrapper.unmount()
  })

  it('assigns distinct per-class colors and renders class color legend in normal view', () => {
    const boxes: BoxXYXY[] = [
      {
        id: 'c-car',
        x1: 100,
        y1: 200,
        x2: 300,
        y2: 400,
        class_id: 2,
        class_name: 'car',
        confidence: 0.9,
        provenance: 'yolo_baseline',
      },
      {
        id: 'c-person',
        x1: 320,
        y1: 210,
        x2: 380,
        y2: 390,
        class_id: 4,
        class_name: 'person',
        confidence: 0.82,
        provenance: 'yolo_baseline',
      },
      {
        id: 'c-rider',
        x1: 420,
        y1: 220,
        x2: 500,
        y2: 410,
        class_id: 5,
        class_name: 'rider',
        confidence: 0.85,
        provenance: 'yolo_baseline',
      },
      {
        id: 'c-motor',
        x1: 520,
        y1: 240,
        x2: 610,
        y2: 420,
        class_id: 3,
        class_name: 'motor',
        confidence: 0.78,
        provenance: 'yolo_baseline',
      },
    ]

    const wrapper = mount(AnnotationCanvas, {
      props: {
        imageUrl: 'data:image/svg+xml;utf8,<svg/>',
        imageName: 'bdd_colors.jpg',
        naturalWidth: 1280,
        naturalHeight: 720,
        displayWidthOverride: 640,
        displayHeightOverride: 360,
        boxes,
        highlightDiff: false,
      },
    })

    const strokes = ['c-car', 'c-person', 'c-rider', 'c-motor'].map((id) =>
      wrapper.find(`g[data-box-id="${id}"] rect`).attributes('stroke'),
    )
    expect(new Set(strokes).size).toBe(4)
    expect(strokes[0]).toBe(getClassColor(2))
    expect(strokes[1]).toBe(getClassColor(4))
    expect(strokes[2]).toBe(getClassColor(5))
    expect(strokes[3]).toBe(getClassColor(3))

    expect(wrapper.find('[data-testid="class-legend-2"]').text()).toContain('car (1)')
    expect(wrapper.find('[data-testid="class-legend-4"]').text()).toContain('person (1)')
    expect(wrapper.find('[data-testid="class-legend-5"]').text()).toContain('rider (1)')
    expect(wrapper.find('[data-testid="class-legend-3"]').text()).toContain('motor (1)')

    // All 10 BDD100K classes (0..9) and extended custom class IDs (10..15) must have unique colors
    const all16Colors = Array.from({ length: 16 }, (_, id) => getClassColor(id))
    expect(new Set(all16Colors).size).toBe(16)
  })

  it('toggles prediction layers (yolo_baseline / sahi) in BoxListPanel synced 1:1 with Inspector canvas', async () => {
    const router = createRouter({ history: createMemoryHistory(), routes })
    await router.push('/inspector')
    await router.isReady()

    const wrapper = mount(InspectorView, {
      global: { plugins: [router] },
    })
    await flushPromises()

    // Switch to single mode on v1 (which has yolo_baseline + sahi boxes)
    await wrapper.find('[data-testid="mode-single-btn"]').trigger('click')
    await flushPromises()

    expect(wrapper.find('[data-testid="source-layer-toggles"]').exists()).toBe(true)
    const yoloToggle = wrapper.find('[data-testid="layer-toggle-yolo_baseline"] input')
    const sahiToggle = wrapper.find('[data-testid="layer-toggle-sahi"] input')
    expect(yoloToggle.exists()).toBe(true)
    expect(sahiToggle.exists()).toBe(true)

    const allGroupsBefore = wrapper.findAll('g.box-group').length
    const allRowsBefore = wrapper.findAll('[data-testid="box-list-panel"] tbody tr').length
    expect(allGroupsBefore).toBe(allRowsBefore)
    expect(allGroupsBefore).toBeGreaterThan(2)

    // Uncheck yolo_baseline -> only SAHI boxes remain on canvas and in table
    await yoloToggle.trigger('change')
    await flushPromises()

    const sahiOnlyGroups = wrapper.findAll('g.box-group')
    const sahiOnlyRows = wrapper.findAll('[data-testid="box-list-panel"] tbody tr')
    expect(sahiOnlyGroups.length).toBe(2)
    expect(sahiOnlyRows.length).toBe(2)
    expect(sahiOnlyGroups.every((g) => g.text().includes('[sahi]'))).toBe(true)

    // Re-check yolo_baseline -> restores all boxes
    await yoloToggle.trigger('change')
    await flushPromises()
    expect(wrapper.findAll('g.box-group')).toHaveLength(allGroupsBefore)
    expect(wrapper.findAll('[data-testid="box-list-panel"] tbody tr')).toHaveLength(allRowsBefore)

    wrapper.unmount()
  })
})
