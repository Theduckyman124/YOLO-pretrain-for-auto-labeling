<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import { apiClient, isMockMode, setMockMode } from '@/api/client'
import { getApiBaseUrl } from '@/api/http'

const STORAGE_KEY = 'm24-sidebar-collapsed'
const COMPACT_MEDIA_QUERY = '(max-width: 1024px)'

const route = useRoute()
const healthStatus = ref<'idle' | 'ok' | 'error'>('idle')
const healthDetail = ref<string>('')
const theme = ref<'light' | 'dark'>('light')
const apiBaseUrl = getApiBaseUrl()

const sidebarCollapsed = ref<boolean>(false)
const mobileDrawerOpen = ref<boolean>(false)
const isCompactViewport = ref<boolean>(false)

let mediaQueryList: MediaQueryList | null = null

const isDesktopRailCollapsed = computed(
  () => !isCompactViewport.value && sidebarCollapsed.value,
)

const isSidebarExpanded = computed(() =>
  isCompactViewport.value ? mobileDrawerOpen.value : !sidebarCollapsed.value,
)

const toggleButtonLabel = computed(() => {
  if (isCompactViewport.value) {
    return mobileDrawerOpen.value ? 'Đóng menu điều hướng' : 'Mở menu điều hướng'
  }
  return sidebarCollapsed.value ? 'Mở rộng thanh bên (Ctrl+B)' : 'Thu gọn thanh bên (Ctrl+B)'
})

const activePageLabel = computed(() => {
  switch (route.path) {
    case '/upload':
      return 'Upload Images'
    case '/jobs':
      return 'Jobs'
    case '/inspector':
      return 'Inspector'
    case '/review-queue':
      return 'Review & CVAT'
    case '/observability':
      return 'Benchmark & Trace'
    case '/al/queue':
      return 'Active Learning Queue'
    case '/al/results':
      return 'Active Learning Results'
    default:
      return 'M24 Pipeline'
  }
})

function readPersistedCollapse(): boolean {
  try {
    return window.localStorage?.getItem(STORAGE_KEY) === '1'
  } catch {
    return false
  }
}

function writePersistedCollapse(collapsed: boolean): void {
  try {
    window.localStorage?.setItem(STORAGE_KEY, collapsed ? '1' : '0')
  } catch {
    // Ignore storage errors in restricted/private environments
  }
}

function toggleSidebar(): void {
  if (isCompactViewport.value) {
    mobileDrawerOpen.value = !mobileDrawerOpen.value
  } else {
    sidebarCollapsed.value = !sidebarCollapsed.value
    writePersistedCollapse(sidebarCollapsed.value)
  }
}

function closeMobileDrawer(): void {
  mobileDrawerOpen.value = false
}

function syncBodyScrollLock(): void {
  if (typeof document === 'undefined') return
  const shouldLock = isCompactViewport.value && mobileDrawerOpen.value
  document.body.style.overflow = shouldLock ? 'hidden' : ''
}

function handleMediaChange(event?: MediaQueryListEvent): void {
  const matches = event ? event.matches : Boolean(mediaQueryList?.matches)
  isCompactViewport.value = matches
  if (!matches) {
    mobileDrawerOpen.value = false
  }
  syncBodyScrollLock()
}

function handleKeyDown(event: KeyboardEvent): void {
  if (event.key === 'Escape' && mobileDrawerOpen.value) {
    mobileDrawerOpen.value = false
    return
  }

  const target = event.target as HTMLElement | null
  if (
    target &&
    (target.tagName === 'INPUT' ||
      target.tagName === 'TEXTAREA' ||
      target.tagName === 'SELECT' ||
      target.isContentEditable)
  ) {
    return
  }

  if ((event.ctrlKey || event.metaKey) && !event.altKey && event.key.toLowerCase() === 'b') {
    event.preventDefault()
    toggleSidebar()
  }
}

function applyTheme(next: 'light' | 'dark'): void {
  theme.value = next
  document.documentElement.setAttribute('data-theme', next)
}

function toggleTheme(): void {
  applyTheme(theme.value === 'light' ? 'dark' : 'light')
}

