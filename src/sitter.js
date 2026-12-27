import * as T from 'three'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js'
import { asset } from './assets.js'
import { shadowMap } from './build.js'
import { pigmentNoise } from './sfumato.js'
import { createPose, skinning } from './gesture.js'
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
function portraitMaterial(name, fibres, rig) {
  return new T.ShaderMaterial({
    name,
    uniforms: rig.uniforms,
    transparent: name === 'Voile',
    depthWrite: name !== 'Voile',
    side: name === 'Voile' ? T.DoubleSide : T.FrontSide,
    vertexColors: true,
    defines: {
      BUNDLES: +fibres,
      VEIL: +(name === 'Voile'),
      FLESH: +(name === 'Carnation'),
      EYE: +(name === 'Iris' || name === 'Sclera'),
      LASHES: +(name === 'Cils'),
      HAIR: +(name === 'Chevelure'),
      SATIN: +(name === 'Brocart' || name === 'Damas'),
      SLEEVE: +(name === 'Brocart'),
      ROBE: +(name === 'Velours'),
      WOOD: +(name === 'Noyer'),
      THREAD: +(name === 'Galon'),
    },
    vertexShader: `
      #include <morphtarget_pars_vertex>
      ${skinning}
      varying vec3 pigment, norm, eye, local;
      #if BUNDLES == 1
        attribute float _fibre;
        varying float arc;
      #endif
      void main() {
        vec3 transformed=position;
        #include <morphtarget_vertex>
        #if BUNDLES == 1
          arc = _fibre;
        #endif
        pigment=color.rgb;
        mat4 bones=posture(position.y, ${name === 'Chevelure' || name === 'Voile' ? '1.' : '0.'});
        vec3 direction=normal;
        #if EYE == 1
          // Turn the reflection with the curved iris (12.22 mm globe).
          direction+=(transformed-position)/.01222;
        #endif
        norm=mat3(modelMatrix)*mat3(bones)*direction;
        local=position;
        vec4 point=modelMatrix*bones*vec4(transformed,1.);
        eye=cameraPosition-point.xyz;
        gl_Position=projectionMatrix*viewMatrix*point;
      }`,
    fragmentShader: `
      varying vec3 pigment, norm, eye, local;
      #if BUNDLES == 1
        varying float arc;
      #endif
      ${pigmentNoise}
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
          // Broad, diffused light from the window and the pale stone sill.
          float skinKey=dot(n,normalize(vec3(-.51,.51,.86)));
          float glow=pow(max(0.,(skinKey+.46)/1.46),1.38);
          base=pigment*(vec3(.48,.419,.353)+glow*vec3(.64,.653,.62)+fill*.19);
          float bloom=noise3(local*122.)*.048+noise3(local*513.)*.059;
          float glaze=noise3(local*vec3(143.,91.,157.)+bloom*.32);
          base*=1.+vec3(.002,.055,.096)*glaze;
          float tooth = noise3(local*1531.)*.115;
          base*=1.+(bloom+tooth)*vec3(.87,1.,1.15);
          base+=gold*(.004*pow(shine,22.)+.008*rim*fill);
          // A deeper tone on the lap and hands.
          float lowKey=pow(max(0.,(key+.32)/1.32),1.58);
          vec3 shade=pigment*(vec3(.284,.211,.079)+lowKey*vec3(.699,.798,.529)+fill*.16);
          // Fill from the stone sill reaches the collarbones and the knuckles.
          vec3 chalk = pigment*(vec3(.42,.36,.24)+lowKey*vec3(.81,.96,.87)+fill*.22);
          chalk += vec3(.052,.054,.022)*max(.08,n.z);
          vec3 vellum=mix(shade*(1.+bloom+tooth),chalk,smoothstep(.848,.923,local.y));
          base=mix(vellum,base,smoothstep(1.026,1.114,local.y));
        #elif EYE == 1
          base = pigment*(.77+.385*max(0.,key));
          vec3 window=normalize(view+normalize(vec3(-.317,.557,.79)));
          float glass=max(0.,dot(n,window));
          base+=gold*(.004*pow(shine,33.)+.173*pow(glass,1090.)+.009*pow(glass,102.));
        #elif LASHES == 1
          // Reflected light in the narrow line where the lids meet.
          base=pigment*(.41+.32*max(0.,key))+vec3(.083,.027,.008);
        #elif VEIL == 1
          float gauze=noise3(local*vec3(1950.,614.,1400.));
          base=pigment*(.24+.71*max(key,0.))+.009*gold*rim;
          coverage=clamp(.106+.109*rim+.15*gauze,.035,.265);
        #elif HAIR == 1
          // The translucent edge of the parted hair spreads the light of
          // the high window. The locks at the nape are out of that light.
          vec3 p=local*1000.;
          float fibre=noise3(local*vec3(1993.,314.,1748.));
          float wave=noise3(local*vec3(146.,58.,139.)+fibre*.11);

          float edge=(1.-smoothstep(-93.,-36.,p.x));
          float chestnut=smoothstep(.02,.95,dot(n,normalize(vec3(-.96,.074,.27))));
          base=pigment*(.48+.68*max(key,0.)+.31*fill)+vec3(.001,.0004,.0036);
          base*=1.+.42*fibre+.49*wave;
          base+=vec3(.012,.003,.0014)*chestnut*(1.+fibre+.5*wave);
          #if BUNDLES == 1
            float width=fwidth(arc);
            float glint=sin(arc*2.28+sin(arc*.91))*(1.-smoothstep(.72,2.3,width))
                     +.58*cos(arc*5.26)*(1.-smoothstep(.3,1.07,width));
            base*=1.+.225*glint;
            base+=gold*.004*max(0.,glint)*(.32+.68*pow(shine,7.));
          #endif
          base+=gold*(.007*pow(shine,27.)+.014*rim*fill)*(.96+fibre);
          vec3 tuft=(p-vec3(-28.,1354.,111.))/vec3(24.,21.,34.);
          vec3 aureole=(p-vec3(-66.,1356.,90.))/vec3(21.,20.,46.);
          vec3 parting=(p-vec3(-36.,1366.,105.))/vec3(2.,21.,30.);
          vec3 soft=(p-vec3(-73.,1326.,77.))/vec3(9.,24.,41.);
          float honey=exp(-.5*dot(tuft,tuft))+.72*exp(-.5*dot(aureole,aureole))
                     +.54*exp(-.5*dot(parting,parting))+.58*exp(-.5*dot(soft,soft));
          base*=vec3(.57,.51,.89)+edge*vec3(.21,.17,.04);
          base+=vec3(.083,.036,.006)*honey*(1.+.24*fibre+.35*wave);
          base+=vec3(.015,.002,.0039)*edge*(.43+1.13*wave+.92*fibre);
          // Amber and umber reflected by the folded edge of the sleeve.
          vec3 curl=(p-vec3(62.,1082.,116.))/vec3(15.,36.,32.);
          vec3 lock=(p-vec3(-81.,1097.,81.))/vec3(15.,42.,32.);
          base+=vec3(.047,.022,.004)*(exp(-.5*dot(curl,curl))+.71*exp(-.5*dot(lock,lock)))
                  *(.74+.96*wave+.91*fibre);
        #else
          // Coloured shadow in velvet. The exposed silk of the gathered
          // sleeves catches more light than the plush above the elbow.
          float yarn=noise3(local*vec3(1320.,441.,1240.));
          float raw=noise3(local*vec3(311.,143.,265.)+yarn*.14);
          float upper=smoothstep(.69,1.05,local.y);
          base=pigment*(.28+.83*max(key,0.)+.14*fill);
          #if SATIN == 1
            base=pigment*(.21+.94*max(0.,key)+.09*fill);
            float worn=smoothstep(.027,.18,pigment.r);
            base+=gold*(.011*pow(shine,21.)+.004*rim)*(.42+.74*yarn);
            #if SLEEVE == 1
              base*=vec3(.993,1.03,.93);
              base*=.92+.23*upper+.22*max(0.,n.y);
              base+=vec3(.008,.003,.005)*(.92-worn*.78)*(.73+raw);
            #endif
          #elif ROBE == 1
            base*=vec3(1.04,1.14,.89);
            base+=vec3(.004,.002,.007)*(.69+raw);
          #elif THREAD == 1
            base=pigment*(.44+.79*max(.0,key));
            base+=gold*(.07*pow(shine,22.)+.008*rim);
          #elif WOOD == 1
            base*=.68;
          #endif
          base*=1.+.52*yarn+.32*raw;
        #endif
        // The pigments share a slight warm reflected light.
        #if SATIN == 1 || ROBE == 1 || WOOD == 1
          base+=vec3(.0024,.0016,.0055);
        #else
          base+=vec3(.005,.0027,.0047);
        #endif
        // Pigment and short brush strokes live in local 3D coordinates.
        // They stay on the surface when the camera walks around it.
        float stipple=noise3(local*vec3(2641.,1244.,1676.));
        float scumble=noise3(local*vec3(702.,217.,502.)+stipple*.17);
        base*=1.+.244*stipple+.153*scumble;
        gl_FragColor=vec4(base,coverage);
        #include <colorspace_fragment>
      }`,
  })
}

