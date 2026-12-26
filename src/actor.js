import * as T from 'three'
import { materials } from './build.js'
import { loadFigure } from './sitter.js'
import { smooth } from './space.js'
import poses from './poses.json'

// The public-domain panel has its own static reconstruction. Only this
// independently painted, rigged fictional character receives motion.
export function samplePose(seconds) {
  const duration = poses.at(-1)[0]
  const now = seconds % duration
  const b = poses.findIndex((key) => key[0] > now)
  const prev = poses[b - 1],
    next = poses[b]
  const u = smooth(prev[0], next[0], now)
  return prev.slice(1).map((v, i) => v + (next[i + 1] - v) * u)
}

export async function actor() {
  const manager = new T.LoadingManager()
  const ready = new Promise((resolve, reject) => {
    manager.onLoad = resolve
    manager.onError = () => reject(new Error('Missing fictional sitter texture'))
  })
  const [group] = await Promise.all([loadFigure(materials(manager), false), ready])
  const face = []
  group.traverse((node) => {
    if (node.morphTargetDictionary?.Smile !== undefined) face.push(node)
  })
  const bones = ['Spine', 'Neck', 'Head'].map((name) => group.getObjectByName(name))
  const [spine, neck, head] = bones
  if (bones.some((bone) => !bone?.isBone) || !face.length) throw new Error('Incomplete sitter rig')
  let elapsed = 0
  function tick(dt) {
    elapsed += dt
    const [yaw, nod, tilt, smile, attention] = samplePose(elapsed)
    spine.rotation.x = 0.005 * Math.sin(elapsed * Math.PI * 0.4)
    function pose(bone, fraction) {
      const f = (fraction * Math.PI) / 180
      bone.rotation.set(nod * f, yaw * f, tilt * f, 'YXZ')
    }
    pose(neck, 0.32)
    pose(head, 0.68)
    for (const mesh of face) {
      const morph = mesh.morphTargetDictionary
      mesh.morphTargetInfluences[morph.Smile] = smile
      mesh.morphTargetInfluences[morph.Attention] = attention
    }
  }
  tick(0)
  return { group, tick }
}
