// How the pub looks. Two houses: the full one (the light of the film, baked; on top of it reflections, the fine surface of clay and cloth, a fire that flickers) and the simple one (shapes and colours).
import * as THREE from 'three';

export const shared = {time: {value: 0}, flick: {value: 0}, level: {value: 2}, raw: {value: 0}, probing: {value: 0}, touch: {value: null}, day: {value: 0}, breath: {value: new THREE.Vector3()}, stock: {value: null}, stops: {value: new THREE.Vector3(24, -10, 16)}};      // level: 0 only the baked light, 1 reflections too. raw: the picture goes on to the lens (light as it is, and how far away in alpha), not to the screen

// The baked pictures were exposed like film: what is brighter than white was pressed into the last bit. grow() gives lamps their strength back, so that they glow and throw ovals when out of focus; film() is the way back.
const LIGHT = `
vec3 grow(vec3 c){return mix(c,.2+.16/(1.-min(c,vec3(.985))),step(vec3(.6),c));}
vec3 film(vec3 x){return mix(x,1.-.16/(max(x,vec3(.6))-.2),step(vec3(.6),x));}
vec3 screen(vec3 x){x=clamp(x,0.,1.);return mix(x*12.92,1.055*pow(x,vec3(.41666))-.055,step(vec3(.0031308),x));}
vec3 ground(vec3 x){return mix(x/12.92,pow((x+.055)/1.055,vec3(2.4)),step(vec3(.04045),x));}`;
export const FILM = LIGHT;
const SEND = 'uniform float raw;void send(vec3 c,float far){gl_FragColor=raw>.5?vec4(c,far):vec4(screen(film(c)),1.);}';
const ROOM = `uniform samplerCube env;uniform vec3 envAt,envLo,envHi;uniform float envOn;
vec3 mirror(vec3 p,vec3 r,float lod){vec3 d=mix(r,sign(r+1e-5)*1e-4,step(abs(r),vec3(1e-4))),m=max((envHi-p)/d,(envLo-p)/d);float t=min(min(m.x,m.y),m.z);return textureLod(env,p+r*max(t,.05)-envAt,lod).rgb;}`;

// Gravy breathes: his ribs first, his belly a moment later, and his head hardly at all. He lies on his side of the basket, so what touches it stays where it is.
const BREATHE = `uniform vec3 breath;vec4 breathe(vec3 p){vec2 e=vec2(.975,-.222),a=vec2(.222,.975),o=p.xy-vec2(.80,6.46);float l=dot(o,e),up=smoothstep(.15,.36,p.z),ribs=exp(-pow((l-.05)/.24,2.))*up,belly=exp(-pow((l+.21)/.17,2.))*up,head=smoothstep(.24,.52,l);
 vec3 out_=normalize(vec3(a*dot(o,a),p.z-.22)+vec3(0.,0.,1e-4));return vec4(p+out_*(ribs*breath.x*.019+belly*breath.y*.012)+vec3(e*.003,.0035)*head*breath.z,ribs*breath.x+belly*breath.y*.6);}`;
