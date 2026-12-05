import { ref } from 'vue'
import type {
  ActionEvent,
  CocoDatasetJson,
  CocoExportScope,
  CreateJobPayload,
  CvatImportResult,
  Dataset,
  DatasetUploadPayload,
  HealthResponse,
  ImageAnnotationsResponse,
  ImageItem,
  Job,
  MemoryStat,
  MetricsSummary,
  ReviewEventResponse,
  ReviewSubmitPayload,
} from '@/types/api'
import { getApiBaseUrl, requestJson } from '@/api/http'
import { mockApiClient } from '@/mocks/mockClient'

export interface M24ApiClient {
  getHealth(): Promise<HealthResponse>
  listDatasets(): Promise<Dataset[]>
  uploadDataset(payload: DatasetUploadPayload): Promise<Dataset>
  listJobs(): Promise<Job[]>
  createJob(payload: CreateJobPayload): Promise<Job>
  getJob(jobId: string): Promise<Job>
  cancelJob(jobId: string): Promise<Job>
  retryJob(jobId: string): Promise<Job>
  listDatasetImages(datasetId: string): Promise<ImageItem[]>
  getImageAnnotations(imageId: string): Promise<ImageAnnotationsResponse>
  getImageTrace(imageId: string): Promise<ActionEvent[]>
  listActionEvents(datasetId: string): Promise<ActionEvent[]>
  listReviewQueue(datasetId: string): Promise<ImageItem[]>
  submitReview(imageId: string, payload: ReviewSubmitPayload): Promise<ReviewEventResponse>
  exportCoco(datasetId: string, scope: CocoExportScope): Promise<CocoDatasetJson>
  importCvatReview(
    datasetId: string,
    file: File,
    reviewBatchId: string,
  ): Promise<CvatImportResult>
  getMemoryStats(): Promise<MemoryStat[]>
  getDatasetMetrics(datasetId: string): Promise<MetricsSummary>
}

function parseInitialMockFlag(): boolean {
  const raw = (import.meta.env.VITE_USE_MOCK as string | undefined) ?? 'true'
  return raw.trim().toLowerCase() !== 'false'
}

/**
 * Reactive toggle allowing D1 local dev in MOCK MODE and quick switch to REAL FastAPI at IC1/IC2.
 * At IC2 (A2-05), .env.example default switches to VITE_USE_MOCK=false.
 */
export const isMockMode = ref<boolean>(parseInitialMockFlag())

export function setMockMode(enabled: boolean): void {
  isMockMode.value = enabled
}

