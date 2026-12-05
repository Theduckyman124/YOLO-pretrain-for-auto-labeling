import type {
  ActionEvent,
  AnnotationVersion,
  ClassMap,
  Dataset,
  ImageItem,
  Job,
  MemoryStat,
  MetricsSummary,
} from '@/types/api'

/**
 * 10 standard BDD100K detection classes (provisional until contracts/class_map.json is frozen at M0).
 */
export const BDD100K_CLASS_MAP: ClassMap = {
  '0': 'pedestrian',
  '1': 'rider',
  '2': 'car',
  '3': 'truck',
  '4': 'bus',
  '5': 'train',
  '6': 'motorcycle',
  '7': 'bicycle',
  '8': 'traffic light',
  '9': 'traffic sign',
}

/**
 * Generates crisp, stylized 1280x720 BDD100K dashcam road scenes with vehicles,
 * pedestrians, and traffic signals positioned inside mock bounding boxes so the
 * Annotation Inspector looks visually meaningful offline in MOCK MODE.
 */
function buildMockSceneSvg(
  variant: 'dense' | 'night' | 'bus' | 'highway',
  title: string,
): string {
  const palettes = {
    dense: {
      skyTop: '#1d4ed8',
      skyBot: '#93c5fd',
      horizon: '#334155',
      road: '#334155',
      asphalt: '#1e293b',
      badge: '#38bdf8',
      objects: `
        <!-- Car 1 (260,390 -> 520,580) -->
        <g>
          <rect x="272" y="455" width="236" height="92" rx="18" fill="#e2e8f0" stroke="#94a3b8" stroke-width="3"/>
          <path d="M310 455 L345 405 L445 405 L480 455 Z" fill="#cbd5e1" stroke="#94a3b8" stroke-width="3"/>
          <rect x="348" y="416" width="90" height="32" rx="4" fill="#38bdf8" opacity="0.65"/>
          <circle cx="318" cy="548" r="24" fill="#0f172a"/><circle cx="462" cy="548" r="24" fill="#0f172a"/>
          <rect x="280" y="485" width="26" height="14" rx="4" fill="#ef4444"/>
          <rect x="476" y="485" width="26" height="14" rx="4" fill="#ef4444"/>
        </g>
        <!-- Car 2 (672,404 -> 892,556) -->
        <g>
          <rect x="684" y="452" width="196" height="78" rx="14" fill="#3b82f6" stroke="#1d4ed8" stroke-width="3"/>
          <path d="M712 452 L738 414 L824 414 L852 452 Z" fill="#60a5fa"/>
          <circle cx="724" cy="532" r="20" fill="#0f172a"/><circle cx="842" cy="532" r="20" fill="#0f172a"/>
          <rect x="692" y="476" width="20" height="10" rx="3" fill="#fca5a5"/>
          <rect x="850" y="476" width="20" height="10" rx="3" fill="#fca5a5"/>
        </g>
        <!-- Small Pedestrian SAHI (585,372 -> 616,436) -->
        <g>
          <circle cx="600" cy="382" r="7" fill="#fde68a"/>
          <rect x="593" y="390" width="14" height="24" rx="4" fill="#f97316"/>
          <line x1="597" y1="414" x2="594" y2="432" stroke="#1e293b" stroke-width="4"/>
          <line x1="603" y1="414" x2="607" y2="432" stroke="#1e293b" stroke-width="4"/>
        </g>
        <!-- Pedestrian right (930,365 -> 965,435) -->
        <g>
          <circle cx="947" cy="376" r="8" fill="#fde68a"/>
          <rect x="939" y="385" width="16" height="26" rx="4" fill="#ec4899"/>
          <line x1="943" y1="411" x2="940" y2="432" stroke="#0f172a" stroke-width="4"/>
          <line x1="951" y1="411" x2="955" y2="432" stroke="#0f172a" stroke-width="4"/>
        </g>
        <!-- Motorcycle SAHI (1015,395 -> 1072,468) -->
        <g>
          <circle cx="1028" cy="452" r="12" fill="#0f172a" stroke="#64748b" stroke-width="2"/>
          <circle cx="1058" cy="452" r="12" fill="#0f172a" stroke="#64748b" stroke-width="2"/>
          <rect x="1026" y="424" width="34" height="20" rx="5" fill="#14b8a6"/>
          <circle cx="1044" cy="408" r="8" fill="#e2e8f0"/>
        </g>
        <!-- Traffic light (180,230 -> 225,295) -->
        <g>
          <rect x="190" y="236" width="24" height="54" rx="5" fill="#0f172a" stroke="#475569" stroke-width="2"/>
          <circle cx="202" cy="248" r="5" fill="#ef4444"/>
          <circle cx="202" cy="263" r="5" fill="#f59e0b" opacity="0.35"/>
          <circle cx="202" cy="278" r="5" fill="#22c55e" opacity="0.35"/>
        </g>
      `,
    },
    night: {
      skyTop: '#020617',
      skyBot: '#1e1b4b',
      horizon: '#0f172a',
      road: '#0f172a',
      asphalt: '#111827',
      badge: '#fbbf24',
      objects: `
        <!-- Crosswalk stripes -->
        <g opacity="0.45">
          <polygon points="360,570 430,570 410,630 330,630" fill="#e2e8f0"/>
          <polygon points="480,570 550,570 540,630 465,630" fill="#e2e8f0"/>
          <polygon points="600,570 670,570 675,630 600,630" fill="#e2e8f0"/>
          <polygon points="720,570 790,570 810,630 735,630" fill="#e2e8f0"/>
        </g>
        <!-- Streetlamp glow -->
        <circle cx="280" cy="180" r="55" fill="#fbbf24" opacity="0.14"/>
        <circle cx="960" cy="175" r="55" fill="#fbbf24" opacity="0.14"/>
        <!-- Car (420,420 -> 640,590) -->
        <g>
          <rect x="432" y="478" width="196" height="84" rx="16" fill="#1e293b" stroke="#475569" stroke-width="3"/>
          <path d="M462 478 L490 434 L575 434 L600 478 Z" fill="#334155"/>
          <circle cx="468" cy="562" r="21" fill="#020617"/><circle cx="590" cy="562" r="21" fill="#020617"/>
          <rect x="442" y="502" width="24" height="12" rx="4" fill="#ef4444"/>
          <rect x="594" y="502" width="24" height="12" rx="4" fill="#ef4444"/>
        </g>
        <!-- Dim pedestrian near crosswalk (missed by YOLO) -->
        <g opacity="0.65">
          <circle cx="758" cy="465" r="9" fill="#94a3b8"/>
          <rect x="748" y="476" width="20" height="34" rx="5" fill="#475569"/>
          <line x1="754" y1="510" x2="750" y2="538" stroke="#64748b" stroke-width="5"/>
          <line x1="762" y1="510" x2="766" y2="538" stroke="#64748b" stroke-width="5"/>
        </g>
      `,
    },
    bus: {
      skyTop: '#475569',
      skyBot: '#cbd5e1',
      horizon: '#334155',
      road: '#334155',
      asphalt: '#1f2937',
      badge: '#34d399',
      objects: `
        <!-- Transit Bus (308,268 -> 765,562) -->
        <g>
          <rect x="316" y="280" width="440" height="248" rx="18" fill="#f59e0b" stroke="#b45309" stroke-width="4"/>
          <rect x="336" y="308" width="90" height="84" rx="6" fill="#bae6fd" opacity="0.85"/>
          <rect x="440" y="308" width="90" height="84" rx="6" fill="#bae6fd" opacity="0.85"/>
          <rect x="544" y="308" width="90" height="84" rx="6" fill="#bae6fd" opacity="0.85"/>
          <rect x="648" y="308" width="88" height="84" rx="6" fill="#bae6fd" opacity="0.85"/>
          <rect x="316" y="432" width="440" height="24" fill="#0f172a" opacity="0.22"/>
          <circle cx="408" cy="532" r="28" fill="#0f172a" stroke="#64748b" stroke-width="4"/>
          <circle cx="670" cy="532" r="28" fill="#0f172a" stroke="#64748b" stroke-width="4"/>
        </g>
        <!-- Bicycle + Rider (860,365 -> 960,520) -->
        <g>
          <circle cx="882" cy="492" r="22" fill="none" stroke="#e2e8f0" stroke-width="5"/>
          <circle cx="940" cy="492" r="22" fill="none" stroke="#e2e8f0" stroke-width="5"/>
          <line x1="882" y1="492" x2="914" y2="452" stroke="#38bdf8" stroke-width="5"/>
          <line x1="914" y1="452" x2="940" y2="492" stroke="#38bdf8" stroke-width="5"/>
          <circle cx="912" cy="382" r="11" fill="#fde68a"/>
          <rect x="899" y="395" width="26" height="44" rx="7" fill="#10b981"/>
        </g>
      `,
    },
    highway: {
      skyTop: '#0284c7',
      skyBot: '#bae6fd',
      horizon: '#64748b',
      road: '#475569',
      asphalt: '#1e293b',
      badge: '#67e8f9',
      objects: `
        <!-- Car left (380,430 -> 610,610) -->
        <g>
          <rect x="394" y="492" width="204" height="88" rx="16" fill="#f8fafc" stroke="#94a3b8" stroke-width="3"/>
          <path d="M426 492 L456 446 L544 446 L572 492 Z" fill="#e2e8f0"/>
          <circle cx="436" cy="580" r="22" fill="#0f172a"/><circle cx="556" cy="580" r="22" fill="#0f172a"/>
          <rect x="404" y="518" width="24" height="12" rx="4" fill="#ef4444"/>
          <rect x="564" y="518" width="24" height="12" rx="4" fill="#ef4444"/>
        </g>
        <!-- Car right (720,425 -> 910,580) -->
        <g>
          <rect x="732" y="480" width="166" height="74" rx="14" fill="#ef4444" stroke="#b91c1c" stroke-width="3"/>
          <path d="M758 480 L782 438 L854 438 L878 480 Z" fill="#f87171"/>
          <circle cx="768" cy="554" r="19" fill="#0f172a"/><circle cx="864" cy="554" r="19" fill="#0f172a"/>
        </g>
      `,
    },
  }[variant]

  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="720" viewBox="0 0 1280 720">
    <defs>
      <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stop-color="${palettes.skyTop}" />
        <stop offset="100%" stop-color="${palettes.skyBot}" />
      </linearGradient>
    </defs>
    <rect width="1280" height="360" fill="url(#sky)" />
    <rect y="360" width="1280" height="360" fill="${palettes.road}" />
    <!-- Skyline silhouettes -->
    <g fill="${palettes.horizon}" opacity="0.65">
      <rect x="30" y="210" width="110" height="150" />
      <rect x="155" y="170" width="130" height="190" />
      <rect x="975" y="185" width="125" height="175" />
      <rect x="1120" y="220" width="130" height="140" />
    </g>
    <!-- Perspective Highway / Road -->
    <polygon points="490,360 790,360 1180,720 100,720" fill="${palettes.asphalt}" />
    <line x1="640" y1="365" x2="640" y2="720" stroke="#facc15" stroke-width="6" stroke-dasharray="28 22" opacity="0.85" />
    <line x1="490" y1="360" x2="100" y2="720" stroke="#e2e8f0" stroke-width="4" opacity="0.6" />
    <line x1="790" y1="360" x2="1180" y2="720" stroke="#e2e8f0" stroke-width="4" opacity="0.6" />
    ${palettes.objects}
    <!-- Dashcam HUD stamp -->
    <rect x="22" y="20" width="470" height="38" rx="8" fill="#020617" opacity="0.72" />
    <circle cx="42" cy="39" r="5" fill="${palettes.badge}" />
    <text x="58" y="45" fill="#f8fafc" font-family="monospace" font-size="16" font-weight="600">${title} • 1280×720 BDD100K</text>
  </svg>`
  return `data:image/svg+xml;charset=utf-8,${encodeURIComponent(svg)}`
}

export const MOCK_DATASETS: Dataset[] = [
  {
    id: 'ds-bdd100k-demo-30',
    name: 'BDD100K Demo Batch (30 ảnh mẫu)',
    split: 'demo',
    class_map: BDD100K_CLASS_MAP,
    total_files_received: 33,
    valid_image_count: 30,
    corrupt_count: 1,
    duplicate_count: 2,
    invalid_files: [
      {
        file_name: 'corrupt_night_004.jpg',
        reason: 'Không thể đọc ảnh (truncated JPEG bytes)',
        category: 'corrupt',
      },
      {
        file_name: 'dup_frame_012_copy.jpg',
        reason: 'Trùng SHA-256 với bdd_00012.jpg',
        category: 'duplicate_sha256',
        sha256: 'e3b0c44298fc1c149afbf4c8996fb924',
      },
      {
        file_name: 'dup_frame_019_copy.jpg',
        reason: 'Trùng SHA-256 với bdd_00019.jpg',
        category: 'duplicate_sha256',
        sha256: '9f86d081884c7d659a2feaa0c55ad015',
      },
    ],
    created_at: '2026-12-05T09:15:00+07:00',
  },
]

export const MOCK_JOBS: Job[] = [
  {
    id: 'job-20261205-001',
    dataset_id: 'ds-bdd100k-demo-30',
    status: 'PARTIAL_FAILED',
    max_actions: 2,
    budget_ms: 45000,
    audit_seed: 42,
    audit_ratio: 0.1,
    total_count: 30,
    processed_count: 29,
    failed_count: 1,
    progress_pct: 100,
    elapsed_ms: 18420,
    item_errors: [
      {
        image_id: 'img-bdd-027',
        file_name: 'bdd_night_rain_027.jpg',
        state: 'FAILED',
        error_code: 'IMAGE_DECODE_ERROR',
        message: 'Lỗi giải mã kênh màu khi chạy inference — đã cô lập, không ảnh hưởng 29 ảnh còn lại.',
      },
    ],
    created_at: '2026-12-05T09:20:00+07:00',
    updated_at: '2026-12-05T09:20:19+07:00',
  },
]

export const MOCK_IMAGES: ImageItem[] = [
  {
    id: 'img-bdd-001',
    dataset_id: 'ds-bdd100k-demo-30',
    file_name: 'bdd_downtown_dense_001.jpg',
    width: 1280,
    height: 720,
    sha256: 'a1b2c3d40001',
    state: 'PROVISIONAL',
    risk_bucket: 'SMALL_DENSE',
    audit_selected: false,
    latest_version_tag: 'v1',
    label_status: 'PROVISIONAL',
    image_url: buildMockSceneSvg('dense', 'bdd_downtown_dense_001.jpg'),
    critic: {
      risk_bucket: 'SMALL_DENSE',
      flags: ['small_objects', 'high_density'],
      reasons: [
        'Phát hiện 3 box nhỏ ở xa (area < 0.8% diện tích ảnh)',
        'Mật độ vật thể tập trung cao quanh giao lộ',
      ],
      small_box_ratio: 0.43,
      box_count: 4,
      min_confidence: 0.41,
    },
  },
  {
    id: 'img-bdd-002',
    dataset_id: 'ds-bdd100k-demo-30',
    file_name: 'bdd_night_crosswalk_002.jpg',
    width: 1280,
    height: 720,
    sha256: 'a1b2c3d40002',
    state: 'REVIEW_REQUIRED',
    risk_bucket: 'MISSING_SUSPECTED',
    audit_selected: false,
    latest_version_tag: 'v0',
    label_status: 'PROVISIONAL',
    image_url: buildMockSceneSvg('night', 'bdd_night_crosswalk_002.jpg'),
    critic: {
      risk_bucket: 'MISSING_SUSPECTED',
      flags: ['low_brightness', 'empty_or_sparse_prediction'],
      reasons: [
        'Ảnh thiếu sáng, chỉ có 1 box dự đoán nhưng vùng vạch sang đường có tương phản nghi sót người đi bộ',
        'Grounding DINO unavailable (MX150 2GB VRAM) → fallback REVIEW_REQUIRED',
      ],
      small_box_ratio: 0.0,
      box_count: 1,
      min_confidence: 0.52,
    },
  },
  {
    id: 'img-bdd-003',
    dataset_id: 'ds-bdd100k-demo-30',
    file_name: 'bdd_occlusion_bus_003.jpg',
    width: 1280,
    height: 720,
    sha256: 'a1b2c3d40003',
    state: 'VERIFIED',
    risk_bucket: 'AMBIGUOUS',
    audit_selected: false,
    latest_version_tag: 'v2',
    label_status: 'VERIFIED',
    image_url: buildMockSceneSvg('bus', 'bdd_occlusion_bus_003.jpg'),
    critic: {
      risk_bucket: 'AMBIGUOUS',
      flags: ['low_confidence', 'class_overlap'],
      reasons: [
        'Box xe tải/xe buýt chồng lấn IoU = 0.84 giữa truck và bus',
        'Confidence thấp 0.34 ở vùng bị che khuất',
      ],
      small_box_ratio: 0.15,
      box_count: 3,
      min_confidence: 0.34,
    },
  },
  {
    id: 'img-bdd-004',
    dataset_id: 'ds-bdd100k-demo-30',
    file_name: 'bdd_highway_clear_004.jpg',
    width: 1280,
    height: 720,
    sha256: 'a1b2c3d40004',
    state: 'PROVISIONAL',
    risk_bucket: 'LOW_RISK',
    audit_selected: true,
    latest_version_tag: 'v0',
    label_status: 'PROVISIONAL',
    image_url: buildMockSceneSvg('highway', 'bdd_highway_clear_004.jpg'),
    critic: {
      risk_bucket: 'LOW_RISK',
      flags: ['audit_sampled_by_seed'],
      reasons: [
        'Tất cả box có confidence cao (> 0.85), không có dấu hiệu bất thường',
        'Được chọn kiểm tra chéo ngẫu nhiên theo audit_seed=42',
      ],
      small_box_ratio: 0.0,
      box_count: 2,
      min_confidence: 0.88,
    },
  },
]

export const MOCK_VERSIONS_BY_IMAGE: Record<string, AnnotationVersion[]> = {
  'img-bdd-001': [
    {
      id: 'ver-001-v0',
      image_id: 'img-bdd-001',
      version_tag: 'v0',
      version_type: 'baseline',
      label_status: 'PROVISIONAL',
      is_immutable: true,
      parent_version_id: null,
      model_version: 'yolov8n-pretrained',
      provenance: 'yolo_baseline',
      diff_summary: null,
      created_at: '2026-12-05T09:20:02+07:00',
      boxes: [
        {
          id: 'b1',
          x1: 260,
          y1: 390,
          x2: 520,
          y2: 580,
          class_id: 2,
          class_name: 'car',
          confidence: 0.91,
          provenance: 'yolo_baseline',
          diff_status: 'kept',
        },
        {
          id: 'b2',
          x1: 680,
          y1: 410,
          x2: 880,
          y2: 550,
          class_id: 2,
          class_name: 'car',
          confidence: 0.82,
          provenance: 'yolo_baseline',
          diff_status: 'modified',
        },
        {
          id: 'b3',
          x1: 930,
          y1: 365,
          x2: 965,
          y2: 435,
          class_id: 0,
          class_name: 'pedestrian',
          confidence: 0.41,
          provenance: 'yolo_baseline',
          diff_status: 'kept',
        },
        {
          id: 'b4',
          x1: 180,
          y1: 230,
          x2: 225,
          y2: 295,
          class_id: 8,
          class_name: 'traffic light',
          confidence: 0.36,
          provenance: 'yolo_baseline',
          diff_status: 'removed',
        },
      ],
    },
    {
      id: 'ver-001-v1',
      image_id: 'img-bdd-001',
      version_tag: 'v1',
      version_type: 'candidate',
      label_status: 'PROVISIONAL',
      is_immutable: false,
      parent_version_id: 'ver-001-v0',
      model_version: 'yolov8n-pretrained+sahi',
      provenance: 'sahi',
      diff_summary: {
        base_version_tag: 'v0',
        added: 2,
        modified: 1,
        kept: 2,
        removed: 1,
      },
      created_at: '2026-12-05T09:20:04+07:00',
      boxes: [
        {
          id: 'b1',
          x1: 260,
          y1: 390,
          x2: 520,
          y2: 580,
          class_id: 2,
          class_name: 'car',
          confidence: 0.91,
          provenance: 'yolo_baseline',
          diff_status: 'kept',
        },
        {
          id: 'b2-refined',
          x1: 672,
          y1: 404,
          x2: 892,
          y2: 556,
          class_id: 2,
          class_name: 'car',
          confidence: 0.89,
          provenance: 'sahi',
          diff_status: 'modified',
        },
        {
          id: 'b3',
          x1: 930,
          y1: 365,
          x2: 965,
          y2: 435,
          class_id: 0,
          class_name: 'pedestrian',
          confidence: 0.41,
          provenance: 'yolo_baseline',
          diff_status: 'kept',
        },
        {
          id: 'b5-sahi',
          x1: 585,
          y1: 372,
          x2: 616,
          y2: 436,
          class_id: 0,
          class_name: 'pedestrian',
          confidence: 0.74,
          provenance: 'sahi',
          diff_status: 'added',
        },
        {
          id: 'b6-sahi',
          x1: 1015,
          y1: 395,
          x2: 1072,
          y2: 468,
          class_id: 6,
          class_name: 'motorcycle',
          confidence: 0.68,
          provenance: 'sahi',
          diff_status: 'added',
        },
      ],
    },
  ],
  'img-bdd-002': [
    {
      id: 'ver-002-v0',
      image_id: 'img-bdd-002',
      version_tag: 'v0',
      version_type: 'baseline',
      label_status: 'PROVISIONAL',
      is_immutable: true,
      parent_version_id: null,
      model_version: 'yolov8n-pretrained',
      provenance: 'yolo_baseline',
      diff_summary: null,
      created_at: '2026-12-05T09:20:05+07:00',
      boxes: [
        {
          id: 'b201',
          x1: 420,
          y1: 420,
          x2: 640,
          y2: 590,
          class_id: 2,
          class_name: 'car',
          confidence: 0.52,
          provenance: 'yolo_baseline',
          diff_status: 'kept',
        },
      ],
    },
  ],
  'img-bdd-003': [
    {
      id: 'ver-003-v0',
      image_id: 'img-bdd-003',
      version_tag: 'v0',
      version_type: 'baseline',
      label_status: 'PROVISIONAL',
      is_immutable: true,
      parent_version_id: null,
      model_version: 'yolov8n-pretrained',
      provenance: 'yolo_baseline',
      diff_summary: null,
      created_at: '2026-12-05T09:20:06+07:00',
      boxes: [
        {
          id: 'b301',
          x1: 310,
          y1: 270,
          x2: 760,
          y2: 560,
          class_id: 3,
          class_name: 'truck',
          confidence: 0.44,
          provenance: 'yolo_baseline',
          diff_status: 'modified',
        },
        {
          id: 'b302',
          x1: 325,
          y1: 280,
          x2: 750,
          y2: 550,
          class_id: 4,
          class_name: 'bus',
          confidence: 0.34,
          provenance: 'yolo_baseline',
          diff_status: 'removed',
        },
        {
          id: 'b303',
          x1: 860,
          y1: 410,
          x2: 960,
          y2: 520,
          class_id: 7,
          class_name: 'bicycle',
          confidence: 0.77,
          provenance: 'yolo_baseline',
          diff_status: 'kept',
        },
      ],
    },
    {
      id: 'ver-003-v1',
      image_id: 'img-bdd-003',
      version_tag: 'v1',
      version_type: 'candidate',
      label_status: 'PROVISIONAL',
      is_immutable: false,
      parent_version_id: 'ver-003-v0',
      model_version: 'yolov8n-pretrained+sahi',
      provenance: 'sahi',
      diff_summary: {
        base_version_tag: 'v0',
        added: 0,
        modified: 1,
        kept: 1,
        removed: 1,
      },
      created_at: '2026-12-05T09:20:08+07:00',
      boxes: [
        {
          id: 'b301-sahi',
          x1: 308,
          y1: 268,
          x2: 765,
          y2: 562,
          class_id: 4,
          class_name: 'bus',
          confidence: 0.79,
          provenance: 'sahi',
          diff_status: 'modified',
        },
        {
          id: 'b303',
          x1: 860,
          y1: 410,
          x2: 960,
          y2: 520,
          class_id: 7,
          class_name: 'bicycle',
          confidence: 0.77,
          provenance: 'yolo_baseline',
          diff_status: 'kept',
        },
      ],
    },
    {
      id: 'ver-003-v2',
      image_id: 'img-bdd-003',
      version_tag: 'v2',
      version_type: 'verified',
      label_status: 'VERIFIED',
      is_immutable: true,
      parent_version_id: 'ver-003-v1',
      model_version: null,
      provenance: 'cvat_import',
      diff_summary: {
        base_version_tag: 'v1',
        added: 1,
        modified: 0,
        kept: 2,
        removed: 0,
      },
      created_at: '2026-12-05T09:35:00+07:00',
      boxes: [
        {
          id: 'b301-verified',
          x1: 308,
          y1: 268,
          x2: 765,
          y2: 562,
          class_id: 4,
          class_name: 'bus',
          confidence: null,
          provenance: 'cvat_import',
          diff_status: 'kept',
        },
        {
          id: 'b303-verified',
          x1: 860,
          y1: 410,
          x2: 960,
          y2: 520,
          class_id: 7,
          class_name: 'bicycle',
          confidence: null,
          provenance: 'cvat_import',
          diff_status: 'kept',
        },
        {
          id: 'b304-human',
          x1: 878,
          y1: 365,
          x2: 942,
          y2: 472,
          class_id: 1,
          class_name: 'rider',
          confidence: null,
          provenance: 'cvat_import',
          diff_status: 'added',
        },
      ],
    },
  ],
  'img-bdd-004': [
    {
      id: 'ver-004-v0',
      image_id: 'img-bdd-004',
      version_tag: 'v0',
      version_type: 'baseline',
      label_status: 'PROVISIONAL',
      is_immutable: true,
      parent_version_id: null,
      model_version: 'yolov8n-pretrained',
      provenance: 'yolo_baseline',
      diff_summary: null,
      created_at: '2026-12-05T09:20:09+07:00',
      boxes: [
        {
          id: 'b401',
          x1: 380,
          y1: 430,
          x2: 610,
          y2: 610,
          class_id: 2,
          class_name: 'car',
          confidence: 0.94,
          provenance: 'yolo_baseline',
          diff_status: 'kept',
        },
        {
          id: 'b402',
          x1: 720,
          y1: 425,
          x2: 910,
          y2: 580,
          class_id: 2,
          class_name: 'car',
          confidence: 0.88,
          provenance: 'yolo_baseline',
          diff_status: 'kept',
        },
      ],
    },
  ],
}

export const MOCK_ACTION_EVENTS: ActionEvent[] = [
  {
    id: 'act-1',
    job_id: 'job-20261205-001',
    image_id: 'img-bdd-001',
    step: 1,
    state: 'REPAIRING',
    risk_bucket: 'SMALL_DENSE',
    chosen_action: 'SAHI',
    utility: 0.72,
    reason: 'Risk SMALL_DENSE → SAHI có kỳ vọng delta_f1 cao nhất trong budget_ms còn lại',
    status: 'ok',
    budget_used_ms: 1420,
    latency_ms: 1420,
    input_version: 'v0',
    output_version: 'v1',
    created_at: '2026-12-05T09:20:04+07:00',
  },
  {
    id: 'act-2',
    job_id: 'job-20261205-001',
    image_id: 'img-bdd-002',
    step: 1,
    state: 'REVIEW_REQUIRED',
    risk_bucket: 'MISSING_SUSPECTED',
    chosen_action: 'DINO',
    utility: 0.61,
    reason: 'Grounding DINO unavailable (thiếu VRAM 2GB MX150) → fallback REVIEW_REQUIRED',
    status: 'fallback_review',
    budget_used_ms: 80,
    latency_ms: 80,
    input_version: 'v0',
    output_version: null,
    created_at: '2026-12-05T09:20:05+07:00',
  },
]

export const MOCK_MEMORY_STATS: MemoryStat[] = [
  {
    risk_bucket: 'SMALL_DENSE',
    action: 'SAHI',
    n: 4,
    k: 3,
    delta_f1: 0.08,
    fp_rate: 0.09,
    avg_cost_ms: 1380,
    source: 'cold_prior',
  },
  {
    risk_bucket: 'MISSING_SUSPECTED',
    action: 'DINO',
    n: 2,
    k: 1,
    delta_f1: 0.05,
    fp_rate: 0.14,
    avg_cost_ms: 3200,
    source: 'cold_prior',
  },
]

export const MOCK_METRICS_SUMMARY: MetricsSummary = {
  dataset_id: 'ds-bdd100k-demo-30',
  has_ground_truth: false,
  status_label: 'Chưa có GT độc lập (đo thực tế từ CVAT/Review + ước lượng baseline)',
  processed_images: 29,
  failed_images: 1,
  verified_images: 1,
  precision: null,
  recall: null,
  f1: null,
  baseline_precision: null,
  baseline_recall: null,
  baseline_f1: null,
  delta_f1: null,
  new_fp_rate: null,
  correction_rate: 0.33,
  edit_rate: 0.33,
  time_saved_pct: 64.2,
  manual_sec_per_image: 42.0,
  pilot_sec_per_image: 15.0,
  boxes_added: 1,
  boxes_modified: 0,
  boxes_removed: 0,
  avg_latency_ms: 635,
  checkpoint: 'yolo-colab-best.pt (mock)',
  unavailable_tools: ['DINO'],
}

