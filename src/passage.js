import { asset } from './assets.js'
import * as T from 'three'
import { lisa } from './space.js'

// Mix two independent live renders. At the threshold the opening is registered
// to the projected corners of the wood panel, even on portrait screens.
export async function passage(renderer, renderWorld) {
  const res = await fetch(asset('/world/portrait.bin'))
  const data = new Uint8Array(await res.arrayBuffer())
  if (!res.ok || data.length !== 256 * 384) throw new Error('肖像深度数据不完整')
  const depth = new T.DataTexture(data, 256, 384, T.RedFormat)
  depth.minFilter = depth.magFilter = T.LinearFilter
  depth.needsUpdate = true
  const target = () => new T.WebGLRenderTarget(1, 1, { colorSpace: T.SRGBColorSpace })
  const hall = target(),
    valley = target()
  const ortho = new T.OrthographicCamera(-1, 1, 1, -1, 0, 1)
  const uniforms = {
    portrait: { value: depth },
    hall: { value: hall.texture },
    valley: { value: valley.texture },
    halfSize: { value: new T.Vector2() },
    phase: { value: 0 },
  }
  const mix = new T.ShaderMaterial({
    uniforms,
    depthTest: false,
    depthWrite: false,
    vertexShader: `
    varying vec2 tex;
    void main(){tex=uv;gl_Position=vec4(position.xy,0.,1.);}`,
    fragmentShader: `
    varying vec2 tex;
    uniform sampler2D portrait;
    uniform sampler2D hall;
    uniform sampler2D valley;
    uniform vec2 halfSize;
    uniform float phase;
    void main(){
      vec2 p=abs(tex-.5)-halfSize-smoothstep(.3,.97,phase)*.68;
      float edge=max(p.x,p.y);
      vec3 a=texture2D(hall,tex).rgb;
      vec3 b=texture2D(valley,tex).rgb;
      // Preserve the sitter while the painted background opens up first.
      vec2 panel=(tex-.5)/halfSize*vec2(.5,-.5)+.5;
      float proximity=texture2D(portrait,panel).r;
      float delay=.38*smoothstep(.06,.63,proximity);
      float fade=smoothstep(delay,delay+.39,phase);
      float ripple=sin(phase*3.14159);
      float st=.001+.095*ripple;
      float amount=(1.-smoothstep(-st,st,edge))*fade;
      vec3 light=vec3(1.,.73,.32)*(.15*exp(-25.*abs(edge))+.045)*ripple;
      gl_FragColor=vec4(mix(a,b,amount)+light,1.);
      #include <colorspace_fragment>
    }`,
  })
  const quad = new T.Mesh(new T.PlaneGeometry(2, 2), mix)
  quad.frustumCulled = false
  const size = new T.Vector2()
  function render(hallScene, worldScene, camera, inside, fraction) {
    renderer.getDrawingBufferSize(size)
    hall.setSize(size.x, size.y)
    valley.setSize(size.x, size.y)
    renderer.setRenderTarget(hall)
    renderer.render(hallScene, camera)
    const corner = new T.Vector3(lisa.width / 2, lisa.y + lisa.height / 2, lisa.z + 0.048).project(
      camera,
    )
    uniforms.halfSize.value.set(Math.abs(corner.x) * 0.5, Math.abs(corner.y) * 0.5)
    uniforms.phase.value = fraction
    renderer.setRenderTarget(valley)
    renderWorld(worldScene, inside)
    renderer.setRenderTarget(null)
    renderer.render(quad, ortho)
  }
  return {
    data,
    render,
    release() {
      hall.setSize(1, 1)
      valley.setSize(1, 1)
    },
  }
}
