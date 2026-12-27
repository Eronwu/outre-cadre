import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js'

// Store each ridge as a difference from the previous row. Meshopt
// delta-codes across each row as well. The fourth lane aligns the stream.
export async function decodeBasin(bytes, columns, rows) {
  const count = columns * rows
  const packed = new Int16Array(count * 4)
  await MeshoptDecoder.ready
  MeshoptDecoder.decodeGltfBuffer(
    new Uint8Array(packed.buffer),
    count,
    8,
    new Uint8Array(bytes),
    'ATTRIBUTES',
  )
  const xyz = new Int16Array(count * 3)
  for (let i = 0; i < xyz.length; i++) {
    const above = i < columns * 3 ? 0 : xyz[i - columns * 3]
    xyz[i] = packed[i + Math.floor(i / 3)] + above
  }
  return xyz
}
