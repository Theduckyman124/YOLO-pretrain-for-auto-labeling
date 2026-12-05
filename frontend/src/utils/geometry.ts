import type { BoxXYXY } from '@/types/api'

export interface ScaledRect {
  x: number
  y: number
  width: number
  height: number
}

/**
 * Scales pixel-space xyxy coordinates from natural image resolution to rendered viewport pixels.
 */
export function scaleBoxToDisplay(
  box: Pick<BoxXYXY, 'x1' | 'y1' | 'x2' | 'y2'>,
  naturalWidth: number,
  naturalHeight: number,
  renderedWidth: number,
  renderedHeight: number,
): ScaledRect {
  if (naturalWidth <= 0 || naturalHeight <= 0 || renderedWidth <= 0 || renderedHeight <= 0) {
    return { x: 0, y: 0, width: 0, height: 0 }
  }

  const scaleX = renderedWidth / naturalWidth
  const scaleY = renderedHeight / naturalHeight

  const clampedX1 = Math.max(0, Math.min(naturalWidth, box.x1))
  const clampedY1 = Math.max(0, Math.min(naturalHeight, box.y1))
  const clampedX2 = Math.max(clampedX1, Math.min(naturalWidth, box.x2))
  const clampedY2 = Math.max(clampedY1, Math.min(naturalHeight, box.y2))

  const x = clampedX1 * scaleX
  const y = clampedY1 * scaleY
  const width = Math.max(0, (clampedX2 - clampedX1) * scaleX)
  const height = Math.max(0, (clampedY2 - clampedY1) * scaleY)

  return {
    x: Number(x.toFixed(2)),
    y: Number(y.toFixed(2)),
    width: Number(width.toFixed(2)),
    height: Number(height.toFixed(2)),
  }
}

export function formatConfidence(confidence: number | null): string {
  if (confidence === null || Number.isNaN(confidence)) {
    return 'verified'
  }
  return `${Math.round(confidence * 100)}%`
}
