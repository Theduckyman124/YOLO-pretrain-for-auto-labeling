<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import { apiClient, isMockMode, setMockMode } from '@/api/client'
import { getApiBaseUrl } from '@/api/http'

const route = useRoute()
const healthStatus = ref<'idle' | 'ok' | 'error'>('idle')
const healthDetail = ref<string>('')
const apiBaseUrl = getApiBaseUrl()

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
  void checkHealth()
})
</script>

<template>
  <div class="app-shell">
    <div v-if="isMockMode" class="mock-banner" role="alert" data-testid="mock-mode-banner">
      <span class="mock-dot" aria-hidden="true" />
      <strong>MOCK MODE — KHÔNG DÙNG NGHIỆM THU</strong>
      <span class="mock-sub">
        Dữ liệu mẫu D1 • API thật cấu hình tại <code>{{ apiBaseUrl }}</code>
      </span>
    </div>

    <header class="topbar">
      <div class="topbar-inner">
        <div class="brand">
          <div class="brand-icon" aria-hidden="true">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none">
              <path
                d="M4 8V5a1 1 0 0 1 1-1h3M16 4h3a1 1 0 0 1 1 1v3M20 16v3a1 1 0 0 1-1 1h-3M8 20H5a1 1 0 0 1-1-1v-3"
                stroke="#818cf8"
                stroke-width="2"
                stroke-linecap="round"
              />
              <rect x="8" y="8" width="8" height="8" rx="1.5" stroke="#38bdf8" stroke-width="2" />
            </svg>
          </div>
          <div class="brand-text">
            <strong>M24 Auto-Labeling</strong>
            <span>BDD100K Studio</span>
          </div>
        </div>

        <nav class="nav-tabs" aria-label="Main navigation">
          <RouterLink
            to="/datasets"
            class="nav-tab"
            :class="{ active: route.path === '/datasets' || route.path === '/jobs' }"
          >
            <span class="tab-num">01</span> Datasets &amp; Jobs
          </RouterLink>
          <RouterLink
            to="/inspector"
            class="nav-tab"
            :class="{ active: route.path === '/inspector' }"
          >
            <span class="tab-num">02</span> Inspector
          </RouterLink>
          <RouterLink
            to="/review-queue"
            class="nav-tab"
            :class="{ active: route.path === '/review-queue' }"
          >
            <span class="tab-num">03</span> Review &amp; CVAT
          </RouterLink>
          <RouterLink
            to="/observability"
            class="nav-tab"
            :class="{ active: route.path === '/observability' }"
          >
            <span class="tab-num">04</span> Trace &amp; Metrics
          </RouterLink>
        </nav>

        <div class="topbar-actions">
          <div
            class="health-pill"
            :class="healthStatus === 'ok' ? 'health-ok' : 'health-err'"
            :title="healthDetail"
          >
            <span class="status-dot" />
            <span>{{ healthStatus === 'ok' ? (isMockMode ? 'MOCK OK' : 'LIVE API') : 'OFFLINE' }}</span>
          </div>
          <button
            type="button"
            class="mode-btn"
            data-testid="toggle-mock-btn"
            @click="toggleMockMode"
          >
            {{ isMockMode ? 'Chuyển API thật' : 'Bật Mock D1' }}
          </button>
        </div>
      </div>
    </header>

    <div
      v-if="route.path === '/datasets' || route.path === '/jobs'"
      class="subnav"
      aria-label="Datasets and Jobs sub-navigation"
    >
      <div class="subnav-inner">
        <RouterLink to="/datasets" class="subnav-link" :class="{ active: route.path === '/datasets' }">
          Upload &amp; Quản lý Datasets
        </RouterLink>
        <RouterLink to="/jobs" class="subnav-link" :class="{ active: route.path === '/jobs' }">
          Khởi chạy Jobs &amp; Polling Progress
        </RouterLink>
      </div>
    </div>

    <main class="main-content">
      <slot />
    </main>
  </div>
</template>

<style scoped>
.app-shell {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
}

.mock-banner {
  background: linear-gradient(90deg, #991b1b 0%, #b91c1c 50%, #991b1b 100%);
  color: #fef2f2;
  padding: 6px 16px;
  font-size: 12.5px;
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  align-items: center;
  justify-content: center;
  border-bottom: 1px solid rgba(255, 255, 255, 0.14);
}

.mock-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #fde047;
  box-shadow: 0 0 0 3px rgba(253, 224, 71, 0.25);
}

