import * as T from 'three'
import { builder, shadowMap } from './build.js'
import { smooth } from './space.js'

// The portrait camera, the relief and the painted rectangle share one frustum.
// The viewer can move independently of the sitter once they leave this point.
export const painter = { x: -3, z: 20.95, y: 6.445, yaw: 0, pitch: 0 }
export const chair = { x: -3, z: 19.32 }
const height = 0.943,
  width = (height * 960) / 1431,
  distance = painter.z - chair.z
export const portraitFov = (aspect) =>
  (2 * Math.atan((Math.max(height, width / aspect) * 0.5) / distance) * 180) / Math.PI

// Hand-traced left/right contour in pixels of the original panel. Column 4
// is the estimated back half-depth. No measurements survive outside the panel.
const profile = [
  [136, 469, 484, 0.003],
  [139, 441, 508, 0.024],
  [145, 417, 537, 0.044],
  [158, 396, 564, 0.066],
  [178, 371, 591, 0.085],
  [204, 356, 612, 0.102],
  [236, 339, 631, 0.113],
  [267, 317, 642, 0.12],
  [298, 306, 647, 0.122],
  [326, 303, 651, 0.126],
  [344, 309, 653, 0.126],
  [374, 294, 656, 0.125],
  [411, 290, 659, 0.117],
  [461, 296, 672, 0.113],
  [490, 298, 674, 0.109],
  [546, 316, 672, 0.106],
  [595, 311, 694, 0.11],
  [627, 301, 713, 0.118],
  [659, 290, 742, 0.132],
  [679, 259, 772, 0.14],
  [710, 231, 808, 0.153],
  [738, 217, 831, 0.155],
  [762, 186, 842, 0.153],
  [800, 175, 852, 0.151],
  [830, 175, 864, 0.154],
  [863, 165, 875, 0.155],
  [903, 146, 886, 0.159],
  [927, 119, 902, 0.16],
  [952, 80, 912, 0.164],
  [991, 51, 917, 0.17],
  [1040, 33, 919, 0.178],
  [1090, 20, 920, 0.186],
  [1150, 27, 923, 0.187],
  [1192, 19, 924, 0.19],
  [1270, 18, 927, 0.193],
  [1350, 26, 929, 0.2],
  [1430, 28, 924, 0.21],
]
const rearProfile = [
  [0, 510, 510],
  [0.02, 435, 586],
  [0.055, 403, 619],
  [0.1, 374, 653],
  [0.17, 339, 685],
  [0.23, 324, 698],
  [0.31, 300, 723],
  [0.395, 282, 743],
  [0.42, 248, 775],
  [0.455, 187, 834],
  [0.49, 140, 882],
  [0.54, 110, 909],
  [0.64, 85, 923],
  [0.77, 56, 960],
  [0.87, 53, 969],
  [1, 18, 997],
]
function sample(rows, y) {
  const b = rows.findIndex((p) => p[0] >= y)
  if (b <= 0) return b === 0 ? rows[0] : rows.at(-1)
  const l = rows[b - 1],
    r = rows[b]
  return r.map((v, i) => T.MathUtils.lerp(l[i], v, (y - l[0]) / (r[0] - l[0])))
}