const VERT = `varying vec2 at;varying vec3 n,p;flat varying float s;varying float far,lift;uniform float time;
#ifdef CORD
attribute vec3 facing;const float shine=62240.;
#else
attribute float shine;attribute vec2 facing;
#endif
#ifdef PUPPET
varying vec3 o,on;flat varying mat3 turn;
#else
uniform vec2 spin;
#endif
#ifdef BREATH
${BREATHE}
#endif
void main(){at=uv;s=shine;lift=0.;
#ifdef CORD
 vec3 q=facing;
#else
 vec2 f=facing*2.-1.;vec3 q=vec3(f,1.-abs(f.x)-abs(f.y));float t=max(-q.z,0.);q.xy-=sign(q.xy)*t;
#endif
#ifdef PUPPET
 mat3 m=mat3(modelMatrix);vec3 big=vec3(length(m[0]),length(m[1]),length(m[2]));turn=mat3(m[0]/big.x,m[1]/big.y,m[2]/big.z);on=q;o=position*big;n=turn*q;
#else
 n=vec3(q.x*spin.x-q.y*spin.y,q.x*spin.y+q.y*spin.x,q.z);
#endif
 vec4 w=modelMatrix*vec4(position,1.);
#ifdef BREATH
 vec4 b=breathe(w.xyz);w.xyz=b.xyz;lift=b.w;
#endif
 if(mod(shine,16.)>.5){float k=floor(time*9.);w.xyz+=.0045*sin(vec3(k*2.1,k*3.7,k*1.3)+w.zxy*vec3(21.,17.,26.));}
 p=w.xyz;vec4 v=viewMatrix*w;far=-v.z;gl_Position=projectionMatrix*v;}`;      // the clay flames are pushed about nine times a second, as an animator would
const FRAG = `uniform sampler2D map,touch;uniform float time,flick,level,probing,day,up;varying vec2 at;varying vec3 n,p;flat varying float s;varying float far,lift;${LIGHT}${SEND}${ROOM}
#ifdef PUPPET
uniform vec3 lamp[12],cord;varying vec3 o,on;flat varying mat3 turn;      // the light of the place where he is: from six sides, low and high
vec3 side(int b,vec3 d){vec3 q=d*d;return q.x*(d.x>0.?lamp[b]:lamp[b+1])+q.y*(d.y>0.?lamp[b+2]:lamp[b+3])+q.z*(d.z>0.?lamp[b+4]:lamp[b+5]);}
vec3 around(vec3 d){return mix(side(0,d),side(6,d),clamp((p.z-.55)/.83,0.,1.));}
uniform sampler3D stock;uniform vec3 stops;vec3 developed(vec3 x){return ground(texture(stock,(clamp((log2(max(x,vec3(1e-6)))-stops.y)/stops.z,0.,1.)*(stops.x-1.)+.5)/stops.x).rgb);}      // the same film as in the stills
#endif
float height(vec2 q,float k){vec3 t=texture2D(touch,q).rgb;return k<1.5?t.r:k<2.5?t.g:t.b;}
void main(){
#ifdef PUPPET
#ifdef CORD
 vec3 paint=cord;
#else
 vec3 paint=texture2D(map,at).rgb;
#endif
 vec3 base=developed(around(normalize(gl_FrontFacing?n:-n))*paint);
#else
 vec3 base=texture2D(map,at).rgb*(1.+.055*lift)*mix(vec3(1.),vec3(.34,.23,.13),up*(1.-day));      // the rooms upstairs were lit by the day; from an evening street they show one lamp
#endif
 vec3 c=grow(base);float bits=mod(s,256.),rough=floor(s/256.)/255.,metal=floor(bits/64.)/3.,kind=floor(mod(bits,64.)/16.),fire=mod(bits,16.);
 if(level>.5&&probing<.5&&envOn>.5){vec3 N=normalize(n),V=normalize(cameraPosition-p);if(dot(N,V)<0.)N=-N;float near=smoothstep(3.6,.5,far),l=dot(base,vec3(.3,.6,.1));
#ifdef PUPPET
#define SPOT o
#define WAY normalize(on)
#else
#define SPOT p
#define WAY N
#endif
  if(kind>.5&&near>.01){vec3 a=abs(WAY),T=a.z>a.x&&a.z>a.y?vec3(1,0,0):a.x>a.y?vec3(0,1,0):vec3(1,0,0),B=a.z>a.x&&a.z>a.y?vec3(0,1,0):vec3(0,0,1);vec2 q=vec2(dot(SPOT,T),dot(SPOT,B))/.6;
#ifdef PUPPET
   T=turn*T;B=turn*B;
#endif
   float e=1./700.,h=height(q,kind),hx=height(q+vec2(e,0.),kind)-h,hy=height(q+vec2(0.,e),kind)-h;
   vec3 M=normalize(N-(T*hx+B*hy)*near*(kind<1.5?2.2:kind<2.5?1.5:1.7));float was=dot(textureLod(env,N,6.).rgb,vec3(.33)),now=dot(textureLod(env,M,6.).rgb,vec3(.33));vec3 L=normalize(mix(envAt+vec3(0.,0.,1.2)-p,V,.25));c*=clamp((now+.02)/(was+.02),.7,1.4)*(1.+(h-.5)*.22*near)*clamp(1.+.55*(dot(M,L)-dot(N,L)),.5,1.6);N=M;}
  vec3 R=reflect(-V,N),e_=mirror(p,R,7.5*pow(rough,.62));float nv=clamp(dot(N,V),0.,1.),f=.04+(max(1.-rough,.04)-.04)*pow(1.-nv,5.)*.85;vec3 tint=base/(max(base.r,max(base.g,base.b))+.04);
#ifdef PUPPET
  tint=paint;metal*=.5;
#endif
  c=mix(c+e_*f*mix(.35,1.,smoothstep(0.,.05,l)),c*.42+e_*tint*.92,metal*.86);}
 float d1=dot(p-vec3(-.1,4.2,.5),p-vec3(-.1,4.2,.5)),d2=dot(p-vec3(8.5,13.3,1.2),p-vec3(8.5,13.3,1.2));c*=1.+flick*(.24*exp(-d1/3.2)+.20*exp(-d2/2.2));if(fire>.5)c*=1.18+flick*.35;
 send(c,far);}`;
