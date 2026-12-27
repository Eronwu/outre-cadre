import assert from 'node:assert/strict'
import test from 'node:test'
import { BoxGeometry, Mesh, Ray, Scene, Vector3 } from 'three'
import { breeze } from '../src/breeze.js'
import { river } from '../src/river.js'
import { bridgeY, ground, inValley, land, onBridge, stops, studyPose, waterline } from '../src/space.js'
import { bearing, paperCorner } from '../src/studies.js'
import { swallows } from '../src/swallows.js'

test('each study starts on foot, in reading range, with a clear line of sight', () => {
  for (const [i, view] of ['easel', 'bridge', 'grove'].entries()) {
    for (const narrow of [true, false]) {
      const { x, y, z, yaw } = studyPose(view, narrow)
      assert(inValley(x, z))
      assert.equal(y, ground(x, z) + 1.62)
      const dx = x - stops[i].x,
        dz = z - stops[i].z
      assert(Math.hypot(dx, dz) < 3.15)
      const objectZ = i === 1 ? -1.36 : stops[i].z
      assert(Math.abs(Math.atan2(dx, z - objectZ) - yaw) < 0.36)
    }
  }
  assert.equal(studyPose('portrait'), null)
  assert.equal(studyPose('unknown'), null)
})

test('stones and reed beds follow the waterline on both banks of the river', () => {
  for (const side of [-1, 1]) {
    for (let z = -32; z <= 32; z += 0.125) {
      const edge = waterline(z, side)
      assert(land(edge, z) >= 0)
      assert(land(edge - side * 0.013, z) < 0)
    }
  }
})

test('a passing gust rolls only the loose paper corner and leaves the centre and pins fixed', () => {
  for (const [width, height, side] of [
    [0.79, 0.79, 1],
    [0.52, 0.32, -1],
  ]) {
    const { geometry, bend } = paperCorner(width, height, side)
    const { position: p, normal } = geometry.attributes
    const start = p.array.slice()
    bend(0.83)
    const tip = side === 1 ? 24 : p.count - 1
    assert(p.getZ(tip) > 0.05)
    for (let i = 0; i < p.count; i++) {
      const x = start[3 * i],
        y = start[3 * i + 1]
      if (x <= 0 || side * y < -height * 0.36 || Math.hypot(x, y) < 0.07) {
        assert.deepEqual([p.getX(i), p.getY(i), p.getZ(i)], [x, y, 0])
      }
      assert(p.getZ(i) >= 0)
      assert(Math.abs(new Vector3().fromBufferAttribute(normal, i).length() - 1) < 1e-5)
    }
    bend(0.13)
    assert(p.getZ(tip) < 0.02)
    bend(0.83)
    assert(p.getZ(tip) > 0.05)
  }
  const samples = Array.from({ length: 600 }, (_, i) => breeze(i / 60, -5.8, 16.9))
  assert(Math.max(...samples) > 0.72 && Math.min(...samples) < 0.16)
  assert(samples.every((s, i) => Math.abs(s - breeze(i / 60, -5.81, 16.9)) < 0.01))
})

test('the needle settles, staying quiet until the visitor has walked away', () => {
  const needle = bearing()
  const idle = bearing()
  const swing = (t, d) => Math.abs(needle(t, d) - idle(t, 10))
  assert.equal(swing(0, 1.8), 0)
  assert(swing(0.23, 1.7) > 0.34)
  assert(swing(4.3, 3.1) < 0.01)
  assert.equal(swing(6, 1.7), 0)
  swing(7, 5)
  swing(8, 2)
  assert(swing(8.23, 2) > 0.34)
})

test('swallows clear the bridge, touch only the tips of their bills to water and ripple once per dip', () => {
  const scene = new Scene(),
    dips = []
  const fly = swallows(scene, (x, z, t) => dips.push({ x, z, t }), 3)
  const vertex = new Vector3()
  let nearWater = 0
  for (let frame = 0; frame <= 32 * 60; frame++) {
    fly(frame / 60, true)
    scene.updateMatrixWorld()
    const [a, b] = scene.children
    assert(a.position.distanceTo(b.position) > 0.45)
    for (const bird of scene.children) {
      const { x, y, z } = bird.position
      assert(y > land(x, z) + 0.45)
      if (onBridge(x, z)) assert(y > bridgeY(x) + 2.3)
      if (y > 0.25) continue
      const p = bird.geometry.attributes.position
      for (let i = 0; i < p.count; i++) {
        vertex.fromBufferAttribute(p, i).applyMatrix4(bird.matrixWorld)
        if (vertex.y < 0) {
          assert(vertex.y > -0.005 && p.getZ(i) > 0.08)
          nearWater++
        }
      }
    }
  }
  assert(nearWater > 0)
  assert.equal(dips.length, 4)
  assert.equal(dips[0].t, 3)
  assert(dips.every(({ x, z }) => land(x, z) < 0 && z < -2))
  assert.deepEqual(
    dips.map((d) => d.x),
    [dips[0].x, dips[1].x, dips[0].x, dips[1].x],
  )
  fly(32, false)
  assert(scene.children.every((bird) => !bird.visible))
})

test('only visible water responds to a tap, and the ripple pool stays bounded', () => {
  const scene = new Scene()
  const banks = []
  const water = river(scene, banks)
  const { rings } = scene.children[0].material.uniforms
  const tap = new Ray(new Vector3(4, 4, -6), new Vector3(0, -1, 0))
  assert(!water.splash(new Ray(new Vector3(4, 4, -6), new Vector3(0, 0, -1))))
  assert(!water.splash(new Ray(new Vector3(-8, 4, -6), new Vector3(0, -1, 0))))
  const parapet = new Mesh(new BoxGeometry(1, 0.1, 1))
  parapet.position.set(4, 2.5, -6)
  parapet.updateMatrixWorld()
  banks.push(parapet)
  assert(!water.splash(tap))
  banks.pop()
  for (let t = 1; t <= 10; t++) {
    water.tick(t, true)
    assert(water.splash(tap))
  }
  assert.deepEqual(
    rings.value.map((r) => r.z).sort((a, b) => a - b),
    [7, 8, 9, 10],
  )
  water.tick(10, false)
  assert(water.splash(tap))
  assert(rings.value.every((r) => r.w === 0))
  scene.children[0].dispose()
})