export function sitter(scene, m, depth) {
  const group = new T.Group()
  scene.add(group)
  group.position.set(chair.x, 5.4, chair.z)
  const half = 96,
    rows = 216
  for (const reverse of [false, true]) {
    const g = new T.PlaneGeometry(1, 1, half, rows)
    const p = g.attributes.position,
      uv = g.attributes.uv,
      shade = []
    for (let row = 0; row <= rows; row++) {
      const t = row / rows,
        py = 136 + 1294 * t
      const [, left, right, thickness] = sample(profile, py)
      const [, backL, backR] = sample(rearProfile, t)
      for (let col = 0; col <= half; col++) {
        const i = row * (half + 1) + col,
          angle = (Math.PI * col) / half
        const s = (1 - Math.cos(angle)) * 0.5,
          curve = Math.sin(angle)
        const px = left + (right - left) * s,
          u = px / 960,
          v = py / 1431
        const d = depth[Math.floor(v * 384) * 256 + Math.floor(u * 256)] / 255
        const torso = smooth(525, 770, py),
          arms = smooth(960, 1190, py)
        const local = torso * (d - 0.5) * 0.16 + (1 - torso) * (d - 0.5) * 0.24
        const nose = 0.016 * Math.exp(-(((px - 420) / 37) ** 2 + ((py - 395) / 50) ** 2))
        const z = reverse ? -thickness * curve : (thickness + local + arms * 0.112 + nose) * curve
        // Back-project the front onto the original viewing rays so that eye,
        // hands and smile stay registered to the painting from the easel.
        const perspective = reverse ? 1 : (distance - z) / distance
        p.setXYZ(
          i,
          (u - 0.5) * width * perspective,
          painter.y - 5.4 + (0.5 - v) * height * perspective,
          z,
        )
        if (reverse) uv.setXY(i, (backR - (backR - backL) * s) / 1024, 1 - (95 + t * 1430) / 1536)
        else uv.setXY(i, u, 1 - v)
        const light = 0.68 + 0.32 * smooth(0.02, 0.4, curve)
        shade.push(light, light, light)
      }
    }
    g.setAttribute('color', new T.Float32BufferAttribute(shade, 3))
    g.computeVertexNormals()
    const mat = m.flat(0xffffff, {
      map: m.texture(reverse ? '/world/reverse.webp' : '/art/lisa.webp'),
      side: T.DoubleSide,
      vertexColors: true,
    })
    const obj = new T.Mesh(g, mat)
    obj.castShadow = true
    group.add(obj)
  }
  // Folded skirt below the bottom edge of the original, and a wooden chair.
  const b = builder(group)
  const dark = m.paint(0x34231a),
    oak = m.paint(0x583117),
    brass = m.paint(0xb99344)
  const skirt = new T.CylinderGeometry(1, 1, 0.65, 96, 20)
  const p = skirt.attributes.position
  for (let i = 0; i < p.count; i++) {
    const x = p.getX(i),
      z = p.getZ(i),
      a = Math.atan2(x, z),
      s = 0.5 - p.getY(i) / 0.65
    const fold = 0.023 * Math.sin(17 * a + s * 1.75) + 0.012 * Math.cos(27 * a - s)
    const lap = smooth(0, 0.25, s)
    p.setXYZ(
      i,
      x * (0.25 + 0.13 * s + fold),
      p.getY(i),
      z * (0.232 + 0.14 * lap + 0.04 * s + fold) + 0.035 + 0.145 * lap + 0.068 * s,
    )
  }
  skirt.computeVertexNormals()
  const fabric = m.texture('/world/reverse.webp').clone()
  fabric.repeat.set(0.42, 0.126)
  fabric.offset.set(0.31, 0.046)
  fabric.needsUpdate = true
  b.add(skirt, m.paint(0xdbcfc3, null, { map: fabric }), 0, 0.337, 0)
  b.box(oak, 0, 0.487, -0.05, 0.56, 0.057, 0.515)
  for (const s of [-1, 1]) {
    b.cyl(dark, 0.225 * s, 0.388, -0.255, 0.019, 0.023, 0.776)
    b.cyl(brass, 0.225 * s, 0.776, -0.255, 0.025, 0.025, 0.016)
    b.add(new T.SphereGeometry(0.023, 12, 10), oak, 0.225 * s, 0.804, -0.255)
    b.cyl(oak, 0.207 * s, 0.282, 0.15, 0.018, 0.027, 0.564)
    b.box(oak, 0.207 * s, 0.55, -0.004, 0.036, 0.038, 0.47)
  }
  for (const y of [0.54, 0.72]) b.box(oak, 0, y, -0.254, 0.46, 0.06, 0.036)
  b.add(
    new T.PlaneGeometry(1.62, 1.84),
    m.flat(0xffffff, { map: shadowMap(), transparent: true, depthWrite: false }),
    0,
    0.01,
    0.1,
    0,
    -Math.PI / 2,
  )
  b.finish()
}
