import test from 'node:test'
import { readFileSync, readdirSync } from 'node:fs'
import assert from 'node:assert/strict'
import { PerspectiveCamera, Vector3 } from 'three'
import { content, languages } from '../src/content.js'
import { chair, painter, portraitFov } from '../src/sitter.js'
import { inspection } from '../src/orbit.js'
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

test('the sitter is one untextured, static sculpture with independent eyes and hands', () => {
  assert.deepEqual(
    readdirSync('public/world').filter((name) => name.endsWith('.glb')),
    ['joconde-3d.glb'],
  )
  for (const key of ['images', 'textures', 'skins', 'animations']) assert(!doc[key], key)
  assert(!doc.buffers.some((b) => b.uri))
  for (const p of doc.meshes.flatMap((m) => m.primitives)) {
    assert(!p.targets)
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
        assert(camera.fov > 25 && camera.fov < 57)
        if (camera.position.z < chair.z) behind = true
      }
      assert(behind)
      assert(camera.position.distanceTo(start) < 1e-6)
    }
  }
  assert.deepEqual(painter, initial)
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