const PLAIN_V = `attribute vec4 tint;varying vec4 c;varying vec3 p;varying float far;uniform float time;${BREATHE}void main(){c=tint;vec4 w=modelMatrix*vec4(position,1.);if(abs(tint.a-.0118)<.002)w.xyz=breathe(w.xyz).xyz;if(abs(tint.a-.996)<.002){float k=floor(time*9.);w.xyz+=.008*sin(vec3(k*2.1,k*3.7,k*1.3)+w.zxy*9.);}p=w.xyz;vec4 v=viewMatrix*w;far=-v.z;gl_Position=projectionMatrix*v;}`;
const PLAIN_F = `uniform float day,flick,evening;varying vec4 c;varying vec3 p;varying float far;${LIGHT}${SEND}
void main(){vec3 n=normalize(cross(dFdx(p),dFdy(p))),b=ground(c.rgb);if(dot(n,cameraPosition-p)<0.)n=-n;float l=.66+.20*n.z+.10*n.x-.13*n.y;vec3 k=mix(vec3(1.10,1.,.86),vec3(1.,1.01,1.03),evening>.5?day:1.);float d=dot(p-vec3(-.1,4.2,.5),p-vec3(-.1,4.2,.5));
 vec3 o=c.a>.5?b*(c.a>.998?1.5:1.15+.25*flick):b*l*k*1.25+b*vec3(1.,.42,.14)*.5*(1.+.5*flick)*exp(-d/2.6)*step(0.,p.z)*step(p.z,2.9);send(o,far);}`;
