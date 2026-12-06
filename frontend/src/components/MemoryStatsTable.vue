<script setup lang="ts">
import type { MemoryStat } from '@/types/api'

defineProps<{
  stats: MemoryStat[]
  loading?: boolean
}>()

const emit = defineEmits<{
  (e: 'refresh'): void
}>()

function formatSuccessRate(stat: MemoryStat): string {
  if (stat.n <= 0) return '0%'
  return `${Math.round((stat.k / stat.n) * 100)}%`
}
</script>

<template>
  <section class="card" data-testid="memory-stats-table">
    <div class="card-header">
      <div>
        <h3 style="margin-bottom: 3px">Bộ nhớ Kinh nghiệm (<code>MemoryStat</code>)</h3>
        <span class="muted" style="font-size: 12.5px">
          Chỉ cập nhật từ nhãn <code>VERIFIED</code> (Web <code>complete=true</code> hoặc CVAT <code>import-review</code>),
          idempotent theo <code>review_id</code> và chặn ghi từ <code>split=test</code>.
        </span>
      </div>
      <button type="button" class="btn btn-sm" :disabled="loading" @click="emit('refresh')">
        {{ loading ? 'Đang tải...' : 'Làm mới MemoryStat' }}
      </button>
    </div>

    <div v-if="stats.length === 0" class="muted" style="padding: 12px 0; font-size: 13px">
      Chưa có bản ghi kinh nghiệm nào. Hãy xác nhận ít nhất 1 ảnh <code>VERIFIED</code> để hệ thống tự học.
    </div>

    <div v-else class="table-wrap">
      <table class="data-table">
        <thead>
          <tr>
            <th>Risk Bucket</th>
            <th>Action</th>
            <th>Lượt thử (n)</th>
            <th>Cải thiện (k)</th>
            <th>Tỷ lệ hữu ích</th>
            <th>Avg ΔF1</th>
            <th>FP Rate</th>
            <th>Avg Cost</th>
            <th>Nguồn dữ liệu</th>
          </tr>
        </thead>
        <tbody>
          <tr
            v-for="row in stats"
            :key="`${row.risk_bucket}-${row.action}`"
            :data-testid="`memory-row-${row.risk_bucket}-${row.action}`"
          >
            <td>
              <span class="badge" :class="`badge-risk-${row.risk_bucket}`">{{ row.risk_bucket }}</span>
            </td>
            <td>
              <code class="mono">{{ row.action }}</code>
            </td>
            <td class="mono">{{ row.n }}</td>
            <td class="mono">{{ row.k }}</td>
            <td class="mono">{{ formatSuccessRate(row) }}</td>
            <td class="mono" style="color: var(--ok)">
              {{ row.delta_f1 >= 0 ? `+${(row.delta_f1 * 100).toFixed(1)}%` : `${(row.delta_f1 * 100).toFixed(1)}%` }}
            </td>
            <td class="mono">{{ (row.fp_rate * 100).toFixed(1) }}%</td>
            <td class="mono">{{ row.avg_cost_ms }} ms</td>
            <td>
              <span
                class="badge"
                :class="
                  row.source === 'observed'
                    ? 'badge-verified'
                    : row.source === 'val_calibration'
                      ? 'badge-info'
                      : 'badge-neutral'
                "
              >
                {{
                  row.source === 'observed'
                    ? 'observed (VERIFIED)'
                    : row.source === 'val_calibration'
                      ? 'val_calibration'
                      : 'cold_prior'
                }}
              </span>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  </section>
</template>

