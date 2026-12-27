import * as T from 'three'
import { Reflector } from 'three/addons/objects/Reflector.js'
import { bankDistance, land } from './space.js'

export function river(scene, banks) {
  const shader = {
    uniforms: {
      ...Reflector.ReflectorShader.uniforms,
      time: { value: 0 },
      rings: { value: Array.from({ length: 4 }, () => new T.Vector4(0, 0, -4, 0)) },
    },
    vertexShader: `
    varying vec3 wp;
    varying vec4 mirrorUv;
    uniform mat4 textureMatrix;
    void main(){
      mirrorUv=textureMatrix*vec4(position,1.);
      wp=(modelMatrix*vec4(position,1.)).xyz;
      gl_Position=projectionMatrix*viewMatrix*vec4(wp,1.);
    }`,
    fragmentShader: `
    varying vec3 wp;
    uniform float time;
    uniform vec4 rings[4];
    uniform sampler2D tDiffuse;
    varying vec4 mirrorUv;
    float hash(vec2 p){return fract(sin(dot(mod(p,300.),vec2(127.1,311.7)))*43758.5453);}
    float wave(vec2 p){
      vec2 i=floor(p),f=fract(p);
      f=f*f*(3.-2.*f);
      return mix(mix(hash(i),hash(i+vec2(1.,0.)),f.x),
                 mix(hash(i+vec2(0.,1.)),hash(i+1.),f.x),f.y);
    }
    void main(){
      vec3 view=normalize(cameraPosition-wp);
      vec2 st=wp.xz*vec2(2.,13.);
      float n=wave(st+vec2(time*.3,-time*1.8));
      float n2=wave(st*.36+vec2(-time*.23,time*.63));
      float rip=n*.46+n2*.54;
      // Circular wave packets drift with the current. Damp the shorter
      // waves as their spacing approaches the width of a screen pixel.
      vec2 slope=vec2(0.);
      float detail=1.-smoothstep(.06,.18,length(fwidth(wp.xz)));
      for(int i=0;i<4;i++){
        float age=time-rings[i].z;
        if(age<0. || age>2.4) continue;
        vec2 delta=wp.xz-rings[i].xy-age*vec2(.025,.14);
        float r=length(delta);
        float front=r-age*.85+.018*(n+n2-1.);
        if(abs(front)>.65) continue;
        float envelope=exp(-22.*front*front)*smoothstep(.0,.10,age)*(1.-smoothstep(.32,2.4,age));
        float swell=sin(29.*front-.8*age)*envelope*rings[i].w*detail;
        slope+=delta/max(r,.045)*swell;
      }
      float light=pow(1.-max(view.y,0.),3.);
      vec3 c=mix(vec3(.034,.115,.102),vec3(.43,.51,.37),light*.85+rip*.26);
      vec2 reflected=mirrorUv.xy/mirrorUv.w + vec2(n-.5,n2-.5)*vec2(.012,.043);
      vec3 reflection=texture2D(tDiffuse,reflected+slope*vec2(.017,.038)).rgb;
      c=mix(c,reflection*vec3(.83,.92,.87),.36+.33*light);
      float glint=dot(slope,vec2(-.41,.92));
      c*=1.+min(glint,0.)*.53;
      c+=vec3(.83,.67,.4)*max(glint,0.)*.58;
      c+=vec3(.98,.76,.4)*smoothstep(.73,.95,rip)*.55;
      c*=.48+.52*smoothstep(1.24,2.1,abs(wp.z+.13));
      c=mix(c,vec3(.48,.51,.35),smoothstep(19.,55.,distance(cameraPosition,wp))*.63);
      gl_FragColor=vec4(c,1.);
      #include <colorspace_fragment>
    }`,
  }
  const mesh = new Reflector(new T.PlaneGeometry(87, 88), {
    shader,
    textureWidth: 480,
    textureHeight: 320,
    multisample: 0,
    clipBias: 0.001,
  })
  mesh.rotation.x = -Math.PI / 2
  // WebGL2 doesn't guarantee float render targets on all phones.
  mesh.getRenderTarget().texture.type = T.UnsignedByteType
  const update = mesh.onBeforeRender
  const { time, rings } = mesh.material.uniforms
  let lastView = null,
    lastTime = -1,
    cursor = 0,
    enabled = true
  mesh.onBeforeRender = function (renderer, scene, cam) {
    const state = cam.matrixWorld.elements.join(',') + cam.projectionMatrix.elements.join(',')
    // At the bank keep moving reflections alive even when standing still.
    // The loggia is far enough to cache the landscape without the birds.
    const close = bankDistance(cam.position.x, cam.position.z) < 6
    if (state === lastView && (!close || time.value - lastTime < 1 / 30)) return
    const mirror = this.getReflectionCamera(cam)
    mirror.layers.set(0)
    if (close) mirror.layers.enable(1)
    update.call(this, renderer, scene, cam)
    lastView = state
    lastTime = time.value
  }
  scene.add(mesh)
  function ripple(x, z, start, strength) {
    rings.value[cursor].set(x, z, start, strength)
    cursor = (cursor + 1) % rings.value.length
  }
  const surface = new T.Plane(new T.Vector3(0, 1, 0))
  const hit = new T.Vector3()
  const probe = new T.Raycaster()
  probe.firstHitOnly = true
  function splash(ray) {
    if (!ray.intersectPlane(surface, hit)) return false
    const depth = ray.origin.distanceTo(hit)
    if (depth > 24 || Math.abs(hit.x) > 43.5 || Math.abs(hit.z) > 44 || land(hit.x, hit.z) >= 0)
      return false
    // A click on the parapet, compass or a stone must not disturb the
    // river behind it. Intersect the built geometry before the water.
    probe.ray.copy(ray)
    probe.far = depth - 0.002
    if (probe.intersectObjects(banks, true).length) return false
    if (enabled) ripple(hit.x, hit.z, time.value, 1)
    return true
  }
  return {
    splash,
    ripple,
    tick(t, motion) {
      time.value = t
      if (motion !== enabled) {
        enabled = motion
        lastView = null
        for (const ring of rings.value) ring.w = 0
      }
    },
  }
}
