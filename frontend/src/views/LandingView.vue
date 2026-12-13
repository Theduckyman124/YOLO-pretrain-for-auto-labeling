<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { RouterLink } from 'vue-router'
import { getClassColor, getClassTextColor } from '@/utils/classColors'

type DemoSource = 'yolo_baseline' | 'sahi' | 'dino'
type ShowcaseMode = 'before' | 'split' | 'after'

interface ShowcaseBox {
  id: string
  classId: number
  className: string
  confidence: number
  source: DemoSource
  x: number
  y: number
  w: number
  h: number
  labelPos?: 'top' | 'bottom' | 'none'
}

// Auto-loads realistic photos from frontend/src/assets/
const assetGlobs = import.meta.glob('../assets/*.{jpg,jpeg,png,webp}', {
  eager: true,
  import: 'default',
}) as Record<string, string>

function findAssetUrl(baseName: string): string | null {
  const entry = Object.entries(assetGlobs).find(([path]) =>
    new RegExp(`/${baseName}\\.(jpg|jpeg|png|webp)$`, 'i').test(path),
  )
  return entry ? entry[1] : null
}

const heroPhotoUrl = computed<string | null>(() => findAssetUrl('hero-street'))
const nightPhotoUrl = computed<string | null>(() => findAssetUrl('feature-night'))
const teamPhotoUrl = computed<string | null>(() => findAssetUrl('feature-team'))

const theme = ref<'light' | 'dark'>('light')
const mobileNavOpen = ref(false)
const evidenceTab = ref<'val45' | 'dense10'>('val45')
const showcaseMode = ref<ShowcaseMode>('split')
const splitPos = ref<number>(52)
const stageRef = ref<HTMLDivElement | null>(null)
const topbarInnerRef = ref<HTMLDivElement | null>(null)
const isDraggingSplit = ref(false)

// Interactive layer toggles on the real Night Street photo
const nightLayers = ref<Record<DemoSource, boolean>>({
  yolo_baseline: true,
  sahi: true,
  dino: true,
})

// Daytime golden-hour boulevard (1000x562 viewBox)
const HERO_BOXES: ShowcaseBox[] = [
  { id: 'car-sedan', classId: 2, className: 'car', confidence: 0.96, source: 'yolo_baseline', x: 68, y: 262, w: 315, h: 176 },
  { id: 'car-suv', classId: 2, className: 'car', confidence: 0.94, source: 'yolo_baseline', x: 748, y: 258, w: 219, h: 134 },
  { id: 'bus-city', classId: 1, className: 'bus', confidence: 0.91, source: 'yolo_baseline', x: 655, y: 218, w: 153, h: 100 },
  { id: 'rider-front', classId: 5, className: 'rider', confidence: 0.89, source: 'yolo_baseline', x: 582, y: 255, w: 55, h: 124 },
  { id: 'rider-mid', classId: 5, className: 'rider', confidence: 0.84, source: 'yolo_baseline', x: 530, y: 261, w: 35, h: 76, labelPos: 'bottom' },
  { id: 'sign-left', classId: 7, className: 'traffic sign', confidence: 0.88, source: 'yolo_baseline', x: 189, y: 142, w: 45, h: 43 },
  { id: 'light-top-1', classId: 6, className: 'traffic light', confidence: 0.87, source: 'yolo_baseline', x: 647, y: 45, w: 55, h: 19 },
  { id: 'light-top-2', classId: 6, className: 'traffic light', confidence: 0.85, source: 'yolo_baseline', x: 757, y: 46, w: 56, h: 19 },
  // Rescued by SAHI
  { id: 'sahi-ped-1', classId: 4, className: 'person', confidence: 0.78, source: 'sahi', x: 382, y: 263, w: 12, h: 34, labelPos: 'top' },
  { id: 'sahi-ped-2', classId: 4, className: 'person', confidence: 0.76, source: 'sahi', x: 394, y: 263, w: 10, h: 34, labelPos: 'none' },
  { id: 'sahi-ped-3', classId: 4, className: 'person', confidence: 0.79, source: 'sahi', x: 404, y: 262, w: 14, h: 35, labelPos: 'bottom' },
  { id: 'sahi-motor-far', classId: 3, className: 'motor', confidence: 0.74, source: 'sahi', x: 493, y: 263, w: 14, h: 29, labelPos: 'top' },
  { id: 'sahi-car-far', classId: 2, className: 'car', confidence: 0.71, source: 'sahi', x: 509, y: 263, w: 16, h: 13, labelPos: 'bottom' },
  { id: 'sahi-light-mid', classId: 6, className: 'traffic light', confidence: 0.75, source: 'sahi', x: 479, y: 184, w: 30, h: 11 },
  // Verified by Grounding DINO
  { id: 'dino-car-tree', classId: 2, className: 'car', confidence: 0.73, source: 'dino', x: 82, y: 266, w: 70, h: 26, labelPos: 'bottom' },
  { id: 'dino-light-shadow', classId: 6, className: 'traffic light', confidence: 0.72, source: 'dino', x: 882, y: 182, w: 39, h: 35 },
]

// Night intersection (1000x562 viewBox) — calibrated to feature-night.jpg
const NIGHT_BOXES: ShowcaseBox[] = [
  { id: 'n-car-mid', classId: 2, className: 'car', confidence: 0.95, source: 'yolo_baseline', x: 470, y: 291, w: 96, h: 87 },
  { id: 'n-car-left', classId: 2, className: 'car', confidence: 0.92, source: 'yolo_baseline', x: 165, y: 296, w: 117, h: 58 },
  { id: 'n-rider-1', classId: 5, className: 'rider', confidence: 0.9, source: 'yolo_baseline', x: 725, y: 291, w: 62, h: 105 },
  { id: 'n-rider-2', classId: 5, className: 'rider', confidence: 0.86, source: 'yolo_baseline', x: 632, y: 292, w: 34, h: 72 },
  { id: 'n-rider-3', classId: 5, className: 'rider', confidence: 0.85, source: 'yolo_baseline', x: 682, y: 293, w: 33, h: 63, labelPos: 'bottom' },
  { id: 'n-rider-4', classId: 5, className: 'rider', confidence: 0.84, source: 'yolo_baseline', x: 84, y: 294, w: 53, h: 69 },
  // SAHI at night
  { id: 'n-sahi-p1', classId: 4, className: 'person', confidence: 0.79, source: 'sahi', x: 413, y: 291, w: 17, h: 35, labelPos: 'top' },
  { id: 'n-sahi-p2', classId: 4, className: 'person', confidence: 0.76, source: 'sahi', x: 428, y: 292, w: 14, h: 34, labelPos: 'none' },
  { id: 'n-sahi-p3', classId: 4, className: 'person', confidence: 0.78, source: 'sahi', x: 441, y: 290, w: 18, h: 36, labelPos: 'bottom' },
  { id: 'n-sahi-r5', classId: 5, className: 'rider', confidence: 0.75, source: 'sahi', x: 595, y: 291, w: 23, h: 49, labelPos: 'bottom' },
  { id: 'n-sahi-tl', classId: 6, className: 'traffic light', confidence: 0.77, source: 'sahi', x: 440, y: 204, w: 30, h: 16 },
  // DINO in low light & shadows
  { id: 'n-dino-p4', classId: 4, className: 'person', confidence: 0.74, source: 'dino', x: 820, y: 288, w: 22, h: 54, labelPos: 'top' },
  { id: 'n-dino-p5', classId: 4, className: 'person', confidence: 0.71, source: 'dino', x: 841, y: 292, w: 19, h: 48, labelPos: 'bottom' },
  { id: 'n-dino-m1', classId: 3, className: 'motor', confidence: 0.73, source: 'dino', x: 929, y: 297, w: 69, h: 52 },
  { id: 'n-dino-ts', classId: 7, className: 'traffic sign', confidence: 0.76, source: 'dino', x: 636, y: 191, w: 40, h: 24 },
]

const BDD_CLASS_SHOWCASE = [
  { id: 0, name: 'bike', vi: 'Xe đạp' },
  { id: 1, name: 'bus', vi: 'Xe buýt' },
  { id: 2, name: 'car', vi: 'Ô tô' },
  { id: 3, name: 'motor', vi: 'Xe máy' },
  { id: 4, name: 'person', vi: 'Người đi bộ' },
  { id: 5, name: 'rider', vi: 'Người lái xe' },
  { id: 6, name: 'traffic light', vi: 'Đèn tín hiệu' },
  { id: 7, name: 'traffic sign', vi: 'Biển báo' },
  { id: 8, name: 'train', vi: 'Tàu hỏa' },
  { id: 9, name: 'truck', vi: 'Xe tải' },
]

// Verified V2 numbers from annotation_3way_comparison_report.md (val-45 + 10-class-dense)
const EVIDENCE_KPIS = [
  {
    id: 'recall-val',
    label: 'Recall Ngày / Đêm',
    value: '92,7% / 97,4%',
    badge: '45 ảnh val',
    tone: 'blue',
    detail: '15 ảnh ngày mưa, 30 ảnh đêm · tổng 94,3% → 94,6%',
  },
  {
    id: 'time',
    label: 'Thời gian gán 10 ảnh',
    value: '32 → 15,5 phút',
    badge: 'Nhanh 2,06×',
    tone: 'ok',
    detail: '3,2 → 1,55 p/ảnh (-51,6%) · gồm 37s máy là 16,1 phút',
  },
  {
    id: 'machine',
    label: 'Tốc độ chạy máy',
    value: '3,70 giây / ảnh',
    badge: 'GTX 1650',
    tone: 'cyan',
    detail: '37s trọn pipeline (10 ảnh) · YOLO GPU 0,019–0,138 s/ảnh',
  },
  {
    id: 'draw',
    label: 'Box phải vẽ bằng tay',
    value: '142 → 20 box',
    badge: 'Giảm 85,9%',
    tone: 'amber',
    detail: '88,2% box giữ nguyên · bắt thêm +20 vật thể so với gán tay',
  },
] as const

const EVIDENCE_VAL45_ROWS = [
  { split: 'Tổng tập val', count: '45', yolo: '94,3%', m24: '94,6%', delta: '+0,3', sahi: '+70' },
  { split: 'Ban ngày (mưa)', count: '15', yolo: '92,1%', m24: '92,7%', delta: '+0,6', sahi: '+55' },
  { split: 'Ban đêm (gộp)', count: '30', yolo: '97,4%', m24: '97,4%', delta: '', sahi: '+15' },
  { split: '↳ Đêm thường', count: '15', yolo: '96,0%', m24: '96,0%', delta: '', sahi: '+7' },
  { split: '↳ Đêm mưa', count: '15', yolo: '100%', m24: '100%', delta: '', sahi: '+8' },
] as const

