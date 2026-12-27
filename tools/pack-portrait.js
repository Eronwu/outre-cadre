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

// Each Blender stream occupies one tightly packed view.
assert.equal(doc.buffers.length, 1)
assert.equal(doc.accessors.length, new Set(doc.accessors.map((a) => a.bufferView)).size)
assert.equal(doc.accessors.length, doc.bufferViews.length)
const indices = new Set(doc.meshes.flatMap((mesh) => mesh.primitives.map((p) => p.indices)))
// A shape key is a displacement for each original vertex. Carry it
// through exactly the same permutation as its base position.
function attributes(p) {
  const streams = Object.entries(p.attributes)
  for (const target of p.targets ?? []) {
    assert.deepEqual(Object.keys(target), ['POSITION'])
    streams.push(['DELTA', target.POSITION])
  }
  return streams
}
function stream(id) {
  const a = doc.accessors[id]
  const view = doc.bufferViews[a.bufferView]
  assert.equal(view.buffer, 0)
  assert.equal(a.byteOffset || 0, 0)
  const at = end + 8 + (view.byteOffset || 0)
  return input.subarray(at, at + view.byteLength)
}

// Compare the oriented faces as multisets. A cyclic shift of the first
// corner is allowed. Reversing the winding or losing a face is not.
function faces(array, count, map) {
  assert(Number.isSafeInteger(count ** 3))
  const keys = new Float64Array(array.length / 3)
  const vertex = (i) => (map ? map[array[i]] : array[i])
  for (let i = 0; i < array.length; i += 3) {
    const a = vertex(i),
      b = vertex(i + 1),
      c = vertex(i + 2)
    keys[i / 3] = Math.min(
      (a * count + b) * count + c,
      (b * count + c) * count + a,
      (c * count + a) * count + b,
    )
  }
  return keys.sort()
}

// Keep adjacent triangles together for the GPU cache and delta coding.
// Preserve the drawing order of translucent fabric, even at grazing angles.
const reordered = new Map()
for (const mesh of doc.meshes) {
  for (const p of mesh.primitives) {
    const material = doc.materials[p.material]
    if (material.alphaMode === 'BLEND' || material.name === 'Voile') continue
    const index = doc.accessors[p.indices]
    assert(index.componentType === 5123 || index.componentType === 5125)
    const Index = index.componentType === 5123 ? Uint16Array : Uint32Array
    const raw = stream(p.indices)
    const before = new Index(raw.buffer, raw.byteOffset, index.count)
    const sorted = new Uint32Array(before)
    const [remap, count] = encoder.reorderMesh(sorted, true, true)
    assert.equal(count, doc.accessors[p.attributes.POSITION].count)
    assert.equal(new Set(remap).size, count)
    assert(remap.every((i) => i < count))
    assert.deepEqual(faces(before, count, remap), faces(sorted, count))
    // Blender shares identical index streams across symmetric parts.
    const packed = Buffer.from(new Index(sorted).buffer)
    if (reordered.has(p.indices)) assert(packed.equals(reordered.get(p.indices)))
    else reordered.set(p.indices, packed)
    for (const [, id] of attributes(p)) {
      assert(!reordered.has(id))
      assert.equal(doc.accessors[id].count, count)
      const src = stream(id)
      const stride = src.length / count
      const dst = Buffer.alloc(src.length)
      for (let i = 0; i < count; i++) src.copy(dst, remap[i] * stride, i * stride, (i + 1) * stride)
      reordered.set(id, dst)
    }
  }
}
// A crease or narrow strand can be much smaller than its parent mesh.
// Use higher precision for a whole primitive if any face would collapse,
// flip or change area substantially. Never remove faces for delivery.
const parts = new Map()
for (const mesh of doc.meshes) {
  for (const p of mesh.primitives) {
    for (const [name, id] of attributes(p))
      parts.set(id, { name, primitive: p, material: doc.materials[p.material].name })
  }
}
function safeGeometry(primitive, original, decoded) {
  const a = doc.accessors[primitive.indices]
  const bytes = reordered.get(primitive.indices) ?? stream(primitive.indices)
  const Index = a.componentType === 5123 ? Uint16Array : Uint32Array
  const ids = new Index(bytes.buffer, bytes.byteOffset, a.count)
  const cross = (v, i, j, k) => {
    const x = v[j] - v[i],
      y = v[j + 1] - v[i + 1],
      z = v[j + 2] - v[i + 2]
    const u = v[k] - v[i],
      w = v[k + 1] - v[i + 1],
      t = v[k + 2] - v[i + 2]
    return [y * t - z * w, z * u - x * t, x * w - y * u]
  }
  for (let pos = 0; pos < ids.length; pos += 3) {
    const i = 3 * ids[pos],
      j = 3 * ids[pos + 1],
      k = 3 * ids[pos + 2]
    const [x, y, z] = cross(original, i, j, k)
    const [u, v, w] = cross(decoded, i, j, k)
    if ((x - u) ** 2 + (y - v) ** 2 + (z - w) ** 2 > 0.12 * (x * x + y * y + z * z)) return false
  }
  return true
}

