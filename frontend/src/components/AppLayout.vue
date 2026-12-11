<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import { apiClient, isMockMode, setMockMode } from '@/api/client'
import { getApiBaseUrl } from '@/api/http'

const route = useRoute()
const healthStatus = ref<'idle' | 'ok' | 'error'>('idle')
const healthDetail = ref<string>('')
const theme = ref<'light' | 'dark'>('light')
const apiBaseUrl = getApiBaseUrl()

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

onMounted(() => {
  const existing = document.documentElement.getAttribute('data-theme')
  if (existing === 'dark' || existing === 'light') {
    theme.value = existing
  } else {
    applyTheme(theme.value)
  }
  void checkHealth()
})
</script>

<template>
  <div class="app-shell">
    <aside class="sidebar" aria-label="Sidebar navigation">
      <div class="sidebar-top">
        <RouterLink to="/" class="brand" title="Về trang giới thiệu M24">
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

        <nav class="side-nav">
          <div class="nav-group-label">Pipeline</div>

          <RouterLink to="/upload" class="side-link" :class="{ active: route.path === '/upload' }">
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" aria-hidden="true">
              <path d="M12 16V4m0 0-4 4m4-4 4 4M4 17v2a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-2" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" />
            </svg>
            <span>Upload Images</span>
          </RouterLink>

          <RouterLink to="/jobs" class="side-link" :class="{ active: route.path === '/jobs' }">
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" aria-hidden="true">
              <path d="M13 2 3 14h7l-1 8 10-12h-7l1-8Z" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round" />
            </svg>
            <span>Jobs</span>
          </RouterLink>

          <RouterLink to="/inspector" class="side-link" :class="{ active: route.path === '/inspector' }">
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" aria-hidden="true">
              <rect x="3" y="4" width="18" height="16" rx="2" stroke="currentColor" stroke-width="1.8" />
              <rect x="7" y="8" width="6" height="5" rx="0.8" stroke="currentColor" stroke-width="1.8" />
              <path d="M15 15h3" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" />
            </svg>
            <span>Inspector</span>
          </RouterLink>

          <div class="nav-group-label" style="margin-top: 14px">Review &amp; Evaluation</div>

          <RouterLink to="/review-queue" class="side-link" :class="{ active: route.path === '/review-queue' }">
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" aria-hidden="true">
              <path d="M9 11l3 3L22 4" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" />
              <path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" />
            </svg>
            <span>Review &amp; CVAT</span>
          </RouterLink>

          <RouterLink to="/observability" class="side-link" :class="{ active: route.path === '/observability' }">
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" aria-hidden="true">
              <path d="M4 19V5M4 19h16M8 15l3-4 4 2 4-6" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" />
            </svg>
            <span>Benchmark &amp; Trace</span>
          </RouterLink>

          <div class="nav-group-label" style="margin-top: 14px">Active Learning (v2)</div>

          <RouterLink to="/al/queue" class="side-link" :class="{ active: route.path === '/al/queue' }">
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" aria-hidden="true">
              <path d="M4 6h16M4 12h10M4 18h6M16 14l2 2 4-4" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" />
            </svg>
            <span>AL Priority Queue</span>
          </RouterLink>

          <RouterLink to="/al/results" class="side-link" :class="{ active: route.path === '/al/results' }">
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" aria-hidden="true">
              <circle cx="12" cy="12" r="8" stroke="currentColor" stroke-width="1.8" />
              <path d="M12 8v4l3 2" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" />
            </svg>
            <span>AL Rounds &amp; Critic</span>
          </RouterLink>
        </nav>
      </div>

      <div class="sidebar-footer">
        <div
          class="status-card"
          :class="healthStatus === 'ok' ? 'status-ok' : 'status-err'"
          :title="healthDetail"
        >
          <div class="status-row">
            <span class="status-dot" />
            <span>{{ healthStatus === 'ok' ? (isMockMode ? 'Mock Engine' : 'FastAPI Live') : 'API Offline' }}</span>
          </div>
          <span class="mono status-url">{{ isMockMode ? 'local-mock-fixtures' : apiBaseUrl }}</span>
        </div>

        <div class="footer-actions">
          <button
            type="button"
            class="btn btn-sm"
            data-testid="toggle-mock-btn"
            @click="toggleMockMode"
          >
            {{ isMockMode ? 'API thật' : 'Mock D1' }}
          </button>
          <button
            type="button"
            class="btn btn-sm"
            data-testid="toggle-theme-btn"
            @click="toggleTheme"
          >
            {{ theme === 'light' ? 'Tối' : 'Sáng' }}
          </button>
        </div>
      </div>
    </aside>

    <div class="workspace-col">
      <header class="topbar">
        <div class="crumb">
          <span class="muted">M24</span>
          <span class="crumb-sep">/</span>
          <strong>{{ activePageLabel }}</strong>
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
  display: grid;
  grid-template-columns: 228px minmax(0, 1fr);
}

.sidebar {
  background: var(--sidebar-bg);
  border-right: 1px solid var(--border);
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  padding: 14px 12px;
  position: sticky;
  top: 0;
  height: 100vh;
  overflow-y: auto;
}

.brand {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 2px 6px 14px;
  border-bottom: 1px solid var(--border);
  margin-bottom: 14px;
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
}

.brand-meta strong {
  font-size: 13px;
  font-weight: 600;
  color: var(--text);
  letter-spacing: -0.01em;
}

.brand-meta span {
  font-size: 11px;
  color: var(--text-muted);
}

.nav-group-label {
  font-size: 11px;
  font-weight: 500;
  color: var(--text-muted);
  padding: 0 8px 5px;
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
  padding: 7px 9px;
  border-radius: var(--radius-sm);
  color: var(--text-secondary);
  font-size: 13px;
  font-weight: 500;
  transition: background-color 0.12s ease, color 0.12s ease;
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
}

.status-row {
  display: flex;
  align-items: center;
  gap: 7px;
  font-size: 12px;
  font-weight: 500;
  color: var(--text);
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

.workspace-col {
  min-width: 0;
  display: flex;
  flex-direction: column;
}

.topbar {
  position: sticky;
  top: 0;
  z-index: 20;
  height: 48px;
  background: var(--surface);
  border-bottom: 1px solid var(--border);
  padding: 0 24px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.crumb {
  display: flex;
  align-items: center;
  gap: 7px;
  font-size: 13px;
}

.crumb-sep {
  color: var(--border-strong);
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
}

.mock-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--danger);
}

.main-content {
  flex: 1;
  max-width: 1360px;
  width: 100%;
  margin: 0 auto;
  padding: 20px 24px 36px;
}

@media (max-width: 900px) {
  .app-shell {
    grid-template-columns: 1fr;
  }

  .sidebar {
    position: relative;
    height: auto;
    border-right: none;
    border-bottom: 1px solid var(--border);
  }
}
</style>
