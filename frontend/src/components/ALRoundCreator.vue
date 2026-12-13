<script setup lang="ts">
import { computed, ref } from 'vue'
import type { CriticVersionRead } from '@/types/activeLearning'
import type { Dataset } from '@/types/api'

const props = defineProps<{
  datasets: Dataset[]
  selectedDatasetId: string
  criticVersions: CriticVersionRead[]
  activeCriticVersion: string
  creating: boolean
}>()

const emit = defineEmits<{
  (e: 'update:selectedDatasetId', datasetId: string): void
  (
    e: 'create-round',
    payload: { dataset_id: string; budget_b: number; seed: number; critic_version: string | null },
  ): void
}>()

const budgetB = ref<number>(10)
const seed = ref<number>(42)
const criticOverride = ref<string>('')
const localValidationError = ref<string | null>(null)

const selectedDataset = computed<Dataset | null>(
  () => props.datasets.find((d) => d.id === props.selectedDatasetId) ?? null,
)

const isTestSplit = computed(() => selectedDataset.value?.split === 'test')

function onDatasetChange(event: Event): void {
  const value = (event.target as HTMLSelectElement).value
  emit('update:selectedDatasetId', value)
  localValidationError.value = null
}

function handleSubmit(): void {
  localValidationError.value = null
  if (!props.selectedDatasetId) {
    localValidationError.value = 'Vui lòng chọn batch ảnh trước khi tạo vòng học.'
    return
  }
  if (isTestSplit.value) {
    localValidationError.value =
      'Không được tạo vòng Active Learning trên tập split="test" (chống rò rỉ dữ liệu N06).'
    return
  }
  if (!Number.isFinite(budgetB.value) || budgetB.value < 0 || budgetB.value > 5000) {
    localValidationError.value = 'Ngân sách review B phải là số nguyên trong khoảng 0–5000.'
    return
  }
  if (!Number.isFinite(seed.value)) {
    localValidationError.value = 'Seed phải là số nguyên hợp lệ.'
    return
  }

  emit('create-round', {
    dataset_id: props.selectedDatasetId,
    budget_b: Math.floor(budgetB.value),
    seed: Math.floor(seed.value),
    critic_version: criticOverride.value || null,
  })
}
</script>

<template>
  <section class="card" data-testid="al-round-creator">
    <div class="card-header" style="margin-bottom: 10px">
      <div>
        <h3 style="margin: 0">Tạo vòng Active Learning mới (<code>POST /al/rounds</code>)</h3>
        <span class="muted" style="font-size: 12.5px">
          Chấm điểm xếp hạng cấp ảnh trên <code>v0</code> bất biến và chọn đúng
          <code>min(B, N)</code> ảnh gồm <strong>ưu tiên (top_risk)</strong> +
          <strong>kiểm tra ngẫu nhiên (audit)</strong> theo <code>seed</code>. Không gọi
          <code>SAHI</code>/<code>DINO</code>.
        </span>
      </div>
      <span class="badge badge-info mono" data-testid="active-critic-badge">
        Active Critic: {{ activeCriticVersion }}
      </span>
    </div>

    <div v-if="isTestSplit" class="alert-error" role="alert" data-testid="al-test-split-warning">
      Tập <strong>{{ selectedDataset?.name }}</strong> thuộc <code>split="test"</code>. Hệ thống
      chặn tạo vòng chọn ảnh trên tập <code>test</code> để chống rò rỉ dữ liệu (<code>N06</code>).
    </div>

    <div v-if="localValidationError" class="alert-error" role="alert">
      {{ localValidationError }}
    </div>

    <form class="al-creator-form" @submit.prevent="handleSubmit">
      <div class="field field-al-dataset">
        <label for="al-dataset-select">Batch ảnh (Dataset)</label>
        <select
          id="al-dataset-select"
          :value="selectedDatasetId"
          :disabled="creating"
          data-testid="al-dataset-select"
          @change="onDatasetChange"
        >
          <option v-if="datasets.length === 0" value="">Chưa có batch ảnh nào</option>
          <option v-for="ds in datasets" :key="ds.id" :value="ds.id">
            {{ ds.name }} ({{ ds.valid_image_count }} ảnh • split={{ ds.split }})
          </option>
        </select>
      </div>

      <div class="field field-al-num">
        <label for="al-budget-input">Ngân sách B</label>
        <input
          id="al-budget-input"
          v-model.number="budgetB"
          type="number"
          min="0"
          max="5000"
          step="1"
          :disabled="creating"
          data-testid="al-budget-input"
        />
      </div>

      <div class="field field-al-num">
        <label for="al-seed-input">Audit Seed</label>
        <input
          id="al-seed-input"
          v-model.number="seed"
          type="number"
          step="1"
          :disabled="creating"
          data-testid="al-seed-input"
        />
      </div>

      <div class="field field-al-critic">
        <label for="al-critic-select">Phiên bản Critic</label>
        <select id="al-critic-select" v-model="criticOverride" :disabled="creating">
          <option value="">Mặc định active ({{ activeCriticVersion }})</option>
          <option v-for="cv in criticVersions" :key="cv.version_id" :value="cv.version_id">
            {{ cv.version_id }} ({{ cv.model_type }})
          </option>
        </select>
      </div>

      <button
        type="submit"
        class="btn btn-primary al-create-btn"
        :disabled="creating || !selectedDatasetId || isTestSplit"
        data-testid="create-al-round-btn"
      >
        {{ creating ? 'Đang khởi tạo vòng...' : 'Tạo vòng chọn ảnh (202)' }}
      </button>
    </form>
  </section>
</template>

<style scoped>
.al-creator-form {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  align-items: flex-end;
}

.field-al-dataset {
  flex: 1.3 1 230px;
}

.field-al-num {
  flex: 0 1 125px;
  min-width: 105px;
}

.field-al-critic {
  flex: 1 1 190px;
}

@media (max-width: 640px) {
  .field-al-dataset,
  .field-al-critic {
    flex: 1 1 100%;
  }

  .field-al-num {
    flex: 1 1 calc(50% - 6px);
    min-width: 0;
  }

  .al-create-btn {
    width: 100%;
  }
}
</style>

