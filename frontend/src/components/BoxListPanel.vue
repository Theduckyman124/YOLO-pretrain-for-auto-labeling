<script setup lang="ts">
import type { AnnotationVersion, BoxXYXY, CriticReport } from '@/types/api'
import { formatConfidence } from '@/utils/geometry'

defineProps<{
  critic: CriticReport
  auditSelected: boolean
  activeVersion: AnnotationVersion | null
  selectedBoxId: string | null
}>()

const emit = defineEmits<{
  (e: 'select-box', boxId: string): void
}>()

function diffBadgeClass(box: BoxXYXY): string {
  switch (box.diff_status) {
    case 'added':
      return 'badge-verified'
    case 'modified':
      return 'badge-provisional'
    case 'removed':
      return 'badge-danger'
    default:
      return 'badge-neutral'
  }
}
</script>

<template>
  <aside class="panel" data-testid="box-list-panel">
    <div class="card critic-card" style="margin-bottom: 14px">
      <div class="card-header" style="margin-bottom: 10px">
        <h3 style="margin: 0">Critic &amp; Risk Bucket</h3>
        <span
          class="badge"
          :class="`badge-risk-${critic.risk_bucket}`"
          data-testid="critic-risk-badge"
        >
          {{ critic.risk_bucket }}
        </span>
      </div>

      <div class="flags-row">
        <span v-if="auditSelected" class="badge badge-provisional">AUDIT SAMPLED (seed)</span>
        <span v-for="flag in critic.flags" :key="flag" class="badge badge-neutral mono">
          {{ flag }}
        </span>
      </div>

      <ul v-if="critic.reasons.length > 0" class="reason-list">
        <li v-for="reason in critic.reasons" :key="reason">{{ reason }}</li>
      </ul>
    </div>

    <div v-if="activeVersion" class="card" style="margin-bottom: 0">
      <div class="card-header" style="margin-bottom: 10px">
        <div>
          <h3 style="margin: 0">
            Boxes ({{ activeVersion.version_tag }} • {{ activeVersion.boxes.length }})
          </h3>
          <span v-if="activeVersion.model_version" class="mono muted" style="font-size: 11.5px">
            {{ activeVersion.model_version }}
          </span>
        </div>
        <span
          class="badge"
          :class="activeVersion.label_status === 'VERIFIED' ? 'badge-verified' : 'badge-provisional'"
          data-testid="active-version-status"
        >
          {{ activeVersion.label_status }}
        </span>
      </div>

      <div v-if="activeVersion.diff_summary" class="diff-summary" data-testid="diff-summary">
        <span class="muted">So với <code>{{ activeVersion.diff_summary.base_version_tag }}</code>:</span>
        <span class="badge badge-verified">+{{ activeVersion.diff_summary.added }} added</span>
        <span class="badge badge-provisional">~{{ activeVersion.diff_summary.modified }} modified</span>
        <span class="badge badge-neutral">={{ activeVersion.diff_summary.kept }} kept</span>
        <span class="badge badge-danger">-{{ activeVersion.diff_summary.removed }} removed</span>
      </div>

      <div v-if="activeVersion.boxes.length === 0" class="muted" style="padding: 8px 0">
        Ảnh trống (0 bounding box).
      </div>

      <div v-else class="table-wrap">
        <table class="data-table">
          <thead>
            <tr>
              <th>Lớp</th>
              <th>Conf</th>
              <th>Nguồn</th>
              <th>xyxy</th>
              <th>Diff</th>
            </tr>
          </thead>
          <tbody>
            <tr
              v-for="box in activeVersion.boxes"
              :key="box.id"
              :class="{ selected: selectedBoxId === box.id }"
              style="cursor: pointer"
              @click="emit('select-box', box.id)"
            >
              <td>
                <strong>{{ box.class_name }}</strong>
                <span class="muted" style="font-size: 11px"> #{{ box.class_id }}</span>
              </td>
              <td class="mono">{{ formatConfidence(box.confidence) }}</td>
              <td class="mono" style="font-size: 11.5px">{{ box.provenance }}</td>
              <td class="mono" style="font-size: 11.5px">
                [{{ box.x1 }}, {{ box.y1 }}, {{ box.x2 }}, {{ box.y2 }}]
              </td>
              <td>
                <span class="badge" :class="diffBadgeClass(box)">
                  {{ box.diff_status ?? 'kept' }}
                </span>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </aside>
</template>

<style scoped>
.critic-card {
  background: linear-gradient(180deg, #ffffff 0%, #fafbff 100%);
}

.flags-row {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.reason-list {
  margin: 10px 0 0;
  padding-left: 18px;
  font-size: 12.5px;
  color: var(--text-secondary);
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.diff-summary {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
  padding: 8px 10px;
  background: var(--bg-subtle);
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  margin-bottom: 12px;
  font-size: 12px;
}

tr.selected {
  background: var(--primary-soft) !important;
}
</style>
