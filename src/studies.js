import * as T from 'three'
import { canvasTexture } from './build.js'
import { ground, seeded, stops } from './space.js'
import { breeze } from './breeze.js'
import { pigmentNoise } from './sfumato.js'

// Grain follows the wood and stone in world space. A soft contact shadow
// grounds the sheet on the easel and the envelope on the round table.
export function support(material, wood) {
  material.defines.BOARD = Number(wood)
  const { x, z } = stops[wood ? 0 : 2]
  const center = new T.Vector3(x, wood ? 6.66 : ground(x, z) + 1.06, wood ? z + 0.105 : z)
  material.onBeforeCompile = (shader) => {
    shader.uniforms.centerOfSheet = { value: center }
    shader.vertexShader =
      'varying vec3 board;\n' +
      shader.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\nboard=position;')
    shader.fragmentShader =
      'varying vec3 board; uniform vec3 centerOfSheet;\n' +
      pigmentNoise +
      shader.fragmentShader.replace(
        '#include <map_fragment>',
        `
      vec3 r=board-centerOfSheet;
      float close=1.-smoothstep(.002,.015,length(fwidth(board)));
      #if BOARD == 1
        vec3 p=board*vec3(3.,52.,18.);
        p.y+=1.26*noise3(board*5.);
        float patina=noise3(p)*.37+close*noise3(5.*p)*.23;
        vec2 off=abs(r.xy)-.395;
      #else
        float patina=noise3(board*11.)*.24+noise3(board*47.)*.21+close*noise3(board*204.)*.29;
        vec2 off=abs(mat2(.978,.208,-.208,.978)*r.xz)-vec2(.26,.16);
        if (length(r)<.65) {
          float radius=length(r.xz);
          patina-=.33*(1.-smoothstep(.001,.004,abs(radius-.566)));
          patina+=.19*(1.-smoothstep(.001,.003,abs(radius-.561)));
        }
      #endif
      float shade=(1.-smoothstep(.0,.043,length(max(off,vec2(0.)))))*(1.-smoothstep(.5,.7,length(r)));
      diffuseColor.rgb*=(1.+patina)*(1.-shade*.61);
    `,
      )
  }
  return material
}

// A dry-point drawing of the same three arches seen from the terrace.
function study(ctx) {
  const random = seeded(1517)
  ctx.strokeStyle = '#593616'
  ctx.lineJoin = 'round'
  function line(points, width = 1.4, alpha = 0.65) {
    ctx.beginPath()
    for (const [x, y] of points) ctx.lineTo(x, y)
    ctx.lineWidth = width
    ctx.globalAlpha = alpha
    ctx.stroke()
  }
  // Several light passes, with the construction lines left on the page.
  for (let i = 0; i < 3; i++) {
    let noise = 0
    const ridge = []
    for (let x = 38; x < 614; x += 4) {
      noise = noise * 0.88 + random() * 13 - 6
      const y = 122 + 37 * i + 30 * Math.sin(x / 80 + 2 * i) + 16 * Math.sin(x / 28) + noise
      ridge.push([x, y])
      line(
        [
          [x, y + 2],
          [x - 11, y + 14 + random() * 19],
        ],
        1.2,
        0.14,
      )
    }
    line(ridge, 1.7, 0.44)
  }
  const deck = (x) => 297 + 0.00052 * (x - 320) ** 2
  for (const off of [-15, -9, 0, 2, 10]) {
    line(Array.from({ length: 27 }, (_, i) => [60 + 20 * i, deck(60 + 20 * i) + off + random() * 2]))
  }
  line(
    [
      [45, 405],
      [595, 405],
    ],
    1.4,
  )
  for (const cx of [174, 320, 466]) {
    line(
      [
        [cx, 245],
        [cx, 480],
      ],
      1,
      0.36,
    )
    for (const size of [49, 57, 59, 68]) {
      const arch = []
      for (let i = 0; i <= 40; i++) {
        const a = (Math.PI * i) / 40
        const x = cx + Math.cos(a) * size,
          y = 405 - Math.sin(a) * size
        arch.push([x, y])
        if (size === 68 && i % 2 === 0)
          line(
            [
              [x, y],
              [cx + (x - cx) * 0.85, 405 + (y - 405) * 0.85],
            ],
            1.5,
          )
        if (size === 57)
          line(
            [
              [x, y],
              [x - 9, y + 13],
            ],
            2.8,
            0.55,
          )
      }
      line(arch, size === 57 ? 2.6 : 1.2)
    }
  }
  for (const s of [1, -1]) {
    for (let i = 0; i < 3; i++) {
      const x = 320 + s * (207 + 26 * i),
        top = 236 - 100 * random()
      line(
        [
          [x, top],
          [x, 339],
        ],
        2,
      )
      for (let y = top; y < 318; y += 3) {
        const w = 11 * Math.sin(((y - top) * 2.9) / (318 - top)) * (0.5 + random())
        line(
          [
            [x - w, y],
            [x, y - 8],
            [x + w, y + 2],
          ],
          2,
          0.62,
        )
      }
    }
    for (let i = 0; i < 6; i++)
      line(
        [
          [320 + s * 164, 408 + i],
          [320 + s * 278, 341 + 8 * i],
        ],
        1.6,
        0.4,
      )
  }
  for (let i = 0; i < 114; i++) {
    const x = 98 + random() * 416,
      y = 411 + random() ** 2 * 136
    line(
      [
        [x, y],
        [x + 4 + random() * 46, y + random() * 3],
      ],
      1.5,
      0.33,
    )
  }
  ctx.globalAlpha = 1
}

