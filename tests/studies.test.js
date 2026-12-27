import test from 'node:test'
import { readFileSync, readdirSync } from 'node:fs'
import assert from 'node:assert/strict'
import { Matrix4, PerspectiveCamera, Ray, Vector3 } from 'three'
import { content, languages } from '../src/content.js'
import { chair, painter, portraitFov } from '../src/sitter.js'
import { inspection } from '../src/orbit.js'
import { studioLens } from '../src/sfumato.js'
import { createPose, duration, gesture, ramps } from '../src/gesture.js'
import { terrace } from '../src/space.js'

const file = readFileSync('public/world/joconde-3d.glb')
assert.equal(file.subarray(0, 4).toString(), 'glTF')
assert.equal(file.readUInt32LE(4), 2)
assert.equal(file.readUInt32LE(8), file.length)
const end = 20 + file.readUInt32LE(12)
const doc = JSON.parse(file.subarray(20, end))
function stream(i) {
  const a = doc.accessors[i]
  const Typed = { 5123: Uint16Array, 5125: Uint32Array, 5126: Float32Array }[a.componentType]
  const view = doc.bufferViews[a.bufferView]
  const stride = Typed.BYTES_PER_ELEMENT * { SCALAR: 1, VEC3: 3, VEC4: 4 }[a.type]
  assert.equal(view.byteStride ?? stride, stride)
  assert.equal(a.count * stride, view.byteLength)
  return new Typed(
    file.buffer,
    file.byteOffset + end + 8 + (view.byteOffset || 0) + (a.byteOffset || 0),
    view.byteLength / Typed.BYTES_PER_ELEMENT,
  )
}
function meshes(material) {
  return doc.meshes
    .flatMap((m) => m.primitives)
    .filter((p) => doc.materials[p.material].name === material)
}

test('one untextured sculpture carries the expression keys and independent eyes and hands', () => {
  assert.deepEqual(
    readdirSync('public/world').filter((name) => name.endsWith('.glb')),
    ['joconde-3d.glb'],
  )
  for (const key of ['images', 'textures', 'skins', 'animations']) assert(!doc[key], key)
  assert(!doc.buffers.some((b) => b.uri))
  for (const p of doc.meshes.flatMap((m) => m.primitives)) {
    for (const target of p.targets ?? []) {
      assert.deepEqual(Object.keys(target), ['POSITION'])
      assert.equal(doc.accessors[target.POSITION].count, doc.accessors[p.attributes.POSITION].count)
      assert(stream(target.POSITION).every(Number.isFinite))
    }
    assert(!Object.keys(p.attributes).some((k) => k.startsWith('TEXCOORD_')))
    if (!['Walnut', 'Brass'].includes(doc.materials[p.material].name)) {
      const c = doc.accessors[p.attributes.COLOR_0]
      assert.equal(c.count, doc.accessors[p.attributes.POSITION].count)
    }
  }
  for (const name of ['Iris', 'Sclera', 'Cils', 'Chevelure', 'Brocart'])
    assert.equal(meshes(name).length, 2, name)
  assert.equal(doc.meshes.filter((m) => m.name.startsWith('Main ')).length, 2)
  const flow = meshes('Chevelure').find((p) => p.attributes._FIBRE !== undefined)
  assert(flow)
  const fibre = stream(flow.attributes._FIBRE)
  assert.equal(fibre.length, doc.accessors[flow.attributes.POSITION].count)
  assert(fibre.every(Number.isFinite))
  const head =
    doc.accessors[doc.meshes.find((m) => m.name.startsWith('Visage')).primitives[0].attributes.POSITION]
  assert(head.count > 50000 && head.max[2] - head.min[2] > 0.16)
})

