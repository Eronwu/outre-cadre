import * as T from 'three'
import { music } from './music.js'
import { materials } from './build.js'
import { loadFigure, painter, chair, portraitFov } from './sitter.js'
import { studioLens } from './sfumato.js'
import { createPose } from './gesture.js'
import { inspection } from './orbit.js'
import { gallery } from './gallery.js'
import { landscape } from './landscape.js'
import { passage } from './passage.js'
import { localize, t as copy } from './locale.js'
import { journal } from './journal.js'
import { clamp, smooth, ground, inValley, inRoom, stops, lisa, terrace, studyPose } from './space.js'

const $ = (s) => document.querySelector(s)
const canvas = $('#view')
const lerp = T.MathUtils.lerp
const keys = new Set()
const joy = new T.Vector2()
const fingers = new Map()
let drag,
  stick,
  transition,
  near = -1,
  inside = false,
  walking = 0,
  toastTimer
const markers = stops.map((_, i) => {
  const el = document.createElement('div')
  el.className = 'beacon'
  el.hidden = true
  el.innerHTML = '<span>' + copy.labels[i] + '</span><i></i>'
  $('#markers').append(el)
  return el
})

function pause() {
  keys.clear()
  fingers.clear()
  drag = null
  stick = null
  joy.set(0, 0)
  $('#joystick i').style.transform = ''
}
const notes = journal(pause)
function toast(message) {
  clearTimeout(toastTimer)
  $('#toast').textContent = message
  $('#toast').classList.add('visible')
  toastTimer = setTimeout(() => $('#toast').classList.remove('visible'), 3300)
}
function fail(err) {
  console.error(err)
  const el = $('#loading')
  el.hidden = false
  el.classList.remove('hide')
  $('#loading span').textContent = /WebGL/i.test(String(err))
    ? copy.gpu
    : document.body.dataset.download
      ? copy.error
      : copy.errorFile
  $('#loading progress').hidden = true
  $('#model-progress').hidden = true
  $('#recovery').hidden = false
}
async function start() {
  const renderer = new T.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' })
  renderer.shadowMap.enabled = true
  renderer.shadowMap.type = T.PCFShadowMap
  const camera = new T.PerspectiveCamera(51, 1, 0.028, 540)
  camera.layers.enable(1) // Flights are omitted from distant, cached water reflections.
  camera.rotation.order = 'YXZ'
  const other = camera.clone()
  const rig = createPose()
  const renderWorld = studioLens(renderer, new T.Vector3(chair.x, terrace.level, chair.z), rig)
  let rise = 0,
    stand = false,
    sitterTime = 0,
    orbit = null,
    stroll = null
  const galleryFov = (ratio) => (ratio < 0.86 ? 64 : 51)
  // Hold the original painted composition looking ahead. When turning around
  // in the chair, open the field of view to reveal the frame behind the easel.
  function valleyFov(ratio, yaw = 0) {
    const turn = 1 - Math.cos(yaw)
    const walking = ratio < 0.86 ? 76 : 65
    const wide = lerp(walking, ratio < 0.86 ? 114 : 98, smooth(1.1, 2, turn))
    const seated = lerp(portraitFov(ratio), wide, smooth(0.04, 0.88, turn))
    return lerp(seated, walking, smooth(0, 1, rise))
  }
  const resize = () => {
    const ratio = innerWidth / innerHeight
    renderer.setPixelRatio(
      Math.min(devicePixelRatio, 1.65, Math.sqrt(3100000 / (innerWidth * innerHeight))),
    )
    renderer.setSize(innerWidth, innerHeight, false)
    for (const c of [camera, other]) {
      c.aspect = ratio
      c.fov = c === other || (inside && !transition) ? valleyFov(ratio) : galleryFov(ratio)
      c.updateProjectionMatrix()
    }
    orbit?.frame(camera)
  }
  resize()
  window.addEventListener('resize', resize)
  const params = new URLSearchParams(location.search)
  const startView = params.get('view')
  const study = studyPose(startView, camera.aspect < 0.86)
  const direct = startView === 'portrait' || startView === 'orbit' || !!study
  const soundtrack = music($('#music'), toast)
  let lookingAtFeast = false,
    turnTimer
  function hallMusic(feast, immediate = false) {
    if (!immediate && lookingAtFeast === feast) return
    lookingAtFeast = feast
    clearTimeout(turnTimer)
    const play = () => soundtrack.visit(feast ? 'cana' : 'gallery')
    // Walking past the painting should not make the score flicker.
    if (immediate) play()
    else turnTimer = setTimeout(play, 700)
  }
  const bar = $('#loading progress')
  const transfer = $('#model-progress')
  const modelSize = Number($('#sculpture-file')?.dataset.bytes)
  const entry = $('#enter')
  let sculpture = 0,
    scenery = 0,
    opening = false
  let world, gate, preparation
  function progress() {
    const ratio = 0.6 * sculpture + 0.4 * scenery
    if (direct) bar.value = ratio
    if (opening) {
      const percent = Math.min(99, Math.floor(100 * ratio)) + '%'
      entry.style.setProperty('--loaded', percent)
      $('#enter span').textContent = copy.preparing + ' · ' + percent
    }
  }
  function modelProgress({ loaded }) {
    if (bar.hidden || !document.body.dataset.download) return
    if (modelSize) sculpture = Math.min(1, loaded / modelSize)
    const amount = modelSize ? Math.floor(sculpture * 100) + '%' : (loaded / 1e6).toFixed(1) + ' MB'
    transfer.hidden = false
    transfer.textContent = copy.sculpture + ' · ' + amount
    progress()
  }
  // Each scene owns its textures. Hold the batch open while async geometry
  // is being built, since the landscape also requests its distant panorama.
  function batch(build, update) {
    const manager = new T.LoadingManager()
    const textures = new Promise((resolve, reject) => {
      manager.onProgress = (_, n, count) => update(n / count)
      manager.onLoad = resolve
      manager.onError = () => reject(new Error('A scene texture failed to load'))
    })
    manager.itemStart('scene')
    const geometry = Promise.resolve()
      .then(() => build(materials(manager)))
      .finally(() => manager.itemEnd('scene'))
    return Promise.all([geometry, textures]).then(([result]) => result)
  }
  const hallReady = batch(gallery, (ratio) => {
    if (!direct) bar.value = ratio
  })
  function prepare() {
    if (preparation) return preparation
    sculpture = scenery = 0
    // A failed attempt may still have outstanding responses when the
    // visitor retries. Only the current attempt owns the progress display.
    const attempt = batch(
      async (m) => {
        const [valley, passageEffect, sitter] = await Promise.all([
          landscape(m, returnFrame.texture, startView === 'bridge' ? 3 : undefined),
          passage(renderer, renderWorld),
          loadFigure(
            m,
            (event) => {
              if (preparation === attempt) modelProgress(event)
            },
            rig,
          ),
        ])
        valley.scene.add(sitter)
        valley.poseSitter = sitter.pose
        if (preparation === attempt) sculpture = 1
        return { valley, passageEffect }
      },
      (amount) => {
        if (preparation !== attempt) return
        scenery = Math.max(scenery, amount)
        progress()
      },
    )
      .then(async ({ valley, passageEffect }) => {
        await renderer.compileAsync(valley.scene, other)
        gate = passageEffect
        world = valley
      })
      .catch((error) => {
        preparation = null
        throw error
      })
    preparation = attempt
    return preparation
  }
  const returnFrame = new T.WebGLRenderTarget(1024, 1536, { colorSpace: T.SRGBColorSpace })
  const [hall] = await Promise.all([hallReady, direct && prepare()])

  const startPose = () => ({
    x: 0,
    z: innerWidth < 550 ? 2.32 : 2.26,
    y: lisa.y,
    yaw: 0,
    pitch: -0.046,
  })
  const spawn = painter
  let pose = startPose(),
    galleryStop = 0
  function setStop(i) {
    if (transition || inside || notes.panel.open) return
    if (opening) waiting(false)
    pause()
    galleryStop = i
    hallMusic(i === 2, true)
    const overview = { x: 0, y: lisa.y, z: 17.6, yaw: 0, pitch: 0.155 }
    const feast = {
      x: 0,
      y: lisa.y,
      z: innerWidth / innerHeight < 0.8 ? 2 : 7.4,
      yaw: Math.PI,
      pitch: 0.17,
    }
    pose = [startPose(), overview, feast][i]
    $('#gallery-view span').textContent = copy.change[i]
    setView(camera, pose)
  }
  $('#gallery-view').onclick = () => setStop((galleryStop + 1) % 3)
  function setView(cam, p, offset = 0) {
    cam.position.set(p.x, p.y + offset, p.z)
    cam.rotation.set(p.pitch, p.yaw, 0, 'YXZ')
    cam.updateMatrixWorld()
  }
  setView(camera, pose)
  setView(other, spawn)
  renderer.render(hall.scene, camera)
  const reverseCamera = new T.PerspectiveCamera(61, 2 / 3, 0.05, 80)
  reverseCamera.position.set(0, 1.65, 2.1)
  reverseCamera.lookAt(0, 5.2, 20)
  renderer.setRenderTarget(returnFrame)
  renderer.render(hall.scene, reverseCamera)
  renderer.setRenderTarget(null)
  $('#loading').classList.add('hide')
  setTimeout(() => {
    if ($('#loading').classList.contains('hide')) $('#loading').hidden = true
  }, 550)
  function waiting(value) {
    opening = value
    entry.toggleAttribute('data-opening', value)
    if (value) {
      entry.title = copy.cancel
      entry.setAttribute('aria-label', copy.cancel)
      progress()
    } else {
      entry.removeAttribute('title')
      entry.removeAttribute('aria-label')
      $('#enter span').textContent = copy.enter
    }
  }
  function go(enter) {
    if (transition || opening || notes.panel.open) return
    if (enter && !world) {
      pause()
      waiting(true)
      // A visitor can stay in the hall while the assets finish loading.
      // Keep one preparation in flight and never enter after cancellation.
      prepare().then(
        () => {
          if (!opening) return
          waiting(false)
          if (!entry.hidden && !notes.panel.open) go(true)
        },
        () => {
          if (!opening) return
          waiting(false)
          toast(copy.retryWorld)
        },
      )
      return
    }
    clearTimeout(turnTimer)
    if (enter) soundtrack.visit('terrace')
    else hallMusic(false, true)
    if (orbit) easel()
    pause()
    stroll = null
    if (enter) {
      rise = 0
      stand = false
    }
    transition = { enter, elapsed: 0, from: { ...pose } }
    resize()
    if (!enter) {
      other.fov = valleyFov(camera.aspect, pose.yaw)
      other.updateProjectionMatrix()
    }
    document.body.classList.add('transit')
    document.body.dataset.scene = 'passage'
  }
  function reset() {
    setStop(0)
  }
  function facingFrame() {
    return !orbit && pose.z > 20.7 && Math.abs(pose.x + 3) < 1.45 && Math.cos(pose.yaw) < -0.75
  }
  function contextAction() {
    if (transition || notes.panel.open) return
    if (opening) return waiting(false)
    if (inside) {
      if (facingFrame()) go(false)
      else if (!stand) startWalk()
      else if (near >= 0) notes.story(near)
      else toast(copy.inspect)
    } else if ($('#enter').hidden) reset()
    else go(true)
  }
  function startWalk() {
    if (stand || transition || !inside) return
    if (orbit) easel()
    stand = true
    stroll = { elapsed: 0, yaw: Math.atan2(Math.sin(pose.yaw), Math.cos(pose.yaw)), pitch: pose.pitch }
  }
  function easel() {
    orbit = null
    pause()
    stroll = null
    // Rejoin Leonardo's composition before the sitter moves again.
    sitterTime = 0
    pose = { ...painter }
    stand = false
    rise = 0
    resize()
    setView(camera, pose)
  }
  function toggleInspection() {
    if (!inside || stand || transition || notes.panel.open) return
    if (orbit) return easel()
    pause()
    orbit = inspection()
    orbit.frame(camera)
  }
  $('#painter').onclick = easel
  $('#orbit').onclick = toggleInspection
  $('#closer').onclick = () => orbit?.dolly(0.13)
  $('#farther').onclick = () => orbit?.dolly(-0.13)
  canvas.addEventListener(
    'wheel',
    (e) => {
      if (!orbit || transition || notes.panel.open || e.ctrlKey) return
      e.preventDefault()
      const delta = e.deltaY * (e.deltaMode === 1 ? 16 : e.deltaMode === 2 ? innerHeight : 1)
      orbit.dolly(clamp(-delta / 940, -0.22, 0.22))
    },
    { passive: false },
  )
  $('#explore').onclick = contextAction
  entry.onclick = () => (opening ? waiting(false) : go(true))
  $('#inspect').onclick = contextAction
  $('#exit').onclick = () => go(false)
  $('#locate').onclick = reset
  const full = $('#full')
  if (!document.fullscreenEnabled) full.hidden = true
  full.onclick = async () => {
    try {
      if (document.fullscreenElement) await document.exitFullscreen()
      else await document.documentElement.requestFullscreen()
    } catch {
      toast(copy.fullscreenError)
    }
  }
  document.addEventListener('fullscreenchange', () =>
    full.querySelector('use').setAttribute('href', document.fullscreenElement ? '#collapse' : '#expand'),
  )
  window.addEventListener('blur', pause)
  document.addEventListener('visibilitychange', pause)
  window.addEventListener('keyup', (e) => keys.delete(e.code))
  window.addEventListener('keydown', (e) => {
    if (e.ctrlKey || e.altKey || e.metaKey || transition || e.target === $('#language')) return
    if (notes.panel.open) {
      if (e.code === 'KeyB') notes.panel.close()
      return
    }
    if (e.key === 'Enter' && e.target.closest('button')) return
    if (e.code.startsWith('Arrow')) e.preventDefault()
    if (e.repeat) return
    keys.add(e.code)
    switch (e.code) {
      case 'KeyE':
      case 'Enter':
        contextAction()
        break
      case 'KeyM':
        $('#music').click()
        break
      case 'KeyO':
        toggleInspection()
        break
      case 'Escape':
      case 'KeyB':
        if (opening) waiting(false)
        else orbit ? easel() : inside ? go(false) : reset()
        break
      case 'KeyT':
        setStop((galleryStop + 1) % 3)
        break
      case 'KeyJ':
        notes.list()
        break
      case 'KeyH':
        notes.help()
        break
      case 'KeyF':
        full.click()
        break
    }
  })
  function span() {
    const [a, b] = fingers.values()
    return Math.max(1, a.distanceTo(b))
  }
  let tapped = false
  canvas.onpointerdown = (e) => {
    tapped = false
    if (transition || e.button !== 0) return
    if (orbit) {
      if (fingers.size >= 2) return
      canvas.setPointerCapture(e.pointerId)
      fingers.set(e.pointerId, new T.Vector2(e.clientX, e.clientY))
      return
    }
    if (drag) return
    stroll = null
    canvas.setPointerCapture(e.pointerId)
    drag = { id: e.pointerId, x: e.clientX, y: e.clientY, dist: 0 }
  }
  canvas.onpointermove = (e) => {
    if (orbit && fingers.has(e.pointerId)) {
      const last = fingers.get(e.pointerId)
      const dx = e.clientX - last.x,
        dy = e.clientY - last.y
      const scale = (2 * Math.PI) / Math.max(480, Math.min(1260, innerWidth * 1.14))
      const previous = fingers.size === 2 ? span() : null
      last.set(e.clientX, e.clientY)
      if (previous !== null) orbit.dolly(Math.log(span() / previous) * 0.73)
      else orbit.turn(-dx * scale, dy * scale * 0.62)
      return
    }
    if (drag?.id !== e.pointerId) return
    const dx = e.clientX - drag.x,
      dy = e.clientY - drag.y
    const factor = 2.7 / Math.max(600, Math.min(innerWidth, 1100))
    pose.yaw -= dx * factor
    pose.pitch = clamp(pose.pitch - dy * factor, -1.34, 1.34)
    drag.x = e.clientX
    drag.y = e.clientY
    drag.dist += Math.abs(dx) + Math.abs(dy)
  }
  canvas.onpointerup = (e) => {
    if (fingers.delete(e.pointerId) || drag?.id !== e.pointerId) return
    tapped = drag.dist < 6
    drag = null
  }
  // Touch generates a click after pointerup. Opening a note on pointerup
  // would send that same click to the new dialog or its backdrop.
  canvas.onclick = (e) => {
    if (!tapped || transition || notes.panel.open) return
    tapped = false
    const ray = new T.Raycaster()
    ray.setFromCamera(
      new T.Vector2((2 * e.clientX) / innerWidth - 1, 1 - (2 * e.clientY) / innerHeight),
      camera,
    )
    if (inside) {
      if (stand && world.splash(ray.ray)) return
      if (near >= 0) notes.story(near)
      return
    }
    const hit = ray.ray.intersectPlane(new T.Plane(new T.Vector3(0, 0, 1), -0.16), new T.Vector3())
    if (
      hit &&
      pose.z > 0 &&
      Math.abs(hit.x) < 0.39 &&
      Math.abs(hit.y - lisa.y) < 0.52 &&
      !$('#enter').hidden
    )
      go(true)
  }
  canvas.onpointercancel = canvas.onlostpointercapture = (e) => {
    fingers.delete(e.pointerId)
    if (drag?.id === e.pointerId) drag = null
  }
  const pad = $('#joystick')
  pad.onpointerdown = (e) => {
    if (transition) return
    pad.setPointerCapture(e.pointerId)
    stick = e.pointerId
    pad.onpointermove(e)
  }
  pad.onpointermove = (e) => {
    if (e.pointerId !== stick) return
    const r = pad.getBoundingClientRect()
    joy
      .set((e.clientX - r.left - r.width / 2) / 28, (e.clientY - r.top - r.height / 2) / 28)
      .clampLength(0, 1)
    pad.firstElementChild.style.transform = 'translate(' + joy.x * 23 + 'px,' + joy.y * 23 + 'px)'
  }
  pad.onpointerup = pad.onpointercancel = () => {
    stick = null
    joy.set(0, 0)
    pad.firstElementChild.style.transform = ''
  }

  const held = (...codes) => (codes.some((key) => keys.has(key)) ? 1 : 0)
  function allowed(x, z) {
    if (!inside) return inRoom(x, z)
    if (!inValley(x, z)) return false
    if ((x - chair.x) ** 2 + (z - chair.z - 0.13) ** 2 < 0.76 ** 2) return false
    if (Math.abs(ground(x, z) - ground(pose.x, pose.z)) > 0.32) return false
    if ((x + 5.8) ** 2 + (z - 16.9) ** 2 < 0.23 || (x - 15.5) ** 2 + (z + 9) ** 2 < 0.49) return false
    return !world.trunks.some((t) => (x - t.x) ** 2 + (z - t.z) ** 2 < t.r * t.r)
  }
  function move(dt) {
    const french = document.documentElement.lang === 'fr'
    const f = held('KeyW', 'ArrowUp', french && 'KeyZ') - held('KeyS', 'ArrowDown') - joy.y
    const r = held('KeyD', 'ArrowRight') - held('KeyA', 'ArrowLeft', french && 'KeyQ') + joy.x
    if (orbit) {
      orbit.turn(r * dt * 1.45, 0)
      orbit.dolly((f + held('Equal', 'NumpadAdd') - held('Minus', 'NumpadSubtract')) * dt * 0.65)
      orbit.frame(camera)
      return
    }
    const len = Math.hypot(f, r)
    if (inside && len > 0.03) {
      stand = true
      stroll = null
    }
    if (inside && rise < 1) {
      if (stand) rise = Math.min(1, rise + dt / 0.85)
      const fov = valleyFov(camera.aspect, pose.yaw)
      if (fov !== camera.fov) {
        camera.fov = fov
        camera.updateProjectionMatrix()
      }
    }
    if (stroll) {
      const t = clamp((stroll.elapsed += dt) / 2.7, 0, 1)
      pose.x = chair.x - 1.23 * smooth(0, 0.44, t) + 0.36 * smooth(0.74, 1, t)
      pose.z = painter.z - 3.3 * smooth(0.21, 1, t)
      pose.yaw = lerp(stroll.yaw, -0.3, smooth(0, 0.44, t)) + 0.17 * smooth(0.55, 1, t)
      pose.pitch = lerp(stroll.pitch, -0.25, smooth(0, 0.55, t)) + 0.12 * smooth(0.55, 1, t)
      if (t === 1) stroll = null
    }
    if (len > 0.03) {
      const speed = held('ShiftLeft', 'ShiftRight') ? 5.9 : 3.18
      const dist = (dt * speed) / Math.max(1, len)
      const c = Math.cos(pose.yaw),
        s = Math.sin(pose.yaw)
      let dx = (r * c - f * s) * dist
      const dz = (-f * c - r * s) * dist
      // Glide around the sitter when walking straight out of the easel.
      if (
        inside &&
        dz < 0 &&
        Math.abs(dx) < 0.1 * Math.abs(dz) &&
        pose.z > chair.z + 0.4 &&
        pose.z <= painter.z + 0.01 &&
        Math.abs(pose.x - chair.x) < 1.12
      ) {
        dx = (pose.x > chair.x ? -1 : 1) * dz * 1.55
      }
      const steps = Math.max(1, Math.ceil(Math.hypot(dx, dz) / 0.07))
      const prev = { ...pose }
      for (let i = 0; i < steps; i++) {
        if (allowed(pose.x + dx / steps, pose.z)) pose.x += dx / steps
        if (allowed(pose.x, pose.z + dz / steps)) pose.z += dz / steps
      }
      const moved = Math.hypot(prev.x - pose.x, prev.z - pose.z)
      if (
        moved < 0.001 &&
        inside &&
        Math.hypot(pose.x - 2, pose.z - 3) > 31.8 &&
        !$('#toast').classList.contains('visible')
      )
        toast(copy.edge)
      walking += moved * 3.5
      if (!inside && pose.z < 1.47 && pose.z > 0 && Math.abs(pose.x) < 0.52 && c > 0.72 && dz < 0)
        go(true)
      if (inside && pose.z > 21.26 && Math.abs(pose.x + 3) < 0.97 && c < -0.6 && dz > 0) go(false)
    }
    pose.y = lerp(
      pose.y,
      inside ? world.height(pose.x, pose.z) + lerp(1.045, 1.62, smooth(0, 1, rise)) : lisa.y,
      1 - Math.exp(-dt * 19),
    )
    setView(camera, pose, len > 0.03 ? Math.sin(walking) * 0.019 : 0)
  }
  function text(selector, value) {
    const el = $(selector)
    if (el.textContent !== value) el.textContent = value
  }
  // Separate thresholds keep the cue stable when pausing at the steps.
  let downriver = false
  function labels() {
    document.body.classList.toggle('seated', inside && !stand)
    document.body.classList.toggle('orbiting', Boolean(orbit))
    $('#orbit').hidden = !inside || stand || Boolean(orbit)
    $('#lens').hidden = !orbit
    if (inside) {
      const river = stand && pose.z < (downriver ? 14 : 12)
      if (downriver !== river) {
        downriver = river
        soundtrack.visit(river ? 'river' : 'terrace')
      }
      const returning = facingFrame()
      $('#explore').hidden = stand && !returning
      const action = returning ? copy.return : copy.walk
      if ($('#explore span').textContent !== action) $('#explore span').textContent = action
      $('#painter').hidden = !stand && !orbit
      text('#eyebrow', copy.inside)
      text('#subtitle', orbit ? copy.orbitHint : copy.portrait)
      $('#markers').hidden = rise < 1
      const name = orbit
        ? copy.orbit
        : !stand
          ? copy.painter
          : pose.z > 14 && Math.abs(pose.x + 3) < 8
            ? copy.places[0]
            : Math.abs(pose.z) < 3 && Math.abs(pose.x - 5) < 10
              ? copy.places[1]
              : copy.places[2]
      if ($('#title').textContent !== name) $('#title').textContent = name
      near = -1
      const v = new T.Vector3()
      stops.forEach((s, i) => {
        const d = Math.hypot(s.x - pose.x, s.z - pose.z)
        if (d < 3.15 && stand && !stroll) near = i
        const y = ground(s.x, s.z) + [2.1, 1.85, 1.6][i]
        v.set(s.x, y, s.z).project(camera)
        const el = markers[i]
        el.hidden = v.z >= 1 || v.z < 0 || Math.abs(v.x) > 0.95 || Math.abs(v.y) > 0.72 || d < 1.7
        el.classList.toggle('read', notes.read.has(i))
        if (!el.hidden) el.style.cssText = 'left:' + (v.x + 1) * 50 + '%;top:' + (1 - v.y) * 50 + '%'
      })
      $('#inspect').hidden = near < 0 || returning
      if (near >= 0)
        text(
          '#inspect span',
          (notes.read.has(near) ? copy.reread : copy.reading) + ' · ' + copy.labels[near],
        )
    } else {
      const overview = pose.z > 9 && Math.cos(pose.yaw) > 0.55
      const toward = pose.z > 0 && Math.abs(pose.x) < 5.5 && Math.cos(pose.yaw) > 0.4
      const canEnter = toward && pose.z < 5.6 && Math.abs(pose.x) < 2.4 && Math.abs(pose.pitch) < 0.72
      const opposite = pose.z > 0 && Math.cos(pose.yaw) < -0.6
      hallMusic(opposite)
      const label = opposite ? 2 : toward && !overview ? 0 : 1
      text('#eyebrow', copy.museum)
      text('#title', copy.art[label])
      text('#subtitle', copy.credits[label])
      text('#gallery-view span', copy.change[galleryStop])
      if (opening && (!canEnter || notes.panel.open)) waiting(false)
      entry.hidden = !canEnter
      $('#locate').hidden = canEnter || galleryStop === 2
    }
  }
  function arrive(toWorld) {
    clearTimeout(toastTimer)
    $('#toast').classList.remove('visible')
    inside = toWorld
    transition = null
    pose = inside ? { ...spawn } : startPose()
    resize()
    setView(camera, pose)
    document.body.classList.toggle('valley', inside)
    document.body.dataset.scene = inside ? 'valley' : 'gallery'
    document.body.classList.remove('transit')
    $('#markers').hidden = true
    $('#explore').hidden = $('#painter').hidden = true
    $('#exit').hidden = !inside
    $('#gallery-view').hidden = inside
    if (!inside) setStop(0)
    $('#enter').hidden = inside
    $('#locate').hidden = $('#inspect').hidden = true
    labels()
    gate.release()
    if (!inside) {
      renderWorld.release()
      stand = false
      rise = 0
    }
  }
  function crossing(dt) {
    const { enter, from } = transition
    transition.elapsed += dt
    const t = clamp(transition.elapsed / 2.18, 0, 1)
    const a = enter ? t : 1 - t
    const origin = enter ? from : startPose()
    const align = smooth(0, 0.37, a),
      travel = smooth(0.06, 0.55, a)
    const endZ =
      lisa.z +
      0.048 +
      (lisa.height / (2 * Math.tan(T.MathUtils.degToRad(camera.fov * 0.5)))) *
        Math.max(1, lisa.width / lisa.height / camera.aspect)
    const hallPose = {
      x: origin.x * (1 - align),
      z: lerp(origin.z, endZ, travel),
      y: lerp(origin.y, lisa.y, align),
      pitch: origin.pitch * (1 - align),
      yaw: Math.atan2(Math.sin(origin.yaw), Math.cos(origin.yaw)) * (1 - align),
    }
    setView(camera, hallPose)
    const dest = enter ? spawn : from
    setView(other, dest)
    if (enter) {
      const zoom = (hallPose.z - lisa.z - 0.048) / (endZ - lisa.z - 0.048)
      other.fov = T.MathUtils.radToDeg(
        2 * Math.atan(Math.tan(T.MathUtils.degToRad(portraitFov(other.aspect) * 0.5)) * zoom),
      )
      other.updateProjectionMatrix()
    }
    if (a < 0.36) renderer.render(hall.scene, camera)
    else if (a > 0.94) renderWorld(world.scene, other)
    else gate.render(hall.scene, world.scene, camera, other, smooth(0.36, 0.94, a))
    if (t >= 1) arrive(enter)
  }
  if (direct) {
    soundtrack.visit('terrace')
    arrive(true)
    if (study) {
      pose = study
      stand = true
      rise = 1
      resize()
      setView(camera, pose)
      labels()
    } else if (startView === 'orbit') {
      orbit = inspection({ closeUp: true })
      const degrees = Number(params.get('angle'))
      if (Number.isFinite(degrees)) orbit.turn(T.MathUtils.degToRad(degrees % 360), 0)
      orbit.frame(camera)
      labels()
    }
  } else document.body.dataset.scene = 'gallery'
  localize(() => {
    soundtrack.label()
    if (opening) waiting(true)
    pause()
    labels()
  })
  // Time belongs to the visible scene. Loading, hidden tabs and reading a
  // note must not skip the beginning of a flight or advance a fading ripple.
  let last = performance.now(),
    valleyTime = 0,
    hallTime = 0
  document.addEventListener('visibilitychange', () => {
    last = performance.now()
  })
  function frame(ms) {
    const dt = clamp((ms - last) / 1000, 0, 0.085)
    last = ms
    if (document.hidden) return
    const motion = notes.animated()
    const elapsed = motion && !notes.panel.open ? dt : 0
    if (inside || transition) {
      if (!inside || !notes.sitterMoves()) sitterTime = 0
      else if (!transition && !notes.panel.open) sitterTime += dt
      world.poseSitter(sitterTime)
      if (inside) valleyTime += elapsed
      world.tick(valleyTime, pose, motion)
    }
    if (!inside || transition) hall.tick((hallTime += elapsed))
    if (transition) crossing(dt)
    else {
      if (!notes.panel.open) move(dt)
      labels()
      if (inside) renderWorld(world.scene, camera)
      else renderer.render(hall.scene, camera)
    }
  }
  canvas.addEventListener('webglcontextlost', (e) => {
    e.preventDefault()
    fail('WebGL context lost')
  })
  renderer.setAnimationLoop(frame)
}
start().catch(fail)
