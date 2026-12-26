import test from 'node:test'
import { readFileSync } from 'node:fs'
import assert from 'node:assert/strict'
import { content, languages } from '../src/content.js'
import { chair, painter, portraitFov } from '../src/sitter.js'
import { terrace } from '../src/space.js'

function glb(name) {
  const file = readFileSync('public/world/' + name + '.glb')
  assert.equal(file.subarray(0, 4).toString(), 'glTF')
  assert.equal(file.readUInt32LE(4), 2)
  assert.equal(file.readUInt32LE(8), file.length)
  const end = 20 + file.readUInt32LE(12)
  const doc = JSON.parse(file.subarray(20, end).toString())
  assert(!doc.images, 'Textures should be reused from the local gallery or world files')
  assert(!doc.buffers[0].uri, 'No external buffer')
  function vectors(index, n) {
    const a = doc.accessors[index]
    assert.equal(a.componentType, 5126)
    assert.equal(a.type, 'VEC' + n)
    const view = doc.bufferViews[a.bufferView]
    const start = end + 8 + (view.byteOffset ?? 0) + (a.byteOffset ?? 0)
    const stride = view.byteStride ?? 4 * n
    return Array.from({ length: a.count }, (_, i) =>
      Array.from({ length: n }, (_, j) => file.readFloatLE(start + stride * i + j * 4)),
    )
  }
  return { doc, vectors }
}

test('the static seated study registers to the original face and hands from the easel', () => {
  const { doc, vectors } = glb('portrait')
  assert.equal(doc.skins, undefined)
  assert.equal(doc.animations, undefined)
  const idx = doc.materials.findIndex((m) => m.name === 'Panel_Front')
  const patch = doc.meshes.flatMap((m) => m.primitives).find((p) => p.material === idx)
  assert.equal(patch.targets, undefined)
  const coords = vectors(patch.attributes.POSITION, 3)
  const uv = vectors(patch.attributes.TEXCOORD_0, 2)
  assert(coords.length > 15000)
  assert.equal(coords.length, uv.length)
  const f = 0.5 / Math.tan((portraitFov(16 / 10) * Math.PI) / 360)
  let max = 0
  for (const [i, [x, y, z]] of coords.entries()) {
    const depth = painter.z - chair.z - z
    const px = 480 + ((x + chair.x - painter.x) * f * 1431) / depth
    const py = 715.5 - ((y + terrace.level - painter.y) * f * 1431) / depth
    max = Math.max(max, Math.hypot(px - uv[i][0] * 960, py - uv[i][1] * 1431))
  }
  assert(max < 0.001, 'Maximum reprojection error in source pixels: ' + max)
})

test('the separate fictional study has a working skeleton and two nonempty face targets', () => {
  const { doc } = glb('caterina')
  const bones = doc.skins[0].joints.map((i) => doc.nodes[i].name)
  for (const name of ['Spine', 'Head', 'Neck']) assert(bones.includes(name))
  const body = doc.meshes.find((m) => m.extras?.targetNames)
  assert.deepEqual(body.extras.targetNames, ['Smile', 'Attention'])
  const face = body.primitives.find((p) => doc.materials[p.material].name === 'Caterina_FirstLight')
  for (const { POSITION } of face.targets) {
    const bounds = doc.accessors[POSITION]
    assert(bounds.max[1] > 0.001 && bounds.max[1] < 0.006)
  }
  const poses = JSON.parse(readFileSync('src/poses.json', 'utf8'))
  assert.deepEqual(poses[0].slice(1), poses.at(-1).slice(1))
  assert(poses.some((p) => p[1] < -5) && poses.some((p) => p[1] > 5))
  assert(poses.every((p, i) => !i || p[0] > poses[i - 1][0]))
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
