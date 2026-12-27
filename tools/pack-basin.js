import { readFile, writeFile, unlink } from 'node:fs/promises'
import assert from 'node:assert/strict'
import { MeshoptEncoder } from 'meshoptimizer/encoder'
import { decodeBasin } from '../src/basin.js'

const source = 'public/world/ridges.bin'
const original = await readFile(source)
const { columns, rows } = JSON.parse(await readFile('public/world/ridges.json', 'utf8'))
const xyz = new Int16Array(original.buffer, original.byteOffset, original.length / 2)
assert.equal(xyz.length, columns * rows * 3)
const packed = new Int16Array(columns * rows * 4)
for (let i = 0; i < xyz.length; i++) {
  const above = i < columns * 3 ? 0 : xyz[i - columns * 3]
  packed[i + Math.floor(i / 3)] = xyz[i] - above
}
await MeshoptEncoder.ready
const bytes = MeshoptEncoder.encodeGltfBuffer(
  new Uint8Array(packed.buffer),
  columns * rows,
  8,
  'ATTRIBUTES',
)
assert.deepEqual(await decodeBasin(bytes, columns, rows), xyz)
await writeFile('dist/world/ridges-v1.bin', bytes)
await unlink('dist/world/ridges.bin')
console.log('Verified all valley coordinates.', original.length, '→', bytes.length, 'bytes')