const EVIDENCE_DENSE10_ROWS = [
  { split: 'Tổng 10 ảnh khó', yolo: '79,9%', m24: '81,2%', m24Delta: '+1,3', after: '91,9%', afterDelta: '+12,1' },
  { split: 'Ban ngày mưa (3 ảnh)', yolo: '84,2%', m24: '84,2%', m24Delta: '', after: '87,7%', afterDelta: '+3,5' },
  { split: 'Ban đêm (7 ảnh)', yolo: '77,2%', m24: '79,3%', m24Delta: '+2,1', after: '94,6%', afterDelta: '+17,4' },
  { split: 'So bản chốt (169 box)', yolo: '84,0%', m24: '86,4%', m24Delta: '+2,4', after: '100%', afterDelta: '' },
  { split: 'mAP@0.50', yolo: '53,0%', m24: '45,3%', m24Delta: '', after: '73,7%', afterDelta: '+20,7' },
] as const

const EVIDENCE_TIME_BARS = [
  { label: 'Gán tay từ đầu (149 box, vẽ 142)', value: '32,0 phút', sub: '3,20 p/ảnh', pct: 100, tone: 'muted' },
  { label: 'Sửa trên prelabel (169 box, vẽ 20)', value: '15,5 phút', sub: '1,55 p/ảnh', pct: 48.4, tone: 'ok' },
  { label: 'Cộng cả máy (37s) + người sửa', value: '16,12 phút', sub: 'nhanh 1,99×', pct: 50.4, tone: 'blue' },
] as const

const EVIDENCE_BUDGET_TILES = [
  { budget: 'B = 5 ảnh', scope: 'SMALL_DENSE', time: '8,5 phút', caught: '60,6% lỗi', saved: '-73,4%' },
  { budget: 'B = 8 ảnh', scope: 'NEEDS_REVIEW', time: '13,0 phút', caught: '81,8% lỗi', saved: '-59,4%' },
  { budget: 'B = 10 ảnh', scope: 'Duyệt toàn bộ', time: '15,5 phút', caught: '100% lỗi', saved: '-51,6%' },
] as const

const heroBaselineBoxes = computed(() =>
  HERO_BOXES.filter((b) => b.source === 'yolo_baseline'),
)
const heroRecoveredBoxes = computed(() =>
  HERO_BOXES.filter((b) => b.source !== 'yolo_baseline'),
)

const visibleNightBoxes = computed(() =>
  NIGHT_BOXES.filter((b) => nightLayers.value[b.source]),
)
const nightYoloCount = computed(() => NIGHT_BOXES.filter((b) => b.source === 'yolo_baseline').length)
const nightSahiCount = computed(() => NIGHT_BOXES.filter((b) => b.source === 'sahi').length)
const nightDinoCount = computed(() => NIGHT_BOXES.filter((b) => b.source === 'dino').length)

const effectiveSplit = computed(() => {
  if (showcaseMode.value === 'before') return 100
  if (showcaseMode.value === 'after') return 0
  return splitPos.value
})

function toggleNightLayer(src: DemoSource): void {
  nightLayers.value = {
    ...nightLayers.value,
    [src]: !nightLayers.value[src],
  }
}

function updateSplitFromClientX(clientX: number): void {
  const el = stageRef.value
  if (!el) return
  const rect = el.getBoundingClientRect()
  if (rect.width <= 0) return
  const pct = ((clientX - rect.left) / rect.width) * 100
  splitPos.value = Math.max(8, Math.min(92, Math.round(pct)))
  showcaseMode.value = 'split'
}

function onStagePointerDown(event: PointerEvent): void {
  isDraggingSplit.value = true
  updateSplitFromClientX(event.clientX)
  window.addEventListener('pointermove', onWindowPointerMove)
  window.addEventListener('pointerup', onWindowPointerUp)
}

function onWindowPointerMove(event: PointerEvent): void {
  if (!isDraggingSplit.value) return
  updateSplitFromClientX(event.clientX)
}

function onWindowPointerUp(): void {
  isDraggingSplit.value = false
  window.removeEventListener('pointermove', onWindowPointerMove)
  window.removeEventListener('pointerup', onWindowPointerUp)
}

function boxTag(box: ShowcaseBox): string {
  const pct = Math.round(box.confidence * 100)
  if (box.source === 'yolo_baseline') return `${box.className} ${pct}%`
  return `${box.className} · ${box.source.toUpperCase()}`
}

function labelWidth(box: ShowcaseBox): number {
  return Math.max(46, boxTag(box).length * 5.6 + 9)
}

function labelX(box: ShowcaseBox): number {
  return Math.max(4, Math.min(box.x, 1000 - labelWidth(box) - 6))
}

function labelY(box: ShowcaseBox): number {
  if (box.labelPos === 'bottom') return Math.min(544, box.y + box.h + 2)
  return Math.max(4, box.y - 16)
}

function applyTheme(next: 'light' | 'dark'): void {
  theme.value = next
  document.documentElement.setAttribute('data-theme', next)
}

function toggleTheme(): void {
  applyTheme(theme.value === 'light' ? 'dark' : 'light')
}

function closeMobileNav(): void {
  mobileNavOpen.value = false
}

function scrollToSection(sectionId: string, event?: MouseEvent): void {
  event?.preventDefault()
  mobileNavOpen.value = false

  const prefersReduced =
    typeof window !== 'undefined' &&
    typeof window.matchMedia === 'function' &&
    window.matchMedia('(prefers-reduced-motion: reduce)').matches
  const behavior: 'auto' | 'smooth' = prefersReduced ? 'auto' : 'smooth'

  if (sectionId === 'top') {
    window.scrollTo({ top: 0, behavior })
    window.history.replaceState(null, '', '#top')
    return
  }

  const target = document.getElementById(sectionId)
  if (!target) return

  const headerHeight = topbarInnerRef.value?.offsetHeight ?? 64
  const extraGap = sectionId === 'before-after' ? 14 : 0
  const targetTop = Math.max(
    0,
    target.getBoundingClientRect().top + window.scrollY - headerHeight - extraGap,
  )
  window.scrollTo({ top: targetTop, behavior })
  window.history.replaceState(null, '', `#${sectionId}`)
}

function onLandingKeyDown(event: KeyboardEvent): void {
  if (event.key === 'Escape' && mobileNavOpen.value) {
    mobileNavOpen.value = false
  }
}

onMounted(() => {
  const current = document.documentElement.getAttribute('data-theme')
  if (current === 'dark' || current === 'light') {
    theme.value = current
  } else {
    applyTheme('light')
  }
  window.addEventListener('keydown', onLandingKeyDown)
})

onUnmounted(() => {
  window.removeEventListener('keydown', onLandingKeyDown)
  onWindowPointerUp()
})
</script>

