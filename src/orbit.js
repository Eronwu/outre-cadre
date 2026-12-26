import { clamp, terrace } from './space.js'
import { chair } from './sitter.js'

// Inspection moves only the camera. The sitter keeps her position in the
// playable world. The focus rises from the chair to eye level as we approach.
export function inspection({ closeUp = false } = {}) {
  // The direct link starts near the easel axis. Entering from the easel
  // opens at an angle so the change in depth is immediately visible.
  let angle = closeUp ? 0.115 : 0.57
  let elevation = closeUp ? 0.015 : 0.1
  let zoom = closeUp ? 0.86 : 0.54
  function turn(horizontal, vertical) {
    angle += horizontal
    elevation = clamp(elevation + vertical, -0.165, 1.06)
  }
  function dolly(amount) {
    zoom = clamp(zoom + amount, 0, 1)
  }
  function frame(camera) {
    const radius = 2.68 * Math.pow(0.247, zoom)
    const x = chair.x - 0.022 * zoom
    const z = chair.z + 0.149 - 0.084 * zoom
    const y = terrace.level + 1.292 - 0.537 * (1 - zoom) ** 1.59
    const flat = radius * Math.cos(elevation)
    camera.position.set(
      x + flat * Math.sin(angle),
      y + radius * Math.sin(elevation),
      z + flat * Math.cos(angle),
    )
    camera.lookAt(x, y, z)
    const fov = (360 / Math.PI) * Math.atan(0.327 * Math.max(1, 0.65 / camera.aspect))
    if (camera.fov !== fov) {
      camera.fov = fov
      camera.updateProjectionMatrix()
    }
    camera.updateMatrixWorld()
  }
  return { turn, dolly, frame }
}
