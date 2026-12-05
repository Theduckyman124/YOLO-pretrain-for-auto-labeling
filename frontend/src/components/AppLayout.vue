<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import { apiClient, isMockMode, setMockMode } from '@/api/client'
import { getApiBaseUrl } from '@/api/http'

const route = useRoute()
const healthStatus = ref<'idle' | 'ok' | 'error'>('idle')
const healthDetail = ref<string>('')
const theme = ref<'dark' | 'light'>('dark')
const apiBaseUrl = getApiBaseUrl()

const activePageLabel = computed(() => {
  switch (route.path) {
    case '/datasets':
      return 'Datasets • Upload & Validate'
    case '/jobs':
      return 'Jobs • Async Worker & Polling'
    case '/inspector':
      return 'Annotation Inspector • Before / After'
    case '/review-queue':
      return 'Review Queue & CVAT Round-Trip'
    case '/observability':
      return 'Agent Trace, MemoryStat & Metrics'
    default:
      return 'M24 Vision Studio'
  }
})

const pipelineSteps = [
  { num: 1, label: 'Validate', activeOn: ['/datasets'] },
  { num: 2, label: 'YOLO v0', activeOn: ['/jobs', '/inspector'] },
  { num: 3, label: 'Critic', activeOn: ['/jobs', '/inspector'] },
  { num: 4, label: 'Repair v1', activeOn: ['/inspector'] },
  { num: 5, label: 'CVAT Review', activeOn: ['/review-queue'] },
  { num: 6, label: 'MemoryStat', activeOn: ['/observability'] },
]

function applyTheme(next: 'dark' | 'light'): void {
  theme.value = next
  document.documentElement.setAttribute('data-theme', next)
}

function toggleTheme(): void {
  applyTheme(theme.value === 'dark' ? 'light' : 'dark')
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
  applyTheme(theme.value)
  void checkHealth()
})
</script>

<template>
  <div class="studio-shell">
    <aside class="sidebar" aria-label="Sidebar navigation">
      <div class="sidebar-top">
        <div class="brand">
          <div class="brand-logo" aria-hidden="true">
            <svg width="22" height="22" viewBox="0 0 24 24" fill="none">
              <path
                d="M4 9V5.5A1.5 1.5 0 0 1 5.5 4H9M15 4h3.5A1.5 1.5 0 0 1 20 5.5V9M20 15v3.5a1.5 1.5 0 0 1-1.5 1.5H15M9 20H5.5A1.5 1.5 0 0 1 4 18.5V15"
                stroke="url(#logoGrad)"
                stroke-width="2.2"
                stroke-linecap="round"
              />
              <rect x="8.5" y="8.5" width="7" height="7" rx="1.5" stroke="#22d3ee" stroke-width="2" />
              <defs>
                <linearGradient id="logoGrad" x1="4" y1="4" x2="20" y2="20" gradientUnits="userSpaceOnUse">
                  <stop stop-color="#818cf8" />
                  <stop offset="1" stop-color="#22d3ee" />
                </linearGradient>
              </defs>
            </svg>
          </div>
          <div class="brand-meta">
            <strong>M24 STUDIO</strong>
            <span>BDD100K Auto-Labeling</span>
          </div>
        </div>

        <nav class="side-nav">
          <div class="nav-section-label">WORKSPACE (D1)</div>

          <RouterLink to="/datasets" class="side-link" :class="{ active: route.path === '/datasets' }">
            <svg width="17" height="17" viewBox="0 0 24 24" fill="none" aria-hidden="true">
              <path d="M4 7c0-1.66 3.58-3 8-3s8 1.34 8 3-3.58 3-8 3-8-1.34-8-3Z" stroke="currentColor" stroke-width="1.8" />
              <path d="M4 12c0 1.66 3.58 3 8 3s8-1.34 8-3M4 7v10c0 1.66 3.58 3 8 3s8-1.34 8-3V7" stroke="currentColor" stroke-width="1.8" />
            </svg>
            <span>Datasets</span>
            <span class="nav-pill">Upload</span>
          </RouterLink>

          <RouterLink to="/jobs" class="side-link" :class="{ active: route.path === '/jobs' }">
            <svg width="17" height="17" viewBox="0 0 24 24" fill="none" aria-hidden="true">
              <path d="M13 2 3 14h7l-1 8 10-12h-7l1-8Z" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round" />
            </svg>
            <span>Jobs &amp; Worker</span>
            <span class="nav-pill">202</span>
          </RouterLink>

          <RouterLink to="/inspector" class="side-link" :class="{ active: route.path === '/inspector' }">
            <svg width="17" height="17" viewBox="0 0 24 24" fill="none" aria-hidden="true">
              <rect x="3" y="4" width="18" height="16" rx="2.5" stroke="currentColor" stroke-width="1.8" />
              <rect x="7" y="8" width="6" height="5" rx="1" stroke="#22d3ee" stroke-width="1.8" />
              <path d="M15 15h3" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" />
            </svg>
            <span>Inspector</span>
            <span class="nav-pill">v0/v1</span>
          </RouterLink>

          <div class="nav-section-label" style="margin-top: 14px">PIPELINE (D2)</div>

          <RouterLink to="/review-queue" class="side-link" :class="{ active: route.path === '/review-queue' }">
            <svg width="17" height="17" viewBox="0 0 24 24" fill="none" aria-hidden="true">
              <path d="M9 11l3 3L22 4" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" />
              <path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" />
            </svg>
            <span>Review &amp; CVAT</span>
            <span class="nav-pill dim">D2</span>
          </RouterLink>

          <RouterLink to="/observability" class="side-link" :class="{ active: route.path === '/observability' }">
            <svg width="17" height="17" viewBox="0 0 24 24" fill="none" aria-hidden="true">
              <path d="M4 19V5M4 19h16M8 15l3-4 4 2 4-6" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" />
            </svg>
            <span>Trace &amp; Metrics</span>
            <span class="nav-pill dim">D2</span>
          </RouterLink>
        </nav>

        <div class="pipeline-mini">
          <div class="mini-title">LUỒNG 6 BƯỚC M24</div>
          <div class="mini-steps">
            <span
              v-for="step in pipelineSteps"
              :key="step.num"
              class="mini-step"
              :class="{ active: step.activeOn.includes(route.path) }"
            >
              <i>{{ step.num }}</i> {{ step.label }}
            </span>
          </div>
        </div>
      </div>

      <div class="sidebar-footer">
        <div
          class="api-dock"
          :class="healthStatus === 'ok' ? 'dock-ok' : 'dock-err'"
          :title="healthDetail"
        >
          <div class="dock-row">
            <span class="pulse-dot" />
            <strong>{{ healthStatus === 'ok' ? (isMockMode ? 'MOCK ENGINE' : 'FASTAPI LIVE') : 'API OFFLINE' }}</strong>
          </div>
          <span class="mono dock-url">{{ isMockMode ? 'local-mock-fixtures' : apiBaseUrl }}</span>
        </div>

        <div class="footer-controls">
          <button
            type="button"
            class="dock-btn"
            data-testid="toggle-mock-btn"
            @click="toggleMockMode"
          >
            {{ isMockMode ? 'API thật' : 'Mock D1' }}
          </button>
          <button
            type="button"
            class="dock-btn"
            data-testid="toggle-theme-btn"
            @click="toggleTheme"
          >
            {{ theme === 'dark' ? '☀ Sáng' : '☾ Tối' }}
          </button>
        </div>
      </div>
    </aside>

    <div class="workspace-col">
      <header class="workspace-bar">
        <div class="crumb">
          <span class="crumb-root">M24</span>
          <span class="crumb-sep">/</span>
          <strong>{{ activePageLabel }}</strong>
        </div>

        <div
          v-if="isMockMode"
          class="mock-pill"
          role="alert"
          data-testid="mock-mode-banner"
        >
          <span class="mock-dot" aria-hidden="true" />
          <strong>MOCK MODE — KHÔNG DÙNG NGHIỆM THU</strong>
        </div>
      </header>

      <main class="main-content">
        <slot />
      </main>
    </div>
  </div>
