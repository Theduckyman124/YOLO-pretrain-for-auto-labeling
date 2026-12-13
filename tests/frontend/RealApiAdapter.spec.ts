import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { apiClient, setMockMode } from '@/api/client'
import { ApiClientError } from '@/api/http'

function mockJsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  })
}

describe('Real FastAPI Adapter (contracts/api_contract.md 1-to-1 verification)', () => {
  beforeEach(() => {
    setMockMode(false)
  })

  afterEach(() => {
    vi.restoreAllMocks()
    setMockMode(true)
  })

  it('maps GET /health and GET /class-map/default accurately', async () => {
    const fetchSpy = vi
      .spyOn(globalThis, 'fetch')
      .mockResolvedValueOnce(
        mockJsonResponse({
          status: 'ok',
          database: 'connected',
          database_detail: null,
          timestamp: '2026-12-06T12:00:00Z',
        }),
      )
      .mockResolvedValueOnce(
        mockJsonResponse({
          '0': 'bike',
          '1': 'bus',
          '2': 'car',
          '3': 'motor',
          '4': 'person',
          '5': 'rider',
          '6': 'traffic light',
          '7': 'traffic sign',
          '8': 'train',
          '9': 'truck',
        }),
      )

    const health = await apiClient.getHealth()
    expect(health.status).toBe('ok')
    expect(health.db).toBe('connected')

    const classMap = await apiClient.getDefaultClassMap()
    expect(classMap['0']).toBe('bike')
    expect(classMap['4']).toBe('person')
    expect(fetchSpy).toHaveBeenCalledTimes(2)
  })

  it('executes 2-step uploadDataset (POST /datasets JSON + POST /datasets/{id}/upload FormData)', async () => {
    const dsId = '11111111-1111-4111-8111-111111111111'
    const fetchSpy = vi
      .spyOn(globalThis, 'fetch')
      .mockResolvedValueOnce(
        mockJsonResponse(
          {
            id: dsId,
            name: 'bdd100k_live',
            description: null,
            split: 'train',
            class_map: { '0': 'bike', '2': 'car' },
            storage_path: null,
            total_files: 0,
            valid_images: 0,
            corrupt_files: 0,
            duplicate_files: 0,
            validation_report: {},
            created_at: '2026-12-06T12:00:00Z',
            updated_at: '2026-12-06T12:00:00Z',
          },
          201,
        ),
      )
      .mockResolvedValueOnce(
        mockJsonResponse(
          {
            dataset_id: dsId,
            uploaded_files: 3,
            valid_images_added: 1,
            corrupt_files_added: 1,
            duplicate_files_skipped: 1,
            dataset_totals: {
              total_files: 3,
              valid_images: 1,
              corrupt_files: 1,
              duplicate_files: 1,
            },
            corrupt_details: [{ filename: 'bad.txt', reason: 'unsupported_extension: .txt' }],
            duplicate_details: [{ filename: 'dup.jpg', sha256: 'abc123' }],
          },
          201,
        ),
      )

    const ds = await apiClient.uploadDataset({
      name: 'bdd100k_live',
      split: 'train',
      class_map: { '0': 'bike', '2': 'car' },
      files: [new File(['img'], 'cam01.jpg', { type: 'image/jpeg' })],
    })

    expect(fetchSpy).toHaveBeenCalledTimes(2)
    expect(String(fetchSpy.mock.calls[0][0])).toContain('/datasets')
    expect(String(fetchSpy.mock.calls[1][0])).toContain(`/datasets/${dsId}/upload`)
    expect(fetchSpy.mock.calls[1][1]?.body).toBeInstanceOf(FormData)

    expect(ds.id).toBe(dsId)
    expect(ds.valid_image_count).toBe(1)
    expect(ds.corrupt_count).toBe(1)
    expect(ds.duplicate_count).toBe(1)
    expect(ds.invalid_files).toHaveLength(2)
    expect(ds.invalid_files[0].category).toBe('unsupported_format')
    expect(ds.invalid_files[1].category).toBe('duplicate_sha256')
  })

  it('splits large file uploads into chunks of <= 10 files to avoid proxy/browser timeouts', async () => {
    const dsId = '11111111-1111-4111-8111-111111111112'
    const files = Array.from({ length: 25 }, (_, i) =>
      new File(['img'], `frame_${i}.jpg`, { type: 'image/jpeg' }),
    )
    const fetchSpy = vi
      .spyOn(globalThis, 'fetch')
      .mockResolvedValueOnce(
        mockJsonResponse(
          {
            id: dsId,
            name: 'chunked_batch',
            description: null,
            split: 'train',
            class_map: { '2': 'car' },
            storage_path: null,
            total_files: 0,
            valid_images: 0,
            corrupt_files: 0,
            duplicate_files: 0,
            validation_report: {},
            created_at: '2026-12-13T09:00:00Z',
            updated_at: '2026-12-13T09:00:00Z',
          },
          201,
        ),
      )
      .mockResolvedValueOnce(
        mockJsonResponse(
          {
            dataset_id: dsId,
            uploaded_files: 10,
            valid_images_added: 10,
            corrupt_files_added: 0,
            duplicate_files_skipped: 0,
            dataset_totals: { total_files: 10, valid_images: 10, corrupt_files: 0, duplicate_files: 0 },
            corrupt_details: [],
            duplicate_details: [],
          },
          201,
        ),
      )
      .mockResolvedValueOnce(
        mockJsonResponse(
          {
            dataset_id: dsId,
            uploaded_files: 10,
            valid_images_added: 9,
            corrupt_files_added: 1,
            duplicate_files_skipped: 0,
            dataset_totals: { total_files: 20, valid_images: 19, corrupt_files: 1, duplicate_files: 0 },
            corrupt_details: [{ filename: 'frame_15.jpg', reason: 'corrupt_image' }],
            duplicate_details: [],
          },
          201,
        ),
      )
      .mockResolvedValueOnce(
        mockJsonResponse(
          {
            dataset_id: dsId,
            uploaded_files: 5,
            valid_images_added: 5,
            corrupt_files_added: 0,
            duplicate_files_skipped: 0,
            dataset_totals: { total_files: 25, valid_images: 24, corrupt_files: 1, duplicate_files: 0 },
            corrupt_details: [],
            duplicate_details: [],
          },
          201,
        ),
      )

    const ds = await apiClient.uploadDataset({
      name: 'chunked_batch',
      split: 'train',
      class_map: { '2': 'car' },
      files,
    })

    // 1 POST /datasets + 3 chunked POST /datasets/{id}/upload (10 + 10 + 5)
    expect(fetchSpy).toHaveBeenCalledTimes(4)
    expect(ds.valid_image_count).toBe(24)
    expect(ds.corrupt_count).toBe(1)
    expect(ds.invalid_files).toHaveLength(1)
  })

  it('fetches job item errors from /jobs/{id}/items?state=FAILED and assembles /images/{id} + /annotations', async () => {
    const jobId = '22222222-2222-4222-8222-222222222222'
    const imgId = '33333333-3333-4333-8333-333333333333'
    const dsId = '11111111-1111-4111-8111-111111111111'

    vi.spyOn(globalThis, 'fetch')
      .mockResolvedValueOnce(
        mockJsonResponse({
          id: jobId,
          dataset_id: dsId,
          status: 'COMPLETED_WITH_ERRORS',
          max_actions: 1,
          budget_ms: 5000,
          audit_seed: 42,
          audit_ratio: 0.05,
          model_version: 'best-mvp:d39aa60491ec',
          total_count: 2,
          processed_count: 1,
          failed_count: 1,
          elapsed_ms: 4200,
          progress_pct: 100.0,
          error_message: null,
          created_at: '2026-12-06T12:00:00Z',
          updated_at: '2026-12-06T12:00:05Z',
        }),
      )
      .mockResolvedValueOnce(
        mockJsonResponse([
          {
            id: 'item-1',
            job_id: jobId,
            image_id: imgId,
            state: 'FAILED',
            actions_used: 0,
            budget_used_ms: 120,
            retry_count: 0,
            error_message: 'Corrupted JPEG stream',
          },
        ]),
      )
      .mockResolvedValueOnce(
        mockJsonResponse({
          id: imgId,
          dataset_id: dsId,
          external_image_id: 1,
          filename: 'bdd_0001.jpg',
          width: 1280,
          height: 720,
          sha256: 'deadbeef',
          split: 'train',
          is_valid: true,
          status: 'PROVISIONAL',
          risk_bucket: 'SMALL_DENSE',
          risk_reasons: ['small_objects_detected'],
          audit_selected: false,
          created_at: '2026-12-06T12:00:00Z',
          updated_at: '2026-12-06T12:00:05Z',
        }),
      )
      .mockResolvedValueOnce(
        mockJsonResponse([
          {
            id: 'ver-0',
            image_id: imgId,
            job_id: jobId,
            parent_version_id: null,
            version_number: 0,
            version_tag: 'v0',
            status: 'PROVISIONAL',
            source: 'yolo_baseline',
            model_version: 'best-mvp:d39aa60491ec',
            is_baseline: true,
            diff_summary: {},
            created_at: '2026-12-06T12:00:03Z',
            boxes: [
              {
                id: 'box-1',
                version_id: 'ver-0',
                class_id: 2,
                class_name: 'car',
                x1: 386.5,
                y1: 433.2,
                x2: 548.6,
                y2: 575.6,
                confidence: 0.86,
                provenance: 'yolo_baseline',
                diff_status: null,
                attributes: {},
              },
            ],
          },
        ]),
      )

    const job = await apiClient.getJob(jobId)
    expect(job.status).toBe('COMPLETED_WITH_ERRORS')
    expect(job.item_errors).toHaveLength(1)
    expect(job.item_errors[0].message).toBe('Corrupted JPEG stream')

    const ann = await apiClient.getImageAnnotations(imgId)
    expect(ann.image.file_name).toBe('bdd_0001.jpg')
    expect(ann.image.image_url).toBe(`http://localhost:8000/images/${imgId}/file`)
    expect(ann.versions).toHaveLength(1)
    expect(ann.versions[0].is_immutable).toBe(true)
    expect(ann.versions[0].label_status).toBe('PROVISIONAL')
    expect(ann.versions[0].boxes[0].class_name).toBe('car')
  })

  it('maps POST /images/{id}/reviews, POST /import-review, GET /memory, GET /metrics, and ErrorEnvelope', async () => {
    const dsId = '11111111-1111-4111-8111-111111111111'
    const imgId = '33333333-3333-4333-8333-333333333333'
    const reviewId = '44444444-4444-4444-8444-444444444444'

    vi.spyOn(globalThis, 'fetch')
      .mockResolvedValueOnce(
        mockJsonResponse(
          {
            id: 'rev-row-1',
            review_id: reviewId,
            dataset_id: dsId,
            image_id: imgId,
            base_version_id: 'ver-0',
            result_version_id: 'ver-1',
            source: 'web_ui',
            reviewer: 'qa',
            complete: true,
            added_boxes: 1,
            modified_boxes: 0,
            removed_boxes: 0,
            edit_rate: 0.25,
            delta_f1: 0.05,
            new_fp_rate: 0.0,
            memory_updated: true,
            memory_skip_reason: null,
            idempotent_replay: false,
            created_at: '2026-12-06T12:01:00Z',
          },
          201,
        ),
      )
      .mockResolvedValueOnce(
        mockJsonResponse({
          dataset_id: dsId,
          import_batch_key: 'batch-001',
          matched_images: 2,
          verified_created: 2,
          idempotent_replays: 0,
          memory_updates: 2,
          error_count: 0,
          errors: [],
          reviews: [
            { image_id: imgId, edit_rate: 0.2, memory_updated: true, idempotent_replay: false },
          ],
        }),
      )
      .mockResolvedValueOnce(
        mockJsonResponse([
          {
            id: 'mem-1',
            risk_bucket: 'SMALL_DENSE',
            action: 'SAHI',
            n: 5,
            k: 4,
            delta_f1: 0.09,
            fp_rate: 0.06,
            avg_cost_ms: 1412.4,
            stat_source: 'observed',
          },
        ]),
      )
      .mockResolvedValueOnce(
        mockJsonResponse({
          dataset_id: dsId,
          split: 'train',
          valid_images: 10,
          corrupt_files: 0,
          duplicate_files: 0,
          audit_selected_count: 1,
          status_counts: { PROVISIONAL: 8, VERIFIED: 2 },
          risk_bucket_counts: { SMALL_DENSE: 4, LOW_RISK: 6 },
          verified_reviews_count: 2,
          avg_edit_rate: 0.25,
          box_edits_summary: { added: 2, modified: 1, removed: 0 },
          avg_latency_ms: 710.6,
          ground_truth_status: 'no_ground_truth',
          benchmarks: [],
        }),
      )
      .mockResolvedValueOnce(
        mockJsonResponse(
          {
            error_code: 'HTTP_404',
            message: 'Dataset not found',
            details: {},
          },
          404,
        ),
      )

    const rev = await apiClient.submitReview(imgId, {
      review_id: reviewId,
      base_version_id: 'ver-0',
      complete: true,
      source: 'web_ui',
      reviewer: 'qa',
      boxes: [
        {
          id: 'b1',
          x1: 10,
          y1: 20,
          x2: 100,
          y2: 200,
          class_id: 2,
          class_name: 'car',
          confidence: null,
          provenance: 'human',
        },
      ],
    })
    expect(rev.label_status).toBe('VERIFIED')
    expect(rev.memory_updated).toBe(true)

    const imp = await apiClient.importCvatReview(
      dsId,
      new File(['{}'], 'cvat.json', { type: 'application/json' }),
      'batch-001',
    )
    expect(imp.verified_versions_created).toBe(2)
    expect(imp.correction_rate).toBe(0.2)
    expect(imp.memory_updated).toBe(true)

    const mem = await apiClient.getMemoryStats()
    expect(mem[0].source).toBe('observed')
    expect(mem[0].avg_cost_ms).toBe(1412)

    const metrics = await apiClient.getDatasetMetrics(dsId)
    expect(metrics.has_ground_truth).toBe(false)
    expect(metrics.verified_images).toBe(2)
    expect(metrics.correction_rate).toBe(0.25)
    expect(metrics.avg_latency_ms).toBe(711)

    await expect(apiClient.getDatasetMetrics('missing')).rejects.toThrowError(ApiClientError)
  })

  it('maps GET /datasets/{id}, GET /jobs/{id}/items, POST /images/{id}/annotations, and GET/POST /benchmarks', async () => {
    const dsId = '11111111-1111-4111-8111-111111111111'
    const jobId = '22222222-2222-4222-8222-222222222222'
    const imgId = '33333333-3333-4333-8333-333333333333'

    vi.spyOn(globalThis, 'fetch')
      .mockResolvedValueOnce(
        mockJsonResponse({
          id: dsId,
          name: 'bdd_single',
          description: null,
          split: 'val',
          class_map: { '2': 'car' },
          storage_path: null,
          total_files: 5,
          valid_images: 5,
          corrupt_files: 0,
          duplicate_files: 0,
          validation_report: {},
          created_at: '2026-12-06T12:00:00Z',
          updated_at: '2026-12-06T12:00:00Z',
        }),
      )
      .mockResolvedValueOnce(
        mockJsonResponse([
          {
            id: 'ji-1',
            job_id: jobId,
            image_id: imgId,
            state: 'PROVISIONAL',
            actions_used: 1,
            budget_used_ms: 950,
            retry_count: 0,
            error_message: null,
            updated_at: '2026-12-06T12:01:00Z',
          },
        ]),
      )
      .mockResolvedValueOnce(
        mockJsonResponse(
          {
            id: 'ver-new',
            image_id: imgId,
            job_id: jobId,
            parent_version_id: null,
            version_number: 0,
            version_tag: 'v0',
            status: 'PROVISIONAL',
            source: 'yolo_baseline',
            model_version: 'best-mvp.pt',
            is_baseline: true,
            diff_summary: {},
            created_at: '2026-12-06T12:01:00Z',
            boxes: [],
          },
          201,
        ),
      )
      .mockResolvedValueOnce(
        mockJsonResponse(
          {
            id: 'bench-1',
            dataset_id: dsId,
            job_id: null,
            name: 'Val Pilot v1',
            method: 'pilot_v1',
            split: 'val',
            model_version: 'best-mvp.pt',
            checkpoint_path: null,
            image_count: 50,
            precision: 0.87,
            recall: 0.82,
            f1: 0.844,
            delta_f1: 0.055,
            new_fp_rate: 0.03,
            edit_rate: 0.18,
            avg_latency_ms: 540,
            unavailable_tools: ['DINO'],
            details: {},
            created_at: '2026-12-06T14:00:00Z',
          },
          201,
        ),
      )
      .mockResolvedValueOnce(
        mockJsonResponse([
          {
            id: 'bench-1',
            dataset_id: dsId,
            job_id: null,
            name: 'Val Pilot v1',
            method: 'pilot_v1',
            split: 'val',
            model_version: 'best-mvp.pt',
            checkpoint_path: null,
            image_count: 50,
            precision: 0.87,
            recall: 0.82,
            f1: 0.844,
            delta_f1: 0.055,
            new_fp_rate: 0.03,
            edit_rate: 0.18,
            avg_latency_ms: 540,
            unavailable_tools: ['DINO'],
            details: {},
            created_at: '2026-12-06T14:00:00Z',
          },
        ]),
      )

    const singleDs = await apiClient.getDataset(dsId)
    expect(singleDs.name).toBe('bdd_single')
    expect(singleDs.valid_image_count).toBe(5)

    const items = await apiClient.listJobItems(jobId)
    expect(items).toHaveLength(1)
    expect(items[0].state).toBe('PROVISIONAL')

    const createdVer = await apiClient.createAnnotationVersion(imgId, {
      job_id: jobId,
      is_baseline: true,
      boxes: [],
    })
    expect(createdVer.version_tag).toBe('v0')

    const createdBench = await apiClient.createBenchmark({
      dataset_id: dsId,
      name: 'Val Pilot v1',
      method: 'pilot_v1',
      split: 'val',
      model_version: 'best-mvp.pt',
      image_count: 50,
      precision: 0.87,
      recall: 0.82,
      f1: 0.844,
      unavailable_tools: ['DINO'],
    })
    expect(createdBench.id).toBe('bench-1')
    expect(createdBench.precision).toBe(0.87)

    const listed = await apiClient.listBenchmarks(dsId)
    expect(listed).toHaveLength(1)
    expect(listed[0].unavailable_tools).toEqual(['DINO'])
  })

  it('calls GET /export/cvat-labels, GET /export/classes, GET /export/cvat-bundle, and quality_status filter on /export/coco', async () => {
    const dsId = '11111111-1111-4111-8111-111111111111'
    const fetchSpy = vi
      .spyOn(globalThis, 'fetch')
      .mockResolvedValueOnce(
        mockJsonResponse({
          info: { description: 'M24', version: '1.2', date_created: '2026-12-10', dataset_id: dsId, scope: 'provisional' },
          images: [],
          categories: [{ id: 1, name: 'bike' }],
          annotations: [],
        }),
      )
      .mockResolvedValueOnce(
        mockJsonResponse([
          { name: 'bike', color: '#e6194b', type: 'rectangle', attributes: [] },
          { name: 'car', color: '#4363d8', type: 'rectangle', attributes: [] },
        ]),
      )
      .mockResolvedValueOnce(
        new Response('bike\ncar\n', {
          status: 200,
          headers: {
            'Content-Type': 'text/plain; charset=utf-8',
            'Content-Disposition': 'attachment; filename="m24_demo_classes.txt"',
          },
        }),
      )
      .mockResolvedValueOnce(
        new Response(new Uint8Array([80, 75, 3, 4]), {
          status: 200,
          headers: {
            'Content-Type': 'application/zip',
            'Content-Disposition': 'attachment; filename="m24_demo_provisional_needs_review_cvat.zip"',
          },
        }),
      )

    const coco = await apiClient.exportCoco(dsId, 'provisional', 'NEEDS_REVIEW')
    expect(coco.categories[0].id).toBe(1)

    const labels = await apiClient.exportCvatLabels(dsId)
    expect(labels).toHaveLength(2)
    expect(labels[0].name).toBe('bike')

    const classesFile = await apiClient.exportClasses(dsId, 'txt')
    expect(classesFile.filename).toBe('m24_demo_classes.txt')
    expect(classesFile.contentType).toContain('text/plain')

    const bundleFile = await apiClient.exportCvatBundle(dsId, 'provisional', 'NEEDS_REVIEW')
    expect(bundleFile.filename).toBe('m24_demo_provisional_needs_review_cvat.zip')
    expect(bundleFile.contentType).toBe('application/zip')

    expect(fetchSpy).toHaveBeenCalledTimes(4)
    expect(String(fetchSpy.mock.calls[0][0])).toContain(
      `/datasets/${dsId}/export/coco?scope=provisional&quality_status=NEEDS_REVIEW`,
    )
    expect(String(fetchSpy.mock.calls[1][0])).toContain(`/datasets/${dsId}/export/cvat-labels`)
    expect(String(fetchSpy.mock.calls[2][0])).toContain(
      `/datasets/${dsId}/export/classes?format=txt&download=true`,
    )
    expect(String(fetchSpy.mock.calls[3][0])).toContain(
      `/datasets/${dsId}/export/cvat-bundle?scope=provisional&quality_status=NEEDS_REVIEW`,
    )
  })
})