function parchment(letter) {
  const h = letter ? 394 : 640
  return canvasTexture(640, h, (ctx) => {
    ctx.fillStyle = '#efd5a1'
    ctx.fillRect(0, 0, 640, h)
    if (letter) {
      ctx.strokeStyle = '#a77441'
      ctx.lineWidth = 2
      ctx.beginPath()
      ctx.moveTo(0, h)
      ctx.lineTo(320, 152)
      ctx.lineTo(640, h)
      ctx.stroke()
      ctx.beginPath()
      ctx.moveTo(0, 0)
      ctx.lineTo(320, 212)
      ctx.lineTo(640, 0)
      ctx.fillStyle = '#fae5b9'
      ctx.fill()
      ctx.stroke()
      const seal = ctx.createRadialGradient(327, 201, 50, 327, 201, 88)
      seal.addColorStop(0, '#48210ad9')
      seal.addColorStop(1, '#48190500')
      ctx.fillStyle = seal
      ctx.fillRect(0, 0, 640, h)
    } else study(ctx)
    const random = seeded(1511)
    ctx.fillStyle = '#69390724'
    for (let i = 0; i < 12500; i++) ctx.fillRect(random() * 640, random() * h, random() * 3 + 1, 1)
  })
}

// Roll the free corner around a diagonal cylinder. Preserve arc length
// along the sheet and update the surface normal with the same rotation.
export function paperCorner(width, height, sign) {
  const geometry = new T.PlaneGeometry(width, height, 24, 20)
  const { position, normal } = geometry.attributes
  const color = new T.BufferAttribute(new Float32Array(position.count * 3).fill(1), 3)
  geometry.setAttribute('color', color)
  const loose = []
  const reach = width * 0.32
  const c = Math.SQRT1_2
  for (let i = 0; i < position.count; i++) {
    const x = position.getX(i),
      y = position.getY(i)
    const distance = reach - c * (width / 2 - x + height / 2 - sign * y)
    if (distance > 0) loose.push({ i, x, y, distance })
  }
  function bend(angle) {
    const radius = reach / Math.max(angle, 1e-6)
    for (const { i, x, y, distance } of loose) {
      const a = distance / radius,
        s = Math.sin(a),
        n = Math.cos(a)
      const shift = (s * radius - distance) * c
      position.setXYZ(i, x + shift, y + sign * shift, radius * (1 - n))
      normal.setXYZ(i, -s * c, -sign * s * c, n)
      // The turning edge catches light against the darker inner fold.
      const light = 1 - 0.49 * s + 1.83 * (1 - n)
      color.setXYZ(i, light, light, light)
    }
    position.needsUpdate = normal.needsUpdate = color.needsUpdate = true
  }
  return { geometry, bend }
}

function compassFace() {
  return canvasTexture(512, 512, (ctx) => {
    ctx.translate(256, 256)
    const brass = ctx.createRadialGradient(-65, -90, 20, 0, 0, 248)
    brass.addColorStop(0, '#ffebaf')
    brass.addColorStop(0.78, '#d59d53')
    brass.addColorStop(1, '#83502a')
    ctx.fillStyle = brass
    ctx.fillRect(-256, -256, 512, 512)
    ctx.lineWidth = 3
    ctx.strokeStyle = '#5b351d'
    for (const r of [155, 201, 207, 235, 241]) {
      ctx.beginPath()
      ctx.arc(0, 0, r, 0, 2 * Math.PI)
      ctx.stroke()
    }
    ctx.textAlign = 'center'
    ctx.font = 'bold 34px Georgia, serif'
    for (let i = 0; i < 96; i++) {
      ctx.fillStyle = '#462713'
      ctx.fillRect(-1.25, -235, 2.5, i % 3 ? 11 : 27)
      if (i % 24 === 0) ctx.fillText('NESO'[i / 24], 0, -166)
      if (i % 6 === 0) {
        const tip = i % 12 ? 91 : 151
        for (const sign of [1, -1]) {
          ctx.beginPath()
          ctx.moveTo(0, 0)
          ctx.lineTo(sign * 21, -39)
          ctx.lineTo(0, -tip)
          ctx.fillStyle = sign > 0 ? '#fbe5a4' : '#754320'
          ctx.fill()
        }
      }
      ctx.rotate(Math.PI / 48)
    }
  })
}

// The needle oscillates about its bearing only when a visitor approaches.
export function bearing() {
  let start = -Infinity,
    armed = true
  return (time, distance) => {
    if (distance > 4) armed = true
    if (armed && distance < 2.7) {
      start = time
      armed = false
    }
    const dt = time - start
    const flick = dt < 5 ? 0.52 * Math.sin(dt * 6.4) * Math.exp(-dt * 1.1) : 0
    return 0.38 + flick + 0.015 * Math.sin(2.2 * time)
  }
}