<template>
  <div class="lp-root" data-testid="landing-page">
    <!-- TOP BAR -->
    <header class="lp-topbar">
      <div ref="topbarInnerRef" class="lp-wrap lp-topbar-inner">
        <a href="#top" class="lp-brand" @click="scrollToSection('top', $event)">
          <span class="lp-brand-badge" aria-hidden="true">
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none">
              <path
                d="M4 9V5.5A1.5 1.5 0 0 1 5.5 4H9M15 4h3.5A1.5 1.5 0 0 1 20 5.5V9M20 15v3.5a1.5 1.5 0 0 1-1.5 1.5H15M9 20H5.5A1.5 1.5 0 0 1 4 18.5V15"
                stroke="currentColor"
                stroke-width="2.2"
                stroke-linecap="round"
              />
              <rect x="9" y="9" width="6" height="6" rx="1" stroke="currentColor" stroke-width="2" />
            </svg>
          </span>
          <span class="lp-brand-name">
            <strong>M24 Studio</strong>
            <small>Auto-Labeling</small>
          </span>
        </a>

        <nav class="lp-nav" aria-label="Điều hướng chính">
          <a href="#before-after" @click="scrollToSection('before-after', $event)">So sánh trực tiếp</a>
          <a href="#evidence" @click="scrollToSection('evidence', $event)">Số liệu đo</a>
          <a href="#why-m24" @click="scrollToSection('why-m24', $event)">Lý do chọn M24</a>
          <a href="#night-demo" @click="scrollToSection('night-demo', $event)">Thử cảnh đêm</a>
          <a href="#workflow" @click="scrollToSection('workflow', $event)">Quy trình</a>
        </nav>

        <div class="lp-topbar-actions">
          <button
            type="button"
            class="btn btn-sm lp-theme-btn"
            data-testid="landing-theme-toggle"
            :aria-label="theme === 'light' ? 'Giao diện tối' : 'Giao diện sáng'"
            @click="toggleTheme"
          >
            <span class="lp-theme-full">{{ theme === 'light' ? 'Giao diện tối' : 'Giao diện sáng' }}</span>
            <span class="lp-theme-short">{{ theme === 'light' ? 'Tối' : 'Sáng' }}</span>
          </button>
          <RouterLink to="/inspector" class="btn btn-sm lp-inspector-btn">Inspector</RouterLink>
          <RouterLink to="/upload" class="lp-btn-accent lp-btn-nav" data-testid="landing-nav-cta">
            Dùng thử ngay
          </RouterLink>
          <button
            type="button"
            class="lp-menu-toggle"
            data-testid="landing-menu-toggle"
            :aria-expanded="mobileNavOpen"
            aria-label="Mở menu điều hướng"
            @click="mobileNavOpen = !mobileNavOpen"
          >
            <svg v-if="!mobileNavOpen" width="18" height="18" viewBox="0 0 24 24" fill="none" aria-hidden="true">
              <path d="M4 7h16M4 12h16M4 17h16" stroke="currentColor" stroke-width="2" stroke-linecap="round" />
            </svg>
            <svg v-else width="18" height="18" viewBox="0 0 24 24" fill="none" aria-hidden="true">
              <path d="M18 6 6 18M6 6l12 12" stroke="currentColor" stroke-width="2" stroke-linecap="round" />
            </svg>
          </button>
        </div>
      </div>

      <div v-if="mobileNavOpen" class="lp-mobile-drawer" data-testid="landing-mobile-menu">
        <div class="lp-wrap lp-mobile-drawer-inner">
          <a href="#before-after" @click="scrollToSection('before-after', $event)">So sánh trực tiếp</a>
          <a href="#evidence" @click="scrollToSection('evidence', $event)">Số liệu đo</a>
          <a href="#why-m24" @click="scrollToSection('why-m24', $event)">Lý do chọn M24</a>
          <a href="#night-demo" @click="scrollToSection('night-demo', $event)">Thử cảnh đêm</a>
          <a href="#workflow" @click="scrollToSection('workflow', $event)">Quy trình</a>
          <div class="lp-mobile-drawer-actions">
            <RouterLink to="/inspector" class="btn btn-sm lp-mobile-drawer-btn" @click="closeMobileNav">
              Mở Inspector
            </RouterLink>
            <RouterLink to="/review-queue" class="btn btn-sm lp-mobile-drawer-btn" @click="closeMobileNav">
              Review &amp; CVAT
            </RouterLink>
            <RouterLink to="/upload" class="lp-btn-accent lp-mobile-drawer-cta" @click="closeMobileNav">
              Tải ảnh &amp; Dùng thử ngay
            </RouterLink>
          </div>
        </div>
      </div>
    </header>

    <main id="top">
      <!-- CRISP MODERN HERO WITH SUBTLE CV GRID -->
      <section class="lp-hero">
        <div class="lp-hero-grid-bg" aria-hidden="true" />
        <div class="lp-wrap lp-hero-inner">
          <div class="lp-hero-copy">
            <p class="lp-eyebrow-text">M24 STUDIO · GÁN NHÃN TỰ ĐỘNG CHO DỮ LIỆU GIAO THÔNG</p>

            <h1 class="lp-headline">
              Gán nhãn ảnh đường phố nhanh gấp 2×,
              <span class="lp-headline-accent">giảm bỏ sót người đi bộ và xe ở xa.</span>
            </h1>

            <p class="lp-subhead">
              Chạy YOLO đơn lẻ rất dễ sót vật thể nhỏ ở cuối đường, còn chạy mô hình nặng lên cả
              nghìn ảnh lại mất quá nhiều thời gian. <strong>M24</strong> chỉ gọi
              <strong>SAHI</strong> và <strong>Grounding DINO</strong> trên đúng những khung hình
              khó, giữ nguyên bản gốc để đối chiếu và xuất thẳng sang <strong>CVAT</strong>.
            </p>

            <div class="lp-hero-btns">
              <RouterLink to="/upload" class="lp-btn-accent lp-btn-hero" data-testid="hero-start-cta">
                Tải ảnh của bạn &amp; chạy thử
              </RouterLink>
              <a
                href="#night-demo"
                class="lp-btn-secondary lp-btn-hero"
                @click="scrollToSection('night-demo', $event)"
              >
                Xem thử trên cảnh phố đêm
              </a>
            </div>

            <div class="lp-trust-row">
              <span>
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" aria-hidden="true">
                  <path d="M5 13l4 4L19 7" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" />
                </svg>
                10 lớp giao thông tách màu rõ
              </span>
              <span>
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" aria-hidden="true">
                  <path d="M5 13l4 4L19 7" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" />
                </svg>
                Kéo chỉnh box trực tiếp như CVAT
              </span>
              <span>
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" aria-hidden="true">
                  <path d="M5 13l4 4L19 7" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" />
                </svg>
                Tự lọc ảnh ưu tiên cho vòng học sau
              </span>
            </div>
          </div>

          <!-- REAL DAYTIME GOLDEN-HOUR INTERACTIVE BEFORE / AFTER -->
          <div id="before-after" class="lp-stage-card" data-testid="landing-interactive-demo">
            <div class="lp-stage-header">
              <div class="lp-stage-tabs" role="tablist" aria-label="Chế độ xem minh họa ban ngày">
                <button
                  type="button"
                  role="tab"
                  class="lp-stage-tab"
                  :class="{ active: showcaseMode === 'before' }"
                  data-testid="showcase-mode-before"
                  @click="showcaseMode = 'before'"
                >
                  Chỉ dùng YOLO ({{ heroBaselineBoxes.length }})
                </button>
                <button
                  type="button"
                  role="tab"
                  class="lp-stage-tab"
                  :class="{ active: showcaseMode === 'split' }"
                  data-testid="showcase-mode-split"
                  @click="showcaseMode = 'split'"
                >
                  Kéo so sánh Trước / Sau
                </button>
                <button
                  type="button"
                  role="tab"
                  class="lp-stage-tab"
                  :class="{ active: showcaseMode === 'after' }"
                  data-testid="showcase-mode-after"
                  @click="showcaseMode = 'after'"
                >
                  Đủ bộ M24 ({{ HERO_BOXES.length }})
                </button>
              </div>

              <div class="lp-delta-chip" data-testid="showcase-delta-badge">
                +{{ heroRecoveredBoxes.length }} vật thể nhỏ &amp; bị khuất vừa được thu hồi
              </div>
            </div>

            <div
              ref="stageRef"
              class="lp-split-viewport"
              @pointerdown="onStagePointerDown"
            >
              <!-- AFTER: FULL M24 -->
              <div class="lp-photo-wrap">
                <img
                  v-if="heroPhotoUrl"
                  :src="heroPhotoUrl"
                  alt="Ảnh giao thông đại lộ ban ngày được M24 gắn nhãn với YOLO, SAHI và Grounding DINO"
                  class="lp-photo"
                  draggable="false"
                />
                <svg viewBox="0 0 1000 562" class="lp-svg-overlay">
                  <rect v-if="!heroPhotoUrl" width="1000" height="562" fill="#171b24" />
                  <g
                    v-for="box in HERO_BOXES"
                    :key="`h-after-${box.id}`"
                    :data-source="box.source"
                  >
                    <rect
                      :x="box.x"
                      :y="box.y"
                      :width="box.w"
                      :height="box.h"
                      :stroke="getClassColor(box.classId)"
                      :stroke-width="box.source === 'yolo_baseline' ? 1.8 : 2.5"
                      :fill="getClassColor(box.classId)"
                      :fill-opacity="box.source === 'yolo_baseline' ? 0.08 : 0.22"
                      rx="2.5"
                    />
                    <rect
                      v-if="box.labelPos !== 'none'"
                      :x="labelX(box)"
                      :y="labelY(box)"
                      :width="labelWidth(box)"
                      height="15"
                      :fill="getClassColor(box.classId)"
                      rx="3"
                    />
                    <text
                      v-if="box.labelPos !== 'none'"
                      :x="labelX(box) + 4"
                      :y="labelY(box) + 11"
                      :fill="getClassTextColor(box.classId)"
                      font-size="9.5"
                      font-family="'JetBrains Mono', monospace"
                      font-weight="600"
                    >
                      {{ boxTag(box) }}
                    </text>
                  </g>
                </svg>
              </div>

              <!-- BEFORE: YOLO ONLY -->
              <div
                class="lp-photo-wrap lp-clip-layer"
                :style="{ clipPath: `inset(0 ${100 - effectiveSplit}% 0 0)` }"
              >
                <img
                  v-if="heroPhotoUrl"
                  :src="heroPhotoUrl"
                  alt="Ảnh giao thông chỉ dùng YOLO bỏ sót người đi bộ và xe ở xa"
                  class="lp-photo"
                  draggable="false"
                />
                <svg viewBox="0 0 1000 562" class="lp-svg-overlay">
                  <rect v-if="!heroPhotoUrl" width="1000" height="562" fill="#171b24" />
                  <g v-for="box in heroBaselineBoxes" :key="`h-before-${box.id}`">
                    <rect
                      :x="box.x"
                      :y="box.y"
                      :width="box.w"
                      :height="box.h"
                      :stroke="getClassColor(box.classId)"
                      stroke-width="1.8"
                      :fill="getClassColor(box.classId)"
                      fill-opacity="0.08"
                      rx="2.5"
                    />
                    <rect
                      v-if="box.labelPos !== 'none'"
                      :x="labelX(box)"
                      :y="labelY(box)"
                      :width="labelWidth(box)"
                      height="15"
                      :fill="getClassColor(box.classId)"
                      rx="3"
                    />
                    <text
                      v-if="box.labelPos !== 'none'"
                      :x="labelX(box) + 4"
                      :y="labelY(box) + 11"
                      :fill="getClassTextColor(box.classId)"
                      font-size="9.5"
                      font-family="'JetBrains Mono', monospace"
                      font-weight="600"
                    >
                      {{ boxTag(box) }}
                    </text>
                  </g>
                </svg>
              </div>

              <span v-if="effectiveSplit > 14" class="lp-float-badge lp-float-left">
                Chỉ dùng YOLO · {{ heroBaselineBoxes.length }} đối tượng
              </span>
              <span v-if="effectiveSplit < 86" class="lp-float-badge lp-float-right">
                <i class="lp-live-dot" />
                M24 (SAHI + DINO) · {{ HERO_BOXES.length }} đối tượng
              </span>

              <div
                v-if="showcaseMode === 'split'"
                class="lp-divider"
                :style="{ left: `${effectiveSplit}%` }"
                aria-hidden="true"
              >
                <span class="lp-divider-btn">⇄</span>
              </div>
            </div>

            <div class="lp-stage-footer">
              <span>
                Kéo thanh trắng qua trái/phải để xem 3 người đi bộ sang đường, xe máy từ xa và chiếc
                ô tô khuất sau tán cây hiện ra rõ ràng.
              </span>
              <RouterLink to="/inspector" class="lp-stage-link">
                Mở trên bộ ảnh thật của bạn →
              </RouterLink>
            </div>
          </div>

          <!-- 10-CLASS PALETTE RIBBON -->
          <div class="lp-palette-strip" aria-label="10 lớp đối tượng giao thông phân màu riêng">
            <span class="lp-palette-title">10 lớp màu phân biệt:</span>
            <div class="lp-palette-chips">
              <span
                v-for="cls in BDD_CLASS_SHOWCASE"
                :key="cls.id"
                class="lp-color-chip"
              >
                <i :style="{ background: getClassColor(cls.id) }" />
                <strong>{{ cls.vi }}</strong>
                <small class="mono">{{ cls.name }}</small>
              </span>
            </div>
          </div>
        </div>
      </section>

      <!-- EMPIRICAL EVIDENCE / COMPACT SINGLE-SCREEN BENCHMARK BENTO (V2) -->
      <section id="evidence" class="lp-evidence-band" data-testid="landing-evidence-section">
        <div class="lp-wrap">
          <div class="lp-ev-topbar">
            <div>
              <p class="lp-sec-eyebrow lp-eyebrow-left">KẾT QUẢ ĐO THỰC TẾ</p>
              <h2 class="lp-ev-title">Số liệu kiểm chứng trên ảnh giao thông</h2>
            </div>
            <div class="lp-ev-env-pill mono">
              <span>Ryzen 5 5500U · GTX 1650 (4 GB)</span>
              <i aria-hidden="true" />
              <span>100% ảnh OK · CVAT Task #30</span>
            </div>
          </div>

          <!-- UNIFIED 4-KPI HAIRLINE STRIP -->
          <div class="lp-ev-strip">
            <article v-for="kpi in EVIDENCE_KPIS" :key="kpi.id" class="lp-ev-stat">
              <div class="lp-ev-stat-head">
                <span>{{ kpi.label }}</span>
                <em class="lp-ev-badge" :class="`lp-ev-badge-${kpi.tone}`">{{ kpi.badge }}</em>
              </div>
              <strong class="lp-ev-stat-val mono">{{ kpi.value }}</strong>
              <p class="lp-ev-stat-sub">{{ kpi.detail }}</p>
            </article>
          </div>

          <!-- 2-COLUMN BALANCED BENTO -->
          <div class="lp-ev-bento">
            <!-- Left: Day/Night Recall Table -->
            <article class="lp-ev-panel">
              <div class="lp-ev-panel-head">
                <h3>Recall theo Ngày / Đêm</h3>
                <div class="lp-ev-tabs" role="tablist" aria-label="Chọn tập ảnh đo Recall">
                  <button
                    type="button"
                    role="tab"
                    class="lp-ev-tab"
                    :class="{ active: evidenceTab === 'val45' }"
                    data-testid="evidence-tab-val45"
                    @click="evidenceTab = 'val45'"
                  >
                    Val 45 ảnh
                  </button>
                  <button
                    type="button"
                    role="tab"
                    class="lp-ev-tab"
                    :class="{ active: evidenceTab === 'dense10' }"
                    data-testid="evidence-tab-dense10"
                    @click="evidenceTab = 'dense10'"
                  >
                    10 ảnh khó
                  </button>
                </div>
              </div>

              <div v-if="evidenceTab === 'val45'" class="lp-ev-table-box">
                <table class="lp-ev-table">
                  <thead>
                    <tr>
                      <th>Tập ảnh</th>
                      <th>Ảnh</th>
                      <th>YOLO gốc</th>
                      <th>M24 + SAHI</th>
                      <th>SAHI thêm</th>
                    </tr>
                  </thead>
                  <tbody>
                    <tr v-for="row in EVIDENCE_VAL45_ROWS" :key="row.split">
                      <td>{{ row.split }}</td>
                      <td class="mono muted">{{ row.count }}</td>
                      <td class="mono muted">{{ row.yolo }}</td>
                      <td class="mono">
                        <strong>{{ row.m24 }}</strong>
                        <span v-if="row.delta" class="lp-ev-delta"> {{ row.delta }}</span>
                      </td>
                      <td class="mono lp-ev-delta">{{ row.sahi }}</td>
                    </tr>
                  </tbody>
                </table>
              </div>

              <div v-else class="lp-ev-table-box">
                <table class="lp-ev-table">
                  <thead>
                    <tr>
                      <th>Tập 10 ảnh khó</th>
                      <th>YOLO gốc</th>
                      <th>M24 + SAHI</th>
                      <th>Sau sửa CVAT</th>
                    </tr>
                  </thead>
                  <tbody>
                    <tr v-for="row in EVIDENCE_DENSE10_ROWS" :key="row.split">
                      <td>{{ row.split }}</td>
                      <td class="mono muted">{{ row.yolo }}</td>
                      <td class="mono">
                        {{ row.m24 }}
                        <span v-if="row.m24Delta" class="lp-ev-delta"> {{ row.m24Delta }}</span>
                      </td>
                      <td class="mono">
                        <strong>{{ row.after }}</strong>
                        <span v-if="row.afterDelta" class="lp-ev-delta"> {{ row.afterDelta }}</span>
                      </td>
                    </tr>
                  </tbody>
                </table>
              </div>

              <div v-if="evidenceTab === 'val45'" class="lp-ev-mini-facts">
                <span>279 GT box · <strong>37 PASS (82,2%)</strong> · <strong>7 cần duyệt (15,6%)</strong></span>
                <span>Tổng box: <strong>491 → 561</strong> (+70 từ SAHI)</span>
              </div>
              <div v-else class="lp-ev-mini-facts">
                <span>SAHI nâng PASS <strong>20% → 70%</strong> (xong 5/5 ảnh <code>SMALL_DENSE</code>)</span>
                <span><strong>+20 box thật</strong> (169 vs 149 tay) · <strong>93,4%</strong> đúng lớp</span>
              </div>
            </article>

            <!-- Right: Human Time + Budget B + Machine Speed -->
            <article class="lp-ev-panel">
              <div class="lp-ev-panel-head">
                <h3>Gán tay vs. Sửa nháp trên cùng 10 ảnh</h3>
                <span class="lp-ev-chip mono">37s máy · 15,5p người</span>
              </div>

              <div class="lp-ev-bars">
                <div v-for="bar in EVIDENCE_TIME_BARS" :key="bar.label" class="lp-ev-bar-row">
                  <div class="lp-ev-bar-meta">
                    <span>{{ bar.label }}</span>
                    <span class="mono">
                      <strong>{{ bar.value }}</strong>
                      <small class="muted"> · {{ bar.sub }}</small>
                    </span>
                  </div>
                  <div class="lp-ev-bar-track">
                    <div
                      class="lp-ev-bar-fill"
                      :class="`lp-ev-fill-${bar.tone}`"
                      :style="{ width: `${bar.pct}%` }"
                    />
                  </div>
                </div>
              </div>

              <div class="lp-ev-budget-grid" aria-label="Tiết kiệm theo ngân sách duyệt B">
                <div v-for="item in EVIDENCE_BUDGET_TILES" :key="item.budget" class="lp-ev-budget-tile">
                  <div class="lp-ev-bt-top">
                    <strong class="mono">{{ item.budget }}</strong>
                    <span class="lp-ev-delta mono">{{ item.saved }}</span>
                  </div>
                  <div class="lp-ev-bt-mid mono">{{ item.time }} · {{ item.caught }}</div>
                  <small class="muted">{{ item.scope }}</small>
                </div>
              </div>

              <div class="lp-ev-machine-grid mono">
                <div>
                  <small class="muted">YOLO GPU</small>
                  <strong>0,019–0,138 s/ảnh</strong>
                </div>
                <div>
                  <small class="muted">Cả pipeline</small>
                  <strong>3,70 s/ảnh</strong>
                </div>
                <div>
                  <small class="muted">DINO</small>
                  <strong>0s (chưa cần gọi)</strong>
                </div>
              </div>
            </article>
          </div>

          <p class="lp-ev-footnote">
            <strong>Ghi chú:</strong> Trên cả 2 tập ảnh, YOLO + SAHI đã đủ xử lý nên DINO không kích hoạt (0 box). SAHI thêm nhiều box nhỏ khiến mAP trước khi duyệt giảm nhẹ (<code>35,6→30,7%</code> ở val 45; <code>53,0→45,3%</code> ở 10 ảnh khó), nhưng Recall tăng ngay và sau khi sửa trên CVAT mAP@0.50 đạt <strong>73,7% (+20,7%)</strong>.
          </p>
        </div>
      </section>

      <!-- 4-COLUMN ADVANTAGE CARDS (SLEEK ICON TILES, NO RAINBOW TOP BORDERS) -->
      <section id="why-m24" class="lp-section">
        <div class="lp-wrap">
          <div class="lp-sec-head">
            <p class="lp-sec-eyebrow">ĐIỂM MẠNH CỦA HỆ THỐNG</p>
            <h2>Tự động phần lặp lại, dồn sức kiểm duyệt vào đúng ảnh khó</h2>
            <p>
              Trên tập thử nghiệm 10 ảnh khó, 88% box prelabel giữ nguyên được ngay và 8/8 ảnh trong
              hàng đợi rủi ro đều chứa lỗi thật — thay vì phải vẽ lại từ đầu hay rà mò cả bộ ảnh.
            </p>
          </div>

          <div class="lp-cards-4">
            <article class="lp-feat-card">
              <div class="lp-icon-tile lp-tile-blue" aria-hidden="true">
                <svg width="20" height="20" viewBox="0 0 24 24" fill="none">
                  <rect x="3" y="3" width="8" height="8" rx="1.5" stroke="currentColor" stroke-width="2" />
                  <rect x="13" y="3" width="8" height="8" rx="1.5" stroke="currentColor" stroke-width="2" />
                  <rect x="3" y="13" width="8" height="8" rx="1.5" stroke="currentColor" stroke-width="2" />
                  <rect x="13" y="13" width="8" height="8" rx="1.5" stroke="currentColor" stroke-width="2" />
                </svg>
              </div>
              <h3>Thu hồi vật thể nhỏ ở xa bằng SAHI</h3>
              <p>
                Tự động cắt nhỏ khung hình đông đúc thành các lát chồng lấp để gom lại người đi bộ,
                xe máy và đèn tín hiệu mà YOLO thường bỏ qua.
              </p>
              <div class="lp-card-foot">Cắt lát thông minh · Tự gộp box trùng</div>
            </article>

            <article class="lp-feat-card">
              <div class="lp-icon-tile lp-tile-teal" aria-hidden="true">
                <svg width="20" height="20" viewBox="0 0 24 24" fill="none">
                  <circle cx="11" cy="11" r="6.5" stroke="currentColor" stroke-width="2" />
                  <path d="M20 20l-4-4M11 8v6M8 11h6" stroke="currentColor" stroke-width="2" stroke-linecap="round" />
                </svg>
              </div>
              <h3>Kiểm tra chéo cảnh khó với Grounding DINO</h3>
              <p>
                Khi gặp góc tối, chói đèn hoặc vật thể bị che khuất một phần, hệ thống rà lại theo
                tên lớp và tự dự phòng an toàn nếu thiếu tài nguyên máy.
              </p>
              <div class="lp-card-foot">Bắt nhãn khuất · An toàn khi thiếu GPU</div>
            </article>

            <article class="lp-feat-card">
              <div class="lp-icon-tile lp-tile-amber" aria-hidden="true">
                <svg width="20" height="20" viewBox="0 0 24 24" fill="none">
                  <path d="M12 3v4M12 17v4M4.9 6.9l2.8 2.8M16.3 14.3l2.8 2.8M3 12h4M17 12h4" stroke="currentColor" stroke-width="2" stroke-linecap="round" />
                  <circle cx="12" cy="12" r="3" stroke="currentColor" stroke-width="2" />
                </svg>
              </div>
              <h3>Chỉ gọi công cụ nặng trên đúng ảnh khó</h3>
              <p>
                Ảnh nào đã rõ đẹp thì đi thẳng luôn, không tốn công chạy lại. Bộ nhớ kinh nghiệm chọn
                đúng công cụ hiệu quả nhất trong ngân sách thời gian bạn đặt.
              </p>
              <div class="lp-card-foot">Khóa chặt ngân sách thời gian (ms)</div>
            </article>

            <article class="lp-feat-card">
              <div class="lp-icon-tile lp-tile-emerald" aria-hidden="true">
                <svg width="20" height="20" viewBox="0 0 24 24" fill="none">
                  <path d="M4 18l5-5 4 4 7-9" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" />
                  <path d="M16 8h4v4" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" />
                </svg>
              </div>
              <h3>Ưu tiên duyệt ảnh dễ sai bằng Active Learning</h3>
              <p>
                Thay vì duyệt mò hàng trăm ảnh giống nhau, hệ thống xếp sẵn các ảnh có rủi ro cao lên
                đầu để đội dữ liệu tập trung sửa đúng chỗ.
              </p>
              <div class="lp-card-foot">Tăng tốc lọc mẫu cho vòng huấn luyện sau</div>
            </article>
          </div>
        </div>
      </section>

      <!-- SLEEK DEEP-NAVY NIGHT SCENE SHOWCASE (CLEAN DARK, ZERO FAKE NEON BLOBS) -->
      <section id="night-demo" class="lp-night-band">
        <div class="lp-wrap">
          <div class="lp-night-grid">
            <div class="lp-night-copy">
              <p class="lp-night-eyebrow">THỬ TRỰC TIẾP TRÊN CẢNH PHỐ ĐÊM</p>
              <h2>Đèn pha chói và nhiều góc tối: tắt thử lớp YOLO để xem sự khác biệt</h2>
              <p>
                Ban đêm luôn là bài toán khó nhất với camera giao thông. Ngay bên cạnh là ngã tư
                thực tế lúc trời tối: hãy thử <strong>bỏ tích lớp YOLO</strong> để nhìn riêng những
                người băng qua đường, xe máy dựng trong góc tối và biển báo mà
                <strong>SAHI</strong> cùng <strong>Grounding DINO</strong> tìm thêm được.
              </p>

              <div class="lp-night-controls" data-testid="feature-layer-demo">
                <div class="lp-night-ctrl-head">
                  <span>Bật / tắt từng nguồn AI</span>
                  <strong class="mono" data-testid="demo-visible-count">
                    {{ visibleNightBoxes.length }} / {{ NIGHT_BOXES.length }} đối tượng
                  </strong>
                </div>

                <label
                  class="lp-night-toggle lp-nt-blue"
                  :class="{ off: !nightLayers.yolo_baseline }"
                  data-testid="demo-toggle-yolo"
                >
                  <input
                    type="checkbox"
                    :checked="nightLayers.yolo_baseline"
                    @change="toggleNightLayer('yolo_baseline')"
                  />
                  <div>
                    <strong>YOLO nền (v0)</strong>
                    <small>Bắt nhanh ô tô &amp; xe máy rõ nét gần camera</small>
                  </div>
                  <span class="mono">{{ nightYoloCount }}</span>
                </label>

                <label
                  class="lp-night-toggle lp-nt-amber"
                  :class="{ off: !nightLayers.sahi }"
                  data-testid="demo-toggle-sahi"
                >
                  <input
                    type="checkbox"
                    :checked="nightLayers.sahi"
                    @change="toggleNightLayer('sahi')"
                  />
                  <div>
                    <strong>SAHI cắt lát</strong>
                    <small>Bắt 3 người đi bộ sang đường, xe ở xa &amp; đèn xanh</small>
                  </div>
                  <span class="mono">+{{ nightSahiCount }}</span>
                </label>

                <label
                  class="lp-night-toggle lp-nt-cyan"
                  :class="{ off: !nightLayers.dino }"
                  data-testid="demo-toggle-dino"
                >
                  <input
                    type="checkbox"
                    :checked="nightLayers.dino"
                    @change="toggleNightLayer('dino')"
                  />
                  <div>
                    <strong>Grounding DINO</strong>
                    <small>Tìm người đi bộ vỉa hè, xe máy góc khuất &amp; biển chỉ dẫn</small>
                  </div>
                  <span class="mono">+{{ nightDinoCount }}</span>
                </label>
              </div>
            </div>

            <div class="lp-night-stage">
              <div class="lp-night-frame">
                <img
                  v-if="nightPhotoUrl"
                  :src="nightPhotoUrl"
                  alt="Ngã tư phố đêm với người đi bộ và xe máy được nhận diện bởi YOLO, SAHI và Grounding DINO"
                  class="lp-photo"
                  draggable="false"
                />
                <svg viewBox="0 0 1000 562" class="lp-svg-overlay">
                  <rect v-if="!nightPhotoUrl" width="1000" height="562" fill="#0f1218" />
                  <g
                    v-for="box in visibleNightBoxes"
                    :key="box.id"
                    :data-source="box.source"
                  >
                    <rect
                      :x="box.x"
                      :y="box.y"
                      :width="box.w"
                      :height="box.h"
                      :stroke="getClassColor(box.classId)"
                      :stroke-width="box.source === 'yolo_baseline' ? 1.8 : 2.4"
                      :fill="getClassColor(box.classId)"
                      :fill-opacity="box.source === 'yolo_baseline' ? 0.08 : 0.22"
                      rx="2.5"
                    />
                    <rect
                      v-if="box.labelPos !== 'none'"
                      :x="labelX(box)"
                      :y="labelY(box)"
                      :width="labelWidth(box)"
                      height="15"
                      :fill="getClassColor(box.classId)"
                      rx="3"
                    />
                    <text
                      v-if="box.labelPos !== 'none'"
                      :x="labelX(box) + 4"
                      :y="labelY(box) + 11"
                      :fill="getClassTextColor(box.classId)"
                      font-size="9.5"
                      font-family="'JetBrains Mono', monospace"
                      font-weight="600"
                    >
                      {{ boxTag(box) }}
                    </text>
                  </g>
                </svg>
              </div>
              <div class="lp-night-caption">
                <span>Ảnh phố đêm thực tế · Bật/tắt 3 lớp bên trái để xem từng box hiện lên tức thì.</span>
                <RouterLink to="/inspector" class="lp-stage-link">Thử trên Inspector →</RouterLink>
              </div>
            </div>
          </div>
        </div>
      </section>

      <!-- HUMAN TEAM & CONNECTED WORKFLOW SECTION -->
      <section id="workflow" class="lp-section lp-team-band">
        <div class="lp-wrap">
          <div class="lp-team-grid">
            <div class="lp-team-photo-col">
              <div class="lp-team-photo-frame">
                <img
                  v-if="teamPhotoUrl"
                  :src="teamPhotoUrl"
                  alt="Đội ngũ kỹ sư thị giác máy tính đang kiểm duyệt dữ liệu gán nhãn giao thông tại văn phòng"
                  class="lp-team-img"
                />
                <div v-else class="lp-team-placeholder">
                  <strong>M24 Studio</strong>
                  <span>Không gian cộng tác giữa kỹ sư AI và đội kiểm duyệt dữ liệu</span>
                </div>
              </div>
              <div class="lp-spec-row">
                <span class="lp-spec-item">
                  <i class="lp-spec-dot lp-dot-ok" />
                  Chỉnh box mượt như CVAT
                </span>
                <span class="lp-spec-item">
                  <i class="lp-spec-dot lp-dot-blue" />
                  Xuất COCO 1.0 &amp; CVAT ZIP
                </span>
                <span class="lp-spec-item">
                  <i class="lp-spec-dot lp-dot-amber" />
                  Undo / Redo Ctrl+Z · Ctrl+Y
                </span>
              </div>
            </div>

            <div class="lp-team-copy">
              <p class="lp-sec-eyebrow lp-eyebrow-left">QUY TRÌNH LÀM VIỆC HÀNG NGÀY</p>
              <h2>Thiết kế cho nhịp làm việc thực tế của đội ngũ AI &amp; Data</h2>
              <p>
                Từ lúc kéo thả thư mục ảnh lên cho tới khi xuất ra bộ nhãn sạch để huấn luyện lại
                mô hình, mọi thao tác đều liền mạch trong một giao diện duy nhất mà không cần viết
                script chuyển đổi lắt nhắt.
              </p>

              <ol class="lp-rail-steps">
                <li>
                  <span class="lp-rail-num mono">1</span>
                  <div>
                    <strong>Kéo thả ảnh hoặc file ZIP</strong>
                    <p>Tự lọc ảnh hỏng, loại ảnh trùng SHA-256 và theo dõi tiến độ gán nhãn theo thời gian thực.</p>
                  </div>
                </li>
                <li>
                  <span class="lp-rail-num mono">2</span>
                  <div>
                    <strong>Tự kiểm lỗi &amp; thu hồi vật thể nhỏ</strong>
                    <p>Tự động chạy SAHI / Grounding DINO trên ảnh khó và luôn giữ nguyên bản gốc v0 để so sánh.</p>
                  </div>
                </li>
                <li>
                  <span class="lp-rail-num mono">3</span>
                  <div>
                    <strong>Sửa nhanh trên web hoặc đẩy thẳng CVAT</strong>
                    <p>Nhấp đúp vào box là sửa ngay, kéo 8 điểm neo, phóng to 600% sắc nét hoặc tải gói CVAT ZIP.</p>
                  </div>
                </li>
                <li>
                  <span class="lp-rail-num mono">4</span>
                  <div>
                    <strong>Đo hiệu quả thật &amp; tự lọc vòng sau</strong>
                    <p>Thống kê rõ thời gian tiết kiệm, tỷ lệ sửa tay và ưu tiên thông minh hơn ở các đợt ảnh tiếp theo.</p>
                  </div>
                </li>
              </ol>
            </div>
          </div>
        </div>
      </section>

      <!-- CRISP ARCHITECTURAL DARK CLOSING CTA (ZERO RAINBOW BLOBS) -->
      <section class="lp-final-band">
        <div class="lp-wrap">
          <div class="lp-final-card">
            <div class="lp-final-grid-bg" aria-hidden="true" />
            <div class="lp-final-content">
              <p class="lp-final-eyebrow">BẮT ĐẦU TRÊN DỮ LIỆU CỦA BẠN</p>
              <h2>Cắt một nửa thời gian gán nhãn và giảm 86% công vẽ tay ngay từ lô ảnh đầu tiên.</h2>
              <p>
                Tải thử vài bức ảnh giao thông thực tế để kiểm chứng cách M24 kết hợp YOLO, SAHI,
                Grounding DINO và Active Learning giúp việc gán nhãn nhẹ nhàng hơn hẳn.
              </p>
              <div class="lp-final-btns">
                <RouterLink to="/upload" class="lp-btn-white" data-testid="footer-start-cta">
                  Tải ảnh &amp; gán nhãn ngay
                </RouterLink>
                <RouterLink to="/review-queue" class="lp-btn-dark-outline">
                  Mở trình chỉnh box CVAT
                </RouterLink>
                <RouterLink to="/al/queue" class="lp-btn-dark-outline">
                  Xem Active Learning
                </RouterLink>
              </div>
            </div>
          </div>
        </div>
      </section>
    </main>

    <!-- FOOTER -->
    <footer class="lp-footer">
      <div class="lp-wrap lp-footer-inner">
        <div class="lp-footer-left">
          <strong>M24 Studio</strong>
          <span class="muted">Nền tảng tự động gán nhãn &amp; tự kiểm lỗi cho Computer Vision</span>
        </div>
        <div class="lp-footer-links">
          <RouterLink to="/upload">Upload</RouterLink>
          <RouterLink to="/jobs">Jobs</RouterLink>
          <RouterLink to="/inspector">Inspector</RouterLink>
          <RouterLink to="/review-queue">Review &amp; CVAT</RouterLink>
          <RouterLink to="/observability">Benchmark</RouterLink>
          <RouterLink to="/al/queue">Active Learning</RouterLink>
        </div>
      </div>
    </footer>
  </div>