const GLASS_V = 'attribute vec4 tint;attribute vec4 facing;varying vec4 c;varying vec3 n,p;varying float far;void main(){c=tint;\n#ifdef PUPPET\nn=normalize(mat3(modelMatrix)*facing.xyz);\n#else\nn=normalize(facing.xyz);\n#endif\nvec4 w=modelMatrix*vec4(position,1.);p=w.xyz;vec4 v=viewMatrix*w;far=-v.z;gl_Position=projectionMatrix*v;}';
const GLASS_F = `uniform float raw,level,probing,day;varying vec4 c;varying vec3 n,p;varying float far;${LIGHT}${ROOM}
void main(){vec3 N=normalize(n),V=normalize(cameraPosition-p);float nv=abs(dot(N,V)),f=pow(1.-nv,4.),a=c.a,lit=step(.97,a);if(abs(a-.59)<.02)a=.16;if(lit>.5)a=mix(.80,.16,day);float side=1.;if(dot(N,V)<0.){N=-N;side=.45;}float hi=max(c.r,max(c.g,c.b)),lo=min(c.r,min(c.g,c.b)),own=max(smoothstep(.12,.34,a),1.-lo/max(hi,.01));vec3 o=ground(c.rgb)*mix(a*.5*own,mix(1.7,.1,day)*(.55+.45*nv),lit);if(level>.5&&probing<.5&&envOn>.5)o+=mirror(p,reflect(-V,N),.6)*(.045+.75*f)*side;else o+=vec3(1.,.86,.66)*f*.16*side;a=clamp(a+f*.14,0.,1.);gl_FragColor=raw>.5?vec4(o,a):vec4(screen(film(o)),a);}`;

const UP = ['miko', 'theirs', 'corridor', 'bath', 'attic'], blank = new THREE.WebGLCubeRenderTarget(4).texture;
const probe = () => ({env: {value: blank}, envAt: {value: new THREE.Vector3()}, envLo: {value: new THREE.Vector3()}, envHi: {value: new THREE.Vector3(1, 1, 1)}, envOn: {value: 0}}), probes = {};
export const probeOf = room => probes[room] ||= probe();
export const walls = (room, map, breathes) => new THREE.ShaderMaterial({side: THREE.DoubleSide, defines: breathes ? {BREATH: 1} : {}, vertexShader: VERT, fragmentShader: FRAG, uniforms: {...shared, ...probeOf(room), map: {value: map}, up: {value: UP.includes(room) ? 1 : 0}, spin: {value: new THREE.Vector2(1, 0)}}});
export const plain = room => new THREE.ShaderMaterial({side: THREE.DoubleSide, vertexShader: PLAIN_V, fragmentShader: PLAIN_F, uniforms: {...shared, evening: {value: room === 'street' ? 1 : 0}}});
export const glass = room => new THREE.ShaderMaterial({side: THREE.DoubleSide, transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor, vertexShader: GLASS_V, fragmentShader: GLASS_F, uniforms: {...shared, ...probeOf(room)}});

/** Coloured glass: it lets its own colour through and keeps the rest, so the panes over the windows burn when there is light behind them. The gleam on it is glass(). */
export const stained = () => new THREE.ShaderMaterial({side: THREE.DoubleSide, transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.DstColorFactor, blendDst: THREE.ZeroFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor, vertexShader: 'attribute vec4 tint;varying vec4 c;void main(){c=tint;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}', fragmentShader: `varying vec4 c;${LIGHT}void main(){float hi=max(c.r,max(c.g,c.b)),lo=min(c.r,min(c.g,c.b));if(c.a<.57||c.a>.61||1.-lo/max(hi,.01)<.22)discard;vec3 t=ground(c.rgb);t/=max(t.r,max(t.g,t.b));gl_FragColor=vec4(t*1.15+.02,1.);}`});

// ---- what moves through the house: it brings its own colours and takes the light from where it is ----

const lamps = () => ({lamp: {value: Array.from({length: 12}, () => new THREE.Vector3(.5, .5, .5))}}), OVER = {transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor};
/** What a moving thing knows about its place: its lamps and what it mirrors. */
export const spot = () => ({...lamps(), ...probe()});
export const mirrors = (at, room) => { const p = probeOf(room); at.env.value = p.env.value; at.envAt.value.copy(p.envAt.value); at.envLo.value.copy(p.envLo.value); at.envHi.value.copy(p.envHi.value); at.envOn.value = p.envOn.value; };
export const puppet = (at, map, cord) => new THREE.ShaderMaterial({side: THREE.DoubleSide, defines: cord ? {PUPPET: 1, CORD: 1} : {PUPPET: 1}, vertexShader: VERT, fragmentShader: FRAG, uniforms: {...shared, ...at, map: {value: map || null}, cord: {value: new THREE.Vector3(...(cord || [0, 0, 0]))}}});
export const pane = at => new THREE.ShaderMaterial({...OVER, side: THREE.DoubleSide, defines: {PUPPET: 1}, vertexShader: GLASS_V, fragmentShader: GLASS_F, uniforms: {...shared, ...at}});
export const shade = () => new THREE.ShaderMaterial({...OVER, polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -2, uniforms: {dark: {value: .5}, hole: {value: 0}}, vertexShader: 'varying vec2 at;void main(){at=uv*2.-1.;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}', fragmentShader: 'uniform float dark,hole;varying vec2 at;void main(){float d=length(at);if(d<hole)discard;gl_FragColor=vec4(0.,0.,0.,dark*pow(max(0.,1.-d),1.6));}'});

