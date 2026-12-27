import { asset } from './assets.js'
import { decodeBasin } from './basin.js'
import * as T from 'three'
import { river } from './river.js'
import { swallows } from './swallows.js'
import { MeshBVH, acceleratedRaycast } from 'three-mesh-bvh'
import { builder, dots, shadowMap } from './build.js'
import { studies, support } from './studies.js'
import { meadow } from './breeze.js'
import {
  bridgeY,
  waterline,
  land,
  ground,
  pathDistance,
  bankDistance,
  seeded,
  smooth,
  stops,
  onDeck,
  onBridge,
} from './space.js'

async function mountainBasin(scene, m) {
  // The far landscape is a stationary mesh in the same world coordinate system
  // as the bridge, not a skybox following the camera.
  const checked = async (url) => {
    const r = await fetch(asset(url))
    if (!r.ok) throw new Error(url + ' ' + r.status)
    return r
  }
  const [meta, bytes] = await Promise.all([
    checked('/world/ridges.json').then((r) => r.json()),
    checked(import.meta.env.PROD ? '/world/ridges-v1.bin' : '/world/ridges.bin').then((r) =>
      r.arrayBuffer(),
    ),
  ])
  const { rows: h, columns: w, unitsPerMeter } = meta
  const xyz = import.meta.env.PROD ? await decodeBasin(bytes, w, h) : new Int16Array(bytes)
  if (xyz.length !== w * h * 3) throw new Error('山谷网格不完整')
  const g = new T.PlaneGeometry(1, 1, w, h + 1)
  const pos = g.attributes.position,
    uv = g.attributes.uv
  for (let y = 0; y < h + 2; y++)
    for (let x = 0; x <= w; x++) {
      const i = y * (w + 1) + x,
        j = ((y - 1) * w + (x % w)) * 3
      if (y === 0 || y === h + 1) pos.setXYZ(i, 0, y ? -65 : 372, 0)
      else pos.setXYZ(i, xyz[j] / unitsPerMeter, xyz[j + 1] / unitsPerMeter, xyz[j + 2] / unitsPerMeter)
      uv.setXY(i, (x + 0.5) / w, 1 - Math.max(0, Math.min(1, (y - 0.5) / h)))
    }
  const map = m.texture('/world/valley.webp')
  map.wrapT = T.ClampToEdgeWrapping
  const basin = new T.Mesh(g, m.flat(0xffffff, { map, side: T.DoubleSide, fog: false }))
  basin.name = 'DA360 · WorldGen'
  basin.scale.y = 0.67
  basin.position.set(2, -8, 3)
  scene.add(basin)
}

function terrain(scene, m) {
  const g = new T.PlaneGeometry(132, 132, 320, 320).rotateX(-Math.PI / 2)
  const p = g.attributes.position,
    uv = g.attributes.uv
  const colors = []
  for (let i = 0; i < p.count; i++) {
    const x = p.getX(i),
      z = p.getZ(i)
    const a = pathDistance(x, z) + 0.15 * Math.sin(x * 4 + z * 2) + 0.08 * Math.cos(x * 2 - z * 4)
    const road = 1 - smooth(0.86, 1.7, a)
    const y = land(x, z)
    p.setY(i, y - (onDeck(x, z) ? 0.13 : 0))
    uv.setXY(i, x / 5, z / 5)
    const dry = 0.76 + 0.13 * Math.sin(0.46 * x + 0.22 * z) + 0.09 * Math.sin(z * 0.62 - x * 0.34)
    colors.push(dry, smooth(-0.3, 1, y), road)
  }
  g.setAttribute('color', new T.Float32BufferAttribute(colors, 3))
  g.computeVertexNormals()
  const grass = m.paint(0xffffff, 'sparse_grass', { vertexColors: true })
  const gravel = m.texture('/mat/stony_dirt_path.webp')
  grass.onBeforeCompile = (shader) => {
    shader.uniforms.uPath = { value: gravel }
    shader.fragmentShader =
      'uniform sampler2D uPath;\n' +
      shader.fragmentShader.replace(
        '#include <color_fragment>',
        `
      vec3 road=texture2D(uPath,vMapUv*1.4).rgb * vec3(2.17,1.83,1.26);
      vec3 herb=diffuseColor.rgb*vec3(1.40,1.52,.85)*vColor.x;
      diffuseColor.rgb=mix(herb,road,max(vColor.b,1.-vColor.g)) * (.6+.4*vColor.g);
    `,
      )
  }
  const soil = new T.Mesh(g, grass)
  soil.receiveShadow = true
  scene.add(soil)
  // Query the same triangles that the player sees, including the uneven banks.
  g.boundsTree = new MeshBVH(g, { targetLeafSize: 12 })
  soil.raycast = acceleratedRaycast
  const down = new T.Raycaster(new T.Vector3(), new T.Vector3(0, -1, 0))
  down.firstHitOnly = true
  const height = (x, z) => {
    if (onBridge(x, z) || onDeck(x, z)) return ground(x, z)
    down.ray.origin.set(x, 30, z)
    return down.intersectObject(soil, false)[0]?.point.y ?? land(x, z)
  }
  return { height, soil }
}