const realApiClient: M24ApiClient = {
  getHealth: () => requestJson<HealthResponse>('/health'),

  listDatasets: () => requestJson<Dataset[]>('/datasets'),

  uploadDataset: (payload: DatasetUploadPayload) => {
    const form = new FormData()
    form.append('name', payload.name)
    form.append('split', payload.split)
    if (payload.class_map) {
      form.append('class_map', JSON.stringify(payload.class_map))
    }
    for (const file of payload.files) {
      form.append('files', file, file.name)
    }
    return requestJson<Dataset>('/datasets', { method: 'POST', body: form }, 60000)
  },

  listJobs: () => requestJson<Job[]>('/jobs'),

  createJob: (payload: CreateJobPayload) =>
    requestJson<Job>('/jobs', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  getJob: (jobId: string) => requestJson<Job>(`/jobs/${encodeURIComponent(jobId)}`),

  cancelJob: (jobId: string) =>
    requestJson<Job>(`/jobs/${encodeURIComponent(jobId)}/cancel`, { method: 'POST' }),

  retryJob: (jobId: string) =>
    requestJson<Job>(`/jobs/${encodeURIComponent(jobId)}/retry`, { method: 'POST' }),

  listDatasetImages: (datasetId: string) =>
    requestJson<ImageItem[]>(`/datasets/${encodeURIComponent(datasetId)}/images`).then((items) =>
      items.map((item) => ({
        ...item,
        image_url:
          item.image_url.startsWith('http') || item.image_url.startsWith('data:')
            ? item.image_url
            : `${getApiBaseUrl()}${item.image_url.startsWith('/') ? '' : '/'}${item.image_url}`,
      })),
    ),

  getImageAnnotations: (imageId: string) =>
    requestJson<ImageAnnotationsResponse>(`/images/${encodeURIComponent(imageId)}/annotations`),

  getImageTrace: (imageId: string) =>
    requestJson<ActionEvent[]>(`/images/${encodeURIComponent(imageId)}/trace`),

  listActionEvents: (datasetId: string) =>
    requestJson<ActionEvent[]>(`/datasets/${encodeURIComponent(datasetId)}/trace`),

  listReviewQueue: (datasetId: string) =>
    requestJson<ImageItem[]>(`/datasets/${encodeURIComponent(datasetId)}/review-queue`),

  submitReview: (imageId: string, payload: ReviewSubmitPayload) =>
    requestJson<ReviewEventResponse>(`/images/${encodeURIComponent(imageId)}/reviews`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  exportCoco: (datasetId: string, scope: CocoExportScope) =>
    requestJson<CocoDatasetJson>(
      `/datasets/${encodeURIComponent(datasetId)}/export/coco?scope=${encodeURIComponent(scope)}`,
    ),

  importCvatReview: (datasetId: string, file: File, reviewBatchId: string) => {
    const form = new FormData()
    form.append('file', file, file.name)
    form.append('review_batch_id', reviewBatchId)
    return requestJson<CvatImportResult>(
      `/datasets/${encodeURIComponent(datasetId)}/import-review`,
      { method: 'POST', body: form },
      60000,
    )
  },

  getMemoryStats: () => requestJson<MemoryStat[]>('/memory'),

  getDatasetMetrics: (datasetId: string) =>
    requestJson<MetricsSummary>(`/datasets/${encodeURIComponent(datasetId)}/metrics`),
}

export const apiClient: M24ApiClient = {
  getHealth: () => (isMockMode.value ? mockApiClient.getHealth() : realApiClient.getHealth()),
  listDatasets: () =>
    isMockMode.value ? mockApiClient.listDatasets() : realApiClient.listDatasets(),
  uploadDataset: (payload) =>
    isMockMode.value
      ? mockApiClient.uploadDataset(payload)
      : realApiClient.uploadDataset(payload),
  listJobs: () => (isMockMode.value ? mockApiClient.listJobs() : realApiClient.listJobs()),
  createJob: (payload) =>
    isMockMode.value ? mockApiClient.createJob(payload) : realApiClient.createJob(payload),
  getJob: (jobId) => (isMockMode.value ? mockApiClient.getJob(jobId) : realApiClient.getJob(jobId)),
  cancelJob: (jobId) =>
    isMockMode.value ? mockApiClient.cancelJob(jobId) : realApiClient.cancelJob(jobId),
  retryJob: (jobId) =>
    isMockMode.value ? mockApiClient.retryJob(jobId) : realApiClient.retryJob(jobId),
  listDatasetImages: (datasetId) =>
    isMockMode.value
      ? mockApiClient.listDatasetImages(datasetId)
      : realApiClient.listDatasetImages(datasetId),
  getImageAnnotations: (imageId) =>
    isMockMode.value
      ? mockApiClient.getImageAnnotations(imageId)
      : realApiClient.getImageAnnotations(imageId),
  getImageTrace: (imageId) =>
    isMockMode.value
      ? mockApiClient.getImageTrace(imageId)
      : realApiClient.getImageTrace(imageId),
  listActionEvents: (datasetId) =>
    isMockMode.value
      ? mockApiClient.listActionEvents(datasetId)
      : realApiClient.listActionEvents(datasetId),
  listReviewQueue: (datasetId) =>
    isMockMode.value
      ? mockApiClient.listReviewQueue(datasetId)
      : realApiClient.listReviewQueue(datasetId),
  submitReview: (imageId, payload) =>
    isMockMode.value
      ? mockApiClient.submitReview(imageId, payload)
      : realApiClient.submitReview(imageId, payload),
  exportCoco: (datasetId, scope) =>
    isMockMode.value
      ? mockApiClient.exportCoco(datasetId, scope)
      : realApiClient.exportCoco(datasetId, scope),
  importCvatReview: (datasetId, file, reviewBatchId) =>
    isMockMode.value
      ? mockApiClient.importCvatReview(datasetId, file, reviewBatchId)
      : realApiClient.importCvatReview(datasetId, file, reviewBatchId),
  getMemoryStats: () =>
    isMockMode.value ? mockApiClient.getMemoryStats() : realApiClient.getMemoryStats(),
  getDatasetMetrics: (datasetId) =>
    isMockMode.value
      ? mockApiClient.getDatasetMetrics(datasetId)
      : realApiClient.getDatasetMetrics(datasetId),
}