</template>

<style scoped>
.lp-root {
  min-height: 100vh;
  background: var(--bg);
  color: var(--text);
  overflow-x: clip;
}

.lp-wrap {
  max-width: 1160px;
  margin: 0 auto;
  padding-inline: 24px;
}

/* Sticky Topbar */
.lp-topbar {
  position: sticky;
  top: 0;
  z-index: 40;
  background: color-mix(in srgb, var(--surface) 90%, transparent);
  backdrop-filter: blur(12px);
  border-bottom: 1px solid var(--border);
}

.lp-topbar-inner {
  height: 64px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
}

.lp-brand {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  color: var(--text);
}

.lp-brand-badge {
  width: 31px;
  height: 31px;
  border-radius: 8px;
  background: var(--primary);
  color: var(--bg);
  display: grid;
  place-items: center;
}

.lp-brand-name {
  display: flex;
  flex-direction: column;
  line-height: 1.15;
}

.lp-brand-name strong {
  font-size: 14.5px;
  font-weight: 700;
  letter-spacing: -0.02em;
}

.lp-brand-name small {
  font-size: 11px;
  color: var(--text-muted);
}

.lp-nav {
  display: flex;
  align-items: center;
  gap: 24px;
}

.lp-nav a {
  font-size: 13.5px;
  font-weight: 500;
  color: var(--text-secondary);
}