function masonry(scene, m, returnView) {
  const b = builder(scene)
  const { box, cyl, add } = b
  const stone = m.paint(0xdabb91, 'stone_wall_02')
  const blocks = m.paint(0xfde1ad, 'stone_tiles')
  const cap = support(m.paint(0xb19573), false),
    base = m.paint(0x8f7352),
    bronze = m.paint(0x5f3d22)
  const gold = m.paint(0xeebc5c, null, { metalness: 0.16 })
  const timber = support(m.paint(0x814524), true)
  // Three openings are cut into a continuous stone profile, with radial voussoirs.
  const face = new T.Shape()
  face.moveTo(-3, -1)
  for (const x of [0, 5, 10]) {
    face.lineTo(x - 2.16, -1)
    for (let i = 0; i <= 24; i++) {
      const a = Math.PI * (1 - i / 24)
      face.lineTo(x + 2.16 * Math.cos(a), 0.02 + Math.sin(a) * 1.52)
    }
    face.lineTo(x + 2.16, -1)
    for (const s of [-1, 1])
      for (let i = 0; i < 19; i++) {
        const a = ((i + 0.5) / 19) * Math.PI
        const tilt = Math.atan2(2.16 * Math.sin(a), 1.52 * Math.cos(a))
        box(
          i % 2 ? cap : base,
          x + 2.22 * Math.cos(a),
          0.06 + 1.6 * Math.sin(a),
          s * 1.46,
          0.22,
          0.289,
          0.11,
          0,
          0,
          tilt,
        )
      }
  }
  face.lineTo(13, -1)
  for (let i = 32; i >= 0; i--) face.lineTo(-3 + i * 0.5, bridgeY(-3 + i * 0.5) - 0.06)
  face.closePath()
  add(new T.ExtrudeGeometry(face, { depth: 2.9, bevelEnabled: false }), stone, 0, 0, -1.45, 0, 0, 0, 2.9)
  for (let i = 0; i < 32; i++) {
    const x = -2.75 + 0.5 * i,
      y = bridgeY(x),
      tilt = Math.atan((bridgeY(x + 0.25) - bridgeY(x - 0.25)) * 2)
    box(blocks, x, y - 0.06, 0, 0.517, 0.12, 3.04, 2.73, 0, tilt)
    for (const s of [-1, 1]) {
      box(stone, x, y + 0.245, s * 1.37, 0.52, 0.5, 0.22, 1.4, 0, tilt)
      box(cap, x, y + 0.53, s * 1.37, 0.513, 0.095, 0.3, 0, 0, tilt)
    }
  }
  for (const x of [-3, 13])
    for (const z of [-1.36, 1.36]) {
      box(stone, x, 2.28, z, 0.46, 0.89, 0.46, 0.85)
      box(cap, x, 2.77, z, 0.54, 0.1, 0.54)
      add(new T.SphereGeometry(0.18, 12, 10), base, x, 2.98, z)
    }
  // Loggia on a rise, with an open centre aligned with the descending path.
  box(stone, -3, 3.77, 19.5, 12, 3.08, 7, 3)
  box(blocks, -3, 5.315, 19.5, 12, 0.17, 7, 2.7)
  for (const s of [-1, 1]) {
    for (const [x, z, w, d] of [
      [-3 + s * 3.97, 16.16, 4.16, 0.28],
      [-3 + s * 5.85, 19.5, 0.29, 7],
      [-3 + s * 3.8, 22.83, 4.4, 0.29],
    ]) {
      box(stone, x, 5.68, z, w, 0.61, d, 1.72)
      box(cap, x, 6.03, z, w + 0.08, 0.12, d + 0.08)
    }
    for (const z of [17.35, 22.4]) {
      const x = -3 + s * 4.25
      box(blocks, x, 5.62, z, 0.86, 0.44, 0.86, 1.24)
      for (const [dy, rt, rb, h] of [
        [0.48, 0.43, 0.48, 0.11],
        [0.61, 0.34, 0.4, 0.15],
        [0.72, 0.33, 0.37, 0.07],
        [2.24, 0.265, 0.32, 3.04],
        [3.77, 0.33, 0.31, 0.13],
        [3.94, 0.45, 0.33, 0.22],
      ]) {
        cyl(blocks, x, 5.4 + dy, z, rt, rb, h, 32)
      }
      box(cap, x, 9.5, z, 0.97, 0.18, 0.97)
    }
  }
  for (const [y, w, h] of [
    [9.68, 9.7, 0.22],
    [9.93, 10, 0.31],
    [10.16, 10.5, 0.16],
  ])
    box(blocks, -3, y, 19.9, w, h, 6.6, 2.5)

  // The reverse portal shows the opposite wall of the actual gallery.
  for (const [w, h, d, mat] of [
    [2.66, 3.26, 0.26, timber],
    [2.57, 3.19, 0.278, gold],
    [2.46, 3.1, 0.3, bronze],
    [2.21, 3.01, 0.33, gold],
    [2.12, 2.92, 0.36, timber],
  ])
    box(mat, -3, 7.03, 22.42, w, h, d)
  add(new T.PlaneGeometry(1.86, 2.77), m.flat(0xffffff, { map: returnView }), -3, 7.03, 22.21, Math.PI)

  // Story props: easel, bronze survey marker, and sealed letter.
  const first = stops[0]
  for (const s of [-1, 1])
    box(timber, first.x + s * 0.23, 6.25, first.z, 0.065, 1.82, 0.073, 0, 0, 0.18 * s)
  box(timber, first.x, 6.21, first.z + 0.08, 1.04, 0.07, 0.22)
  box(timber, first.x, 6.66, first.z + 0.08, 0.86, 0.87, 0.05)
  const { x, z } = stops[2],
    y = ground(x, z)
  cyl(stone, x, y + 0.5, z, 0.28, 0.4, 1)
  cyl(cap, x, y + 1, z, 0.64, 0.59, 0.12, 64)
  add(new T.TorusGeometry(0.613, 0.009, 8, 64), cap, x, y + 1.06, z, 0, Math.PI / 2)
  cyl(base, x, y + 0.92, z, 0.56, 0.48, 0.05, 32)
  cyl(cap, x, y + 0.86, z, 0.4, 0.33, 0.08, 32)
  const tick = studies(scene, m, b, gold, bronze)
  b.finish()
  return tick
}

