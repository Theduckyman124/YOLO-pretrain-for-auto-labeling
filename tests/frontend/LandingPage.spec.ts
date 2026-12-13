import { beforeEach, describe, expect, it } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'
import { createMemoryHistory, createRouter } from 'vue-router'
import { setMockMode } from '@/api/client'
import App from '@/App.vue'
import { mockApiClient } from '@/mocks/mockClient'
import { routes } from '@/router'

describe('Landing Page Marketing View & Standalone Shell Routing', () => {
  beforeEach(() => {
    document.documentElement.removeAttribute('data-theme')
    setMockMode(true)
    mockApiClient.reset()
  })

  it('renders marketing LandingView standalone on "/" with interactive Before/After showcase and layer toggles', async () => {
    const router = createRouter({ history: createMemoryHistory(), routes })
    await router.push('/')
    await router.isReady()

    const wrapper = mount(App, {
      global: { plugins: [router] },
    })
    await flushPromises()

    // Standalone full-bleed marketing layout on "/" (no workbench sidebar)
    expect(wrapper.find('[data-testid="landing-page"]').exists()).toBe(true)
    expect(wrapper.find('aside.sidebar').exists()).toBe(false)

    // Empirical evidence section renders verified V2 val-45 (day/night) & dense-10 metrics
    const evidence = wrapper.find('[data-testid="landing-evidence-section"]')
    expect(evidence.exists()).toBe(true)
    expect(evidence.text()).toContain('94,6%')
    expect(evidence.text()).toContain('92,7%')
    expect(evidence.text()).toContain('97,4%')
    expect(evidence.text()).toContain('15,5')
    expect(evidence.text()).toContain('32')
    expect(evidence.text()).toContain('3,70')

    await wrapper.find('[data-testid="evidence-tab-dense10"]').trigger('click')
    expect(evidence.text()).toContain('79,9%')
    expect(evidence.text()).toContain('91,9%')
    expect(evidence.text()).toContain('94,6%')

    // Interactive Before / Split / After tabs work cleanly
    expect(wrapper.find('[data-testid="showcase-delta-badge"]').text()).toContain('+8')
    await wrapper.find('[data-testid="showcase-mode-before"]').trigger('click')
    expect(wrapper.find('[data-testid="showcase-mode-before"]').classes()).toContain('active')
    await wrapper.find('[data-testid="showcase-mode-after"]').trigger('click')
    expect(wrapper.find('[data-testid="showcase-mode-after"]').classes()).toContain('active')

    // Interactive layer toggles on the Night Street scene start with 15/15 objects (6 YOLO + 5 SAHI + 4 DINO)
    expect(wrapper.find('[data-testid="demo-visible-count"]').text()).toContain('15 / 15 đối tượng')

    await wrapper.find('[data-testid="demo-toggle-yolo"] input').trigger('change')
    await flushPromises()
    expect(wrapper.find('[data-testid="demo-visible-count"]').text()).toContain('9 / 15 đối tượng')

    await wrapper.find('[data-testid="demo-toggle-sahi"] input').trigger('change')
    await flushPromises()
    expect(wrapper.find('[data-testid="demo-visible-count"]').text()).toContain('4 / 15 đối tượng')

    // Theme toggle switches cleanly between light and dark
    expect(document.documentElement.getAttribute('data-theme')).toBe('light')
    await wrapper.find('[data-testid="landing-theme-toggle"]').trigger('click')
    expect(document.documentElement.getAttribute('data-theme')).toBe('dark')

    // Collapsible mobile navigation menu opens and closes cleanly
    expect(wrapper.find('[data-testid="landing-mobile-menu"]').exists()).toBe(false)
    await wrapper.find('[data-testid="landing-menu-toggle"]').trigger('click')
    expect(wrapper.find('[data-testid="landing-mobile-menu"]').exists()).toBe(true)
    await wrapper.find('[data-testid="landing-menu-toggle"]').trigger('click')
    expect(wrapper.find('[data-testid="landing-mobile-menu"]').exists()).toBe(false)

    // Navigating to "/upload" mounts AppLayout sidebar normally
    await router.push('/upload')
    await flushPromises()
    expect(wrapper.find('aside.sidebar').exists()).toBe(true)
    expect(wrapper.find('[data-testid="upload-label-view"]').exists()).toBe(true)

    wrapper.unmount()
  })
})