.lp-nav a:hover {
  color: var(--accent);
}

.lp-topbar-actions {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-shrink: 0;
}

.lp-theme-short {
  display: none;
}

.lp-menu-toggle {
  display: none;
  width: 34px;
  height: 34px;
  border-radius: 7px;
  border: 1px solid var(--border-strong);
  background: var(--surface);
  color: var(--text);
  place-items: center;
  padding: 0;
  flex-shrink: 0;
}

.lp-menu-toggle:hover {
  background: var(--surface-hover);
}

.lp-mobile-drawer {
  display: none;
  border-top: 1px solid var(--border);
  background: var(--surface);
  box-shadow: var(--shadow-md);
}

.lp-mobile-drawer-inner {
  padding-top: 12px;
  padding-bottom: 18px;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.lp-mobile-drawer-inner > a {
  padding: 9px 10px;
  border-radius: 7px;
  font-size: 14px;
  font-weight: 500;
  color: var(--text-secondary);
}

.lp-mobile-drawer-inner > a:hover {
  background: var(--surface-hover);
  color: var(--text);
}

.lp-mobile-drawer-actions {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 8px;
  margin-top: 10px;
  padding-top: 12px;
  border-top: 1px solid var(--border);
}

.lp-mobile-drawer-actions > a {
  width: 100%;
  min-height: 40px;
  padding: 8px 12px;
  font-size: 13px;
  line-height: 1.3;
  text-align: center;
  white-space: nowrap;
}

/* Tactile Solid Cobalt Primary Button (Stripe / Linear style, NO purple glow) */
.lp-btn-accent {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  text-align: center;
  border-radius: 8px;
  background: #2563eb;
  border: 1px solid #1d4ed8;
  color: #ffffff;
  font-weight: 600;
  box-shadow:
    0 1px 2px rgba(15, 23, 42, 0.12),
    inset 0 1px 0 rgba(255, 255, 255, 0.18);
  transition: background-color 0.15s ease, transform 0.15s ease, box-shadow 0.15s ease;
}

.lp-btn-accent:hover {
  background: #1d4ed8;
  color: #ffffff;
  transform: translateY(-1px);
  box-shadow:
    0 6px 16px rgba(37, 99, 235, 0.22),
    inset 0 1px 0 rgba(255, 255, 255, 0.18);
}

.lp-btn-nav {
  padding: 6px 14px;
  font-size: 12.5px;
}

.lp-btn-hero {
  padding: 12px 22px;
  font-size: 14.5px;
}

.lp-btn-secondary {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border-radius: 8px;
  font-weight: 600;
  color: var(--text);
  background: var(--surface);
  border: 1px solid var(--border-strong);
  box-shadow: 0 1px 2px rgba(9, 9, 11, 0.04);
  transition: border-color 0.15s ease, background-color 0.15s ease, color 0.15s ease;
}

.lp-btn-secondary:hover {
  background: var(--surface-hover);
  border-color: var(--text-muted);
  color: var(--text);
}

/* Clean Precision-Grid Hero */
.lp-hero {
  position: relative;
  padding: 68px 0 60px;
  border-bottom: 1px solid var(--border);
  background: var(--surface);
}

.lp-hero-grid-bg {
  position: absolute;
  inset: 0;
  pointer-events: none;
  background-image:
    radial-gradient(ellipse 75% 42% at 50% -6%, rgba(37, 99, 235, 0.1), transparent 72%),
    linear-gradient(to right, color-mix(in srgb, var(--border) 55%, transparent) 1px, transparent 1px),
    linear-gradient(to bottom, color-mix(in srgb, var(--border) 55%, transparent) 1px, transparent 1px);
  background-size: 100% 100%, 40px 40px, 40px 40px;
  mask-image: linear-gradient(180deg, rgba(0, 0, 0, 0.9) 0%, rgba(0, 0, 0, 0.35) 55%, transparent 92%);
  -webkit-mask-image: linear-gradient(180deg, rgba(0, 0, 0, 0.9) 0%, rgba(0, 0, 0, 0.35) 55%, transparent 92%);
}

.lp-hero-inner {
  position: relative;
  z-index: 1;
}

.lp-hero-copy {
  text-align: center;
  max-width: 820px;
  margin: 0 auto 42px;
}

.lp-eyebrow-text {
  margin: 0 0 16px;
  font-family: 'JetBrains Mono', monospace;
  font-size: 11.5px;
  font-weight: 600;
  letter-spacing: 0.09em;
  color: var(--accent);
}

.lp-headline {
  margin: 0 0 18px;
  font-size: clamp(32px, 4.5vw, 52px);
  line-height: 1.12;
  letter-spacing: -0.035em;
  font-weight: 800;
  color: var(--text);
}

.lp-headline-accent {
  display: block;
  color: var(--accent);
}

.lp-subhead {
  margin: 0 auto 28px;
  max-width: 670px;
  font-size: 16px;
  line-height: 1.66;
  color: var(--text-secondary);
}

.lp-hero-btns {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 10px;
  margin-bottom: 24px;
}

.lp-trust-row {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 10px 22px;
  font-size: 13px;
  font-weight: 500;
  color: var(--text-muted);
}

.lp-trust-row span {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}

.lp-trust-row svg {
  color: var(--ok);
  flex-shrink: 0;
}

/* Hero Interactive Stage */
.lp-stage-card {
  border-radius: 14px;
  overflow: hidden;
  border: 1px solid var(--border-strong);
  background: #12141b;
  box-shadow: 0 22px 54px rgba(15, 23, 42, 0.14);
  scroll-margin-top: 84px;
}

.lp-stage-header {
  padding: 10px 14px;
  background: #161820;
  border-bottom: 1px solid #262934;
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 10px;
}

.lp-stage-tabs {
  display: inline-flex;
  flex-wrap: wrap;
  gap: 4px;
  padding: 3px;
  border-radius: 8px;
  background: #0b0d12;
  border: 1px solid #262934;
}

.lp-stage-tab {
  padding: 6px 12px;
  border: none;
  border-radius: 5px;
  background: transparent;
  color: #a1a1aa;
  font-size: 12.5px;
  font-weight: 500;
}

.lp-stage-tab:hover:not(.active) {
  color: #ffffff;
}

.lp-stage-tab.active {
  background: #2563eb;
  color: #ffffff;
  font-weight: 600;
}

.lp-delta-chip {
  padding: 4px 11px;
  border-radius: 6px;
  font-size: 12px;
  font-weight: 600;
  color: #bbf7d0;
  background: rgba(22, 163, 74, 0.18);
  border: 1px solid rgba(74, 222, 128, 0.32);
}

.lp-split-viewport {
  position: relative;
  width: 100%;
  aspect-ratio: 16 / 9;
  overflow: hidden;
  cursor: ew-resize;
  user-select: none;
  touch-action: none;
  background: #12141b;
}

.lp-photo-wrap {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
}

.lp-clip-layer {
  z-index: 2;
}

.lp-photo {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
}

.lp-svg-overlay {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  display: block;
}

.lp-float-badge {
  position: absolute;
  bottom: 14px;
  z-index: 4;
  display: inline-flex;
  align-items: center;
  gap: 7px;
  padding: 6px 12px;
  border-radius: 7px;
  font-size: 12px;
  font-weight: 600;
  color: #ffffff;
  backdrop-filter: blur(8px);
  pointer-events: none;
}

.lp-float-left {
  left: 14px;
  background: rgba(15, 23, 42, 0.8);
  border: 1px solid rgba(255, 255, 255, 0.18);
}

.lp-float-right {
  right: 14px;
  background: rgba(15, 23, 42, 0.86);
  border: 1px solid rgba(59, 130, 246, 0.45);
}

.lp-live-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: #22c55e;
}