</template>

<style scoped>
.studio-shell {
  min-height: 100vh;
  display: grid;
  grid-template-columns: 256px minmax(0, 1fr);
}

.sidebar {
  background: var(--sidebar-bg);
  color: #e2e8f0;
  border-right: 1px solid rgba(148, 163, 184, 0.14);
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  padding: 18px 14px;
  position: sticky;
  top: 0;
  height: 100vh;
  overflow-y: auto;
}

.brand {
  display: flex;
  align-items: center;
  gap: 11px;
  padding: 4px 6px 16px;
  border-bottom: 1px solid rgba(148, 163, 184, 0.12);
  margin-bottom: 16px;
}

.brand-logo {
  width: 38px;
  height: 38px;
  border-radius: 11px;
  background: linear-gradient(135deg, rgba(99, 102, 241, 0.24), rgba(34, 211, 238, 0.14));
  border: 1px solid rgba(129, 140, 248, 0.42);
  display: grid;
  place-items: center;
  box-shadow: 0 0 20px rgba(99, 102, 241, 0.22);
}

.brand-meta {
  display: flex;
  flex-direction: column;
  line-height: 1.2;
}

.brand-meta strong {
  font-size: 14px;
  font-weight: 800;
  letter-spacing: 0.05em;
  color: #ffffff;
}

.brand-meta span {
  font-size: 11px;
  color: #94a3b8;
}

.nav-section-label {
  font-size: 10.5px;
  font-weight: 700;
  letter-spacing: 0.08em;
  color: #64748b;
  padding: 0 10px 6px;
}

.side-nav {
  display: flex;
  flex-direction: column;
  gap: 3px;
}

.side-link {
  position: relative;
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 9px 11px;
  border-radius: 9px;
  color: #94a3b8;
  font-size: 13.5px;
  font-weight: 500;
  border: 1px solid transparent;
  transition: all 0.15s ease;
}

.side-link:not(.active):hover {
  color: #f8fafc;
  background: rgba(255, 255, 255, 0.08);
}

