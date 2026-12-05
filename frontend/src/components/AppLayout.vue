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
      <strong>MOCK MODE — KHÔNG DÙNG NGHIỆM THU</strong>
      <span>
        (Dữ liệu mẫu D1 trước mốc IC2; chuyển sang API thật tại
        <code>{{ apiBaseUrl }}</code> khi FastAPI của agent-3 sẵn sàng)
      </span>
    </div>

    <header class="topbar">
      <div class="brand">
        <strong>M24 Auto-Labeling</strong>
        <span class="muted">BDD100K • Vue 3 MVP</span>
      </div>

      <nav class="nav-tabs" aria-label="Main navigation">
        <RouterLink
          to="/datasets"
          class="nav-tab"
          :class="{ active: route.path === '/datasets' || route.path === '/jobs' }"
        >
          1. Datasets &amp; Jobs
        </RouterLink>
        <RouterLink
          to="/inspector"
          class="nav-tab"
          :class="{ active: route.path === '/inspector' }"
        >
          2. Inspector
        </RouterLink>
        <RouterLink
          to="/review-queue"
          class="nav-tab"
          :class="{ active: route.path === '/review-queue' }"
        >
          3. Review Queue &amp; CVAT
        </RouterLink>
        <RouterLink
          to="/observability"
          class="nav-tab"
          :class="{ active: route.path === '/observability' }"
        >
          4. Trace / Memory / Metrics
        </RouterLink>
      </nav>

      <div class="topbar-actions">
        <span
          class="badge"
          :class="healthStatus === 'ok' ? 'badge-verified' : 'badge-danger'"
          :title="healthDetail"
        >
          API: {{ healthStatus === 'ok' ? (isMockMode ? 'MOCK OK' : 'LIVE OK') : 'OFFLINE' }}
        </span>
        <button
          type="button"
          class="btn"
          data-testid="toggle-mock-btn"
          @click="toggleMockMode"
        >
          {{ isMockMode ? 'Chuyển sang API thật' : 'Bật Mock D1' }}
        </button>
      </div>
    </header>

    <div
      v-if="route.path === '/datasets' || route.path === '/jobs'"
      class="subnav"
      aria-label="Datasets and Jobs sub-navigation"
    >
      <RouterLink to="/datasets" class="subnav-link" :class="{ active: route.path === '/datasets' }">
        Upload &amp; Datasets
      </RouterLink>
      <RouterLink to="/jobs" class="subnav-link" :class="{ active: route.path === '/jobs' }">
        Jobs &amp; Polling Progress
      </RouterLink>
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
  background: #b91c1c;
  color: #ffffff;
  padding: 8px 16px;
  font-size: 13px;
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  align-items: center;
  justify-content: center;
}

.mock-banner code {
  background: rgba(255, 255, 255, 0.18);
  padding: 1px 5px;
  border-radius: 4px;
}

.topbar {
  background: var(--surface);
  border-bottom: 1px solid var(--border);
  padding: 10px 16px;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.brand {
  display: flex;
  flex-direction: column;
  line-height: 1.2;
}

.nav-tabs {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.nav-tab {
  padding: 6px 12px;
  border-radius: var(--radius);
  color: var(--text);
  font-weight: 500;
  border: 1px solid transparent;
}

.nav-tab:hover {
  background: var(--surface-muted);
}

.nav-tab.active {
  background: #dbeafe;
  color: #1e40af;
  border-color: #93c5fd;
}

.topbar-actions {
  display: flex;
  align-items: center;
  gap: 8px;
}

.subnav {
  background: var(--surface-muted);
  border-bottom: 1px solid var(--border);
  padding: 6px 16px;
  display: flex;
  gap: 12px;
}

.subnav-link {
  font-size: 13px;
  font-weight: 500;
  color: var(--text-muted);
  padding: 4px 8px;
  border-radius: 4px;
}

.subnav-link.active {
  background: var(--surface);
  color: var(--primary);
  border: 1px solid var(--border);
}

.main-content {
  flex: 1;
  max-width: 1380px;
  width: 100%;
  margin: 0 auto;
  padding: 16px;
}
</style>
