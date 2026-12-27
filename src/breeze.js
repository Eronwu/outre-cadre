import * as T from 'three'
import { land, onDeck, onBridge, pathDistance, seeded, waterline } from './space.js'

// A long gust and two shorter eddies travel east across the valley. Sample
// the same field at the two sheets of paper and at each clump of grass.
export function breeze(t, x, z) {
  const phase = t * 1.56 - x * 0.62 + z * 0.34
  return (
    0.5 +
    0.28 * Math.sin(phase) +
    0.14 * Math.sin(1.47 * phase - 0.23 * z) +
    0.08 * Math.sin(3.31 * phase - x)
  )
}

// One instanced patch, containing real curved blades and a few oat panicles.
// The bend at each vertex increases with its distance from the root.
function tuft(tall) {
  const positions = [],
    colors = [],
    flex = [],
    indices = []
  function vertex(x, y, z, light, weight) {
    positions.push(x, y, z)
    colors.push(light, light, light * 0.92)
    flex.push(weight)
  }
  const rand = seeded(141)
  for (let i = 0; i < (tall ? 9 : 6); i++) {
    const a = i * 2.4,
      dx = Math.cos(a),
      dz = Math.sin(a)
    const stem = tall && i < 2
    const h = stem ? 1 - i * 0.16 : 0.38 + rand() * 0.5
    const reach = stem ? 0.055 : 0.1 + rand() * 0.24
    const stages = stem
      ? [
          [0, 0.005],
          [0.48, 0.004],
          [0.84, 0.004],
          [0.88, 0.015],
          [0.95, 0.014],
          [1, 0],
        ]
      : [
          [0, 0.022],
          [0.57, 0.019],
          [0.85, 0.011],
          [1, 0],
        ]
    for (const [s, r] of stages) {
      const offset = 0.085 + reach * s * s
      const count = positions.length / 3
      const shade = stem && s > 0.84 ? 1.38 : 0.12 + 0.92 * s
      if (s > 0) {
        indices.push(count - 2, count - 1, count)
        if (r) indices.push(count, count - 1, count + 1)
      }
      for (const k of r ? [-r, r] : [0]) {
        vertex(dx * offset - dz * k, s * h - 0.105, dz * offset + dx * k, shade, (s * h) ** 2)
      }
    }
  }
  const g = new T.BufferGeometry()
  g.setAttribute('position', new T.Float32BufferAttribute(positions, 3))
  g.setAttribute('color', new T.Float32BufferAttribute(colors, 3))
  g.setAttribute('flex', new T.Float32BufferAttribute(flex, 1))
  g.setIndex(indices)
  return g
}

export function meadow(scene, m) {
  const rand = seeded(1734)
  const time = { value: 0 }
  const material = m.flat(0xffffff, { side: T.DoubleSide, vertexColors: true })
  material.onBeforeCompile = (shader) => {
    shader.uniforms.windTime = time
    shader.vertexShader =
      'uniform float windTime; attribute float flex;\n' +
      shader.vertexShader.replace(
        '#include <project_vertex>',
        `
        vec4 blade = instanceMatrix*vec4(transformed,1.);
        vec3 root = instanceMatrix[3].xyz;
        float p = 1.56*windTime - .62*root.x + .34*root.z;
        float gust = .5 + .28*sin(p) + .14*sin(1.47*p-.23*root.z) + .08*sin(3.31*p-root.x);
        float bend = flex * instanceMatrix[1].y;
        blade.x += bend * (.43*gust-.09);
        blade.z += bend * (.07*sin(p+1.4)+.04*cos(2.2*p));
        blade.y -= bend * .056*gust*gust;
        vec4 mvPosition=modelViewMatrix*blade;
        gl_Position=projectionMatrix*mvPosition;`,
      )
  }
  const brush = new T.Object3D(),
    color = new T.Color()
  function bed(tall, limit) {
    const mesh = new T.InstancedMesh(tuft(tall), material, limit)
    mesh.count = 0
    scene.add(mesh)
    return (x, z, h, tint) => {
      const index = mesh.count++
      brush.position.set(x, land(x, z) - 0.016, z)
      brush.rotation.y = rand() * 2 * Math.PI
      brush.scale.setScalar(h)
      brush.updateMatrix()
      mesh.setMatrixAt(index, brush.matrix)
      color.setHSL(0.173 - 0.068 * tint, 0.32 + 0.16 * tint, 0.18 + 0.2 * tint)
      mesh.setColorAt(index, color)
    }
  }
  const grass = bed(false, 9800),
    reeds = bed(true, 2000)
  for (let i = 0; i < 9800; i++) {
    const x = rand() * 54 - 24,
      z = rand() * 45 - 21
    if (onDeck(x, z) || onBridge(x, z) || land(x, z) < 0.22 || pathDistance(x, z) < 1.24 + rand() * 0.5)
      continue
    const patch = Math.sin(x * 1.7 + z * 0.43) + Math.sin(z * 1.26 - x * 0.62)
    if (patch < -0.82) continue
    grass(x, z, 0.12 + rand() ** 2 * 0.22 + 0.045 * patch, rand() * 0.67 + 0.14 * patch)
  }
  // Banks slope sharply. Search each section for the actual waterline
  // instead of spacing the roots uniformly along a straight channel.
  for (let i = 0; i < 80; i++) {
    const z = rand() * 49 - 24
    if (Math.abs(z) < 2.6) continue
    const side = rand() < 0.5 ? -1 : 1
    if (Math.sin(0.77 * z + side * 3.8) < -0.45) continue
    const edge = waterline(z, side)
    for (let j = 0; j < 18; j++) {
      const x = edge + side * (rand() * 0.51 - 0.2),
        b = z + rand() * 1.4 - 0.7
      if (land(x, b) < -0.29 || land(x, b) > 0.5) continue
      reeds(x, b, (0.36 + rand() * 0.64) * (0.85 + 0.2 * Math.cos(z)), 0.06 + rand() * 0.76)
    }
  }
  return (t) => {
    time.value = t
  }
}