/** His face: a panel of 168 by 126 dots. What it shows is worked out dot by dot, as in scripts/pub/pictures.py (face). The eyes are plain lights that move to where he looks; they never have an iris. */
export const screenOf = () => new THREE.ShaderMaterial({side: THREE.DoubleSide, uniforms: {...shared, mood: {value: 1}, eye: {value: new THREE.Vector2()}, open: {value: 1}, age: {value: 0}}, vertexShader: 'attribute vec3 facing;varying vec2 at;varying vec3 n,p;varying float far;void main(){at=uv;n=mat3(modelMatrix)*facing;vec4 w=modelMatrix*vec4(position,1.);p=w.xyz;vec4 v=viewMatrix*w;far=-v.z;gl_Position=projectionMatrix*v;}', fragmentShader: `uniform float mood,open,age;uniform vec2 eye;varying vec2 at;varying vec3 n,p;varying float far;${LIGHT}${SEND}
float oblong(vec2 q,vec2 b,float r){r=min(r,min(b.x,b.y));q=abs(q)-b+r;return length(max(q,0.))+min(max(q.x,q.y),0.)-r;}
float egg(vec2 q,vec2 b){float a=length(q/b),c=length(q/(b*b));return a*(a-1.)/max(c,1e-4);}
float line(vec2 q,vec2 a,vec2 b){vec2 v=b-a,u=q-a;return length(u-v*clamp(dot(u,v)/dot(v,v),0.,1.));}
float heart(vec2 q){q.x=abs(q.x);if(q.y+q.x>1.)return length(q-vec2(.25,.75))-.35355;vec2 a=q-vec2(0.,1.),b=q-.5*max(q.x+q.y,0.);return sqrt(min(dot(a,a),dot(b,b)))*sign(q.x-q.y);}
float shown(vec2 q){
 if(mood<.5){q-=eye*vec2(.050,.035);q.x=abs(q.x)-.215;return max(max(egg(q+vec2(0.,.030),vec2(.130,.125)),-egg(q+vec2(0.,.056),vec2(.096,.074))),-.030-q.y);}
 if(mood<1.5){float d=9.;for(int i=-1;i<2;i+=2){float s=float(i),w=.066*(1.-.22*max(0.,s*eye.x)),h=.098*(1.-.10*abs(eye.y))*max(open,.12);d=min(d,oblong(q-vec2(s*.190+eye.x*.085,eye.y*.060),vec2(w,h),w*.98));}return d;}
 if(mood<2.5){vec2 c=q-vec2(0.,.100);float a=atan(c.y,c.x),d=a>-.691&&a<3.016?abs(length(c)-.092):9.;d=min(min(d,line(q,vec2(.0709,.0414),vec2(.0389,.0030))),min(line(q,vec2(.0389,.0030),vec2(.0141,-.0354)),line(q,vec2(.0141,-.0354),vec2(0.,-.075))));d=min(d,length(c-vec2(-.0913,.0115)));return min(d-.031,length(q-vec2(0.,-.190))-.038);}
 if(mood<3.5){float k=.265*(1.+.07*pow(max(0.,sin(age*7.)),3.));return heart((q-vec2(0.,-.16+(.265-k)*.55))/k)*k;}
 if(mood<4.5){float x=mix(-.27,.32,fract(age*.42));return min(abs(oblong(q,vec2(.35,.085),.030))-.007,oblong(q-vec2((x-.320)*.5,0.),vec2((x+.320)*.5,.056),.012));}
 q.x=abs(q.x)-.215;return oblong(q+vec2(0.,.010),vec2(.112,.017),.017);}
void main(){vec2 D=vec2(168.,126.),cell=at*D;float wide=max(length(dFdx(cell)),length(dFdy(cell)));vec2 q=(mix((floor(cell)+.5)/D,at,smoothstep(.5,1.,wide))-.5)*vec2(1.,.75);float d=shown(q),lit=clamp(.5-d*168./max(1.,wide),0.,1.),halo=1./(1.+exp(d/.0165)),close=1./(1.+exp(d/.0052));
 vec3 c=ground(mix(vec3(9.,12.,14.)+halo*vec3(6.,62.,104.)+close*vec3(8.,46.,70.),vec3(104.,168.,255.),lit)/255.)*1.65;
 float k=1.-smoothstep(.12,.36,wide);if(k>0.){vec2 f=fract(cell);vec3 a=abs(f.x-vec3(.17,.5,.83));vec3 stripe=(1.-smoothstep(vec3(.11),vec3(.17),a))*3.1*smoothstep(0.,.08,f.y)*smoothstep(1.,.92,f.y);c*=mix(vec3(1.),stripe,k);}      // close up one sees what it is made of: red, green and blue, side by side
 c*=mix(.5,1.,clamp(dot(normalize(n),normalize(cameraPosition-p)),0.,1.));send(c,far);}`});