async function checkHealth(): Promise<void> {
  try {
    const res = await apiClient.getHealth()
    healthStatus.value = res.status === 'ok' ? 'ok' : 'error'
    healthDetail.value = `${res.status.toUpperCase()} (${res.db})`
  } catch (err) {
    healthStatus.value = 'error'
    healthDetail.value = err instanceof Error ? err.message : 'Backend unreachable'
  }
}

function toggleMockMode(): void {
  setMockMode(!isMockMode.value)
  void checkHealth()
}

watch(
  () => route.fullPath,
  () => {
    mobileDrawerOpen.value = false
  },
)

watch([mobileDrawerOpen, isCompactViewport], () => {
  syncBodyScrollLock()
})

onMounted(() => {
  sidebarCollapsed.value = readPersistedCollapse()

  if (typeof window !== 'undefined' && typeof window.matchMedia === 'function') {
    mediaQueryList = window.matchMedia(COMPACT_MEDIA_QUERY)
    handleMediaChange()
    if (typeof mediaQueryList.addEventListener === 'function') {
      mediaQueryList.addEventListener('change', handleMediaChange)
    }
  }

  window.addEventListener('keydown', handleKeyDown)

  const existing = document.documentElement.getAttribute('data-theme')
  if (existing === 'dark' || existing === 'light') {
    theme.value = existing
  } else {
    applyTheme(theme.value)
  }
  void checkHealth()
})

onUnmounted(() => {
  window.removeEventListener('keydown', handleKeyDown)
  if (mediaQueryList && typeof mediaQueryList.removeEventListener === 'function') {
    mediaQueryList.removeEventListener('change', handleMediaChange)
  }
  if (typeof document !== 'undefined') {
    document.body.style.overflow = ''
  }
})
</script>

