import * as T from 'three'
import { builder, canvasTexture, dots, shadowMap } from './build.js'
import { room, lisa, cana, seeded } from './space.js'

function frieze() {
  const map = canvasTexture(512, 64, (ctx) => {
    const g = ctx.createLinearGradient(0, 0, 0, 64)
    for (const [i, c] of [
      '#754316',
      '#ebb965',
      '#c58c42',
      '#956225',
      '#c88a48',
      '#80541d',
      '#eabd72',
      '#573718',
    ].entries())
      g.addColorStop(i / 7, c)
    ctx.fillStyle = g
    ctx.fillRect(0, 0, 512, 64)
    for (let i = 0; i < 8; i++) {
      ctx.save()
      ctx.translate(i * 64 + 32, 32)
      for (let a = 0; a < 8; a++) {
        ctx.rotate(Math.PI / 4)
        ctx.beginPath()
        ctx.ellipse(0, -14, 4, 12, 0, 0, Math.PI * 2)
        ctx.strokeStyle = '#67451e'
        ctx.lineWidth = 3
        ctx.stroke()
        ctx.fillStyle = '#e0ad5f'
        ctx.fill()
        ctx.beginPath()
        ctx.ellipse(-1, -15, 1.5, 8, 0.1, 0, Math.PI * 2)
        ctx.fillStyle = '#ffda8d'
        ctx.fill()
      }
      ctx.restore()
    }
  })
  map.wrapS = T.RepeatWrapping
  return map
}
export function gallery(m) {
  const scene = new T.Scene(),
    b = builder(scene)
  const { box, slab, add, cyl } = b
  const { paint, flat, art } = m
  const dark = paint(0x182134),
    plinth = paint(0xcbbca0),
    steel = paint(0x858077, null, { metalness: 0.28 })
  const wall = paint(0x4b6681, 'grey_plaster'),
    panel = paint(0x354e69, 'grey_plaster')
  const walnut = paint(0x7a4023),
    black = paint(0x1a130e)
  const wood = paint(0xffecd5, 'diagonal_parquet', { roughness: 0.42 })
  wood.onBeforeCompile = (shader) => {
    shader.vertexShader =
      'varying vec3 vFloor;\n' +
      shader.vertexShader.replace(
        '#include <begin_vertex>',
        '#include <begin_vertex>\n vFloor=position;',
      )
    shader.fragmentShader =
      'varying vec3 vFloor;\n' +
      shader.fragmentShader.replace(
        '#include <map_fragment>',
        `
      #include <map_fragment>
      float grain=dot(diffuseColor.rgb,vec3(.31,.55,.14));
      diffuseColor.rgb=mix(diffuseColor.rgb,grain*vec3(1.4,1.,.71),.74)*1.65;
      float underWall=length(max(abs(vFloor.xz+vec2(0.,.36))-vec2(5.,.36),0.));
      float wallDist=min(underWall,min(10.-abs(vFloor.x),18.-abs(vFloor.z-3.)));
      diffuseColor.rgb*=mix(.31,1.,smoothstep(-.2,1.3,wallDist));
      vec3 r=reflect(normalize(vFloor-cameraPosition),vec3(0,1,0));
      vec2 ceiling=(vFloor+r*9.6/max(.04,r.y)).xz;
      float sky=(1.-smoothstep(3.,8.,abs(ceiling.x))) * (1.-smoothstep(3.,9.,abs(abs(ceiling.y-1.4)-8.4)));
      diffuseColor.rgb+=sky*vec3(.19,.155,.115);
    `,
      )
  }
  const linen = paint(0xede3d0),
    gold = paint(0xc2914f, null, { metalness: 0.31, roughness: 0.36 })
  const gilt = paint(0x996532, null, { metalness: 0.25, roughness: 0.4 })
  const shine = paint(0xedc981, null, { metalness: 0.18, roughness: 0.33 })
  const relief = paint(0xffffff, null, { map: frieze(), roughness: 0.5 })
  const light = flat(0xfff7e1)
  const { front, rear, halfWidth: w, ceiling: h } = room
  const center = (front + rear) / 2,
    depth = front - rear
  box(wood, 0, -0.09, center, 2 * w, 0.18, depth, 7.8)
  for (const z of [front + 0.12, rear - 0.12]) box(wall, 0, h / 2, z, w * 2, h, 0.24, 6)
  box(linen, 0, h + 0.1, center, 2 * w, 0.2, depth)
  for (const side of [-1, 1]) {
    box(wall, side * (w + 0.1), h / 2, center, 0.2, h, depth, 5)
    for (const [y, th, ext] of [
      [0.14, 0.28, 0.08],
      [8.26, 0.09, 0.09],
      [8.42, 0.21, 0.16],
      [8.61, 0.14, 0.3],
    ]) {
      box(plinth, side * w, y, center, ext * 2, th, depth)
      box(plinth, 0, y, side > 0 ? front : rear, w * 2, th, ext * 2)
    }
    for (let z = rear; z < front; z += 5) box(dark, side * (w - 0.008), 4.3, z, 0.015, 8, 0.023)
    box(steel, side * (w - 0.72), 0.59, center, 0.034, 0.034, depth)
    for (let z = rear + 0.6; z < front; z += 2)
      cyl(steel, side * (w - 0.72), 0.295, z, 0.012, 0.016, 0.59, 8)
    box(plinth, side * 5.18, 4.12, 0.05, 0.3, 8.24, 0.52)
    box(steel, side * 5.02, 4.12, 0.18, 0.02, 8, 0.04)
    for (const z of [front - 0.1, rear + 0.1]) {
      const x = side * 7.35
      box(dark, x, 2.1, z, 2.75, 4.2, 0.1)
      for (const k of [-1, 1]) box(plinth, x + k * 1.43, 2.1, z, 0.13, 4.2, 0.21)
      box(plinth, x, 4.2, z, 3, 0.2, 0.21)
      box(steel, x, 2, z, 0.02, 4, 0.18)
    }
  }
  box(plinth, 0, 8.18, 0.05, 10.65, 0.38, 0.5)
  for (const z of [-7, 9.8]) {
    box(light, 0, h - 0.09, z, 12, 0.1, 13.6)
    for (let i = -6; i <= 6; i++) box(steel, i, h - 0.2, z, 0.032, 0.16, 13.6)
    for (let i = -7; i <= 7; i++) box(steel, 0, h - 0.2, z + i * 0.97, 12, 0.16, 0.035)
  }
  // Freestanding Prussian-blue wall and recessed case, accessible on both sides.
  box(wall, 0, 4, -0.36, 10, 8, 0.72, 4)
  for (const x of [-4.1, -2.55, 2.55, 4.1]) box(panel, x, 4, -0.001, 0.014, 7.9, 0.006)
  for (const s of [-1, 1]) {
    box(dark, s * 1.13, 4, 0.009, 0.024, 8, 0.014)
    box(steel, s * 1.11, 1.905, 0.043, 0.027, 3.51, 0.058)
    box(plinth, s * 1.09, 1.905, 0.061, 0.008, 3.5, 0.024)
  }
  box(panel, 0, 1.905, 0.02, 2.2, 3.5, 0.036, 2.7)
  box(steel, 0, 3.66, 0.045, 2.25, 0.04, 0.04)
  box(gold, 0, 0.715, 0.074, 2.24, 0.13, 0.065)
  box(walnut, 0, 0.7, 0.108, 2.21, 0.081, 0.017)
  slab(walnut, 0, 0.68, 0.79, 7.15, 0.096, 0.18, 0.04)
  slab(gilt, 0, 0.718, 0.79, 7.12, 0.011, 0.17, 0.005)
  for (const x of [-3.45, -1.48, 1.48, 3.45]) {
    cyl(steel, x, 0.327, 0.79, 0.021, 0.028, 0.66)
    cyl(steel, x, 0.016, 0.79, 0.09, 0.09, 0.032)
  }

  const contact = flat(0xffffff, { transparent: true, map: shadowMap(), depthWrite: false })
  function painting(name, x, y, z, ry, width, height, pad) {
    const frontX = Math.sin(ry),
      frontZ = Math.cos(ry)
    const layer = (mat, dx, dy, d, w, h, thick) => {
      box(mat, x + dx * frontZ + d * frontX, y + dy, z - dx * frontX + d * frontZ, w, h, thick, 0, ry)
    }
    const plane = (mat, w, h, d) =>
      add(new T.PlaneGeometry(w, h), mat, x + frontX * d, y, z + frontZ * d, ry)
    const ww = width + 2 * pad,
      hh = name === 'lisa' ? lisa.frameHeight : height + 2 * pad
    plane(contact, ww * 1.78, hh * 1.61, -0.063)
    layer(black, 0, 0, -0.029, ww, hh, 0.065)
    layer(gilt, 0, 0, 0.003, ww - 0.008, hh - 0.008, 0.014)
    function trim(mat, start, end, t) {
      const a = pad * start,
        d = (end - start) * pad
      for (const s of [-1, 1]) {
        layer(mat, s * (ww / 2 - a - d / 2), 0, t, d, hh - 2 * a, 0.014)
        layer(mat, 0, s * (hh / 2 - a - d / 2), t, ww - 2 * a, d, 0.014)
      }
    }
    trim(gilt, 0, 1, 0.014)
    trim(gold, 0.025, 0.12, 0.038)
    trim(shine, 0.12, 0.152, 0.042)
    trim(black, 0.155, 0.192, 0.029)
    trim(gold, 0.19, 0.28, 0.031)
    trim(gilt, 0.28, 0.67, 0.023)
    trim(shine, 0.66, 0.72, 0.038)
    trim(black, 0.73, 0.79, 0.033)
    trim(gold, 0.79, 0.95, 0.036)
    trim(shine, 0.95, 1, 0.04)
    if (name === 'lisa') {
      for (const side of [-1, 1]) {
        for (const vertical of [true, false]) {
          const length = (vertical ? hh : ww) - pad * 0.55
          const g = new T.PlaneGeometry(length, pad * 0.39)
          const uv = g.attributes.uv
          for (let i = 0; i < 4; i++) uv.setX(i, (uv.getX(i) * length) / (pad * 3.12))
          const dx = vertical ? side * (ww / 2 - pad * 0.475) : 0
          const dy = vertical ? 0 : side * (hh / 2 - pad * 0.475)
          add(g, relief, x + dx, y + dy, z + 0.032, 0, 0, vertical ? Math.PI / 2 : 0)
        }
      }
      for (const a of [-1, 1])
        for (const b of [-1, 1]) {
          const cx = a * (ww / 2 - pad * 0.48),
            cy = b * (hh / 2 - pad * 0.48)
          add(new T.OctahedronGeometry(0.038), gold, x + cx, y + cy, z + 0.041)
          add(new T.SphereGeometry(0.017, 10, 8), shine, x + cx, y + cy, z + 0.064)
        }
    }
    plane(art(name), width, height, 0.048)
    if (name !== 'lisa') layer(plinth, ww / 2 + 0.21, -height * 0.38, 0.02, 0.24, 0.14, 0.015)
  }
  painting('lisa', 0, lisa.y, lisa.z, 0, lisa.width, lisa.height, (lisa.frameWidth - lisa.width) / 2)
  painting('cana', 0, cana.y, front - 0.13, Math.PI, cana.width, cana.height, 0.24)
  painting('glove', -w + 0.11, 1.76, 4.4, Math.PI / 2, 0.89, 1.08, 0.13)
  painting('nani', w - 0.11, 1.75, 5, -Math.PI / 2, 1.02, 1.19, 0.14)
  painting('emmaus', -w + 0.11, 2.18, 11, Math.PI / 2, 4.16, 2.4, 0.18)
  painting('paradise', w - 0.11, 2.18, 11.7, -Math.PI / 2, 5.35, 2.05, 0.17)
  painting('thorns', -w + 0.11, 2.21, -0.7, Math.PI / 2, 1.85, 3.06, 0.14)
  painting('tomb', w - 0.11, 1.97, -0.45, -Math.PI / 2, 2.62, 1.86, 0.16)
  painting('rabbit', -w + 0.11, 1.79, -6, Math.PI / 2, 1.6, 1.26, 0.14)
  painting('man', w - 0.11, 1.67, -6.2, -Math.PI / 2, 0.83, 1.04, 0.12)
  const label = canvasTexture(1024, 480, (ctx, w, h) => {
    ctx.fillStyle = '#203043'
    ctx.fillRect(0, 0, w, h)
    ctx.fillStyle = '#d5b778'
    ctx.fillRect(0, 0, 10, h)
    ctx.font = '36px Georgia'
    ctx.fillText('INV 779      /      PEINTURES', 66, 82)
    ctx.fillStyle = '#f9f0dc'
    ctx.font = '76px Georgia'
    ctx.fillText('La Joconde', 62, 192)
    ctx.font = '43px Georgia'
    ctx.fillText('Léonard de Vinci', 66, 274)
    ctx.font = '34px Georgia'
    ctx.fillText('1503 – 1519   ·   Huile sur bois', 66, 347)
    ctx.fillText('Musée du Louvre', 66, 404)
  })
  add(new T.PlaneGeometry(0.44, 0.206), flat(0xffffff, { map: label }), 1.53, 1.33, 0.024)
  b.finish(false)

  scene.background = new T.Color(0x1b2024)
  scene.add(new T.HemisphereLight(0xfff8ed, 0xebd1b3, 1.52))
  const key = new T.DirectionalLight(0xffefdb, 1.22)
  key.position.set(-3, 8, 4)
  scene.add(key)
  function pool(x, y, z, tx, ty, tz, power, angle, color) {
    const light = new T.SpotLight(color, power, 16, angle, 0.98, 1.7)
    light.position.set(x, y, z)
    light.target.position.set(tx, ty, tz)
    scene.add(light, light.target)
  }
  pool(0, 4.1, 1.6, 0, 1.96, 0, 25, 0.59, 0xffedd0)
  for (const s of [-1, 1]) pool(3.5 * s, 5, 2, 3.5 * s, 1, 0, 28, 0.67, 0xb2d7ff)
  pool(0, 8, 13, 0, 1, 18, 150, 1.1, 0xffedce)
  // The glass remains transparent at the portrait, catching only faint highlights.
  const glass = canvasTexture(512, 768, (ctx) => {
    const g = ctx.createLinearGradient(48, 0, 500, 490)
    g.addColorStop(0, '#b6d4ef24')
    g.addColorStop(0.23, '#b8d1ee08')
    g.addColorStop(0.238, '#b8d1ee12')
    g.addColorStop(0.242, '#b8d1ee05')
    g.addColorStop(0.55, '#b8d1ee00')
    g.addColorStop(1, '#91aaba0b')
    ctx.fillStyle = g
    ctx.fillRect(0, 0, 512, 768)
  })
  const sheet = new T.Mesh(
    new T.PlaneGeometry(2.16, 2.88),
    flat(0xffffff, { map: glass, transparent: true, depthWrite: false }),
  )
  sheet.position.set(0, 2.18, 0.23)
  scene.add(sheet)
  const dust = dots(scene, [0, 1.85, 0.82], 90, 0.009, [3.4, 2.2, 1.24], 0xffe0a1, seeded(711))
  return { scene, tick: dust }
}