export const sky = inside => { const m = new THREE.Mesh(new THREE.SphereGeometry(300, 32, 20), new THREE.ShaderMaterial({side: THREE.BackSide, depthWrite: false, uniforms: {...shared, inside}, vertexShader: 'varying vec3 way;void main(){way=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
  fragmentShader: `varying vec3 way;uniform float day,inside;${LIGHT}${SEND}float dab(vec2 q){return fract(sin(dot(q,vec2(41.3,289.1)))*9758.5);}float brush(vec2 q){vec2 i=floor(q),f=fract(q);f=f*f*(3.-2.*f);return mix(mix(dab(i),dab(i+vec2(1.,0.)),f.x),mix(dab(i+vec2(0.,1.)),dab(i+1.),f.x),f.y);}
 void main(){vec3 w=normalize(way);float h=w.z,o=abs(w.y)+.35,a=w.x/o,v=w.z/o,y=v*.72+.05*brush(vec2(a*3.,v*2.)),s=.55*brush(vec2(a*4.5+17.*floor(y*16.),y*16.))+.45*brush(vec2(a*7.+3.,y*42.)),hair=brush(vec2(a*12.,y*260.)),t=clamp(smoothstep(-.02,.62,h)+(s-.5)*.55,0.,1.);      // a painted cloth, like everything outside: a wide brush, drawn across
 vec3 e=mix(vec3(.42,.35,.50),vec3(.09,.25,.43),t),d=mix(vec3(.90,.91,.90),vec3(.70,.79,.87),t);send(ground(mix(vec3(.035,.032,.03),mix(e,d,day)*(.86+.16*s+.12*hair),smoothstep(mix(-.13,-.004,inside),.004,h-inside*.16))),300.);}`})); m.geometry.rotateX(Math.PI / 2); m.renderOrder = -9; return m; };
export const picture = map => new THREE.ShaderMaterial({side: THREE.DoubleSide, uniforms: {...shared, map: {value: map}}, vertexShader: 'varying vec2 at;varying float far;void main(){at=uv;vec4 v=modelViewMatrix*vec4(position,1.);far=-v.z;gl_Position=projectionMatrix*v;}', fragmentShader: `uniform sampler2D map;varying vec2 at;varying float far;${LIGHT}${SEND}void main(){send(texture2D(map,at).rgb,far);}`});