<template>
  <div
    class="app-shell"
    :class="{
      'sidebar-collapsed': isDesktopRailCollapsed,
      'drawer-open': mobileDrawerOpen,
    }"
  >
    <div
      v-if="mobileDrawerOpen"
      class="sidebar-backdrop"
      data-testid="sidebar-backdrop"
      aria-hidden="true"
      @click="closeMobileDrawer"
    />

    <aside
      id="app-sidebar"
      class="sidebar"
      :class="{
        collapsed: isDesktopRailCollapsed,
        open: mobileDrawerOpen,
      }"
      aria-label="Sidebar navigation"
    >
      <div class="sidebar-top">
        <div class="sidebar-header">
          <RouterLink
            to="/"
            class="brand"
            title="M24 Pipeline — Về trang giới thiệu"
            @click="closeMobileDrawer"
          >
            <div class="brand-mark" aria-hidden="true">
              <svg width="15" height="15" viewBox="0 0 24 24" fill="none">
                <path
                  d="M4 9V5.5A1.5 1.5 0 0 1 5.5 4H9M15 4h3.5A1.5 1.5 0 0 1 20 5.5V9M20 15v3.5a1.5 1.5 0 0 1-1.5 1.5H15M9 20H5.5A1.5 1.5 0 0 1 4 18.5V15"
                  stroke="currentColor"
                  stroke-width="2.2"
                  stroke-linecap="round"
                />
                <rect x="9" y="9" width="6" height="6" rx="1" stroke="currentColor" stroke-width="2" />
              </svg>
            </div>
            <div class="brand-meta">
              <strong>M24 Pipeline</strong>
              <span>BDD100K Pre-Annotation</span>
            </div>
          </RouterLink>

          <button
            type="button"
            class="sidebar-icon-btn sidebar-close-mobile"
            data-testid="sidebar-close-btn"
            aria-label="Đóng menu điều hướng"
            title="Đóng menu"
            @click="closeMobileDrawer"
          >
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" aria-hidden="true">
              <path
                d="M18 6 6 18M6 6l12 12"
                stroke="currentColor"
                stroke-width="2"
                stroke-linecap="round"
              />
            </svg>
          </button>

          <button
            v-if="!isDesktopRailCollapsed"
            type="button"
            class="sidebar-icon-btn sidebar-collapse-desktop"
            data-testid="sidebar-collapse-btn"
            aria-label="Thu gọn thanh bên"
            title="Thu gọn thanh bên (Ctrl+B)"
            @click="toggleSidebar"
          >
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" aria-hidden="true">
              <path
                d="m15 18-6-6 6-6"
                stroke="currentColor"
                stroke-width="2"
                stroke-linecap="round"
                stroke-linejoin="round"
              />
            </svg>
          </button>
        </div>

        <nav class="side-nav">
          <div class="nav-group-label"><span>Pipeline</span></div>

          <RouterLink
            to="/upload"
            class="side-link"
            :class="{ active: route.path === '/upload' }"
            title="Upload Images"
            aria-label="Upload Images"
            @click="closeMobileDrawer"
          >
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" aria-hidden="true">
              <path d="M12 16V4m0 0-4 4m4-4 4 4M4 17v2a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-2" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" />
            </svg>
            <span class="nav-label">Upload Images</span>
          </RouterLink>

          <RouterLink
            to="/jobs"
            class="side-link"
            :class="{ active: route.path === '/jobs' }"
            title="Jobs"
            aria-label="Jobs"
            @click="closeMobileDrawer"
          >
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" aria-hidden="true">
              <path d="M13 2 3 14h7l-1 8 10-12h-7l1-8Z" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round" />
            </svg>
            <span class="nav-label">Jobs</span>
          </RouterLink>

          <RouterLink
            to="/inspector"
            class="side-link"
            :class="{ active: route.path === '/inspector' }"
            title="Inspector"
            aria-label="Inspector"
            @click="closeMobileDrawer"
          >
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" aria-hidden="true">
              <rect x="3" y="4" width="18" height="16" rx="2" stroke="currentColor" stroke-width="1.8" />
              <rect x="7" y="8" width="6" height="5" rx="0.8" stroke="currentColor" stroke-width="1.8" />
              <path d="M15 15h3" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" />
            </svg>
            <span class="nav-label">Inspector</span>
          </RouterLink>

          <div class="nav-group-label nav-group-spaced"><span>Review &amp; Evaluation</span></div>

          <RouterLink
            to="/review-queue"
            class="side-link"
            :class="{ active: route.path === '/review-queue' }"
            title="Review & CVAT"
            aria-label="Review & CVAT"
            @click="closeMobileDrawer"
          >
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" aria-hidden="true">
              <path d="M9 11l3 3L22 4" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" />
              <path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" />
            </svg>
            <span class="nav-label">Review &amp; CVAT</span>
          </RouterLink>

          <RouterLink
            to="/observability"
            class="side-link"
            :class="{ active: route.path === '/observability' }"
            title="Benchmark & Trace"
            aria-label="Benchmark & Trace"
            @click="closeMobileDrawer"
          >
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" aria-hidden="true">
              <path d="M4 19V5M4 19h16M8 15l3-4 4 2 4-6" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" />
            </svg>
            <span class="nav-label">Benchmark &amp; Trace</span>
          </RouterLink>

          <div class="nav-group-label nav-group-spaced"><span>Active Learning (v2)</span></div>

          <RouterLink
            to="/al/queue"
            class="side-link"
            :class="{ active: route.path === '/al/queue' }"
            title="AL Priority Queue"
            aria-label="AL Priority Queue"
            @click="closeMobileDrawer"
          >
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" aria-hidden="true">
              <path d="M4 6h16M4 12h10M4 18h6M16 14l2 2 4-4" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" />
            </svg>
            <span class="nav-label">AL Priority Queue</span>
          </RouterLink>

          <RouterLink
            to="/al/results"
            class="side-link"
            :class="{ active: route.path === '/al/results' }"
            title="AL Rounds & Critic"
            aria-label="AL Rounds & Critic"
            @click="closeMobileDrawer"
          >
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" aria-hidden="true">
              <circle cx="12" cy="12" r="8" stroke="currentColor" stroke-width="1.8" />
              <path d="M12 8v4l3 2" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" />
            </svg>
            <span class="nav-label">AL Rounds &amp; Critic</span>
          </RouterLink>
        </nav>
      </div>

      <div class="sidebar-footer">
        <div
          class="status-card"
          :class="healthStatus === 'ok' ? 'status-ok' : 'status-err'"
          :title="`${healthStatus === 'ok' ? (isMockMode ? 'Mock Engine' : 'FastAPI Live') : 'API Offline'} — ${isMockMode ? 'local-mock-fixtures' : apiBaseUrl}${healthDetail ? ` (${healthDetail})` : ''}`"
        >
          <div class="status-row">
            <span class="status-dot" />
            <span class="status-text">
              {{ healthStatus === 'ok' ? (isMockMode ? 'Mock Engine' : 'FastAPI Live') : 'API Offline' }}
            </span>
          </div>
          <span class="mono status-url">{{ isMockMode ? 'local-mock-fixtures' : apiBaseUrl }}</span>
        </div>

        <div class="footer-actions">
          <button
            type="button"
            class="btn btn-sm footer-btn"
            data-testid="toggle-mock-btn"
            :title="isMockMode ? 'Chuyển sang API thật' : 'Chuyển sang Mock D1'"
            :aria-label="isMockMode ? 'Chuyển sang API thật' : 'Chuyển sang Mock D1'"
            @click="toggleMockMode"
          >
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" aria-hidden="true">
              <ellipse cx="12" cy="6" rx="7" ry="3" stroke="currentColor" stroke-width="1.8" />
              <path d="M5 6v6c0 1.66 3.13 3 7 3s7-1.34 7-3V6M5 12v6c0 1.66 3.13 3 7 3s7-1.34 7-3v-6" stroke="currentColor" stroke-width="1.8" />
            </svg>
            <span class="btn-label">{{ isMockMode ? 'API thật' : 'Mock D1' }}</span>
          </button>
          <button
            type="button"
            class="btn btn-sm footer-btn"
            data-testid="toggle-theme-btn"
            :title="theme === 'light' ? 'Chuyển giao diện tối' : 'Chuyển giao diện sáng'"
            :aria-label="theme === 'light' ? 'Chuyển giao diện tối' : 'Chuyển giao diện sáng'"
            @click="toggleTheme"
          >
            <svg
              v-if="theme === 'light'"
              width="14"
              height="14"
              viewBox="0 0 24 24"
              fill="none"
              aria-hidden="true"
            >
              <path
                d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8Z"
                stroke="currentColor"
                stroke-width="1.8"
                stroke-linecap="round"
                stroke-linejoin="round"
              />
            </svg>
            <svg
              v-else
              width="14"
              height="14"
              viewBox="0 0 24 24"
              fill="none"
              aria-hidden="true"
            >
              <circle cx="12" cy="12" r="4" stroke="currentColor" stroke-width="1.8" />
              <path
                d="M12 2v2m0 16v2M4.93 4.93l1.41 1.41m11.32 11.32 1.41 1.41M2 12h2m16 0h2M4.93 19.07l1.41-1.41m11.32-11.32 1.41-1.41"
                stroke="currentColor"
                stroke-width="1.8"
                stroke-linecap="round"
              />
            </svg>
            <span class="btn-label">{{ theme === 'light' ? 'Tối' : 'Sáng' }}</span>
          </button>
        </div>
      </div>
    </aside>

    <div class="workspace-col">
      <header class="topbar">
        <div class="topbar-left">
          <button
            type="button"
            class="topbar-toggle-btn"
            data-testid="sidebar-toggle-btn"
            aria-controls="app-sidebar"
            :aria-expanded="isSidebarExpanded"
            :aria-label="toggleButtonLabel"
            :title="toggleButtonLabel"
            @click="toggleSidebar"
          >
            <svg
              v-if="isCompactViewport"
              width="18"
              height="18"
              viewBox="0 0 24 24"
              fill="none"
              aria-hidden="true"
            >
              <path
                d="M4 7h16M4 12h16M4 17h16"
                stroke="currentColor"
                stroke-width="2"
                stroke-linecap="round"
              />
            </svg>
            <svg
              v-else
              width="17"
              height="17"
              viewBox="0 0 24 24"
              fill="none"
              aria-hidden="true"
            >
              <rect x="3" y="4" width="18" height="16" rx="2.5" stroke="currentColor" stroke-width="1.8" />
              <path d="M9 4v16" stroke="currentColor" stroke-width="1.8" />
            </svg>
          </button>

          <div class="crumb">
            <span class="crumb-root muted">M24</span>
            <span class="crumb-root crumb-sep">/</span>
            <strong class="crumb-current">{{ activePageLabel }}</strong>
          </div>
        </div>

        <div
          v-if="isMockMode"
          class="mock-banner"
          role="alert"
          data-testid="mock-mode-banner"
        >
          <span class="mock-dot" aria-hidden="true" />
          <span>MOCK MODE — KHÔNG DÙNG NGHIỆM THU</span>
        </div>
      </header>

      <main class="main-content">
        <slot />
      </main>
    </div>
  </div>
