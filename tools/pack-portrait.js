// Blender keeps an ordinary, editable GLB under public/. Only the copies
// served by Pages and embedded in the offline HTML require the decoder.
import assert from 'node:assert/strict'
import { readFile, writeFile } from 'node:fs/promises'
import { MeshoptEncoder as encoder } from 'meshoptimizer/encoder'
import { MeshoptDecoder as decoder } from 'three/addons/libs/meshopt_decoder.module.js'

const extension = 'EXT_meshopt_compression'
const path = 'dist/world/joconde-3d.glb'
const input = await readFile('public/world/joconde-3d.glb')
const end = 20 + input.readUInt32LE(12)
const doc = JSON.parse(input.subarray(20, end))
const chunks = []
let offset = 0
await Promise.all([encoder.ready, decoder.ready])

// Each Blender stream occupies one tightly packed view. Preserve the
// original accessors, including all high precision colours and normals.
assert.equal(doc.buffers.length, 1)
assert.equal(doc.accessors.length, new Set(doc.accessors.map((a) => a.bufferView)).size)
assert.equal(doc.accessors.length, doc.bufferViews.length)
const indices = new Set(doc.meshes.flatMap((mesh) => mesh.primitives.map((p) => p.indices)))
for (const [id, a] of doc.accessors.entries()) {
  const view = doc.bufferViews[a.bufferView]
  assert.equal(view.buffer, 0)
  assert.equal(a.byteOffset || 0, 0)
  const at = end + 8 + (view.byteOffset || 0)
  const source = input.subarray(at, at + view.byteLength)
  const stride = source.length / a.count
  const mode = indices.has(id) ? 'TRIANGLES' : 'ATTRIBUTES'
  const bytes = encoder.encodeGltfBuffer(source, a.count, stride, mode)
  const check = new Uint8Array(source.length)
  decoder.decodeGltfBuffer(check, a.count, stride, bytes, mode)
  if (mode === 'TRIANGLES') {
    // Triangle encoding may rotate the three corners but must preserve
    // both the vertices and winding. Check every face before shipping.
    assert(stride === 4 || stride === 2)
    const Index = stride === 4 ? Uint32Array : Uint16Array
    const before = new Index(source.buffer, source.byteOffset, a.count)
    const after = new Index(check.buffer)
    for (let i = 0; i < a.count; i += 3) {
      const start = before[i] === after[i] ? 0 : before[i + 1] === after[i] ? 1 : 2
      for (let k = 0; k < 3; k++) assert.equal(after[i + k], before[i + ((start + k) % 3)])
    }
  } else {
    assert(source.equals(check), 'A vertex changed during compression')
  }
  view.buffer = 1
  view.extensions = {
    [extension]: {
      buffer: 0,
      byteOffset: offset,
      byteLength: bytes.length,
      byteStride: stride,
      count: a.count,
      mode,
    },
  }
  const padding = Buffer.alloc((4 - (bytes.length % 4)) % 4)
  chunks.push(bytes, padding)
  offset += bytes.length + padding.length
}
doc.extensionsUsed = [...(doc.extensionsUsed || []), extension]
doc.extensionsRequired = [...(doc.extensionsRequired || []), extension]
doc.buffers[0].extensions = { [extension]: { fallback: true } }
doc.buffers.unshift({ byteLength: offset })

const json = Buffer.from(JSON.stringify(doc))
const jsonSize = (json.length + 3) & ~3
const header = Buffer.alloc(20 + jsonSize + 8, 0x20)
header.write('glTF')
header.writeUInt32LE(2, 4)
header.writeUInt32LE(header.length + offset, 8)
header.writeUInt32LE(jsonSize, 12)
header.write('JSON', 16)
json.copy(header, 20)
header.writeUInt32LE(offset, 20 + jsonSize)
header.write('BIN\0', 24 + jsonSize)
const glb = Buffer.concat([header, ...chunks])
await writeFile(path, glb)
console.log('Verified the portrait mesh and pigments.', input.length, '→', glb.length, 'bytes')