test('the eyelids close over both irises and the smile stays on the face', () => {
  const face = doc.meshes.find((m) => m.name.startsWith('Visage'))
  const p = face.primitives[0]
  const points = stream(p.attributes.POSITION)
  const delta = (key) => stream(p.targets[face.extras.targetNames.indexOf(key)].POSITION)
  const blink = delta('Blink'),
    smile = delta('Smile'),
    arc = delta('LidArc')
  const closed = points.map((v, i) => v + blink[i])
  for (let i = 0; i < points.length; i += 3) {
    const h = points[i + 1]
    if (h < 1.24 || h > 1.31) {
      assert(blink[i + 1] === 0)
      assert(arc[i + 2] === 0)
    }
    if (h < 1.18 || h > 1.275) assert(smile[i + 1] === 0)
  }
  assert(smile.some((v, i) => i % 3 === 1 && v > 0.0013))
  assert(arc.some((v, i) => i % 3 === 2 && v > 0.0007))
  const faces = stream(p.indices)
  const a = new Vector3(),
    b = new Vector3(),
    c = new Vector3(),
    hit = new Vector3()
  const origin = new Vector3(0, painter.y - terrace.level, painter.z - chair.z)
  // Cast from the easel through the pupil and both sides of each iris.
  // The cornea must be in front at rest and behind the closed eyelids.
  for (const iris of meshes('Iris')) {
    const { min, max } = doc.accessors[iris.attributes.POSITION]
    const centre = new Vector3().fromArray(min).lerp(new Vector3().fromArray(max), 0.5)
    for (const x of [-0.002, 0, 0.002]) {
      const r = new Ray(
        origin,
        centre
          .clone()
          .add(new Vector3(x, 0, 0))
          .sub(origin)
          .normalize(),
      )
      function nearest(vertices, indices) {
        let d = Infinity
        for (let j = 0; j < indices.length; j += 3) {
          a.fromArray(vertices, indices[j] * 3)
          b.fromArray(vertices, indices[j + 1] * 3)
          c.fromArray(vertices, indices[j + 2] * 3)
          if (r.intersectTriangle(a, b, c, false, hit)) d = Math.min(d, hit.distanceTo(origin))
        }
        return d
      }
      const front = nearest(stream(iris.attributes.POSITION), stream(iris.indices))
      assert(Number.isFinite(front))
      assert(nearest(points, faces) > front)
      assert(nearest(closed, faces) < front)
    }
  }
  for (const m of doc.meshes.filter((m) => m.name.startsWith('Cils')))
    assert.deepEqual(m.extras.targetNames, ['Blink', 'LidArc'])
})

test('the pose returns to the panel and keeps the hands and seat anchored', () => {
  const rig = createPose()
  const { torsoPose, headPose, lockPose } = rig.uniforms
  const identity = new Matrix4()
  let previous,
    count = 0,
    reachedLeft = false,
    reachedRight = false
  for (let i = 0; i <= duration * 60; i++) {
    const t = i / 60
    const weights = rig.update(t)
    assert(Object.values(weights).every((v) => v >= -1 && v <= 1))
    if (weights.Blink === 1 && previous?.Blink !== 1) count++
    const angle = gesture(t).head.yaw
    if (angle < -3) reachedLeft = true
    if (angle > 3) reachedRight = true
    assert(Math.abs(angle) < 4)
    if (i === 0 || i === duration * 60) {
      for (const bone of [torsoPose, headPose, lockPose]) assert(bone.value.equals(identity))
      assert(Object.values(weights).every((v) => v === 0))
    }
    previous = weights
  }
  assert(count >= 10 && reachedLeft && reachedRight)
  rig.update(3.9)
  assert(!headPose.value.equals(lockPose.value))
  assert(!lockPose.value.equals(torsoPose.value))
  for (const mesh of doc.meshes.filter((m) => /^(Main |Chaise|Accoudoir)/.test(m.name))) {
    const primitive = mesh.primitives[0]
    assert(!primitive.targets)
    assert(doc.accessors[primitive.attributes.POSITION].max[1] < ramps.torso[0], mesh.name)
  }
})