</template>

<style scoped>
.app-shell {
  min-height: 100vh;
  min-height: 100dvh;
  display: flex;
  width: 100%;
  max-width: 100%;
}

.sidebar-backdrop {
  display: none;
}

.sidebar {
  width: 236px;
  flex-shrink: 0;
  background: var(--sidebar-bg);
  border-right: 1px solid var(--border);
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  padding: 12px;
  position: sticky;
  top: 0;
  height: 100vh;
  height: 100dvh;
  overflow-y: auto;
  overflow-x: hidden;
  transition: width 0.2s cubic-bezier(0.4, 0, 0.2, 1), padding 0.2s ease, transform 0.24s cubic-bezier(0.4, 0, 0.2, 1);
}

.sidebar-top {
  display: flex;
  flex-direction: column;
  min-width: 0;
}

.sidebar-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 6px;
  padding: 2px 2px 12px;
  border-bottom: 1px solid var(--border);
  margin-bottom: 12px;
}

.brand {
  display: flex;
  align-items: center;
  gap: 10px;
  min-width: 0;
  padding: 2px 4px;
  color: inherit;
  text-decoration: none;
  transition: opacity 0.14s ease;
}

.brand:hover {
  opacity: 0.84;
}

.brand-mark {
  width: 28px;
  height: 28px;
  border-radius: 6px;
  background: var(--btn-primary-bg);
  color: var(--btn-primary-text);
  display: grid;
  place-items: center;
  flex-shrink: 0;
}

