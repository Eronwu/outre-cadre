import * as T from 'three'
import { clamp, smooth } from './space.js'

// Flight begins at the low point of a drinking pass, upstream of the bridge.
// The birds take separate lines over the water and round the tree crowns.
export function flightPath(second) {
  const points = [
    [3.64, 0.031, -8.1],
    [3.72, 0.25, -6.7],
    [4.4, 1.84, -4.6],
    [5.65, 5.84, -1.35],
    [9.03, 8.83, 2.42],
    [14, 11.65, 4.2],
    [21.85, 12.4, 0.15],
    [23, 12.55, -8],
    [19.7, 12.28, -14.2],
    [12.2, 11.67, -15.6],
    [6.8, 10.18, -10.7],
    [-1.1, 9.48, 1.2],
    [-10.5, 9.29, 4.7],
    [-17.42, 11.96, -1.7],
    [-23, 13.65, -13.8],
    [-22.4, 13.3, -28.7],
    [-12.4, 13.8, -35],
    [-3.1, 11.94, -32],
    [0.57, 7.94, -26.05],
    [1.5, 4.2, -21],
    [2.9, 1.64, -16.2],
    [3.35, 0.902, -11.44],
    [3.56, 0.25, -9.5],
  ]
  const path = new T.CatmullRomCurve3(
    points.map(([x, y, z], i) => {
      if (!second) return new T.Vector3(x, y, z)
      const spread = smooth(1, 7, y)
      return new T.Vector3(
        x + 1.34 - 1.36 * spread * Math.sin(i),
        y + spread * (1.49 + 0.45 * Math.cos(2 * i)),
        z + 0.72 - 2.1 * spread,
      )
    }),
    true,
  )
  path.arcLengthDivisions = 960
  return path
}

// In local coordinates +Z runs from the tail to the beak. Build the back,
// pale breast, throat and beak as successive elliptical sections.
function swallow(material) {
  const g = new T.BufferGeometry(),
    xyz = [],
    colors = [],
    indices = []
  function point(color, x = 0, y = 0, z = 0) {
    const c = new T.Color(color)
    colors.push(c.r, c.g, c.b)
    xyz.push(x, y, z)
    return xyz.length / 3 - 1
  }
  const rings = [
    [-0.059, 0.003, 0.005, 0.004],
    [-0.028, 0.001, 0.017, 0.013],
    [0.011, 0, 0.023, 0.019],
    [0.036, 0.002, 0.02, 0.018],
    [0.056, 0.009, 0.016, 0.015],
    [0.068, 0.009, 0.011, 0.008],
    [0.089, 0.002, 0, 0],
  ]
  for (const [i, [z, h, w, r]] of rings.entries()) {
    for (let j = 0; j < 10; j++) {
      const a = (j * Math.PI) / 5
      const plumage = Math.cos(a) < -0.2 && i < 5 ? (i === 4 ? 0xa14d27 : 0xe8d3ac) : 0x1f2734
      const v = point(plumage, w * Math.sin(a), h + r * Math.cos(a), z)
      const next = j === 9 ? v - 9 : v + 1
      if (i) indices.push(v - 10, next - 10, v, v, next - 10, next)
    }
  }

  // Each rib has a leading edge, cambered centre and trailing edge.
  const ribs = [
    [0.008, 0.036, -0.032],
    [0.039, 0.038, -0.033],
    [0.08, 0.036, -0.032],
    [0.114, 0.021, -0.035],
    [0.15, -0.004, -0.047],
    [0.177, -0.033, -0.055],
    [0.194, -0.071, -0.071],
  ]
  const wings = []
  for (const side of [-1, 1]) {
    const root = point(0x1d212a)
    const split = point(0x313341)
    const streamer = point(0x1e1e28)
    const outer = point(0x202731)
    indices.push(root, split, streamer, root, streamer, outer)
    const start = colors.length / 3
    for (let j = 0; j < ribs.length; j++) {
      const v = point(0x3e4146)
      point(0x262c3a)
      point(0x171a20)
      if (j) indices.push(v - 3, v - 2, v, v, v - 2, v + 1, v - 2, v - 1, v + 1, v + 1, v - 1, v + 2)
    }
    wings.push({ side, root, split, streamer, outer, start })
  }
  const p = new T.Float32BufferAttribute(xyz, 3).setUsage(T.DynamicDrawUsage)
  g.setAttribute('position', p)
  g.setAttribute('color', new T.Float32BufferAttribute(colors, 3))
  g.setIndex(indices)
  g.boundingSphere = new T.Sphere(new T.Vector3(), 0.24)
  const mesh = new T.Mesh(g, material)
  mesh.name = 'Hirondelle'
  mesh.layers.set(1)
  function beat(phase, effort, bank, skim) {
    const a = 0.14 + 0.76 * effort * Math.sin(phase) + 0.23 * skim
    // A delayed wrist flexes on the recovery stroke. During a glide, the
    // hand opens out and the long tips of the tail steer into the turn.
    const b = -0.11 + 1.02 * effort * Math.sin(phase - 0.74) + 0.25 * skim
    const fan = 0.041 + 0.033 * Math.abs(bank) + 0.012 * skim
    for (const { side, root, split, streamer, outer, start } of wings) {
      p.setXYZ(root, 0, 0, -0.038)
      p.setXYZ(split, 0, 0.003, -0.082)
      p.setXYZ(streamer, side * fan - bank * 0.014, 0.008 + bank * 0.01 * side, -0.158)
      p.setXYZ(outer, side * 0.027, 0.002, -0.074)
      for (let i = 0; i < ribs.length; i++) {
        const [span, lead, trail] = ribs[i]
        const arm = Math.min(span, 0.08),
          hand = span - arm
        const x = side * (arm * Math.cos(a) + hand * Math.cos(b))
        const y = 0.006 + arm * Math.sin(a) + hand * Math.sin(b)
        const sweep = 0.25 * hand * effort * Math.max(0, Math.cos(phase))
        const v = start + 3 * i
        p.setXYZ(v, x, y, lead - sweep)
        p.setXYZ(v + 1, x, y + 0.1 * (lead - trail), (lead + trail) / 2 - sweep)
        p.setXYZ(v + 2, x, y - 0.07 * (lead - trail), trail - sweep)
      }
    }
    p.needsUpdate = true
  }
  return { mesh, beat }
}