test('the sculpture has no collapsed triangles or spikes in the head, hair, veil or hands', () => {
  const ab = new Vector3(),
    ac = new Vector3(),
    bc = new Vector3(),
    a = new Vector3(),
    b = new Vector3(),
    c = new Vector3()
  const limits = {
    Chevelure: 0.045,
    Voile: 0.048,
    Carnation: 0.025,
    Iris: 0.016,
    Sclera: 0.01,
    Cils: 0.005,
  }
  for (const { name: material } of doc.materials) {
    const limit = limits[material] ?? Infinity
    for (const p of meshes(material)) {
      const v = stream(p.attributes.POSITION),
        i = stream(p.indices)
      let longest = 0,
        smallest = Infinity
      for (let k = 0; k < i.length; k += 3) {
        a.fromArray(v, i[k] * 3)
        b.fromArray(v, i[k + 1] * 3)
        c.fromArray(v, i[k + 2] * 3)
        ab.subVectors(b, a)
        ac.subVectors(c, a)
        bc.subVectors(c, b)
        longest = Math.max(longest, ab.lengthSq(), ac.lengthSq(), bc.lengthSq())
        smallest = Math.min(smallest, ab.cross(ac).lengthSq())
      }
      assert(smallest > 1e-30, material + ' contains an invalid or collapsed triangle')
      assert(Math.sqrt(longest) < limit, material + ' has an edge of ' + Math.sqrt(longest) + ' m')
    }
  }
})

test('the same face has relief at the brow, nose, lips and chin and a separate rear surface', () => {
  const { attributes } = doc.meshes.find((m) => m.name.startsWith('Visage')).primitives[0]
  const pts = stream(attributes.POSITION)
  const distance = painter.z - chair.z
  const focal = 1431 / (2 * Math.tan((portraitFov(960 / 1431) * Math.PI) / 360))
  // Find vertices within the same small cone from the easel, in metres.
  function sample(u, v) {
    let front = -Infinity,
      back = Infinity
    for (let i = 0; i < pts.length; i += 3) {
      const z = pts[i + 2]
      const scale = focal / (distance - z)
      const dx = 480 + pts[i] * scale - u
      const dy = 715.5 - (pts[i + 1] + terrace.level - painter.y) * scale - v
      if (dx * dx + dy * dy > 36) continue
      front = Math.max(z, front)
      back = Math.min(z, back)
    }
    assert(Number.isFinite(front), 'No anatomy near ' + u + ', ' + v)
    return { front, back }
  }
  const brow = sample(423, 275)
  const nose = sample(416, 407)
  const lips = sample(429, 450)
  const chin = sample(427, 504)
  assert(brow.front - brow.back > 0.135)
  assert(nose.front - sample(386, 398).front > 0.016)
  assert(nose.front - sample(487, 397).front > 0.006)
  assert(nose.front - lips.front > 0.007)
  assert(lips.front - chin.front > 0.003)
})

test('the nasal bridge projects above the cheek and clears the hair in the right profile', () => {
  const face = doc.meshes.find((m) => m.name.startsWith('Visage'))
  const hair = doc.meshes.filter((m) => /^(Coiffure|Boucles|Voile)/.test(m.name))
  assert(hair.length >= 3)
  // The sitter faces slightly to the left of the easel. Measure relief
  // along her own forward axis, then check the 90° view in chair space.
  function front(parts, height, yaw = 0) {
    let peak = -Infinity
    for (const mesh of parts) {
      const p = stream(mesh.primitives[0].attributes.POSITION)
      for (let i = 0; i < p.length; i += 3) {
        if (Math.abs(1000 * p[i + 1] - height) > 1) continue
        peak = Math.max(peak, p[i + 2] * Math.cos(yaw) - p[i] * Math.sin(yaw))
      }
    }
    assert(Number.isFinite(peak))
    return peak * 1000
  }
  const [root, upper, middle, lower, tip] = [1284, 1266, 1256, 1246, 1237].map((h) =>
    front([face], h, 0.253),
  )
  assert(upper - root > 6 && middle - upper > 3 && lower - middle > 2 && tip > lower)
  assert(tip - root > 16 && tip - root < 21)
  assert(front([face], 1237) - front([face], 1276) > 11)
  for (const h of [1284, 1276, 1266, 1256, 1246, 1237]) {
    assert(front([face], h) - front(hair, h) > 14, 'Hair obscures the face at ' + h + ' mm')
  }
})