.brand-meta {
  display: flex;
  flex-direction: column;
  line-height: 1.25;
  min-width: 0;
}

.brand-meta strong {
  font-size: 13px;
  font-weight: 600;
  color: var(--text);
  letter-spacing: -0.01em;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.brand-meta span {
  font-size: 11px;
  color: var(--text-muted);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.sidebar-icon-btn {
  width: 28px;
  height: 28px;
  border-radius: var(--radius-sm);
  border: 1px solid transparent;
  background: transparent;
  color: var(--text-muted);
  display: grid;
  place-items: center;
  flex-shrink: 0;
  padding: 0;
}

.sidebar-icon-btn:hover {
  background: var(--surface-hover);
  border-color: var(--border);
  color: var(--text);
}

.sidebar-close-mobile {
  display: none;
}

.nav-group-label {
  font-size: 11px;
  font-weight: 500;
  color: var(--text-muted);
  padding: 0 8px 5px;
  white-space: nowrap;
  overflow: hidden;
}

.nav-group-spaced {
  margin-top: 14px;
}

.side-nav {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.side-link {
  display: flex;
  align-items: center;
  gap: 9px;
  padding: 8px 9px;
  border-radius: var(--radius-sm);
  color: var(--text-secondary);
  font-size: 13px;
  font-weight: 500;
  white-space: nowrap;
  overflow: hidden;
  transition: background-color 0.12s ease, color 0.12s ease;
}

.side-link svg {
  flex-shrink: 0;
}

.nav-label {
  overflow: hidden;
  text-overflow: ellipsis;
}

.side-link:hover {
  background: var(--surface-hover);
  color: var(--text);
}

.side-link.active,
.side-link.active:hover {
  background: var(--surface-muted);
  color: var(--text);
  font-weight: 600;
}

.sidebar-footer {
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding-top: 12px;
  margin-top: 12px;
  border-top: 1px solid var(--border);
}

.status-card {
  padding: 8px 10px;
  border-radius: var(--radius-sm);
  border: 1px solid var(--border);
  background: var(--bg);
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
}

.status-row {
  display: flex;
  align-items: center;
  gap: 7px;
  font-size: 12px;
  font-weight: 500;
  color: var(--text);
  white-space: nowrap;
}

.status-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  flex-shrink: 0;
}

.status-ok .status-dot {
  background: var(--ok);
}

.status-err .status-dot {
  background: var(--danger);
}

.status-url {
  font-size: 10.5px;
  color: var(--text-muted);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.footer-actions {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 6px;
}

.footer-btn {
  padding: 6px 8px;
  min-width: 0;
}

/* Desktop collapsed mini-rail */
.sidebar.collapsed {
  width: 64px;
  padding: 12px 8px;
}

.sidebar.collapsed .sidebar-header {
  justify-content: center;
  padding: 2px 0 12px;
}

.sidebar.collapsed .brand {
  padding: 0;
  gap: 0;
}

.sidebar.collapsed .brand-meta,
.sidebar.collapsed .nav-label,
.sidebar.collapsed .status-text,
.sidebar.collapsed .status-url,
.sidebar.collapsed .btn-label {
  display: none;
}

.sidebar.collapsed .nav-group-label {
  height: 1px;
  padding: 0;
  margin: 8px 6px;
  background: var(--border);
}

.sidebar.collapsed .nav-group-label:first-child {
  display: none;
}

.sidebar.collapsed .nav-group-label span {
  display: none;
}

.sidebar.collapsed .side-link {
  justify-content: center;
  padding: 9px;
  gap: 0;
}

.sidebar.collapsed .status-card {
  padding: 8px;
  align-items: center;
  justify-content: center;
}

.sidebar.collapsed .status-row {
  justify-content: center;
  gap: 0;
}

.sidebar.collapsed .footer-actions {
  grid-template-columns: 1fr;
}

.sidebar.collapsed .footer-btn {
  padding: 7px;
  justify-content: center;
}

/* Workspace & Topbar */
.workspace-col {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
}

.topbar {
  position: sticky;
  top: 0;
  z-index: 30;
  min-height: 50px;
  background: var(--surface);
  border-bottom: 1px solid var(--border);
  padding: 8px 20px;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 8px 12px;
}

.topbar-left {
  display: flex;
  align-items: center;
  gap: 10px;
  min-width: 0;
  flex: 1 1 auto;
}

.topbar-toggle-btn {
  width: 32px;
  height: 32px;
  border-radius: var(--radius-sm);
  border: 1px solid var(--border);
  background: var(--surface);
  color: var(--text-secondary);
  display: grid;
  place-items: center;
  flex-shrink: 0;
  padding: 0;
}

.topbar-toggle-btn:hover {
  background: var(--surface-hover);
  border-color: var(--border-strong);
  color: var(--text);
}

.crumb {
  display: flex;
  align-items: center;
  gap: 7px;
  font-size: 13px;
  min-width: 0;
}

.crumb-sep {
  color: var(--border-strong);
}

.crumb-current {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.mock-banner {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 3px 10px;
  border-radius: 5px;
  background: var(--danger-bg);
  border: 1px solid var(--danger-border);
  color: var(--danger);
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.015em;
  max-width: 100%;
  line-height: 1.3;
}

.mock-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--danger);
  flex-shrink: 0;
}

.main-content {
  flex: 1;
  max-width: 1360px;
  width: 100%;
  margin: 0 auto;
  padding: 20px 24px 36px;
  min-width: 0;
}

/* Tablet & Mobile Off-Canvas Drawer (<= 1024px) */
@media (max-width: 1024px) {
  .sidebar-backdrop {
    display: block;
    position: fixed;
    inset: 0;
    z-index: 50;
    background: rgba(9, 9, 11, 0.52);
    backdrop-filter: blur(2px);
  }

  .sidebar {
    position: fixed;
    top: 0;
    left: 0;
    bottom: 0;
    z-index: 60;
    width: min(276px, 86vw);
    height: 100vh;
    height: 100dvh;
    padding: 14px 12px;
    border-right: 1px solid var(--border);
    box-shadow: 0 20px 50px rgba(0, 0, 0, 0.35);
    transform: translateX(-104%);
    visibility: hidden;
    pointer-events: none;
  }

  .sidebar.open {
    transform: translateX(0);
    visibility: visible;
    pointer-events: auto;
  }

  .sidebar-close-mobile {
    display: grid;
  }

  .sidebar-collapse-desktop {
    display: none;
  }

  .topbar {
    padding: 8px 16px;
  }

  .main-content {
    padding: 16px 18px 28px;
  }
}

@media (max-width: 640px) {
  .topbar {
    padding: 8px 12px;
    gap: 6px 10px;
  }

  .mock-banner {
    font-size: 10.5px;
    padding: 3px 8px;
  }

  .main-content {
    padding: 12px 12px 24px;
  }
}

@media (max-width: 440px) {
  .crumb-root {
    display: none;
  }
}
</style>