export function swallows(scene, ripple, firstDip = 15.4) {
  const material = new T.MeshBasicMaterial({ vertexColors: true, side: T.DoubleSide })
  const birds = [0, 1].map((i) => {
    const path = flightPath(i)
    const body = swallow(material)
    scene.add(body.mesh)
    return {
      ...body,
      path,
      span: path.getLength(),
      period: 24.6 + i * 1.73,
      dip: firstDip + i * 1.28,
      lap: null,
    }
  })
  const before = new T.Vector3(),
    after = new T.Vector3(),
    aim = new T.Vector3()
  return (time, enabled) => {
    for (const bird of birds) {
      const { mesh, path, span, period, dip } = bird
      mesh.visible = enabled
      if (!enabled) continue
      const elapsed = (time - dip) / period
      const lap = Math.floor(elapsed)
      const u = elapsed - lap
      if (bird.lap !== null && lap !== bird.lap) {
        const origin = path.points[0]
        ripple(origin.x, origin.z, dip + lap * period, 0.79)
      }
      bird.lap = lap
      const p = path.getPointAt(u, mesh.position)
      // A one-metre baseline smooths the heading and measures curvature.
      const step = 1 / span
      path.getPointAt((u + 1 - step) % 1, before)
      path.getPointAt((u + step) % 1, after)
      aim.subVectors(after, before).normalize()
      const skim = 1 - smooth(0.035, 0.39, p.y)
      const turn = (p.z - before.z) * (after.x - p.x) - (p.x - before.x) * (after.z - p.z)
      const bank = clamp(-Math.atan((turn * (span / period) ** 2) / 9.81), -0.94, 0.94) * (1 - skim)
      const phase = time * 29.8 + 1.5 * Math.sin(1.53 * time) + dip * 5
      const effort =
        (1 - skim) *
        smooth(-0.29, 0.55, Math.sin(time * 2.6 + dip) + 0.32 * Math.cos(time * 4.27) + 1.7 * aim.y)
      mesh.lookAt(aim.add(p))
      mesh.rotateZ(bank)
      mesh.rotateX(0.39 * skim)
      bird.beat(phase, effort, bank, skim)
    }
  }
}
