import { asset } from './assets.js'
import * as T from 'three'
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js'
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js'

// Reuse textures and merge architecture by material once, instead of issuing
// hundreds of draw calls for the mouldings, posts and voussoirs.
export function materials(manager) {
  const loader = new T.TextureLoader(manager)
  const cache = new Map()
  function texture(path) {
    if (!cache.has(path)) {
      const t = loader.load(asset(path))
      t.colorSpace = T.SRGBColorSpace
      t.anisotropy = 4
      t.wrapS = t.wrapT = T.RepeatWrapping
      cache.set(path, t)
    }
    return cache.get(path)
  }
  function paint(color, tile, extras = {}) {
    const opts = { color, ...extras }
    if (tile) opts.map = texture('/mat/' + tile + '.webp')
    return new T.MeshStandardMaterial(opts)
  }
  const flat = (color, extras = {}) => new T.MeshBasicMaterial({ color, ...extras })
  const art = (name) => flat(0xffffff, { map: texture('/art/' + name + '.webp') })
  return { texture, paint, flat, art }
}
export function builder(parent) {
  const entries = new Map()
  const p = new T.Vector3(),
    q = new T.Quaternion(),
    scale = new T.Vector3(1, 1, 1)
  function add(g, mat, x, y, z, ry = 0, rx = 0, rz = 0, tiling = 0) {
    if (tiling) {
      // Project in local metres, before rotating the object.
      const uv = g.attributes.uv,
        v = g.attributes.position,
        n = g.attributes.normal
      for (let i = 0; i < v.count; i++) {
        const side = Math.abs(n.getX(i)) > 0.6
        const top = Math.abs(n.getY(i)) > 0.6
        uv.setXY(i, (side ? v.getZ(i) : v.getX(i)) / tiling, (top ? v.getZ(i) : v.getY(i)) / tiling)
      }
    }
    const m = new T.Matrix4().compose(
      p.set(x, y, z),
      q.setFromEuler(new T.Euler(rx, ry, rz, 'YXZ')),
      scale,
    )
    const geo = g.index ? g.toNonIndexed() : g
    geo.applyMatrix4(m)
    if (!entries.has(mat)) entries.set(mat, [])
    entries.get(mat).push(geo)
    return geo
  }
  function box(m, x, y, z, w, h, d, tiling = 0, ry = 0, rz = 0) {
    add(new T.BoxGeometry(w, h, d), m, x, y, z, ry, 0, rz, tiling)
  }
  function cyl(m, x, y, z, rt, rb, h, n = 16) {
    add(new T.CylinderGeometry(rt, rb, h, n), m, x, y, z)
  }
  function slab(m, x, y, z, w, h, d, r) {
    add(new RoundedBoxGeometry(w, h, d, 1, r), m, x, y, z)
  }
  function finish(cast = true) {
    for (const [mat, list] of entries) {
      const geo = mergeGeometries(list)
      const mesh = new T.Mesh(geo, mat)
      mesh.castShadow = cast && !mat.transparent
      mesh.receiveShadow = true
      parent.add(mesh)
      list.forEach((g) => g.dispose())
    }
    entries.clear()
  }
  return { box, cyl, add, finish, slab }
}
export function canvasTexture(w, h, draw) {
  const c = document.createElement('canvas')
  c.width = w
  c.height = h
  draw(c.getContext('2d'), w, h)
  const t = new T.CanvasTexture(c)
  t.colorSpace = T.SRGBColorSpace
  t.anisotropy = 4
  return t
}
export function shadowMap() {
  return canvasTexture(128, 128, (ctx) => {
    const gradient = ctx.createRadialGradient(64, 64, 1, 64, 64, 64)
    gradient.addColorStop(0, '#180b05e0')
    gradient.addColorStop(0.45, '#190e0773')
    gradient.addColorStop(1, '#190e0700')
    ctx.fillStyle = gradient
    ctx.fillRect(0, 0, 128, 128)
  })
}
export function dots(scene, center, count, size, range, color, rand) {
  const geometry = new T.BufferGeometry()
  const data = new Float32Array(count * 3)
  for (let i = 0; i < data.length; i++) data[i] = (rand() - 0.5) * range[i % 3]
  geometry.setAttribute('position', new T.BufferAttribute(data, 3))
  const m = new T.PointsMaterial({
    color,
    size,
    transparent: true,
    opacity: 0.52,
    depthWrite: false,
    blending: T.AdditiveBlending,
    map: canvasTexture(32, 32, (ctx) => {
      const grad = ctx.createRadialGradient(16, 16, 0, 16, 16, 16)
      grad.addColorStop(0, '#fff')
      grad.addColorStop(0.2, '#fffb')
      grad.addColorStop(1, '#fff0')
      ctx.fillStyle = grad
      ctx.fillRect(0, 0, 32, 32)
    }),
  })
  const points = new T.Points(geometry, m)
  points.position.set(...center)
  scene.add(points)
  return (t) => {
    points.rotation.y = 0.12 * Math.cos(t * 0.17)
    points.position.y = center[1] + 0.17 * Math.sin(t * 0.6)
    points.position.x = center[0] + 0.14 * Math.cos(t * 0.4)
  }
}
