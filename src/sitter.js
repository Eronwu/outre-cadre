import * as T from 'three'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js'
import { asset } from './assets.js'
import { shadowMap } from './build.js'
import { terrace } from './space.js'

// The Blender camera and chair positions are measured in metres.
export const painter = { x: -3, z: 20.95, y: 6.445, yaw: 0, pitch: 0 }
export const chair = { x: -3, z: 19.32 }
const height = 0.943,
  width = (height * 960) / 1431,
  distance = painter.z - chair.z
export const portraitFov = (aspect) =>
  (2 * Math.atan((Math.max(height, width / aspect) * 0.5) / distance) * 180) / Math.PI

// All pigments are linear vertex colours. The surface itself, including
// the iris and the crescent of the eyelid, supplies the shading normals.
function portraitMaterial(name, fibres) {
  return new T.ShaderMaterial({
    name,
    transparent: name === 'Voile',
    depthWrite: name !== 'Voile',
    side: name === 'Voile' ? T.DoubleSide : T.FrontSide,
    vertexColors: true,
    defines: {
      BUNDLES: +fibres,
      VEIL: +(name === 'Voile'),
      FLESH: +(name === 'Carnation'),
      EYE: +(name === 'Iris' || name === 'Sclera'),
      HAIR: +(name === 'Chevelure'),
      SATIN: +(name === 'Brocart' || name === 'Damas'),
      THREAD: +(name === 'Galon'),
    },
    vertexShader: `
      varying vec3 pigment, norm, eye, local;
      #if BUNDLES == 1
        attribute float _fibre;
        varying float arc;
      #endif
      void main() {
        #if BUNDLES == 1
          arc = _fibre;
        #endif
        pigment=color.rgb;
        norm=mat3(modelMatrix)*normal;
        local=position;
        vec4 point=modelMatrix*vec4(position,1.);
        eye=cameraPosition-point.xyz;
        gl_Position=projectionMatrix*viewMatrix*point;
      }`,
    fragmentShader: `
      varying vec3 pigment, norm, eye, local;
      #if BUNDLES == 1
        varying float arc;
      #endif
      float hash3(vec3 p){
        vec3 q=fract(p*.1031);
        q+=dot(q,q.zxy+33.33);
        return fract((q.x+q.y)*q.z);
      }
      float noise3(vec3 p){
        vec3 k=floor(p);
        vec3 w=fract(p);
        w=w*w*(3.-2.*w);
        vec2 u=vec2(1.,0.);
        return mix(mix(mix(hash3(k),hash3(k+u.xyy),w.x),
                       mix(hash3(k+u.yxy),hash3(k+u.xxy),w.x),w.y),
                   mix(mix(hash3(k+u.yyx),hash3(k+u.xyx),w.x),
                       mix(hash3(k+u.yxx),hash3(k+u.xxx),w.x),w.y),w.z)-.5;
      }
      void main() {
        vec3 n = normalize(norm);
        vec3 view = normalize(eye);
        vec3 light = normalize(vec3(-.69, .61, .75));
        vec3 halfLight = normalize(view+light);
        float key = dot(n,light);
        float shine = max(0.,dot(n,halfLight));
        float rim = pow(1.-clamp(dot(view,n),0.,1.),3.);
        float fill = max(0.,dot(n,normalize(vec3(.35,.67,-.7))));
        vec3 gold = vec3(1.,.78,.48);
        vec3 base;
        float coverage=1.;
        #if FLESH == 1
          float glow=pow(max(0.,(key+.32)/1.32),1.58);
          base=pigment*(vec3(.237,.17,.112)+glow*vec3(.857,.959,.702)+fill*.16);
          float bloom=noise3(local*122.)*.078+noise3(local*513.)*.067;
          float glaze=noise3(local*vec3(143.,91.,157.)+bloom*.32);
          base*=1.+vec3(.003,.1,.163)*glaze;
          float tooth = noise3(local*1531.)*.127;
          base*=1.+(bloom+tooth)*vec3(.87,1.,1.15);
          base+=gold*(.013*pow(shine,19.)+.039*rim*fill);
        #elif EYE == 1
          base=pigment*(.68+.45*max(key,0.));
          vec3 window=normalize(view+normalize(vec3(-.47,.41,.89)));
          float glass=max(0.,dot(n,window));
          base+=gold*(.008*pow(shine,29.)+.112*pow(glass,690.));
        #elif VEIL == 1
          float gauze=noise3(local*vec3(1950.,614.,1400.));
          base=pigment*(.24+.71*max(key,0.))+.009*gold*rim;
          coverage=clamp(.106+.109*rim+.15*gauze,.035,.265);
        #elif HAIR == 1
          base=pigment*(.24+.86*max(key,0.)+.4*fill)+vec3(.001,.0009,.0033);
          float fibre=noise3(local*vec3(1740.,184.,1740.));
          base*=1.+.47*fibre;
          #if BUNDLES == 1
            // Fine highlights run along the curved locks. Fade the shortest
            // wavelengths as they drop below one screen pixel.
            float width=fwidth(arc);
            float glint=sin(arc*2.28+sin(arc*.91))*(1.-smoothstep(.72,2.3,width))
                       +.58*cos(arc*5.26)*(1.-smoothstep(.3,1.07,width));
            base*=1.+.31*glint;
            base+=gold*.010*max(0.,glint)*(.34+.66*pow(shine,7.));
          #endif
          base+=gold*(.018*pow(shine,27.)+.019*rim*fill)*(.91+fibre);
        #else
          base=pigment*(.205+1.03*max(key,0.)+.23*fill);
          float yarn=noise3(local*vec3(1320.,441.,1240.));
          base*=1.+.46*yarn;
          #if SATIN == 1
            base+=gold*(.032*pow(shine,25.)+.015*rim)*(.62+.83*yarn);
          #endif
          base+=gold*(.024*rim*max(.0,key+.26)+.014*pow(shine,34.));
          #if THREAD == 1
            base+=gold*(.18*pow(shine,29.)+.03*rim);
          #endif
        #endif
        // The pigments share a slight warm reflected light.
        base+=vec3(.005,.0027,.0047);
        // Pigment and short brush strokes live in local 3D coordinates.
        // They stay on the surface when the camera walks around it.
        float stipple=noise3(local*vec3(2641.,1244.,1676.));
        float scumble=noise3(local*vec3(702.,217.,502.)+stipple*.17);
        base*=1.+.148*stipple+.114*scumble;
        gl_FragColor=vec4(base,coverage);
        #include <colorspace_fragment>
      }`,
  })
}

export async function loadFigure(m) {
  const response = await fetch(asset('/world/joconde-3d.glb'))
  if (!response.ok) throw new Error('portrait ' + response.status)
  const { scene: group } = await new GLTFLoader()
    .setMeshoptDecoder(MeshoptDecoder)
    .parseAsync(await response.arrayBuffer(), '')
  group.position.set(chair.x, terrace.level, chair.z)
  const palette = new Map()
  group.traverse((node) => {
    if (!node.isMesh) return
    if (node.geometry.attributes.color) {
      const name = node.material.name
      const fibres = Boolean(node.geometry.attributes._fibre)
      const key = fibres ? name + '/locks' : name
      if (!palette.has(key)) palette.set(key, portraitMaterial(name, fibres))
      node.material.dispose()
      node.material = palette.get(key)
    }
    node.castShadow = !node.material.transparent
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