function plants(scene, m) {
  const rand = seeded(1503)
  const atlas = m.texture('/world/trees.webp')
  const leaf = m.flat(0xffffff, { side: T.DoubleSide, map: atlas, alphaTest: 0.42 })
  const shadow = m.flat(0xffffff, {
    map: shadowMap(),
    opacity: 0.7,
    transparent: true,
    depthWrite: false,
  })
  const b = builder(scene),
    trunks = []
  const cut = [
    [144, 330],
    [394, 738],
    [738, 1488],
    [1488, 2172],
  ]
  function tree(x, z, height, id) {
    const y = land(x, z) - height * 0.06
    const [u, v] = cut[id]
    const width = (height * (v - u)) / 724
    for (const angle of [0.03, 1.58]) {
      const g = new T.PlaneGeometry(width, height),
        uv = g.attributes.uv
      for (let i = 0; i < 4; i++) uv.setX(i, (u + uv.getX(i) * (v - u)) / 2172)
      b.add(g, leaf, x, y + height / 2, z, angle + rand() * 0.16)
    }
    b.add(
      new T.PlaneGeometry(Math.max(2.5, width), height * 0.75),
      shadow,
      x,
      y + height * 0.045 + 0.055,
      z,
      0,
      -Math.PI / 2,
    )
    trunks.push({ x, z, r: Math.max(0.23, width * 0.09) })
  }
  for (let i = 0; i < 860; i++) {
    const x = rand() * 92 - 44,
      z = rand() * 90 - 41
    const away = Math.hypot(x + 3, z - 19)
    if (
      away < 9 ||
      (Math.abs(x + 3) < 10 && z > 12) ||
      pathDistance(x, z) < 3 ||
      bankDistance(x, z) < 1.3 ||
      (Math.abs(z) < 3 && x > -6 && x < 16)
    )
      continue
    if (z > 0 && z < 17 && x > -8 && x < 14) continue
    if (Math.sin(0.38 * x + z * 0.26) + Math.sin(0.4 * z - 0.24 * x) < 0.4) continue
    const h = 1.9 + rand() * 4.7
    tree(x, z, h, rand() < 0.32 ? (rand() < 0.6 ? 0 : 1) : rand() < 0.55 ? 2 : 3)
  }
  for (const spec of [
    [-9, 12, 6, 0],
    [-10, 13, 6.9, 1],
    [2.75, 13, 5, 0],
    [3.86, 11, 4, 1],
    [-4.5, -3.5, 5, 2],
    [14, 3.2, 6.6, 0],
    [15, 3.8, 5.6, 1],
    [17.4, -10.5, 7, 0],
    [14, -11.6, 5.7, 0],
    [12.9, -12.5, 6.1, 1],
  ])
    tree(...spec)
  b.finish()

  // Keep the stones by the reeds, in little shelves breaking the water.
  const pebble = new T.IcosahedronGeometry(1, 1)
  const p = pebble.attributes.position
  for (let i = 0; i < p.count; i++) {
    const x = p.getX(i),
      y = p.getY(i),
      z = p.getZ(i)
    const k = 1 + 0.13 * Math.sin(3 * x + 4 * z + 1.6 * y)
    p.setXYZ(i, x * k, Math.min(0.77, y) * k, z * k)
  }
  pebble.computeVertexNormals()
  const rocks = new T.InstancedMesh(pebble, m.paint(0xe4d8c3, 'stone_wall_02'), 650)
  const o = new T.Object3D()
  const color = new T.Color()
  rocks.count = 0
  for (let i = 0; i < 130; i++) {
    const center = rand() * 62 - 31,
      side = rand() < 0.5 ? -1 : 1
    if (Math.abs(center) < 2.2) continue
    const radius = 0.11 + 0.39 * rand() ** 2
    for (let j = 0; j < 5; j++) {
      const z = center + (rand() - 0.5) * radius * 5
      const x = waterline(z, side) + side * radius * (rand() - 0.37)
      const y = land(x, z)
      const s = radius * (j === 0 ? 1 : 0.18 + 0.45 * rand())
      if (y < -0.42 * s || y > 0.56) continue
      o.position.set(x, y - s * 0.14, z)
      o.scale.set(s * 1.17, s * (0.46 + 0.36 * rand()), s * 1.52)
      o.rotation.set(rand() * 0.34, rand() * Math.PI, rand() * 0.42)
      o.updateMatrix()
      rocks.setMatrixAt(rocks.count, o.matrix)
      rocks.setColorAt(rocks.count++, color.setScalar(0.53 + 0.87 * rand()))
    }
  }
  rocks.castShadow = rocks.receiveShadow = true
  scene.add(rocks)
  return { trunks, rocks }
}

