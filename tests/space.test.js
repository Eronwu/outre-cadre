import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { createHash } from 'node:crypto'
import { land, ground, bridgeY, inRoom, inValley, pathX, stops, lisa, cana } from '../src/space.js'

test('711 wall blocks walking through it but leaves two side aisles', () => {
  assert(!inRoom(0, -0.4))
  for (const x of [-7, 7]) for (let z = -12; z < 20; z += 0.2) assert(inRoom(x, z))
  assert(inRoom(0, 1.4))
  assert(!inRoom(10, 0))
  assert(!inRoom(0, 21))
  assert.deepEqual([lisa.width, lisa.height, cana.width, cana.height], [0.534, 0.794, 9.94, 6.77])
})

test('bridge deck is distinct from the bed of the river and bank collision', () => {
  assert(land(5, 0) < 0)
  assert(bridgeY(5) > 2)
  assert.equal(ground(5, 0), bridgeY(5))
  assert(!inValley(5, 1.25))
  assert(!inValley(5, 2))
  assert(!inValley(5, -1.2))
  assert(inValley(5, 0.9))
  assert(!inValley(-8, 16))
  assert(!inValley(56, 56))
})

test('continuous route to terrace, across the bridge and into the grove', () => {
  const route = []
  for (let z = 20; z > 0; z -= 0.05) route.push([pathX(z), z])
  for (let x = -3; x <= 13; x += 0.05) route.push([x, 0])
  for (let z = 0; z >= -9; z -= 0.05) route.push([pathX(z), z])
  let previous = ground(...route[0])
  for (const point of route) {
    assert(inValley(...point), 'unreachable ' + point)
    const y = ground(...point)
    assert(Math.abs(previous - y) < 0.1, 'discontinuity ' + point)
    previous = y
  }
  for (const { x, z } of stops) assert(route.some(([px, pz]) => Math.hypot(px - x, pz - z) < 3.15))
})

test('the baked depth and mesh match the corresponding source images', () => {
  const read = (f) => readFileSync('public/world/' + f)
  const hash = (b) => createHash('sha256').update(b).digest('hex')
  const meta = JSON.parse(read('ridges.json'))
  const geom = read('ridges.bin')
  assert.equal(geom.length, meta.rows * meta.columns * 3 * 2)
  assert.equal(meta.inputSHA256, hash(read('valley.webp')))
  assert.equal(meta.meshSHA256, hash(geom))
  const depth = read('portrait.bin')
  assert.equal(depth.length, 256 * 384)
  assert(depth[112 * 256 + 127] > depth[112 * 256 + 31] + 64)
  const ranges = new Set()
  for (let i = 0; i < geom.length; i += 6 * 61) {
    ranges.add(
      Math.round(
        Math.hypot(geom.readInt16LE(i), geom.readInt16LE(i + 2), geom.readInt16LE(i + 4)) /
          meta.unitsPerMeter,
      ),
    )
  }
  assert(ranges.size > 80)
})
