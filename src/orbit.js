import { clamp, terrace } from './space.js'
import { chair, painter } from './sitter.js'

// Inspection moves only the camera. Opening the close-up preserves the
// viewpoint at the easel, including the relative sizes of the two eyes.
// The in-game button starts partway round so the relief is immediately visible.
export function inspection({ closeUp = false } = {}) {
  let angle = closeUp ? 0 : 0.57
  let elevation = closeUp ? 0 : 0.1
  let zoom = closeUp ? 0.86 : 0.54
  function turn(horizontal, vertical) {
    angle += horizontal
    elevation = clamp(elevation + vertical, -0.165, 1.06)
  }
  function dolly(amount) {
    zoom = clamp(zoom + amount, 0, 1)
  }
  function frame(camera) {
    // Move towards the chair for the full-figure study. Close studies
    // use a longer lens so the nose never looms over the jaw.
    const approach = clamp(zoom / 0.68, 0, 1)
    const x = chair.x - 0.019 * approach
    const y = terrace.level + 1.275 - 0.52 * (1 - zoom) ** 2.18
    const z = chair.z + 0.15 - 0.097 * approach
    const distance = painter.z - z + 1.2 * (1 - approach) ** 2
    const span = 1.75 * 0.15 ** zoom * Math.max(1, 0.792 / camera.aspect)
    const ca = Math.cos(angle),
      sa = Math.sin(angle)
    const ce = Math.cos(elevation),
      se = Math.sin(elevation)
    // Off-axis frustum, equivalent to cropping a larger photograph.
    // Continuously recenter the lens when turning away from the easel.
    const weight = Math.max(0, ca) ** 4 * approach
    const right = (painter.x - x) * weight
    const up = (painter.y - y) * weight
    const flat = distance * ce - up * se
    camera.position.set(
      x + flat * sa + right * ca,
      y + distance * se + up * ce,
      z + flat * ca - right * sa,
    )
    camera.rotation.set(-elevation, angle, 0, 'YXZ')
    camera.fov = (360 / Math.PI) * Math.atan(span / (2 * distance))
    camera.updateProjectionMatrix()
    const m = camera.projectionMatrix.elements
    m[8] = (-m[0] * right) / distance
    m[9] = (-m[5] * up) / distance
    camera.projectionMatrixInverse.copy(camera.projectionMatrix).invert()
    camera.updateMatrixWorld()
  }
  return { turn, dolly, frame }
}