let fallback = 0
for (const [id, a] of doc.accessors.entries()) {
  const view = doc.bufferViews[a.bufferView]
  const source = reordered.get(id) ?? stream(id)
  const mode = indices.has(id) ? 'TRIANGLES' : 'ATTRIBUTES'
  const part = parts.get(id)
  let stride = source.length / a.count,
    filter,
    filtered = source
  const floats =
    a.componentType === 5126
      ? new Float32Array(source.buffer, source.byteOffset, source.length / 4)
      : null
  let bytes, check
  // Keep extra angular precision across the face and the eye glints.
  if (part?.name === 'NORMAL') {
    stride = ['Carnation', 'Iris', 'Sclera'].includes(part.material) ? 8 : 4
    const unit = new Float32Array(a.count * 4)
    for (let i = 0; i < a.count; i++) {
      unit[4 * i] = floats[3 * i]
      unit[4 * i + 1] = floats[3 * i + 1]
      unit[4 * i + 2] = floats[3 * i + 2]
    }
    filter = 'OCTAHEDRAL'
    filtered = encoder.encodeFilterOct(unit, a.count, stride, stride === 8 ? 11 : 8)
    a.componentType = stride === 8 ? 5122 : 5120
    a.normalized = true
    view.byteStride = stride
  }
  if (part?.name === '_FIBRE') {
    filter = 'EXPONENTIAL'
    filtered = encoder.encodeFilterExp(floats, a.count, stride, 16, 'SharedComponent')
  }
  if (part?.name === 'COLOR_0') {
    assert.equal(a.componentType, 5123)
    const channels = new Uint16Array(source.buffer, source.byteOffset, source.length / 2)
    const pigment = channels.map((x) => Math.min(65535, Math.round(x / 16) * 16))
    filtered = new Uint8Array(pigment.buffer)
  }
  const delta = part?.name === 'DELTA'
  for (let precision = delta ? 12 : 18; ; precision++) {
    if (delta || part?.name === 'POSITION') {
      filter = precision <= 24 ? 'EXPONENTIAL' : undefined
      filtered = filter
        ? encoder.encodeFilterExp(floats, a.count, stride, precision, 'SharedComponent')
        : source
    }
    bytes = encoder.encodeGltfBuffer(filtered, a.count, stride, mode)
    check = new Uint8Array(a.count * stride)
    decoder.decodeGltfBuffer(check, a.count, stride, bytes, mode, filter)
    if (!delta && part?.name !== 'POSITION') break
    const positions = new Float32Array(check.buffer)
    if (filter && !delta && !safeGeometry(part.primitive, floats, positions)) continue
    a.min = [Infinity, Infinity, Infinity]
    a.max = [-Infinity, -Infinity, -Infinity]
    for (let i = 0; i < positions.length; i++) {
      assert(Math.abs(positions[i] - floats[i]) <= (delta ? 0.000004 : 0.000008))
      const axis = i % 3
      a.min[axis] = Math.min(a.min[axis], positions[i])
      a.max[axis] = Math.max(a.max[axis], positions[i])
    }
    break
  }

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
  } else if (part.name === 'NORMAL') {
    const decoded = stride === 8 ? new Int16Array(check.buffer) : new Int8Array(check.buffer)
    const scale = stride === 8 ? 32767 : 127
    for (let i = 0; i < a.count; i++) {
      const x = decoded[i * 4] / scale,
        y = decoded[i * 4 + 1] / scale,
        z = decoded[i * 4 + 2] / scale
      const length = Math.hypot(x, y, z)
      const cos = (x * floats[i * 3] + y * floats[i * 3 + 1] + z * floats[i * 3 + 2]) / length
      assert(Math.abs(length - 1) < 0.007 && cos > (stride === 8 ? 0.99998 : 0.9995), 'Normal error')
    }
  } else if (part.name === '_FIBRE') {
    const decoded = new Float32Array(check.buffer)
    for (let i = 0; i < decoded.length; i++) assert(Math.abs(decoded[i] - floats[i]) <= 0.009)
  } else if (part.name === 'COLOR_0') {
    const original = new Uint16Array(source.buffer, source.byteOffset, source.length / 2)
    const decoded = new Uint16Array(check.buffer)
    for (let i = 0; i < original.length; i++) assert(Math.abs(original[i] - decoded[i]) <= 8)
  } else {
    assert(delta || part.name === 'POSITION')
  }
  view.byteLength = check.length
  view.byteOffset = fallback
  fallback += (check.length + 3) & ~3

  view.buffer = 1
  view.extensions = {
    [extension]: {
      buffer: 0,
      byteOffset: offset,
      byteLength: bytes.length,
      byteStride: stride,
      count: a.count,
      filter,
      mode,
    },
  }
  const padding = Buffer.alloc((4 - (bytes.length % 4)) % 4)
  chunks.push(bytes, padding)
  offset += bytes.length + padding.length
}
doc.extensionsUsed = [...(doc.extensionsUsed || []), extension, 'KHR_mesh_quantization']
doc.extensionsRequired = [...(doc.extensionsRequired || []), extension, 'KHR_mesh_quantization']
doc.buffers[0].byteLength = fallback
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
