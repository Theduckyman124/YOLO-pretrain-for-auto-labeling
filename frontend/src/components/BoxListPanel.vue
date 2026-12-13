<script setup lang="ts">
import { computed } from 'vue'
import type { AnnotationVersion, BoxProvenance, BoxXYXY, CriticReport } from '@/types/api'
import { getClassColor } from '@/utils/classColors'
import { formatConfidence } from '@/utils/geometry'

const props = withDefaults(
  defineProps<{
    critic: CriticReport
    auditSelected: boolean
    activeVersion: AnnotationVersion | null
    selectedBoxId: string | null
    hiddenSources?: BoxProvenance[]
  }>(),
  {
    hiddenSources: () => [],
  },
)

const emit = defineEmits<{
  (e: 'select-box', boxId: string): void
  (e: 'toggle-source', source: BoxProvenance): void
}>()

const SOURCE_ORDER: BoxProvenance[] = ['yolo_baseline', 'sahi', 'dino', 'cvat_import', 'human']

const sourceLayers = computed(() => {
  const boxes = props.activeVersion?.boxes ?? []
  const counts = new Map<BoxProvenance, number>()
  for (const box of boxes) {
    counts.set(box.provenance, (counts.get(box.provenance) ?? 0) + 1)
  }
  return SOURCE_ORDER.filter((src) => (counts.get(src) ?? 0) > 0).map((src) => ({
    source: src,
    count: counts.get(src) ?? 0,
  }))
})

const visibleBoxes = computed<BoxXYXY[]>(() => {
  const boxes = props.activeVersion?.boxes ?? []
  if (props.hiddenSources.length === 0) return boxes
  return boxes.filter((b) => !props.hiddenSources.includes(b.provenance))
})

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
    <div class="card" style="margin-bottom: 14px">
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
            Boxes ({{ activeVersion.version_tag }} •
            {{
              hiddenSources.length > 0
                ? `${visibleBoxes.length}/${activeVersion.boxes.length}`
                : activeVersion.boxes.length
            }})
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

      <div v-if="sourceLayers.length > 0" class="layer-toggles" data-testid="source-layer-toggles">
        <span class="layer-label">Nguồn</span>
        <label
          v-for="layer in sourceLayers"
          :key="layer.source"
          class="layer-chip"
          :class="{ off: hiddenSources.includes(layer.source) }"
          :data-testid="`layer-toggle-${layer.source}`"
        >
          <input
            type="checkbox"
            :checked="!hiddenSources.includes(layer.source)"
            @change="emit('toggle-source', layer.source)"
          />
          <span class="mono">{{ layer.source }}</span>
          <span class="layer-count mono">{{ layer.count }}</span>
        </label>
      </div>

      <div v-if="activeVersion.boxes.length === 0" class="muted" style="padding: 10px 0">
        Ảnh trống (0 bounding box).
      </div>

      <div v-else-if="visibleBoxes.length === 0" class="muted" style="padding: 10px 0">
        Đang ẩn tất cả nguồn box — tích lại nguồn ở trên để hiển thị.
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
              v-for="box in visibleBoxes"
              :key="box.id"
              :class="{ selected: selectedBoxId === box.id }"
              style="cursor: pointer"
              @click="emit('select-box', selectedBoxId === box.id ? '' : box.id)"
            >
              <td>
                <span class="class-cell">
                  <i class="class-swatch" :style="{ background: getClassColor(box.class_id) }" />
                  <strong>{{ box.class_name }}</strong>
                  <span class="muted" style="font-size: 11px">#{{ box.class_id }}</span>
                </span>
              </td>
              <td class="mono">{{ formatConfidence(box.confidence) }}</td>
              <td class="mono" style="font-size: 11.5px">{{ box.provenance }}</td>
              <td class="mono" style="font-size: 11px; white-space: nowrap">
                [{{ Number(box.x1.toFixed(1)) }}, {{ Number(box.y1.toFixed(1)) }},
                {{ Number(box.x2.toFixed(1)) }}, {{ Number(box.y2.toFixed(1)) }}]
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
.panel {
  min-width: 0;
  max-width: 100%;
}

.flags-row {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.reason-list {
  margin: 12px 0 0;
  padding-left: 18px;
  font-size: 12.5px;
  color: var(--text-secondary);
  display: flex;
  flex-direction: column;
  gap: 5px;
}

.diff-summary {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
  padding: 9px 11px;
  background: var(--surface-muted);
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  margin-bottom: 12px;
  font-size: 12px;
}

tr.selected {
  background: var(--primary-soft) !important;
}

.class-cell {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}

.class-swatch {
  display: inline-block;
  width: 9px;
  height: 9px;
  border-radius: 3px;
  flex-shrink: 0;
}

.layer-toggles {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
  margin-bottom: 10px;
}

.layer-label {
  font-size: 11.5px;
  font-weight: 500;
  color: var(--text-muted);
  margin-right: 2px;
}

.layer-chip {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 3px 8px;
  border-radius: 5px;
  border: 1px solid var(--border-strong);
  background: var(--surface);
  color: var(--text);
  font-size: 11.5px;
  cursor: pointer;
  user-select: none;
  transition: opacity 0.14s ease, background-color 0.14s ease;
}

.layer-chip input {
  margin: 0;
  width: 13px;
  height: 13px;
  accent-color: var(--text);
}

.layer-chip.off {
  opacity: 0.48;
  background: var(--surface-muted);
}

.layer-count {
  font-size: 11px;
  color: var(--text-muted);
}
</style>
