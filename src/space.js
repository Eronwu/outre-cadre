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
  {
    x: -5.8,
    z: 16.9,
    label: '画家的露台',
    title: '她在为谁而坐？',
    type: '史实',
    text: '卢浮宫把画中的人认作佛罗伦萨商人弗朗切斯科·德尔·焦孔多的妻子丽莎·盖拉尔迪尼。约在 1503 年，达·芬奇开始在一块杨木板上画她。这幅肖像一直留在他身边，直到生命的最后。',
    note: '人物与材料见卢浮宫馆藏记录。眼前的露台是想象中的取景地。',
    source: 'https://collections.louvre.fr/en/ark%3A/53355/cl010062370',
  },
  {
    x: 5,
    z: 0,
    label: '石桥',
    title: '远山为何泛蓝？',
    type: '画作观察',
    text: '从桥上望向山谷，再看近处的树叶。距离越远，岩石的轮廓越模糊，颜色也越偏蓝绿。回到画前，你可以在丽莎肩后的远山中找到这种深浅变化。试着再找找她身后那座很小的桥。',
    note: '桥的轮廓取自原作，所在地点、大小和具体路径均为艺术演绎。',
    source: 'https://collections.louvre.fr/en/ark%3A/53355/cl010062370',
  },
  {
    x: 15.5,
    z: -9,
    label: '河谷柏树林',
    title: '寄往画外的信',
    type: '虚构',
    text: '石桌上压着一封没有署名的信。\n\n“你问我为何微笑。那天，远处的桥上有个人把帽子落进河里。他追了很久，才发现帽子已被另一岸的孩子捞了起来。画家看不见那座桥，只有我看得见。”',
    note: '为《画框之外》创作的故事，信件与事件均属虚构。',
  },
]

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
