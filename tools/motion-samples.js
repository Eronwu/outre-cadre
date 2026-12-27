// Sample exactly the poses the visitor sees. Only the Blender build needs
// the baked frames. Pages computes them from the choreography at runtime.
import { createPose, duration, ramps } from '../src/gesture.js'

const rig = createPose()
const fps = 30
const frames = []
for (let i = 0; i <= fps * duration; i++) {
  const morphs = rig.update(i / fps)
  const pose = Object.values(rig.uniforms).map(({ value }) => value.toArray())
  frames.push({ morphs, pose })
}
process.stdout.write(JSON.stringify({ fps, ramps, frames }))
