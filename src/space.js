// One scene unit = one metre. Level camera looks toward -Z.
export const room = { halfWidth: 10, front: 21, rear: -15, partition: 5, ceiling: 9.8 }
export const lisa = {
  width: 0.534,
  height: 0.794,
  frameWidth: 0.77,
  frameHeight: 1.01,
  y: 1.68,
  z: 0.13,
}
export const cana = { width: 9.94, height: 6.77, y: 4.35 }
export const terrace = { x: -3, z: 19, level: 5.4 }
export const stops = [
  { x: -5.8, z: 16.9 },
  { x: 5, z: 0 },
  { x: 15.5, z: -9 },
]

// Ordinary, walkable starting positions for a close look at each object.
export function studyPose(view, narrow) {
  const index = ['easel', 'bridge', 'grove'].indexOf(view)
  if (index < 0) return null
  const [dx, dz, yaw, pitch] = [
    [narrow ? 0.18 : 0.68, 1.48, narrow ? 0.12 : 0.35, -0.245],
    [narrow ? 0 : -0.36, -0.13, 0.035, narrow ? -0.465 : -0.29],
    [0.34, 0.8, 0.41, -0.56],
  ][index]
  const x = stops[index].x + dx,
    z = stops[index].z + dz
  return { x, z, yaw, pitch, y: ground(x, z) + 1.62 }
}

export const clamp = (x, a, b) => Math.min(b, Math.max(a, x))
export function smooth(a, b, v) {
  const t = clamp((v - a) / (b - a), 0, 1)
  return t * t * (3 - 2 * t)
}
export function riverX(z) {
  return 5 + 0.36 * z + 2.8 * (1 - Math.cos(z * 0.135)) + 0.09 * z * Math.sin(0.21 * z)
}
export const bankDistance = (x, z) => Math.abs(x - riverX(z)) - (5 + 0.5 * Math.sin(0.48 * z))
export const bridgeY = (x) => 1.87 + 0.52 * Math.max(0, 1 - ((x - 5) / 8) ** 2)
export const onBridge = (x, z) => Math.abs(x - 5) <= 8 && Math.abs(z) <= 1.46
export const onDeck = (x, z) => Math.abs(x + 3) <= 6 && z >= 16 && z <= 23
export const pathX = (z) => (z > 0 ? -3 - 2.5 * Math.sin(Math.PI * clamp(z / 16, 0, 1)) : 13 - 0.28 * z)
export function pathDistance(x, z) {
  const bend = Math.hypot(x - clamp(x, -3, 13), z)
  if (z >= 0 && z <= 22) return Math.min(bend, Math.abs(x - pathX(z)))
  if (z < 0 && z > -24) return Math.min(bend, Math.abs(x - pathX(z)) + Math.max(0, (-z - 11) / 2))
  return bend
}
export function land(x, z) {
  const bank = bankDistance(x, z)
  const d = Math.hypot((x + 3) * 0.9, (z - 19) * 0.75)
  const crest = (1 - smooth(5.6, 14, d)) * (1 - smooth(0, 8.5, 16 - z))
  const hill = 1.87 + (terrace.level - 1.87) * crest
  const surround = smooth(7, 29, Math.hypot(x - 3, z - 3))
  const roll =
    Math.sin(0.42 * x + 0.7) * Math.cos(0.24 * z) +
    0.37 * Math.cos(0.82 * z + 0.41 * x) +
    0.18 * Math.sin(1.3 * x - z)
  const rise = surround * (2.5 + 2 * Math.cos(0.21 * x + z * 0.12)) + 0.78 * roll
  const wild =
    smooth(1, 5, pathDistance(x, z)) *
    smooth(0, 4, Math.max(Math.abs(x + 3) - 6, Math.abs(z - 19.5) - 3.5))
  const y =
    hill +
    rise * wild * (1 - smooth(25, 46, Math.hypot(x - 3, z - 3))) -
    13 * smooth(35, 62, Math.hypot(x - 3, z - 3))
  const edge = smooth(-1.4, 2.8, bank)
  const approach = 1 - smooth(0.5, 3, Math.abs(z))
  const bankHeight = -0.78 + (y + 0.78) * edge
  return (
    bankHeight +
    (1.87 - bankHeight) * approach * smooth(1.4, 2.9, bank) -
    (1 - edge) * 13 * smooth(35, 62, Math.hypot(x - 3, z - 3))
  )
}
// The sloping sides meet the water at different offsets on each bank.
// Find the first dry point to within a couple of centimetres.
export function waterline(z, side) {
  const center = riverX(z)
  let lo = 3.4,
    hi = 6.5
  for (let i = 0; i < 8; i++) {
    const d = (lo + hi) / 2
    if (land(center + side * d, z) < 0) lo = d
    else hi = d
  }
  return center + side * hi
}

export function ground(x, z) {
  if (onBridge(x, z)) return bridgeY(x)
  if (onDeck(x, z)) return terrace.level
  return land(x, z)
}
export function inRoom(x, z) {
  if (Math.abs(x) > room.halfWidth - 0.85 || z > room.front - 0.95 || z < room.rear + 0.85) return false
  if (Math.abs(x) < 5.4 && z > -1.15 && z < 0.48) return false
  if (Math.abs(x) < 3.85 && z > 0 && z < 1.1) return false
  return true
}
export function inValley(x, z) {
  if (Math.hypot(x - 2, z - 3) > 32) return false
  if (onBridge(x, z)) return Math.abs(z) < 1.16
  if (land(x, z) < 0.22) return false
  if (Math.abs(x + 3) < 6.1 && z > 15.85 && z < 23.15) {
    if (Math.abs(x + 3) > 5.55 || z > 22.55 || (z < 16.42 && Math.abs(x + 3) > 1.7)) return false
    if (Math.abs(x + 3) > 3.85 && Math.abs(x + 3) < 4.65 && Math.abs(z - 17.35) < 0.49) return false
  }
  return true
}
export function seeded(seed) {
  return () => (seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0) / 4294967296
}