.side-link.active,
.side-link.active:hover {
  color: #ffffff;
  font-weight: 600;
  background: linear-gradient(90deg, rgba(99, 102, 241, 0.34) 0%, rgba(34, 211, 238, 0.12) 100%);
  border-color: rgba(129, 140, 248, 0.45);
  box-shadow: inset 3px 0 0 #6366f1;
}

.nav-pill {
  margin-left: auto;
  font-family: 'JetBrains Mono', monospace;
  font-size: 10px;
  font-weight: 600;
  padding: 1px 6px;
  border-radius: 5px;
  background: rgba(99, 102, 241, 0.2);
  color: #c7d2fe;
}

.nav-pill.dim {
  background: rgba(148, 163, 184, 0.12);
  color: #64748b;
}

.pipeline-mini {
  margin-top: 20px;
  padding: 12px;
  border-radius: 10px;
  background: rgba(15, 23, 42, 0.72);
  border: 1px solid rgba(148, 163, 184, 0.12);
}

.mini-title {
  font-size: 10px;
  font-weight: 700;
  letter-spacing: 0.08em;
  color: #64748b;
  margin-bottom: 8px;
}

.mini-steps {
  display: flex;
  flex-wrap: wrap;
  gap: 5px;
}

.mini-step {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 11px;
  padding: 2px 7px;
  border-radius: 6px;
  background: rgba(30, 41, 59, 0.65);
  color: #94a3b8;
  border: 1px solid rgba(148, 163, 184, 0.12);
}

.mini-step i {
  font-style: normal;
  font-family: 'JetBrains Mono', monospace;
  font-size: 10px;
  color: #64748b;
}

.mini-step.active {
  background: rgba(34, 211, 238, 0.15);
  border-color: rgba(34, 211, 238, 0.45);
  color: #67e8f9;
}

.mini-step.active i {
  color: #22d3ee;
}

.sidebar-footer {
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding-top: 14px;
  border-top: 1px solid rgba(148, 163, 184, 0.12);
}

.api-dock {
  padding: 9px 11px;
  border-radius: 9px;
  display: flex;
  flex-direction: column;
  gap: 3px;
  font-size: 11.5px;
}

.dock-ok {
  background: rgba(16, 185, 129, 0.11);
  border: 1px solid rgba(52, 211, 153, 0.28);
  color: #6ee7b7;
}

.dock-err {
  background: rgba(239, 68, 68, 0.13);
  border: 1px solid rgba(248, 113, 113, 0.34);
  color: #fca5a5;
}

.dock-row {
  display: flex;
  align-items: center;
  gap: 7px;
  font-family: 'JetBrains Mono', monospace;
  font-size: 11px;
}

.dock-url {
  font-size: 10.5px;
  color: #94a3b8;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.pulse-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: currentColor;
  box-shadow: 0 0 8px currentColor;
}

.footer-controls {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 6px;
}

.dock-btn {
  padding: 6px 8px;
  border-radius: 8px;
  border: 1px solid rgba(148, 163, 184, 0.22);
  background: rgba(30, 41, 59, 0.6);
  color: #cbd5e1;
  font-size: 12px;
  font-weight: 500;
}

.dock-btn:hover {
  background: rgba(99, 102, 241, 0.22);
  border-color: rgba(129, 140, 248, 0.45);
  color: #ffffff;
}

.workspace-col {
  min-width: 0;
  display: flex;
  flex-direction: column;
}

.workspace-bar {
  position: sticky;
  top: 0;
  z-index: 20;
  backdrop-filter: blur(16px);
  -webkit-backdrop-filter: blur(16px);
  background: var(--surface);
  border-bottom: 1px solid var(--border);
  padding: 11px 24px;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.crumb {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 13px;
}

.crumb-root {
  font-family: 'JetBrains Mono', monospace;
  font-size: 11.5px;
  font-weight: 700;
  color: var(--primary-hover);
  background: var(--primary-soft);
  padding: 2px 7px;
  border-radius: 5px;
}

.crumb-sep {
  color: var(--text-muted);
}

.mock-pill {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 5px 12px;
  border-radius: 999px;
  background: linear-gradient(90deg, rgba(220, 38, 38, 0.22), rgba(185, 28, 28, 0.34));
  border: 1px solid rgba(248, 113, 113, 0.48);
  color: #fecaca;
  font-size: 11.5px;
  letter-spacing: 0.02em;
}

[data-theme='light'] .mock-pill {
  background: #fef2f2;
  color: #b91c1c;
  border-color: #fca5a5;
}

.mock-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: #facc15;
  box-shadow: 0 0 8px #facc15;
}

.main-content {
  flex: 1;
  max-width: 1380px;
  width: 100%;
  margin: 0 auto;
  padding: 22px 24px 36px;
}

@media (max-width: 920px) {
  .studio-shell {
    grid-template-columns: 1fr;
  }

  .sidebar {
    position: relative;
    height: auto;
    border-right: none;
    border-bottom: 1px solid rgba(148, 163, 184, 0.16);
  }

  .pipeline-mini {
    display: none;
  }
}
</style>
