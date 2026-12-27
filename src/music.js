import { asset } from './assets.js'
import { t } from './locale.js'

// One score per destination. The gallery remains silent until the visitor
// opts in. A remembered preference still waits for a browser gesture.
const scores = {
  gallery: { path: '/music/gallery.mp3', duration: 44, padded: 44.064 },
  cana: { path: '/music/cana.mp3', duration: 32.727, padded: 32.796 },
  valley: { path: '/music/valley.mp3', duration: 68, padded: 68.04 },
}
const preference = 'outrecadre:music'
export function music(button, toast) {
  let context,
    voice,
    enabled = false,
    scene = 'gallery',
    version = 0
  const voices = new Set()
  const clips = new Map()
  try {
    enabled = localStorage.getItem(preference) === 'on'
  } catch {}

  function label() {
    button.setAttribute('aria-pressed', String(enabled))
    button.setAttribute('aria-label', t.music)
    button.title = (enabled ? t.mute : t.play) + ' (M)'
  }
  function fadeOut(track, seconds) {
    const { player, level } = track
    const now = context.currentTime
    if (level.gain.cancelAndHoldAtTime) level.gain.cancelAndHoldAtTime(now)
    else level.gain.cancelScheduledValues(now)
    level.gain.setTargetAtTime(0, now, seconds / 5)
    player.stop(now + seconds)
  }
  function stop() {
    version++
    button.removeAttribute('aria-busy')
    for (const track of voices) fadeOut(track, 0.14)
    voice = null
  }
  function clip(path) {
    if (!clips.has(path)) {
      const pending = fetch(asset(path))
        .then((response) => {
          if (!response.ok) throw new Error('Missing score')
          return response.arrayBuffer()
        })
        .then((bytes) => context.decodeAudioData(bytes))
        .catch((error) => {
          clips.delete(path)
          throw error
        })
      clips.set(path, pending)
    }
    return clips.get(path)
  }
  async function play() {
    const request = ++version
    const { path, duration, padded } = scores[scene]
    if (!enabled || !path || voice?.path === path) {
      button.removeAttribute('aria-busy')
      return
    }
    button.setAttribute('aria-busy', 'true')
    try {
      context ??= new AudioContext()
      const [buffer] = await Promise.all([clip(path), document.hidden || context.resume()])
      if (request !== version) return
      // Keep the current music until the incoming track has decoded.
      // Never play a stale request if the visitor has already turned back.
      const player = context.createBufferSource()
      const level = context.createGain()
      const next = { player, level, path }
      player.buffer = buffer
      player.loop = true
      // Some decoders retain the MP3 frame padding. These three encodes
      // have 576 leading samples at 32 kHz when decoded in WebKit. Leave
      // gapless decoders alone, even after resampling to the device rate.
      if (Math.abs(buffer.duration - padded) < 2 / buffer.sampleRate) {
        player.loopStart = 576 / 32000
        player.loopEnd = player.loopStart + duration
      } else {
        player.loopEnd = buffer.duration
      }
      player.connect(level).connect(context.destination)
      player.onended = () => {
        voices.delete(next)
        player.disconnect()
        level.disconnect()
      }
      level.gain.value = 0
      level.gain.setTargetAtTime(0.59, context.currentTime, 0.34)
      player.start(0, player.loopStart)
      if (voice) fadeOut(voice, 1.7)
      voice = next
      voices.add(voice)
    } catch {
      if (request !== version) return
      stop()
      enabled = false
      label()
      toast(t.noMusic)
    } finally {
      if (request === version) button.removeAttribute('aria-busy')
    }
  }
  button.onclick = () => {
    enabled = !enabled
    try {
      localStorage.setItem(preference, enabled ? 'on' : 'off')
    } catch {}
    label()
    if (enabled) play()
    else stop()
  }
  function resume(e) {
    if (!enabled || document.hidden || button.contains(e.target) || e.code === 'KeyM') return
    if (!context) play()
    else if (context.state === 'suspended') context.resume().catch(() => {})
  }
  window.addEventListener('pointerup', resume, true)
  window.addEventListener('click', resume, true)
  window.addEventListener('keydown', resume, true)
  document.addEventListener('visibilitychange', () => {
    if (!context) return
    if (document.hidden) context.suspend().catch(() => {})
    else if (enabled) context.resume().catch(() => {})
  })
  return {
    label,
    visit(destination) {
      if (scene === destination) return
      scene = destination
      if (!enabled || !context) return
      play()
    },
  }
}