// What a room throws back: the room itself, photographed once from its middle in all six directions. Blurred copies of it serve what is dull.
export function photograph(renderer, scene, room, at, lo, hi, side) {
  const t = new THREE.WebGLCubeRenderTarget(side, {type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, colorSpace: THREE.LinearSRGBColorSpace}), c = new THREE.CubeCamera(.05, 400, t); c.position.set(...at); scene.add(c); shared.raw.value = 1; shared.probing.value = 1; c.update(renderer, scene); shared.raw.value = 0; shared.probing.value = 0; scene.remove(c);
  const p = probeOf(room); p.env.value = t.texture; p.envAt.value.set(...at); p.envLo.value.set(...lo); p.envHi.value.set(...hi); p.envOn.value = 1;
}

// ---- from the scene to the screen ----

const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2)), flat = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1), one = new THREE.Scene(); one.add(quad); quad.frustumCulled = false;
export function pass(renderer, mat, to) { quad.material = mat; const auto = renderer.autoClear; renderer.autoClear = false; renderer.setRenderTarget(to || null); renderer.render(one, flat); renderer.autoClear = auto; }
export const screenful = (frag, uniforms) => new THREE.ShaderMaterial({depthTest: false, depthWrite: false, uniforms, vertexShader: 'varying vec2 at;void main(){at=uv;gl_Position=vec4(position.xy,0.,1.);}', fragmentShader: 'varying vec2 at;' + frag});
export const target = (w, h, more = {}) => new THREE.WebGLRenderTarget(Math.max(1, Math.round(w)), Math.max(1, Math.round(h)), {type: THREE.HalfFloatType, depthBuffer: false, magFilter: THREE.LinearFilter, minFilter: THREE.LinearFilter, ...more});

/** The film the stills were shot on: a small cube of colours that comes with his round. */
export const load = f => { if (!f) return; const d = Uint8Array.from(atob(f.data), c => c.charCodeAt(0)), q = new Uint8Array(d.length / 3 * 4); for (let i = 0, j = 0; i < d.length; i += 3, j += 4) { q[j] = d[i]; q[j + 1] = d[i + 1]; q[j + 2] = d[i + 2]; q[j + 3] = 255; } const t = new THREE.Data3DTexture(q, f.cells, f.cells, f.cells); t.minFilter = t.magFilter = THREE.LinearFilter; t.needsUpdate = true; shared.stock.value = t; shared.stops.value.set(f.cells, f.lo, f.hi - f.lo); };