test('eye positions match the painting from the easel across aspect ratios', () => {
  for (const [width, height] of [
    [1280, 800],
    [390, 844],
    [960, 1431],
  ]) {
    const f = (height * 0.5) / Math.tan((portraitFov(width / height) * Math.PI) / 360)
    const scale = Math.min(width / 960, height / 1431)
    const centers = meshes('Iris')
      .map((p) => {
        const a = doc.accessors[p.attributes.POSITION]
        const [x, y, z] = a.min.map((v, i) => (v + a.max[i]) * 0.5)
        const factor = f / ((painter.z - chair.z - z) * scale)
        return [
          480 + (x + chair.x - painter.x) * factor,
          715.5 - (y + terrace.level - painter.y) * factor,
        ]
      })
      .sort((a, b) => a[0] - b[0])
    for (const [i, [u, v]] of [
      [388, 332],
      [484, 331],
    ].entries()) {
      const [x, y] = centers[i]
      assert(Math.hypot(x - u, y - v) < 5, 'Iris centre in painting coordinates ' + x + ', ' + y)
    }
  }
})

test('a close study is a crop of the painter’s view, even when zoomed into the face', () => {
  const eye = new Vector3(painter.x, painter.y, painter.z)
  const points = [
    [-0.057, 1.279, 0.117],
    [0.003, 1.277, 0.135],
    [-0.04, 1.231, 0.152],
    [-0.03, 1.207, 0.14],
    [-0.032, 1.177, 0.135],
    [0.056, 1.26, 0.112],
    [-0.04, 1.352, 0.117],
  ].map(([x, y, z]) => new Vector3(chair.x + x, terrace.level + y, chair.z + z))
  for (const aspect of [390 / 844, 1, 1440 / 960]) {
    const camera = new PerspectiveCamera(51, aspect, 0.028, 540)
    const study = inspection({ closeUp: true })
    const reference = new PerspectiveCamera(portraitFov(aspect), aspect, 0.028, 540)
    reference.position.copy(eye)
    reference.updateMatrixWorld()
    const original = points.map((p) => p.clone().project(reference))
    for (const zoom of [0, 0.14, -0.28]) {
      study.dolly(zoom)
      study.frame(camera)
      assert(camera.position.distanceTo(eye) < 1e-9)
      const close = points.map((p) => p.clone().project(camera))
      const magnification = camera.projectionMatrix.elements[5] / reference.projectionMatrix.elements[5]
      assert(magnification > 1.7)
      for (const [i, p] of close.entries()) {
        assert(Math.abs(p.x) < 1 && Math.abs(p.y) < 1)
        assert(Math.abs((original[i].x - original[0].x) * magnification - (p.x - close[0].x)) < 1e-8)
        assert(Math.abs((original[i].y - original[0].y) * magnification - (p.y - close[0].y)) < 1e-8)
        assert(p.clone().unproject(camera).distanceTo(points[i]) < 1e-8)
      }
    }
  }
})

test('the studio pass keeps the portal destination and bypasses distant or hidden geometry', () => {
  const portal = { width: 610, height: 412 }
  const calls = []
  let target = portal
  const renderer = {
    getRenderTarget: () => target,
    setRenderTarget: (next) => {
      target = next
    },
    getDrawingBufferSize: (size) => size.set(720, 920),
    render: (scene, camera) => calls.push({ target, scene, camera }),
  }
  const world = {}
  const origin = new Vector3(chair.x, terrace.level, chair.z)
  const camera = new PerspectiveCamera(32, 1.5, 0.028, 540)
  inspection({ closeUp: true }).frame(camera)
  const render = studioLens(renderer, origin)
  render(world, camera)
  assert.equal(calls.length, 2)
  const frame = calls[0].target
  assert.equal(frame.width, portal.width)
  assert.equal(frame.height, portal.height)
  assert.equal(calls[0].scene, world)
  assert.equal(calls[1].target, portal)
  assert.equal(target, portal)
  // Recover a point on the sitter in local space from the off-axis projection.
  const pass = calls[1].scene.children[0].material.uniforms
  assert.equal(pass.depths.value, frame.depthTexture)
  const chin = new Vector3(-0.026, 1.18, 0.11)
  const ndc = chin.clone().add(origin).project(camera)
  assert(ndc.applyMatrix4(pass.unproject.value).distanceTo(chin) < 1e-9)
  target = null
  render(world, camera)
  assert.equal(frame.width, 720)
  assert.equal(frame.height, 920)
  assert.equal(target, null)
  render.release()
  assert.equal(frame.width, 1)
  calls.length = 0
  camera.rotation.y = Math.PI
  render(world, camera)
  camera.rotation.y = 0
  camera.position.z += 10
  render(world, camera)
  assert.equal(calls.length, 2)
  assert(calls.every((call) => call.scene === world && call.target === null))
})

