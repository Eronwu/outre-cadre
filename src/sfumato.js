import * as T from 'three'
import { createPose, skinning } from './gesture.js'

// Value noise in object space, shared by the surface and the final glaze.
export const pigmentNoise = `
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
`

// The soft contours of the sitter are rendered from this frame alone.
// The depth buffer keeps the grain of the ground attached to the model
// when the camera circles the chair, including the return of the veil.
export function studioLens(renderer, origin, rig = createPose()) {
  const frame = new T.WebGLRenderTarget(1, 1, {
    colorSpace: T.SRGBColorSpace,
    depthTexture: new T.DepthTexture(1, 1, T.UnsignedIntType),
    samples: 2,
  })
  const canvas = new T.Vector2()
  const glass = new T.OrthographicCamera(-1, 1, 1, -1, 0, 1)
  const lens = new T.Scene()
  const pass = new T.ShaderMaterial({
    uniforms: {
      ...rig.uniforms,
      image: { value: frame.texture },
      depths: { value: frame.depthTexture },
      stepUV: { value: new T.Vector2() },
      aperture: { value: 1 },
      strength: { value: 1 },
      unproject: { value: new T.Matrix4() },
    },
    vertexShader: 'varying vec2 st; void main(){st=uv; gl_Position=vec4(position.xy,0.,1.);}',
    fragmentShader: `
      varying vec2 st;
      uniform sampler2D image,depths;
      uniform vec2 stepUV;
      uniform float aperture, strength;
      uniform mat4 unproject;
      ${skinning}
      ${pigmentNoise}
      // Thin hairlines in the varnish follow the grain of the panel.
      // Offsets change along a split, with much shorter cross branches.
      float splitMark(vec3 p, float radius) {
        float u=p.x+.68*noise3(p*vec3(.42,.351,.69));
        float seed=floor(u);
        float bend=noise3(vec3(seed*5.1,p.y,p.z));
        float fine=noise3(vec3(seed*2.4,p.y*3.73,p.z*1.9));
        float center=.5+.69*(hash3(vec3(seed,2.,11.))-.5)+bend*.45+.163*fine;
        float x=abs(fract(u)-center);
        float stepSize=max(fwidth(u), .0001);
        float sampleWidth=radius+.205*stepSize;
        return exp(-x*x/(sampleWidth*sampleWidth))*min(1.,radius/sampleWidth)
                    *(1.-smoothstep(.22,.66,stepSize));
      }

      // Short cracks meet at the boundaries between nearby flakes.
      // The pigment follows the curvature of the cheeks and forehead.
      float crazing(vec2 p) {
        vec2 cell = floor(p);
        vec2 v = fract(p);
        float first=9., second=9.;
        for(int y=-1;y<=1;y++) {
          for(int x=-1;x<=1;x++) {
            vec2 k=vec2(float(x),float(y));
            vec2 site=vec2(hash3(vec3(cell+k,3.03)),hash3(vec3(cell+k,79.)));
            vec2 r=k+.084+.832*site-v;
            float d=dot(r,r);
            second=min(second,max(d,first));
            first=min(first,d);
          }
        }
        float sep=sqrt(second)-sqrt(first);
        float width=length(fwidth(p));
        float size=.038+.215*width;
        return exp(-sep*sep/(size*size))*(.040/size)*(1.-smoothstep(.42,1.03,width));
      }

      vec3 diffuseEdge(vec3 base, float sigma, float sketch) {
        // Two rings of taps simulate a wider penumbra over the locks
        // and a finer edge on the eyes. Radius is in physical pixels.
        vec2 texel=stepUV*sigma;
        vec3 nearSum=vec3(0.);
        vec3 farSum=vec3(0.);
        for(int i=0;i<8;i++) {
          float angle=float(i)*2.399963;
          vec2 t=vec2(cos(angle),sin(angle))*sqrt((float(i)+.3)/8.);
          nearSum+=texture2D(image,st+texel*t*1.15).rgb;
          farSum+=texture2D(image,st-texel*t*2.28).rgb;
        }
        return mix(base,(nearSum*.716+farSum*.284)*.125,.84*sketch*smoothstep(.22,.77,sigma));
      }

      vec3 varnish(vec3 paint, vec3 r, float face, float dress) {
        // Sweep the grain round both temples. At grazing angles break
        // the long vertical marks into shorter ones to avoid contour lines.
        float arc = smoothstep(22.,98.,abs(r.x+25.))*(1.-dress);
        vec3 pnt=vec3(r.x+.032*r.y-.255*arc*(r.z-112.)*sign(r.x+26.),
                      r.y-.015*r.x+.013*r.z,r.z);
        vec3 plane = cross(dFdx(r),dFdy(r));
        float facing=abs(plane.z)/max(length(plane),1e-6);
        float upright=smoothstep(.54,.96,facing);
        float surface=smoothstep(.02,.40,face)+.35*(1.-dress);
        float stipple=noise3(r*vec3(2.638,1.588,1.177));
        float warp=noise3(r*vec3(.114,.079,.117));
        pnt.x += .36*warp+.26*noise3(r*vec3(.066,.162,.057));
        pnt.y += .52*warp+.36*noise3(r*vec3(.123,.176,.126));
        float wisp=noise3(r*vec3(.73,.3,.67)+warp);
        // Vertical splits run farther than the branches across them.
        float split=splitMark(pnt*vec3(.283,.151,.107),.026);
        float branch=crazing(pnt.xy*vec2(.576,.422)+.118*wisp);
        float twigs=splitMark(pnt.yxz*vec3(.592,.151,.135),.026);
        float spine=splitMark(pnt*vec3(.145,.055,.016),.016);
        float lit=smoothstep(.028,.164,dot(paint,vec3(.23,.63,.14)));
        float fleck=noise3(pnt*vec3(1.2,1.42,.63)+warp);
        float forehead=smoothstep(1275.,1336.,r.y)*face;
        float breaks = smoothstep(-.27,.17,noise3(pnt*vec3(.067,.041,.083))+.39*wisp);
        float vertical=split*(.92+1.1*wisp)*(.61+.59*forehead)*(.46+.54*upright);
        float lateral=(branch*.505+twigs*.716)*(.84+.73*wisp)*smoothstep(-.58,-.035,warp+.73*fleck)
                      *(1.02-.47*forehead)*(.36+.64*upright);
        float wear=max(vertical,lateral)+.37*spine*smoothstep(-.32,.3,wisp)*(.4+.6*upright);
        wear *= (.58+.55*breaks)*(.38+.62*min(1.,surface))*(.68+.32*upright);
        paint*=1.-clamp(wear,.0,.88)*.99*(.28+.72*lit);
        float spark=max(spine*1.52, split*.69)*smoothstep(.014,.347,wisp+stipple*.81+.61*warp);
        // In deep umber only a warm glimmer remains. White cracks on
        // the veil otherwise flash as its fine strands cross a pixel.
        vec3 glint=mix(vec3(.017,.009,.005),vec3(.109,.099,.094),
                       max(dress*(1.-smoothstep(945.,1086.,r.y)),smoothstep(.045,.145,paint.r)));
        paint+=glint*(1.-lit)*spark*mix(.36,1.11,upright)*mix(1.,.53,dress);
        float edge=splitMark((pnt-vec3(.21,0.,0.))*vec3(.283,.151,.107),.022);
        paint+=vec3(.148,.116,.074)*lit*edge*upright*smoothstep(-.21,.23,wisp);
        float chalk=noise3(pnt*vec3(2.284,.951,1.804)+stipple*.29);
        paint*=1.033+.291*fleck+.091*warp+.281*stipple+.211*chalk;
        return paint;
      }

      void main(){
        vec3 base=texture2D(image,st).rgb;
        float depth=texture2D(depths,st).r;
        vec4 q=unproject*vec4(st*2.-1.,depth*2.-1.,1.);
        vec3 local=q.xyz/q.w;
        // Two overlapping volumes cover the figure above the seat.
        vec3 head=(local-vec3(-.02,1.237,.065))/vec3(.184,.242,.213);
        float sketch=1.-smoothstep(.76,1.,dot(head,head));
        vec3 body=(local-vec3(0.,.772,.09))/vec3(.456,.46,.49);
        float dress=1.-smoothstep(.77,1.1,dot(body,body));
        sketch=max(sketch,dress)*strength;
        if (sketch>0.) {
          // Undo the seated pose before applying the grain. On the
          // face this is the exact inverse of the rigid head transform.
          float hair=smoothstep(.046,.086,abs(local.x+.015));
          mat4 bones=posture(local.y,hair);
          vec3 mm=transpose(mat3(bones))*(local-bones[3].xyz)*1000.;
          float rim=smoothstep(26.,89.,abs(mm.x+20.));
          float face=smoothstep(72.,114.,mm.z)*smoothstep(1148.,1182.,mm.y);
          float centre=face*(1.-smoothstep(8.,33.,mm.x))*smoothstep(-66.,-48.,mm.x);
          float eyes=smoothstep(1256.,1275.,mm.y)*(1.-smoothstep(1283.,1305.,mm.y));
          float radius=1.-.41*eyes*face-.314*centre+.203*rim+.51*dress;
          float sigma=clamp(aperture*q.w*radius,.001,6.5);
          vec3 paint=diffuseEdge(base,sigma,sketch);
          base=mix(base,varnish(paint,mm,face,dress),sketch);
        }
        gl_FragColor=vec4(base,1.);
        #include <colorspace_fragment>
      }`,
    depthTest: false,
    depthWrite: false,
  })
  const plane = new T.Mesh(new T.PlaneGeometry(2, 2), pass)
  plane.frustumCulled = false
  lens.add(plane)
  const figure = new T.Sphere(origin.clone().add(new T.Vector3(0, 0.91, 0.07)), 0.74)
  const frustum = new T.Frustum()
  const toLocal = new T.Matrix4().makeTranslation(-origin.x, -origin.y, -origin.z)
  const clip = new T.Matrix4()
  function expose(scene, camera) {
    camera.updateMatrixWorld()
    frustum.setFromProjectionMatrix(
      clip.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse),
    )
    const strength = 1 - T.MathUtils.smoothstep(camera.position.distanceTo(figure.center), 3, 5.2)
    if (!strength || !frustum.intersectsSphere(figure)) {
      renderer.render(scene, camera)
      return
    }
    // The portal asks for a view of the world in its own render target.
    // Preserve that destination through the whole colour and depth pass.
    const destination = renderer.getRenderTarget()
    if (destination) canvas.set(destination.width, destination.height)
    else renderer.getDrawingBufferSize(canvas)
    frame.setSize(canvas.x, canvas.y)
    const next = pass.uniforms
    next.stepUV.value.set(1 / canvas.x, 1 / canvas.y)
    // Project a 0.688 mm diffusion radius. The shader accounts for depth.
    next.aperture.value = 0.5 * camera.projectionMatrix.elements[5] * canvas.y * 0.000688
    next.strength.value = strength
    next.unproject.value
      .multiplyMatrices(toLocal, camera.matrixWorld)
      .multiply(camera.projectionMatrixInverse)
    renderer.setRenderTarget(frame)
    try {
      renderer.render(scene, camera)
    } finally {
      renderer.setRenderTarget(destination)
    }
    renderer.render(lens, glass)
  }
  expose.release = () => frame.setSize(1, 1)
  return expose
}