.lp-divider {
  position: absolute;
  top: 0;
  bottom: 0;
  width: 2px;
  background: #ffffff;
  z-index: 5;
  pointer-events: none;
  box-shadow: 0 0 14px rgba(0, 0, 0, 0.65);
}

.lp-divider-btn {
  position: absolute;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  width: 36px;
  height: 36px;
  border-radius: 50%;
  background: #ffffff;
  color: #09090b;
  display: grid;
  place-items: center;
  font-size: 14px;
  font-weight: 700;
  box-shadow: 0 4px 14px rgba(0, 0, 0, 0.35);
}

.lp-stage-footer {
  padding: 12px 16px;
  background: #161820;
  color: #cbd5e1;
  font-size: 13px;
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 10px;
  border-top: 1px solid #262934;
}

.lp-stage-link {
  color: #60a5fa;
  font-weight: 600;
}

.lp-stage-link:hover {
  color: #93c5fd;
  text-decoration: underline;
}

/* 10-Class Palette Ribbon */
.lp-palette-strip {
  margin-top: 22px;
  padding: 12px 16px;
  border-radius: 10px;
  background: var(--bg);
  border: 1px solid var(--border);
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px 14px;
}

.lp-palette-title {
  font-size: 12.5px;
  font-weight: 600;
  color: var(--text-secondary);
}

.lp-palette-chips {
  display: flex;
  flex-wrap: wrap;
  gap: 7px;
}

.lp-color-chip {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 4px 10px;
  border-radius: 6px;
  background: var(--surface);
  border: 1px solid var(--border);
  font-size: 12px;
}

.lp-color-chip i {
  width: 9px;
  height: 9px;
  border-radius: 2px;
  flex-shrink: 0;
}

.lp-color-chip small {
  font-size: 10.5px;
  color: var(--text-muted);
}

/* Sections */
.lp-section {
  padding: 84px 0;
  scroll-margin-top: 64px;
}

.lp-sec-head {
  text-align: center;
  max-width: 680px;
  margin: 0 auto 44px;
}

.lp-sec-eyebrow {
  margin: 0 0 10px;
  font-family: 'JetBrains Mono', monospace;
  font-size: 11.5px;
  font-weight: 600;
  letter-spacing: 0.08em;
  color: var(--accent);
}

.lp-eyebrow-left {
  text-align: left;
}

.lp-sec-head h2 {
  margin: 0 0 12px;
  font-size: clamp(24px, 3.2vw, 36px);
  line-height: 1.18;
  letter-spacing: -0.03em;
  font-weight: 800;
}

.lp-sec-head p:last-child {
  margin: 0;
  font-size: 15.5px;
  line-height: 1.65;
  color: var(--text-secondary);
}

/* Empirical Evidence / Compact Single-Screen Bento Band */
.lp-evidence-band {
  padding: 52px 0;
  background: var(--surface);
  border-top: 1px solid var(--border);
  border-bottom: 1px solid var(--border);
  scroll-margin-top: 64px;
}

.lp-ev-topbar {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 12px 20px;
  margin-bottom: 18px;
}

