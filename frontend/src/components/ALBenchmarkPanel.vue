<script setup lang="ts">
import { computed } from 'vue'
import type { ALBenchmarkMethodRow, ALBenchmarksResponse } from '@/types/activeLearning'

const props = defineProps<{
  benchmarks: ALBenchmarksResponse | null
  loading: boolean
}>()

interface ParsedReport {
  id: string
  name: string
  split: string
  budgetB: number | string
  poolSize: number | string
  isFixture: boolean
  notes: string
  createdAt: string
  methods: ALBenchmarkMethodRow[]
}

const parsedReports = computed<ParsedReport[]>(() => {
  if (!props.benchmarks || !Array.isArray(props.benchmarks.reports)) return []
  return props.benchmarks.reports.map((rep) => {
    const details = (rep.details ?? {}) as Record<string, unknown>
    const rawMethods = Array.isArray(details.methods)
      ? (details.methods as ALBenchmarkMethodRow[])
      : [
          {
            method: rep.method,
            critic_version: rep.model_version,
            yield_at_b:
              typeof details.yield_at_b === 'number' || details.yield_at_b === 'N/A'
                ? (details.yield_at_b as number | 'N/A')
                : null,
            yield_at_b_std:
              typeof details.yield_at_b_std === 'number' ? details.yield_at_b_std : null,
            recall_at_b:
              typeof details.recall_at_b === 'number' || details.recall_at_b === 'N/A'
                ? (details.recall_at_b as number | 'N/A')
                : null,
            recall_at_b_std:
              typeof details.recall_at_b_std === 'number' ? details.recall_at_b_std : null,
            selected_count:
              typeof details.selected_count === 'number' ? details.selected_count : null,
            errors_found: typeof details.errors_found === 'number' ? details.errors_found : null,
          },
        ]

    return {
      id: rep.id,
      name: rep.name,
      split: rep.split,
      budgetB: (details.budget_b as number | string | undefined) ?? '—',
      poolSize: (details.pool_size as number | string | undefined) ?? rep.image_count,
      isFixture: Boolean(details.is_fixture),
      notes: typeof details.notes === 'string' ? details.notes : '',
      createdAt: rep.created_at,
      methods: rawMethods,
    }
  })
})

function formatScoreWithStd(val: number | 'N/A' | null | undefined, std?: number | null): string {
  if (val === 'N/A' || val === null || val === undefined) return 'N/A'
  const main = `${(val * 100).toFixed(1)}%`
  if (typeof std === 'number' && Number.isFinite(std)) {
    return `${main} ± ${(std * 100).toFixed(1)}%`
  }
  return main
}
</script>

<template>
  <section class="card" data-testid="al-benchmark-panel">
    <div class="card-header">
      <div>
        <h2 style="margin: 0">So sánh Benchmark Offline trên tập <code>test</code> đóng băng (<code>N09</code>)</h2>
        <span class="muted" style="font-size: 12.5px">
          Đánh giá trên cùng pool <code>test</code> frozen, cùng <code>v0</code>, cùng ngân sách
          <code>B</code> và cùng định nghĩa lỗi <code>y</code>: <strong>Random (5 seed, mean ± std)</strong>
          vs <strong>Heuristic + audit</strong> vs <strong>Critic học lại + audit</strong>. Mẫu số 0 ghi <code>N/A</code>.
        </span>
      </div>
      <span
        v-if="benchmarks"
        class="badge"
        :class="benchmarks.status === 'COMPLETED' ? 'badge-verified' : 'badge-provisional'"
        data-testid="al-benchmark-status"
      >
        {{ benchmarks.status }}
      </span>
    </div>

    <div v-if="loading" class="muted" style="padding: 12px 0">Đang tải báo cáo benchmark…</div>

    <div
      v-else-if="!benchmarks || parsedReports.length === 0 || benchmarks.status === 'NOT_TESTED_MISSING_GT'"
      class="missing-gt-box"
      data-testid="al-benchmark-missing-gt"
    >
      <div style="display: flex; align-items: center; gap: 8px; margin-bottom: 6px; flex-wrap: wrap">
        <span class="badge badge-provisional">Chưa kiểm tra</span>
        <strong>Chưa có kết quả Benchmark Active Learning trên tập <code>test</code> GT thật</strong>
      </div>
      <p class="muted" style="margin: 0; font-size: 12.5px">
        {{
          benchmarks?.message ||
            'Cần tập test đóng băng đã xác minh toàn ảnh (GT thật) và chạy script benchmark T14 để hiển thị so sánh yield@B / recall@B. Hệ thống tuyệt đối không tự bịa số liệu.'
        }}
      </p>
    </div>

    <div v-else class="reports-stack">
      <div v-for="rep in parsedReports" :key="rep.id" class="report-block">
        <div class="report-meta">
          <strong>{{ rep.name }}</strong>
          <span class="badge badge-neutral mono">split={{ rep.split }}</span>
          <span class="badge badge-neutral mono">B={{ rep.budgetB }} • pool={{ rep.poolSize }}</span>
          <span v-if="rep.isFixture" class="badge badge-danger">SYNTHETIC FIXTURE</span>
          <span class="mono muted report-time">{{ rep.createdAt }}</span>
        </div>

        <p v-if="rep.notes" class="muted" style="margin: 0 0 8px; font-size: 12px">
          {{ rep.notes }}
        </p>

        <div class="table-wrap">
          <table class="data-table" data-testid="al-benchmark-table">
            <thead>
              <tr>
                <th>Phương pháp</th>
                <th>Critic Version</th>
                <th>Đã chọn (K)</th>
                <th>Ảnh lỗi phát hiện</th>
                <th>yield@B</th>
                <th>recall@B</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="row in rep.methods" :key="`${rep.id}-${row.method}`">
                <td class="mono" style="font-weight: 500">{{ row.method }}</td>
                <td class="mono">{{ row.critic_version ?? '—' }}</td>
                <td class="mono">{{ row.selected_count ?? 'N/A' }}</td>
                <td class="mono">{{ row.errors_found ?? 'N/A' }}</td>
                <td class="mono" style="font-weight: 600">
                  {{ formatScoreWithStd(row.yield_at_b, row.yield_at_b_std) }}
                </td>
                <td class="mono" style="font-weight: 600">
                  {{ formatScoreWithStd(row.recall_at_b, row.recall_at_b_std) }}
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  </section>
</template>

<style scoped>
.missing-gt-box {
  padding: 16px;
  border: 1px dashed var(--warn-border);
  background: var(--warn-bg);
  border-radius: var(--radius-sm);
}

.reports-stack {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.report-block {
  padding: 12px 14px;
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  background: var(--bg);
}

.report-meta {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  margin-bottom: 8px;
}

.report-time {
  font-size: 11px;
  margin-left: auto;
}

@media (max-width: 640px) {
  .report-time {
    margin-left: 0;
    width: 100%;
  }
}
</style>