.mock-sub {
  color: #fecaca;
}

.mock-banner code {
  background: rgba(255, 255, 255, 0.16);
  color: #ffffff;
  padding: 1px 6px;
}

.topbar {
  background: linear-gradient(180deg, #0f172a 0%, #0b1120 100%);
  color: #f8fafc;
  border-bottom: 1px solid rgba(148, 163, 184, 0.16);
  position: sticky;
  top: 0;
  z-index: 30;
  box-shadow: 0 4px 16px rgba(2, 6, 23, 0.2);
}

.topbar-inner {
  max-width: 1440px;
  margin: 0 auto;
  padding: 10px 20px;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 14px;
}

.brand {
  display: flex;
  align-items: center;
  gap: 10px;
}

.brand-icon {
  width: 34px;
  height: 34px;
  border-radius: 9px;
  background: rgba(79, 70, 229, 0.16);
  border: 1px solid rgba(129, 140, 248, 0.35);
  display: grid;
  place-items: center;
}

.brand-text {
  display: flex;
  flex-direction: column;
  line-height: 1.15;
}

.brand-text strong {
  font-size: 14.5px;
  font-weight: 700;
  letter-spacing: -0.01em;
  color: #ffffff;
}

.brand-text span {
  font-size: 11px;
  color: #94a3b8;
  letter-spacing: 0.03em;
}

.nav-tabs {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  background: rgba(15, 23, 42, 0.75);
  padding: 4px;
  border-radius: 10px;
  border: 1px solid rgba(148, 163, 184, 0.16);
}

.nav-tab {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 6px 12px;
  border-radius: 7px;
  color: #cbd5e1;
  font-size: 13px;
  font-weight: 500;
  transition: all 0.15s ease;
}

.tab-num {
  font-family: 'JetBrains Mono', monospace;
  font-size: 11px;
  color: #64748b;
}

.nav-tab:hover {
  color: #ffffff;
  background: rgba(255, 255, 255, 0.06);
}

.nav-tab.active {
  background: linear-gradient(180deg, #5b54f0 0%, #4f46e5 100%);
  color: #ffffff;
  box-shadow: 0 2px 8px rgba(79, 70, 229, 0.38);
}

.nav-tab.active .tab-num {
  color: #c7d2fe;
}

.topbar-actions {
  display: flex;
  align-items: center;
  gap: 8px;
}

.health-pill {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 5px 10px;
  border-radius: 999px;
  font-size: 11.5px;
  font-weight: 600;
  font-family: 'JetBrains Mono', monospace;
}

.health-ok {
  background: rgba(16, 185, 129, 0.14);
  color: #6ee7b7;
  border: 1px solid rgba(52, 211, 153, 0.3);
}

.health-err {
  background: rgba(239, 68, 68, 0.16);
  color: #fca5a5;
  border: 1px solid rgba(248, 113, 113, 0.35);
}

.status-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: currentColor;
}

.mode-btn {
  padding: 6px 11px;
  border-radius: 7px;
  border: 1px solid rgba(148, 163, 184, 0.3);
  background: rgba(255, 255, 255, 0.06);
  color: #e2e8f0;
  font-size: 12.5px;
  font-weight: 500;
}

.mode-btn:hover {
  background: rgba(255, 255, 255, 0.13);
  color: #ffffff;
}

.subnav {
  background: var(--surface);
  border-bottom: 1px solid var(--border);
}

.subnav-inner {
  max-width: 1440px;
  margin: 0 auto;
  padding: 0 20px;
  display: flex;
  gap: 20px;
}

.subnav-link {
  font-size: 13px;
  font-weight: 500;
  color: var(--text-muted);
  padding: 11px 2px;
  border-bottom: 2px solid transparent;
  transition: all 0.15s ease;
}

.subnav-link:hover {
  color: var(--text);
}

.subnav-link.active {
  color: var(--primary);
  font-weight: 600;
  border-bottom-color: var(--primary);
}

.main-content {
  flex: 1;
  max-width: 1440px;
  width: 100%;
  margin: 0 auto;
  padding: 20px;
}
</style>
