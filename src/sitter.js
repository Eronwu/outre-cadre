import * as T from 'three'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
import { asset } from './assets.js'
import { shadowMap } from './build.js'
import { terrace } from './space.js'

// The two Blender scenes use the same real-world units, camera and seat.
export const painter = { x: -3, z: 20.95, y: 6.445, yaw: 0, pitch: 0 }
export const chair = { x: -3, z: 19.32 }
const height = 0.943,
  width = (height * 960) / 1431,
  distance = painter.z - chair.z
export const portraitFov = (aspect) =>
  (2 * Math.atan((Math.max(height, width / aspect) * 0.5) / distance) * 180) / Math.PI

// Continue the last painted row into the newly modelled folds at the knees.
// These bounds match the final front ring in the two Blender studies.
function skirt(m, front, reverse, original) {
  const cloth = m.flat(0xe9d7c5, { map: reverse, side: T.DoubleSide })
  const limits = original
    ? new T.Vector3(28 / 960, 924 / 960, 1430 / 1431)
    : new T.Vector3(13.16 / 1024, 1014 / 1024, 1534 / 1536)
  cloth.onBeforeCompile = (shader) => {
    shader.uniforms.lap = { value: front }
    shader.uniforms.trim = { value: limits }
    shader.fragmentShader =
      'uniform sampler2D lap;uniform vec3 trim;\n' +
      shader.fragmentShader.replace(
        '#include <map_fragment>',
        `
        #include <map_fragment>
        float ring = (vMapUv.x - 0.06) / 0.88 * (124.0/92.0);
        float lower = clamp((vMapUv.y - 0.731) / 0.257, 0., 1.);
        float col = mix(trim.x,trim.y, 0.5-0.5*cos(3.14159265*ring));
        vec3 fabric = texture2D(lap, vec2(col,trim.z-lower*0.22), 1.4).rgb;
        float edge = 1.0-smoothstep(0.0, 0.16, lower);
        float pleat = 0.61 + 0.23*cos(18.0*ring*3.14159265+lower*0.78);
        diffuseColor.rgb = mix(diffuseColor.rgb*pleat, fabric, edge*(1.0-step(1.001,ring)));
      `,
      )
  }
  return cloth
}

export async function loadFigure(m, original) {
  const model = original ? 'portrait' : 'caterina'
  const response = await fetch(asset('/world/' + model + '.glb'))
  if (!response.ok) throw new Error(model + ' ' + response.status)
  const { scene: group } = await new GLTFLoader().parseAsync(await response.arrayBuffer(), '')
  group.position.set(chair.x, terrace.level, chair.z)
  // A separate sampler preserves the gallery panel's UV orientation.
  const front = original ? m.texture('/art/lisa.webp').clone() : m.texture('/world/caterina.webp')
  const reverse = m.texture(original ? '/world/reverse.webp' : '/world/caterina-rear.webp')
  for (const tex of [front, reverse]) {
    tex.flipY = false
    tex.wrapS = tex.wrapT = T.ClampToEdgeWrapping
    tex.needsUpdate = true
  }
  const face = m.flat(original ? 0xffffff : 0xfff9ef, { map: front, side: T.DoubleSide })
  const back = m.flat(0xfff2db, { map: reverse, side: T.DoubleSide })
  const folds = skirt(m, front, reverse, original)
  const materials = {
    Panel_Front: face,
    Panel_Reverse: back,
    Panel_Velvet: folds,
    Caterina_FirstLight: face,
    Caterina_Veil: back,
    Caterina_Velvet: folds,
  }
  group.traverse((node) => {
    if (!node.isMesh) return
    const material = materials[node.material.name]
    if (material) node.material = material
    node.castShadow = true
    node.receiveShadow = true
  })
  const shadow = new T.Mesh(
    new T.PlaneGeometry(1.62, 1.84),
    m.flat(0xffffff, { map: shadowMap(), transparent: true, depthWrite: false }),
  )
  shadow.position.set(0, 0.01, 0.1)
  shadow.rotation.x = -Math.PI / 2
  group.add(shadow)
  return group
}