export async function landscape(m, returnView, firstDip) {
  const scene = new T.Scene()
  scene.background = new T.Color(0xc0b883)
  scene.fog = new T.FogExp2(0xbdbd99, 0.017)
  const pending = mountainBasin(scene, m)
  const { height, soil } = terrain(scene, m)
  const stone = new T.Group()
  scene.add(stone)
  const props = masonry(stone, m, returnView)
  const { trunks, rocks } = plants(scene, m)
  const water = river(scene, [soil, stone, rocks])
  const flight = swallows(scene, water.ripple, firstDip)
  const grass = meadow(scene, m)
  scene.add(new T.HemisphereLight(0xfff1d8, 0xb69e72, 2.05))
  const sun = new T.DirectionalLight(0xffe2af, 2.0)
  sun.position.set(-31, 28, -6)
  sun.castShadow = true
  Object.assign(sun.shadow.camera, { left: -33, right: 33, bottom: -33, top: 33, near: 1, far: 105 })
  sun.shadow.mapSize.set(2048, 2048)
  sun.shadow.bias = -0.00036
  sun.shadow.normalBias = 0.038
  sun.shadow.autoUpdate = false
  sun.shadow.needsUpdate = true
  scene.add(sun)
  const pollen = dots(scene, [-1, 4, 7], 1600, 0.062, [40, 10, 40], 0xffd379, seeded(987))
  await pending
  let previous, animated
  return {
    scene,
    height,
    trunks,
    splash: water.splash,
    tick(t, viewer, motion) {
      if (t === previous && motion === animated) return
      previous = t
      animated = motion
      props(t, viewer)
      grass(t)
      water.tick(t, motion)
      flight(t, motion)
      pollen(t)
    },
  }
}