.lp-ev-title {
  margin: 0;
  font-size: clamp(22px, 2.5vw, 28px);
  line-height: 1.2;
  letter-spacing: -0.025em;
  font-weight: 800;
}

.lp-ev-env-pill {
  display: inline-flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 10px;
  padding: 7px 12px;
  border-radius: 9px;
  border: 1px solid var(--border);
  background: var(--bg);
  font-size: 11.5px;
  color: var(--text-secondary);
}

.lp-ev-env-pill i {
  width: 4px;
  height: 4px;
  border-radius: 50%;
  background: var(--border-strong);
}

.lp-ev-strip {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  border: 1px solid var(--border);
  border-radius: 12px;
  background: var(--bg);
  overflow: hidden;
  margin-bottom: 14px;
}

.lp-ev-stat {
  padding: 14px 16px;
  border-right: 1px solid var(--border);
  display: flex;
  flex-direction: column;
  gap: 5px;
}

.lp-ev-stat:last-child {
  border-right: none;
}

.lp-ev-stat-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 6px;
  font-size: 11.5px;
  font-weight: 600;
  color: var(--text-secondary);
}

.lp-ev-badge {
  font-style: normal;
  padding: 2px 7px;
  border-radius: 999px;
  font-size: 10.5px;
  font-weight: 600;
  white-space: nowrap;
  border: 1px solid transparent;
}

.lp-ev-badge-ok {
  background: var(--ok-bg);
  border-color: var(--ok-border);
  color: var(--ok);
}

.lp-ev-badge-blue {
  background: var(--accent-soft);
  border-color: var(--accent-border);
  color: var(--accent);
}

.lp-ev-badge-cyan {
  background: var(--cyan-soft);
  border-color: color-mix(in srgb, var(--cyan) 28%, transparent);
  color: var(--cyan);
}

.lp-ev-badge-amber {
  background: var(--warn-bg);
  border-color: var(--warn-border);
  color: var(--warn);
}

.lp-ev-stat-val {
  font-size: clamp(18px, 1.8vw, 22px);
  line-height: 1.2;
  letter-spacing: -0.02em;
  color: var(--text);
}

.lp-ev-stat-sub {
  margin: 0;
  font-size: 11.5px;
  line-height: 1.45;
  color: var(--text-muted);
}

.lp-ev-bento {
  display: grid;
  grid-template-columns: minmax(0, 1.12fr) minmax(0, 1fr);
  gap: 14px;
  align-items: stretch;
}

.lp-ev-panel {
  padding: 16px 18px;
  border-radius: 12px;
  border: 1px solid var(--border);
  background: var(--bg);
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.lp-ev-panel-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 8px 10px;
}

.lp-ev-panel-head h3 {
  margin: 0;
  font-size: 14.5px;
  font-weight: 700;
  color: var(--text);
}

.lp-ev-chip {
  padding: 3px 8px;
  border-radius: 6px;
  background: var(--surface);
  border: 1px solid var(--border);
  font-size: 11px;
  color: var(--text-secondary);
  white-space: nowrap;
}

.lp-ev-tabs {
  display: inline-flex;
  padding: 2px;
  border-radius: 8px;
  border: 1px solid var(--border);
  background: var(--surface);
  gap: 2px;
  flex-shrink: 0;
}

.lp-ev-tab {
  padding: 4px 9px;
  border: none;
  border-radius: 6px;
  background: transparent;
  color: var(--text-secondary);
  font-size: 11.5px;
  font-weight: 600;
  white-space: nowrap;
}

.lp-ev-tab.active {
  background: var(--text);
  color: var(--bg);
}

.lp-ev-table-box {
  width: 100%;
  overflow-x: auto;
  border: 1px solid var(--border);
  border-radius: 9px;
  background: var(--surface);
}

.lp-ev-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 12.5px;
}

.lp-ev-table th,
.lp-ev-table td {
  padding: 8px 10px;
  text-align: left;
  border-bottom: 1px solid var(--border);
  vertical-align: middle;
  white-space: nowrap;
}

.lp-ev-table tr:last-child td {
  border-bottom: none;
}

.lp-ev-table th {
  font-size: 10.5px;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  color: var(--text-muted);
  background: var(--surface-hover);
  white-space: nowrap;
}

.lp-ev-delta {
  color: var(--ok);
  font-weight: 700;
  white-space: nowrap;
}

.lp-ev-mini-facts {
  margin-top: auto;
  display: flex;
  flex-wrap: wrap;
  gap: 6px 14px;
  padding-top: 8px;
  border-top: 1px solid var(--border);
  font-size: 12px;
  color: var(--text-secondary);
}

.lp-ev-bars {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.lp-ev-bar-row {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.lp-ev-bar-meta {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 8px;
  font-size: 12px;
  color: var(--text);
}

.lp-ev-bar-track {
  width: 100%;
  height: 7px;
  border-radius: 999px;
  background: var(--surface-hover);
  overflow: hidden;
}

.lp-ev-bar-fill {
  height: 100%;
  border-radius: 999px;
}

.lp-ev-fill-muted {
  background: var(--text-muted);
  opacity: 0.45;
}

.lp-ev-fill-ok {
  background: var(--ok);
}

.lp-ev-fill-blue {
  background: #2563eb;
}

.lp-ev-budget-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 8px;
}

.lp-ev-budget-tile {
  padding: 8px 10px;
  border-radius: 8px;
  border: 1px solid var(--border);
  background: var(--surface);
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.lp-ev-bt-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 12px;
}

.lp-ev-bt-mid {
  font-size: 11.5px;
  color: var(--text);
}

.lp-ev-budget-tile small {
  font-size: 10.5px;
}

.lp-ev-machine-grid {
  margin-top: auto;
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 8px;
  padding-top: 10px;
  border-top: 1px solid var(--border);
}

.lp-ev-machine-grid > div {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.lp-ev-machine-grid small {
  font-size: 10.5px;
}

.lp-ev-machine-grid strong {
  font-size: 12px;
  color: var(--text);
}

.lp-ev-footnote {
  margin: 12px 0 0;
  font-size: 11.5px;
  line-height: 1.5;
  color: var(--text-muted);
}

/* 4-Column Feature Cards with Bespoke Icon Tiles */
.lp-cards-4 {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 16px;
}

.lp-feat-card {
  padding: 24px 22px 20px;
  border-radius: 14px;
  border: 1px solid var(--border);
  background: var(--surface);
  display: flex;
  flex-direction: column;
  gap: 12px;
  box-shadow: var(--shadow-sm);
  transition: transform 0.16s ease, box-shadow 0.16s ease, border-color 0.16s ease;
}

.lp-feat-card:hover {
  transform: translateY(-2px);
  box-shadow: var(--shadow-md);
  border-color: var(--border-strong);
}

.lp-icon-tile {
  width: 40px;
  height: 40px;
  border-radius: 10px;
  display: grid;
  place-items: center;
  border: 1px solid transparent;
}

.lp-tile-blue {
  background: var(--accent-soft);
  border-color: var(--accent-border);
  color: var(--accent);
}

.lp-tile-teal {
  background: var(--cyan-soft);
  border-color: color-mix(in srgb, var(--cyan) 28%, transparent);
  color: var(--cyan);
}

.lp-tile-amber {
  background: var(--warn-bg);
  border-color: var(--warn-border);
  color: var(--warn);
}

.lp-tile-emerald {
  background: var(--ok-bg);
  border-color: var(--ok-border);
  color: var(--ok);
}

.lp-feat-card h3 {
  margin: 2px 0 0;
  font-size: 16px;
  line-height: 1.32;
  font-weight: 700;
  letter-spacing: -0.015em;
}

.lp-feat-card p {
  margin: 0;
  font-size: 13.5px;
  line-height: 1.62;
  color: var(--text-secondary);
  flex: 1;
}

.lp-card-foot {
  margin-top: 6px;
  padding-top: 12px;
  border-top: 1px solid var(--border);
  font-size: 12px;
  font-weight: 600;
  color: var(--text-muted);
}

/* Clean Midnight Night Scene Interactive Band (NO fake neon blobs) */
.lp-night-band {
  padding: 88px 0;
  background: #0b0f17;
  color: #f8fafc;
  border-top: 1px solid #1e2433;
  border-bottom: 1px solid #1e2433;
  scroll-margin-top: 64px;
}

.lp-night-grid {
  display: grid;
  grid-template-columns: minmax(0, 0.92fr) minmax(0, 1.25fr);
  gap: 36px;
  align-items: center;
}

.lp-night-eyebrow {
  margin: 0 0 12px;
  font-family: 'JetBrains Mono', monospace;
  font-size: 11.5px;
  font-weight: 600;
  letter-spacing: 0.08em;
  color: #60a5fa;
}

.lp-night-copy h2 {
  margin: 0 0 14px;
  font-size: clamp(24px, 3vw, 34px);
  line-height: 1.18;
  letter-spacing: -0.025em;
  color: #ffffff;
}

.lp-night-copy p:not(.lp-night-eyebrow) {
  margin: 0 0 24px;
  font-size: 15px;
  line-height: 1.68;
  color: #cbd5e1;
}

.lp-night-copy strong {
  color: #ffffff;
}

.lp-night-controls {
  display: flex;
  flex-direction: column;
  gap: 9px;
}

.lp-night-ctrl-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 12.5px;
  color: #94a3b8;
  margin-bottom: 2px;
}

.lp-night-ctrl-head strong {
  color: #4ade80;
}

.lp-night-toggle {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px 14px;
  border-radius: 10px;
  background: #131824;
  border: 1px solid #242b3d;
  cursor: pointer;
  transition: opacity 0.15s ease, border-color 0.15s ease, background-color 0.15s ease;
}

.lp-night-toggle:hover {
  background: #192030;
  border-color: #36415c;
}

.lp-night-toggle.off {
  opacity: 0.42;
}

.lp-night-toggle input {
  width: 16px;
  height: 16px;
  margin: 0;
  flex-shrink: 0;
}

.lp-nt-blue {
  border-left: 3px solid #3b82f6;
}
.lp-nt-blue input {
  accent-color: #3b82f6;
}

.lp-nt-amber {
  border-left: 3px solid #f59e0b;
}
.lp-nt-amber input {
  accent-color: #f59e0b;
}

.lp-nt-cyan {
  border-left: 3px solid #06b6d4;
}
.lp-nt-cyan input {
  accent-color: #06b6d4;
}

.lp-night-toggle div {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.lp-night-toggle strong {
  font-size: 13.5px;
  color: #ffffff;
}

.lp-night-toggle small {
  font-size: 12px;
  color: #94a3b8;
}

.lp-night-toggle > span {
  font-size: 12.5px;
  font-weight: 700;
  color: #ffffff;
  padding: 3px 9px;
  border-radius: 6px;
  background: #1f2739;
}

.lp-night-stage {
  border-radius: 14px;
  overflow: hidden;
  border: 1px solid #242b3d;
  background: #090b10;
  box-shadow: 0 22px 54px rgba(0, 0, 0, 0.45);
}

.lp-night-frame {
  position: relative;
  width: 100%;
  aspect-ratio: 16 / 9;
  overflow: hidden;
}

.lp-night-caption {
  padding: 11px 16px;
  background: #111622;
  border-top: 1px solid #242b3d;
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
  font-size: 12.5px;
  color: #94a3b8;
}

/* Team & Connected Workflow Section */
.lp-team-band {
  background: var(--surface);
  border-bottom: 1px solid var(--border);
}

.lp-team-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.05fr) minmax(0, 1fr);
  gap: 48px;
  align-items: center;
}

