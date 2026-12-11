export interface ClassColorStyle {
  stroke: string
  text: string
}

/**
 * Maximum perceptual separation palette for the 10 BDD100K detection classes (0..9).
 * Every pair has distinct hue AND luminance/text contrast so co-occurring street objects
 * (bike, car, motor, rider, person, traffic sign, traffic light, truck, bus, train)
 * never look alike on day or night frames.
 *
 * 0: bike          -> Vivid Orange   (#f97316)
 * 1: bus           -> Rich Brown     (#92400e)
 * 2: car           -> Royal Blue     (#2563eb)
 * 3: motor         -> Vivid Purple   (#9333ea)
 * 4: person        -> Crimson Red    (#dc2626)
 * 5: rider         -> Emerald Green  (#16a34a)
 * 6: traffic light -> Bright Yellow  (#facc15)
 * 7: traffic sign  -> Hot Pink       (#f472b6)
 * 8: train         -> Silver White   (#f1f5f9)
 * 9: truck         -> Electric Cyan  (#00e5ff)
 */
export const CLASS_COLOR_PALETTE: readonly ClassColorStyle[] = [
  { stroke: '#f97316', text: '#09090b' }, // 0: bike (Orange)
  { stroke: '#92400e', text: '#ffffff' }, // 1: bus (Brown)
  { stroke: '#2563eb', text: '#ffffff' }, // 2: car (Royal Blue)
  { stroke: '#9333ea', text: '#ffffff' }, // 3: motor (Purple)
  { stroke: '#dc2626', text: '#ffffff' }, // 4: person (Crimson Red)
  { stroke: '#16a34a', text: '#ffffff' }, // 5: rider (Green)
  { stroke: '#facc15', text: '#09090b' }, // 6: traffic light (Yellow)
  { stroke: '#f472b6', text: '#09090b' }, // 7: traffic sign (Pink)
  { stroke: '#f1f5f9', text: '#09090b' }, // 8: train (Silver White)
  { stroke: '#00e5ff', text: '#09090b' }, // 9: truck (Electric Cyan)
]

function hslToHex(h: number, s: number, l: number): string {
  const sNorm = s / 100
  const lNorm = l / 100
  const k = (n: number) => (n + h / 30) % 12
  const a = sNorm * Math.min(lNorm, 1 - lNorm)
  const f = (n: number) =>
    Math.round(255 * (lNorm - a * Math.max(-1, Math.min(k(n) - 3, Math.min(9 - k(n), 1)))))
      .toString(16)
      .padStart(2, '0')
  return `#${f(0)}${f(8)}${f(4)}`
}

export function getClassColorStyle(classId: number): ClassColorStyle {
  const safeId = Number.isFinite(classId) ? Math.abs(Math.trunc(classId)) : 0
  if (safeId < CLASS_COLOR_PALETTE.length) {
    return CLASS_COLOR_PALETTE[safeId]
  }
  // Golden-angle distinct color for custom class IDs >= 10 (never wraps onto 0..9)
  const hue = Math.round(((safeId - CLASS_COLOR_PALETTE.length + 1) * 137.508 + 15) % 360)
  const lightness = safeId % 2 === 0 ? 52 : 66
  return {
    stroke: hslToHex(hue, 82, lightness),
    text: lightness >= 60 ? '#09090b' : '#ffffff',
  }
}

export function getClassColor(classId: number): string {
  return getClassColorStyle(classId).stroke
}

export function getClassTextColor(classId: number): string {
  return getClassColorStyle(classId).text
}