export function studies(scene, m, b, gold, bronze) {
  const { x, z } = stops[2],
    y = ground(x, z)
  const sheet = paperCorner(0.79, 0.79, 1)
  const folds = paperCorner(0.52, 0.32, -1)
  function paper(corner, letter) {
    const mesh = new T.Mesh(
      corner.geometry,
      m.paint(0xffffff, null, { map: parchment(letter), side: T.DoubleSide, vertexColors: true }),
    )
    mesh.name = letter ? 'Letter' : 'Study'
    mesh.receiveShadow = true
    scene.add(mesh)
    return mesh
  }
  const easel = stops[0]
  paper(sheet, false).position.set(easel.x, 6.66, easel.z + 0.109)
  for (const [dx, dy] of [
    [-0.36, 0.356],
    [-0.36, -0.356],
    [0.36, -0.356],
  ]) {
    b.add(new T.SphereGeometry(0.012, 10, 6), gold, easel.x + dx, 6.66 + dy, easel.z + 0.109)
  }

  const letter = paper(folds, true)
  letter.position.set(x, y + 1.076, z)
  letter.rotation.set(-Math.PI / 2, 0.21, 0, 'YXZ')
  b.box(m.paint(0x996337), x, y + 1.067, z, 0.52, 0.014, 0.32, 0, 0.21)
  const wax = m.paint(0x972415, null, { roughness: 0.56 })
  const seal = new T.CylinderGeometry(0.052, 0.057, 0.019, 48)
  const rim = seal.attributes.position
  for (let i = 0; i < rim.count; i++) {
    const a = Math.atan2(rim.getZ(i), rim.getX(i))
    const scale = 1 + 0.052 * Math.sin(a * 5) + 0.045 * Math.cos(a * 7)
    rim.setX(i, rim.getX(i) * scale)
    rim.setZ(i, rim.getZ(i) * scale)
  }
  seal.computeVertexNormals()
  b.add(seal, wax, x, y + 1.085, z)
  b.add(new T.TorusGeometry(0.043, 0.003, 8, 40), wax, x, y + 1.095, z, 0, Math.PI / 2)
  for (let i = 0; i < 6; i++) {
    const petal = new T.SphereGeometry(1, 10, 6).scale(0.005, 0.003, 0.013)
    const a = (i * Math.PI) / 3
    b.add(petal, wax, x + 0.019 * Math.sin(a), y + 1.095, z + 0.019 * Math.cos(a), a)
  }

  b.cyl(bronze, 5, 3.03, -1.36, 0.14, 0.16, 0.21)
  b.cyl(gold, 5, 3.15, -1.36, 0.24, 0.24, 0.05, 48)
  b.add(
    new T.CircleGeometry(0.236, 64),
    m.paint(0xffffff, null, { map: compassFace() }),
    5,
    3.177,
    -1.36,
    0,
    -Math.PI / 2,
  )
  b.add(new T.TorusGeometry(0.234, 0.008, 8, 64), gold, 5, 3.178, -1.36, 0, Math.PI / 2)
  b.cyl(bronze, 5, 3.2, -1.36, 0.016, 0.018, 0.034, 24)
  b.add(new T.SphereGeometry(0.016, 16, 8), gold, 5, 3.215, -1.36)
  const needle = new T.BufferGeometry(),
    vertices = [],
    colors = []
  for (const s of [1, -1]) {
    for (const edge of [1, -1]) {
      vertices.push(0, 0.012, 0, edge * 0.025, 0, 0, 0, 0, s * 0.183)
      const color = new T.Color(s < 0 ? 0xb83618 : 0x223e4d).multiplyScalar(edge > 0 ? 0.7 : 1.35)
      for (let j = 0; j < 3; j++) colors.push(color.r, color.g, color.b)
    }
  }
  needle.setAttribute('position', new T.Float32BufferAttribute(vertices, 3))
  needle.setAttribute('color', new T.Float32BufferAttribute(colors, 3))
  const pointer = new T.Mesh(needle, m.flat(0xffffff, { vertexColors: true, side: T.DoubleSide }))
  pointer.position.set(5, 3.19, -1.36)
  scene.add(pointer)
  const shadow = new T.Mesh(
    needle,
    m.flat(0x301305, { side: T.DoubleSide, transparent: true, opacity: 0.43, depthWrite: false }),
  )
  shadow.position.set(5.013, 3.179, -1.357)
  shadow.scale.y = 0.06
  shadow.material.forceSinglePass = true
  scene.add(shadow)
  const angle = bearing()
  return (t, viewer) => {
    sheet.bend(0.13 + 0.85 * breeze(t, easel.x, easel.z))
    folds.bend(0.07 + 0.63 * breeze(t, x, z))
    pointer.rotation.y = angle(t, Math.hypot(viewer.x - 5, viewer.z + 1.36))
    shadow.rotation.y = pointer.rotation.y
  }
}
