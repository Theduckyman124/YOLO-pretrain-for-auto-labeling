<script setup lang="ts">
import { computed, ref } from 'vue'
import type { ActionEvent, OrchestratorAction, RiskBucket } from '@/types/api'

const props = defineProps<{
  events: ActionEvent[]
  datasetName?: string
  loading?: boolean
}>()

const actionFilter = ref<'ALL' | OrchestratorAction>('ALL')
const riskFilter = ref<'ALL' | RiskBucket>('ALL')

const filteredEvents = computed(() =>
  props.events.filter((ev) => {
    if (actionFilter.value !== 'ALL' && ev.chosen_action !== actionFilter.value) return false
    if (riskFilter.value !== 'ALL' && ev.risk_bucket !== riskFilter.value) return false
    return true
  }),
)

function statusBadgeClass(status: ActionEvent['status']): string {
  switch (status) {
    case 'ok':
      return 'badge-verified'
    case 'fallback_review':
    case 'skipped':
      return 'badge-provisional'
    case 'unavailable':
    case 'timeout':
    case 'oom':
    case 'budget_exceeded':
    case 'error':
      return 'badge-danger'
    default:
      return 'badge-neutral'
  }
}
</script>

<template>
  <section class="card" data-testid="agent-trace-table">
    <div class="card-header">
      <div>
        <h3 style="margin-bottom: 3px">
          Agent Trace — Nhật ký Điều phối (<code>ActionEvent</code>)
          <span v-if="datasetName" class="badge badge-info" style="margin-left: 6px">
            {{ datasetName }} · {{ filteredEvents.length }} sự kiện
          </span>
        </h3>
        <span class="muted" style="font-size: 12.5px">
          Theo dõi quyết định của Orchestrator theo <code>risk_bucket</code>, điểm utility, ngân sách
          <code>budget_ms</code> và fallback an toàn khi công cụ <code>unavailable</code>.
        </span>
      </div>
      <div class="trace-filters">
        <select v-model="actionFilter" aria-label="Lọc theo hành động">
          <option value="ALL">Mọi Action</option>
          <option value="DETECT">DETECT</option>
          <option value="CRITIC">CRITIC</option>
          <option value="SAHI">SAHI</option>
          <option value="DINO">DINO</option>
          <option value="REVIEW">REVIEW</option>
          <option value="STOP">STOP</option>
          <option value="AUDIT">AUDIT</option>
        </select>
        <select v-model="riskFilter" aria-label="Lọc theo Risk Bucket">
          <option value="ALL">Mọi Risk Bucket</option>
          <option value="SMALL_DENSE">SMALL_DENSE</option>
          <option value="MISSING_SUSPECTED">MISSING_SUSPECTED</option>
          <option value="AMBIGUOUS">AMBIGUOUS</option>
          <option value="LOW_RISK">LOW_RISK</option>
        </select>
      </div>
    </div>

    <div v-if="loading" class="muted" style="padding: 12px 0; font-size: 13px">
      Đang tải nhật ký điều phối của batch...
    </div>

    <div v-else-if="filteredEvents.length === 0" class="muted" style="padding: 12px 0; font-size: 13px">
      Không có sự kiện điều phối nào khớp bộ lọc.
    </div>

    <div v-else class="table-wrap">
      <table class="data-table">
        <thead>
          <tr>
            <th>Ảnh</th>
            <th>Step / State</th>
            <th>Risk Bucket</th>
            <th>Action</th>
            <th>Utility</th>
            <th>Version</th>
            <th>Latency / Budget</th>
            <th>Trạng thái</th>
            <th>Lý do quyết định</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="ev in filteredEvents" :key="ev.id" :data-testid="`trace-row-${ev.id}`">
            <td class="mono">{{ ev.image_id }}</td>
            <td class="mono">
              #{{ ev.step }} • {{ ev.state }}
            </td>
            <td>
              <span class="badge" :class="`badge-risk-${ev.risk_bucket}`">{{ ev.risk_bucket }}</span>
            </td>
            <td>
              <code class="mono">{{ ev.chosen_action }}</code>
            </td>
            <td class="mono">
              {{ ev.utility !== null ? ev.utility.toFixed(2) : '—' }}
            </td>
            <td class="mono">
              {{ ev.input_version }} → {{ ev.output_version ?? 'giữ nguyên' }}
            </td>
            <td class="mono">
              {{ ev.latency_ms }} ms
            </td>
            <td>
              <span class="badge" :class="statusBadgeClass(ev.status)">
                {{ ev.status }}
              </span>
            </td>
            <td class="trace-reason-cell">
              {{ ev.reason }}
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  </section>
</template>

<style scoped>
.trace-filters {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.trace-filters select {
  min-width: 145px;
}

.trace-reason-cell {
  min-width: 200px;
  max-width: 340px;
  font-size: 12.5px;
}

@media (max-width: 640px) {
  .trace-filters {
    width: 100%;
  }

  .trace-filters select {
    flex: 1 1 130px;
    min-width: 0;
  }
}
</style>