test('inspection can circle the sitter at both zoom limits without moving the player', () => {
  const initial = { ...painter }
  for (const aspect of [0.462, 1, 1.6]) {
    const camera = new PerspectiveCamera(50, aspect, 0.028, 540)
    for (const zoom of [-1, 1]) {
      const orbit = inspection()
      orbit.dolly(zoom)
      orbit.turn(0, zoom)
      orbit.frame(camera)
      const start = camera.position.clone()
      let behind = false
      for (let i = 0; i < 72; i++) {
        orbit.turn(Math.PI / 36, 0)
        orbit.frame(camera)
        assert(camera.position.y > terrace.level + 0.24)
        // The close lens is narrower than the full-length lens. Neither
        // extreme may pass through the sculpture or a temple column.
        const distance = camera.position.distanceTo(
          new Vector3(chair.x, terrace.level + 1.25, chair.z + 0.06),
        )
        assert(distance > 1.3 && distance < 3.45)
        if (zoom > 0) assert(camera.fov > 9 && camera.fov < 18)
        else assert(camera.fov > 35 && camera.fov < 60)
        if (camera.position.z < chair.z) behind = true
      }
      assert(behind)
      assert(camera.position.distanceTo(start) < 1e-6)
    }
  }
  assert.deepEqual(painter, initial)
})

test('the full-length orbit frames the hem and the whole chair in landscape and portrait', () => {
  const parts = doc.meshes.flatMap((mesh) =>
    mesh.primitives.map((p) => ({ name: mesh.name, vertices: stream(p.attributes.POSITION) })),
  )
  const model = new Matrix4().makeTranslation(chair.x, terrace.level, chair.z)
  const projection = new Matrix4()
  const point = new Vector3()
  for (const aspect of [390 / 844, 1.6]) {
    const camera = new PerspectiveCamera(50, aspect, 0.028, 540)
    for (const pitch of [-0.165, 0, 0.5, 1.06]) {
      const orbit = inspection({ closeUp: true })
      orbit.dolly(-1)
      orbit.turn(0, pitch)
      for (let degrees = 0; degrees < 360; degrees += 30) {
        orbit.frame(camera)
        projection.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse).multiply(model)
        for (const { name, vertices } of parts) {
          let extent = 0
          for (let i = 0; i < vertices.length; i += 3) {
            point.fromArray(vertices, i).applyMatrix4(projection)
            extent = Math.max(extent, Math.abs(point.x), Math.abs(point.y), Math.abs(point.z))
          }
          assert(extent <= 1, `${name} clipped at ${degrees}°, pitch ${pitch}, aspect ${aspect}`)
        }
        orbit.turn(Math.PI / 6, 0)
      }
    }
  }
})

test('all three languages cover the same screens, commands, labels, notes and sources', () => {
  for (const lang of languages) {
    const c = content[lang]
    assert.deepEqual(Object.keys(c).sort(), Object.keys(content.en).sort())
    assert.equal(c.keys.length, c.commands.length)
    for (const name of ['art', 'credits', 'labels', 'stories', 'places', 'change'])
      assert.equal(c[name].length, 3)
    for (const s of c.stories) {
      assert(s.title && s.type && s.text && s.note)
    }
  }
})