.lp-team-photo-col {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.lp-team-photo-frame {
  border-radius: 14px;
  overflow: hidden;
  border: 1px solid var(--border);
  box-shadow: 0 18px 40px rgba(15, 23, 42, 0.09);
  aspect-ratio: 16 / 10;
  background: var(--bg);
}

.lp-team-img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
}

.lp-team-placeholder {
  width: 100%;
  height: 100%;
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  gap: 6px;
  padding: 24px;
  text-align: center;
  color: var(--text-secondary);
}

.lp-spec-row {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.lp-spec-item {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  padding: 6px 11px;
  border-radius: 7px;
  font-size: 12px;
  font-weight: 600;
  color: var(--text-secondary);
  background: var(--bg);
  border: 1px solid var(--border);
}

.lp-spec-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
}

.lp-dot-ok {
  background: #10b981;
}
.lp-dot-blue {
  background: #2563eb;
}
.lp-dot-amber {
  background: #f59e0b;
}

.lp-team-copy h2 {
  margin: 0 0 12px;
  font-size: clamp(24px, 3vw, 34px);
  line-height: 1.18;
  letter-spacing: -0.025em;
  font-weight: 800;
}

.lp-team-copy > p:not(.lp-sec-eyebrow) {
  margin: 0 0 26px;
  font-size: 15px;
  line-height: 1.66;
  color: var(--text-secondary);
}

.lp-rail-steps {
  list-style: none;
  margin: 0;
  padding: 0;
  position: relative;
  display: flex;
  flex-direction: column;
  gap: 18px;
}

.lp-rail-steps::before {
  content: '';
  position: absolute;
  left: 13px;
  top: 28px;
  bottom: 24px;
  width: 1px;
  background: var(--border-strong);
}

.lp-rail-steps li {
  position: relative;
  display: flex;
  align-items: flex-start;
  gap: 14px;
}

.lp-rail-num {
  position: relative;
  z-index: 1;
  width: 28px;
  height: 28px;
  border-radius: 50%;
  display: grid;
  place-items: center;
  background: var(--surface);
  border: 1.5px solid var(--accent);
  color: var(--accent);
  font-size: 12px;
  font-weight: 700;
  flex-shrink: 0;
}

.lp-rail-steps strong {
  display: block;
  font-size: 14.5px;
  font-weight: 700;
  margin-bottom: 3px;
  color: var(--text);
}

.lp-rail-steps p {
  margin: 0;
  font-size: 13.5px;
  line-height: 1.58;
  color: var(--text-muted);
}

/* Crisp Architectural Dark Closing CTA */
.lp-final-band {
  padding: 76px 0;
  background: var(--bg);
}

.lp-final-card {
  position: relative;
  overflow: hidden;
  border-radius: 18px;
  padding: 56px 44px;
  background: #0f172a;
  border: 1px solid #1e293b;
  color: #ffffff;
  text-align: center;
  box-shadow: 0 22px 50px rgba(15, 23, 42, 0.18);
}

.lp-final-grid-bg {
  position: absolute;
  inset: 0;
  pointer-events: none;
  background-image:
    linear-gradient(to right, rgba(148, 163, 184, 0.08) 1px, transparent 1px),
    linear-gradient(to bottom, rgba(148, 163, 184, 0.08) 1px, transparent 1px);
  background-size: 40px 40px;
  mask-image: radial-gradient(ellipse 70% 80% at 50% 50%, rgba(0, 0, 0, 0.7), transparent 100%);
  -webkit-mask-image: radial-gradient(ellipse 70% 80% at 50% 50%, rgba(0, 0, 0, 0.7), transparent 100%);
}

.lp-final-content {
  position: relative;
  z-index: 1;
  max-width: 680px;
  margin: 0 auto;
}

.lp-final-eyebrow {
  margin: 0 0 12px;
  font-family: 'JetBrains Mono', monospace;
  font-size: 11.5px;
  font-weight: 600;
  letter-spacing: 0.09em;
  color: #60a5fa;
}

.lp-final-content h2 {
  margin: 0 0 14px;
  font-size: clamp(26px, 3.3vw, 38px);
  line-height: 1.16;
  letter-spacing: -0.03em;
  color: #ffffff;
}

.lp-final-content p:not(.lp-final-eyebrow) {
  margin: 0 auto 28px;
  max-width: 580px;
  font-size: 15.5px;
  line-height: 1.65;
  color: #cbd5e1;
}

.lp-final-btns {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 10px;
}

.lp-btn-white {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 12px 24px;
  border-radius: 8px;
  font-size: 14.5px;
  font-weight: 700;
  background: #ffffff;
  color: #0f172a;
  transition: transform 0.15s ease, background-color 0.15s ease;
}

.lp-btn-white:hover {
  transform: translateY(-1px);
  background: #f1f5f9;
  color: #0f172a;
}

.lp-btn-dark-outline {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 12px 18px;
  border-radius: 8px;
  font-size: 14px;
  font-weight: 600;
  background: #1e293b;
  border: 1px solid #334155;
  color: #f8fafc;
  transition: background-color 0.15s ease, border-color 0.15s ease;
}

.lp-btn-dark-outline:hover {
  background: #334155;
  border-color: #475569;
  color: #ffffff;
}

/* Footer */
.lp-footer {
  border-top: 1px solid var(--border);
  background: var(--surface);
  padding: 24px 0;
}

.lp-footer-inner {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 14px;
  font-size: 13px;
}

.lp-footer-left {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px;
}

.lp-footer-links {
  display: flex;
  flex-wrap: wrap;
  gap: 18px;
}

.lp-footer-links a {
  color: var(--text-secondary);
  font-weight: 500;
}

.lp-footer-links a:hover {
  color: var(--accent);
}

@media (max-width: 1024px) {
  .lp-nav {
    display: none;
  }

  .lp-menu-toggle {
    display: grid;
  }

  .lp-mobile-drawer {
    display: block;
  }

  .lp-cards-4,
  .lp-ev-strip {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .lp-ev-stat:nth-child(2) {
    border-right: none;
  }

  .lp-ev-stat:nth-child(1),
  .lp-ev-stat:nth-child(2) {
    border-bottom: 1px solid var(--border);
  }

  .lp-ev-bento {
    grid-template-columns: 1fr;
  }

  .lp-night-grid,
  .lp-team-grid {
    grid-template-columns: 1fr;
    gap: 28px;
  }

  .lp-section,
  .lp-night-band {
    padding: 64px 0;
  }
}

@media (max-width: 720px) {
  .lp-wrap {
    padding-inline: 16px;
  }

  .lp-mobile-drawer-actions {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .lp-mobile-drawer-cta {
    grid-column: 1 / -1;
  }

  .lp-topbar-inner {
    height: 58px;
    gap: 8px;
  }

  .lp-inspector-btn {
    display: none;
  }

  .lp-theme-full {
    display: none;
  }

  .lp-theme-short {
    display: inline;
  }

  .lp-btn-nav {
    padding: 6px 10px;
    font-size: 12px;
  }

  .lp-stage-header {
    padding: 10px 12px;
  }

  .lp-stage-tabs {
    width: 100%;
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }

  .lp-stage-tab {
    padding: 6px 6px;
    font-size: 11.5px;
    text-align: center;
  }

  .lp-delta-chip {
    width: 100%;
    text-align: center;
    font-size: 11.5px;
  }

  .lp-float-badge {
    bottom: 8px;
    padding: 4px 8px;
    font-size: 10px;
    gap: 5px;
    max-width: calc(50% - 14px);
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .lp-float-left {
    left: 8px;
  }

  .lp-float-right {
    right: 8px;
  }

  .lp-divider-btn {
    width: 30px;
    height: 30px;
    font-size: 12px;
  }
}

@media (max-width: 640px) {
  .lp-hero {
    padding: 40px 0 36px;
  }

  .lp-hero-copy {
    margin-bottom: 28px;
  }

  .lp-subhead {
    font-size: 14.5px;
  }

  .lp-hero-btns {
    flex-direction: column;
    align-items: stretch;
  }

  .lp-btn-hero {
    width: 100%;
    padding: 11px 16px;
    font-size: 14px;
  }

  .lp-trust-row {
    justify-content: flex-start;
    text-align: left;
    gap: 8px 16px;
    font-size: 12.5px;
  }

  .lp-palette-strip {
    padding: 10px 12px;
  }

  .lp-color-chip {
    padding: 3px 8px;
    font-size: 11.5px;
  }

  .lp-section,
  .lp-night-band {
    padding: 48px 0;
  }

  .lp-sec-head {
    margin-bottom: 28px;
  }

  .lp-evidence-band {
    padding: 36px 0;
  }

  .lp-cards-4,
  .lp-ev-strip,
  .lp-ev-budget-grid,
  .lp-ev-machine-grid {
    grid-template-columns: 1fr;
  }

  .lp-ev-stat {
    border-right: none;
    border-bottom: 1px solid var(--border);
  }

  .lp-ev-stat:last-child {
    border-bottom: none;
  }

  .lp-ev-panel {
    padding: 14px;
    overflow-x: auto;
  }

  .lp-night-toggle {
    padding: 10px 12px;
    gap: 10px;
  }

  .lp-night-toggle strong {
    font-size: 13px;
  }

  .lp-night-toggle small {
    font-size: 11.5px;
  }

  .lp-final-band {
    padding: 48px 0;
  }

  .lp-final-card {
    padding: 32px 18px;
    border-radius: 14px;
  }

  .lp-final-btns {
    flex-direction: column;
    align-items: stretch;
  }

  .lp-btn-white,
  .lp-btn-dark-outline {
    width: 100%;
  }

  .lp-footer-links {
    gap: 10px 14px;
  }
}

@media (max-width: 420px) {
  .lp-wrap {
    padding-inline: 12px;
  }

  .lp-brand {
    gap: 7px;
  }

  .lp-brand-badge {
    width: 27px;
    height: 27px;
  }

  .lp-brand-name strong {
    font-size: 13.5px;
  }

  .lp-brand-name small {
    display: none;
  }

  .lp-topbar-actions {
    gap: 5px;
  }

  .lp-theme-btn {
    padding: 5px 7px;
    font-size: 11.5px;
  }

  .lp-btn-nav {
    padding: 5px 8px;
    font-size: 11.5px;
  }

  .lp-menu-toggle {
    width: 30px;
    height: 30px;
  }

  .lp-stage-tabs {
    grid-template-columns: 1fr;
  }

  .lp-float-badge {
    display: none;
  }
}

@media (max-width: 360px) {
  .lp-mobile-drawer-actions {
    grid-template-columns: 1fr;
  }
}
</style>