/** The glow round lamps: what is brighter than white, made smaller and smaller, then added up again. wide: also drawn out sideways, as in an anamorphic lens. */
export class Glow {
  constructor() {
    const v = x => ({value: x}); this.size = '';
    this.first = screenful('uniform sampler2D map;uniform vec2 dot_;void main(){vec3 c=vec3(0.);for(int y=0;y<2;y++)for(int x=0;x<2;x++){vec3 q=texture2D(map,at+(vec2(x,y)-.5)*dot_*2.).rgb;q=min(q,vec3(12.));c+=q*smoothstep(.75,1.6,max(q.r,max(q.g,q.b)))/(1.+.12*max(q.r,max(q.g,q.b)));}gl_FragColor=vec4(c*.25,1.);}', {map: v(null), dot_: v(new THREE.Vector2())});
    this.down = screenful('uniform sampler2D map;uniform vec2 dot_;void main(){vec3 c=texture2D(map,at).rgb*.4;for(int i=0;i<4;i++)c+=texture2D(map,at+vec2(i<2?-1.:1.,i%2==0?-1.:1.)*dot_).rgb*.15;gl_FragColor=vec4(c,1.);}', {map: v(null), dot_: v(new THREE.Vector2())});
    this.up = screenful('uniform sampler2D map,less;uniform vec2 dot_;void main(){vec3 c=vec3(0.);for(int y=-1;y<2;y++)for(int x=-1;x<2;x++)c+=texture2D(less,at+vec2(x,y)*dot_).rgb*(x==0?2.:1.)*(y==0?2.:1.);gl_FragColor=vec4(texture2D(map,at).rgb+c/16.*.85,1.);}', {map: v(null), less: v(null), dot_: v(new THREE.Vector2())});
    this.side = screenful('uniform sampler2D map;uniform float reach;void main(){vec3 c=vec3(0.);float n=0.;for(int i=-12;i<13;i++){float k=exp(-float(i*i)/40.);c+=texture2D(map,at+vec2(float(i)*reach,0.)).rgb*k;n+=k;}gl_FragColor=vec4(c/n,1.);}', {map: v(null), reach: v(.01)});
  }
  fit(w, h) { const k = `${w}x${h}`; if (k === this.size) return; this.size = k; [...(this.a || []), ...(this.b || []), ...(this.s || [])].forEach(t => t.dispose()); const n = Math.max(3, Math.min(6, Math.floor(Math.log2(h / 12)))); this.a = Array.from({length: n}, (_, i) => target(w >> i + 1, h >> i + 1)); this.b = this.a.slice(0, -1).map(t => target(t.width, t.height)); this.s = [target(w >> 3, h >> 2), target(w >> 3, h >> 2)]; }
  make(renderer, from, wide = false) {
    this.fit(from.width, from.height); let at = from; this.a.forEach((t, i) => { const m = i ? this.down : this.first; m.uniforms.map.value = at.texture; m.uniforms.dot_.value.set(1 / at.width, 1 / at.height); pass(renderer, m, t); at = t; });
    for (let i = this.b.length - 1; i >= 0; i--) { const u = this.up.uniforms; u.map.value = this.a[i].texture; u.less.value = at.texture; u.dot_.value.set(1 / at.width, 1 / at.height); pass(renderer, this.up, this.b[i]); at = this.b[i]; }
    if (wide) { const u = this.side.uniforms; u.map.value = this.a[1].texture; u.reach.value = .006; pass(renderer, this.side, this.s[0]); u.map.value = this.s[0].texture; u.reach.value = .026; pass(renderer, this.side, this.s[1]); }
    return [at.texture, wide ? this.s[1].texture : null];
  }
}

/** The full picture when one walks: a clean frame, a little glow, a trace of grain. */
export class Walking {
  constructor() { this.glow = new Glow(); const v = x => ({value: x}); this.last = screenful(`uniform sampler2D map,glow;uniform float time,ratio;${LIGHT}float grain(vec2 q){return fract(sin(dot(q,vec2(12.9898,78.233))+time)*43758.5453);}void main(){vec3 c=texture2D(map,at).rgb+texture2D(glow,at).rgb*.055;vec2 q=(at-.5)*vec2(min(ratio,1.6),1.);c*=1.-.20*smoothstep(.35,1.1,length(q)*1.25);vec3 o=screen(film(c));gl_FragColor=vec4(o+(grain(gl_FragCoord.xy)-.5)*.022,1.);}`, {map: v(null), glow: v(null), time: v(0), ratio: v(1)}); }
  draw(renderer, scene, camera, w, h, samples) {
    const k = `${w}x${h}x${samples}`; if (k !== this.size) { this.size = k; this.t?.dispose(); this.t = target(w, h, {depthBuffer: true, samples}); } shared.raw.value = 1; renderer.setRenderTarget(this.t); renderer.render(scene, camera); shared.raw.value = 0;
    const [g] = this.glow.make(renderer, this.t), u = this.last.uniforms; u.map.value = this.t.texture; u.glow.value = g; u.time.value = shared.time.value % 10; u.ratio.value = w / h; pass(renderer, this.last, null);
  }
}
