import { Euler, MathUtils, Matrix4 } from 'three'

// Seconds in the painting, measured only while the visitor is present.
// The eyes pick a point, then settle as the head follows. Each phrase
// has its own attack, pause, release, direction and change of expression.
export const duration = 52
const looks = [
  // start, arrive, leave, rest, yaw, nod, tilt (degrees), smile
  [2.13, 3.86, 4.85, 7.07, 3.4, -0.61, 0.55, 0.82],
  [8.87, 10.19, 10.8, 12.65, -1.45, 1.08, -0.23, -0.28],
  [14.22, 16.35, 17.91, 20.17, -3.76, -0.44, -0.86, 0.42],
  [22.84, 24.04, 24.55, 26.39, 1.57, 0.48, -0.51, 0.17],
  [28.64, 30.49, 32.62, 35.24, 3.03, 0.32, 0.73, 0.95],
  [37.26, 38.61, 39.26, 40.88, 0.43, -0.86, 0.52, 0.32],
  [43.64, 45.6, 47.03, 49.09, -2.8, 0.85, 0.29, -0.32],
]
const blinks = [
  // beginning of closure, individual time scale
  [1.61, 1],
  [5.49, 0.91],
  [8.81, 1.09],
  [12.26, 0.87],
  [12.66, 0.8],
  [18.27, 1.11],
  [21.42, 0.91],
  [26.31, 1.02],
  [30.57, 0.96],
  [35.08, 1.15],
  [38.81, 0.88],
  [43.61, 1.01],
  [47.94, 0.96],
  [50.88, 1.05],
]

const ease = (v, a, b) => MathUtils.smootherstep(v, a, b)
function phrase(t, a, b, c, d) {
  return ease(t, a, b) * (1 - ease(t, c, d))
}

function direction(t) {
  let yaw = 0,
    pitch = 0,
    roll = 0
  for (const [a, b, c, d, turn, nod, tilt] of looks) {
    yaw += turn * phrase(t, a, b, c, d)
    pitch += nod * phrase(t - 0.13, a, b, c, d)
    roll += tilt * phrase(t - 0.28, a, b, c, d)
  }
  return { yaw, pitch, roll }
}

export function gesture(seconds) {
  const t = seconds % duration
  let blink = 0,
    smile = 0,
    gaze = 0,
    elevation = 0
  for (const [start, speed] of blinks) {
    const u = (t - start) / speed
    if (u >= 0 && u < 0.31) blink = phrase(u, 0, 0.094, 0.126, 0.31)
  }
  const head = direction(t)
  for (const [a, b, c, d, turn, nod, , warmth] of looks) {
    const attention = phrase(t, a - 0.23, a - 0.06, c - 0.08, c + 0.15)
    gaze += 1.47 * turn * attention
    elevation -= 1.93 * nod * attention
    smile += warmth * phrase(t, a + 0.26, b + 0.52, c + 0.69, d + 0.54)
  }
  gaze += 1.41 * phrase(t, 7.68, 7.82, 8.2, 8.36) - 2.54 * phrase(t, 20.84, 21, 21.52, 21.65)
  elevation -= 2.27 * phrase(t, 12.07, 12.22, 12.91, 13.13)
  elevation += 1.53 * phrase(t, 33.42, 33.61, 34.12, 34.35)
  // Partial counter-rotation keeps a glance from becoming a stare.
  const x = (gaze - head.yaw * 0.76) / 7
  const y = (elevation + head.pitch * 0.63 - blink * 0.72) / 4
  const morphs = {
    Blink: blink,
    LidArc: 4 * blink * (1 - blink),
    Smile: smile,
    LookLeft: Math.max(0, -x),
    LookRight: Math.max(0, x),
    LookDown: Math.max(0, -y),
    LookUp: Math.max(0, y),
  }
  // Slow changes of weight at the waist. The forearms stay on the chair.
  const lean =
    0.64 * phrase(t, 1.91, 5.09, 7.42, 11.35) -
    0.92 * phrase(t, 13.58, 16.72, 20.14, 24.83) +
    0.94 * phrase(t, 27.68, 31.16, 33.81, 36.92) -
    0.46 * phrase(t, 42.69, 45.29, 46.84, 50.79)
  const phase = 1.39 * t + 0.41 * Math.sin(t * 0.61) - 0.8
  const breath =
    phrase(t, 0.6, 2.27, 49.56, duration) * (0.87 * Math.sin(phase) + 0.13 * Math.sin(2 * phase + 0.2))
  return { head, lag: direction(t - 0.156), lean, breath, morphs }
}

// Heights in the Blender bind pose (metres, Y up in glTF). The same
// weight ramps are used by the armature in the editable Blender file.
export const ramps = {
  torso: [0.882, 1.071],
  neck: [1.074, 1.168],
  roots: [1.112, 1.192],
  tips: [1.024, 1.136],
}
export const skinning = `
  uniform mat4 torsoPose, headPose, lockPose;
  mat4 posture(float h, float hair) {
    float body = smoothstep(${ramps.torso},h);
    float skull = mix(smoothstep(${ramps.neck},h),smoothstep(${ramps.roots},h),hair);
    float lock = (1.-skull)*smoothstep(${ramps.tips},h)*hair;
    return mat4(1.) + body*(torsoPose-mat4(1.))
      + skull*(headPose-torsoPose) + lock*(lockPose-torsoPose);
  }`

export function createPose() {
  const torso = new Matrix4(),
    head = new Matrix4(),
    locks = new Matrix4()
  const angles = new Euler(0, 0, 0, 'YXZ')
  const rad = MathUtils.degToRad
  function rotate(m, x, y, z, pitch, yaw, roll) {
    m.makeRotationFromEuler(angles.set(rad(pitch), rad(yaw), rad(roll)))
    const e = m.elements
    m.setPosition(
      x - e[0] * x - e[4] * y - e[8] * z,
      y - e[1] * x - e[5] * y - e[9] * z,
      z - e[2] * x - e[6] * y - e[10] * z,
    )
  }
  function update(t) {
    const g = gesture(t)
    const { lean, breath } = g
    rotate(torso, 0, 0.865, 0, -0.32 * breath + 0.21 * lean, 0.72 * lean, -0.72 * lean)
    torso.elements[13] += 0.00165 * breath
    for (const [m, angle, gain] of [
      [head, g.head, 1],
      [locks, g.lag, 0.49],
    ]) {
      rotate(
        m,
        -0.014,
        1.183,
        0.026,
        gain * (angle.pitch + 0.17 * breath),
        gain * angle.yaw,
        gain * angle.roll,
      )
      m.premultiply(torso)
    }
    return g.morphs
  }
  return {
    uniforms: { torsoPose: { value: torso }, headPose: { value: head }, lockPose: { value: locks } },
    update,
  }
}