export async function loadFigure(m, onProgress, rig = createPose()) {
  // Direct links preload the versioned file. Ordinary visits fetch it on entry.
  const url = document.getElementById('sculpture-file')?.href ?? asset('/world/joconde-3d.glb')
  const buffer = await new T.FileLoader().setResponseType('arraybuffer').loadAsync(url, onProgress)
  const { scene: group } = await new GLTFLoader()
    .setMeshoptDecoder(MeshoptDecoder)
    .parseAsync(buffer, '')
  group.position.set(chair.x, terrace.level, chair.z)
  const palette = new Map()
  const keys = []
  group.traverse((node) => {
    if (!node.isMesh) return
    for (const [name, index] of Object.entries(node.morphTargetDictionary ?? {}))
      keys.push({ name, index, weights: node.morphTargetInfluences })
    if (node.geometry.attributes.color) {
      const name = node.material.name
      const fibres = Boolean(node.geometry.attributes._fibre)
      const key = fibres ? name + '/locks' : name
      if (!palette.has(key)) palette.set(key, portraitMaterial(name, fibres, rig))
      node.material.dispose()
      node.material = palette.get(key)
    }
    node.castShadow = !node.material.transparent
    node.receiveShadow = true
  })
  let last = 0
  group.pose = (seconds) => {
    if (last === seconds) return
    last = seconds
    const frame = rig.update(seconds)
    for (const { name, index, weights } of keys) weights[index] = frame[name]
  }
  const shadow = new T.Mesh(
    new T.PlaneGeometry(1.62, 1.84),
    m.flat(0xffffff, { map: shadowMap(), transparent: true, depthWrite: false }),
  )
  shadow.position.set(0, 0.01, 0.1)
  shadow.rotation.x = -Math.PI / 2
  group.add(shadow)
  return group
}
