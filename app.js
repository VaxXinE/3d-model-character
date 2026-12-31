// Arya 3D Studio: viewer karakter real-time (three.js)
import * as T from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
const $=i=>document.getElementById(i),V=(x=0,y=0,z=0)=>new T.Vector3(x,y,z),clamp=T.MathUtils.clamp,lerp=T.MathUtils.lerp;
const phone=matchMedia('(max-width:819px)'),calm=matchMedia('(prefers-reduced-motion:reduce)').matches;
const S={mode:'final',wire:false,bones:false,rough:0,sss:1,pose:'santai',expr:'senyum',ik:false,idle:!calm,blink:true,gaze:true,
 key:1,fill:1,rim:1,keyOn:true,fillOn:true,rimOn:true,angle:-38,shadow:'pcf',soft:4,dof:true,aperture:.5,frame:'half',lens:60,blazer:true,bokeh:true,bg:'#8e9fd2'};

// ---------- renderer, target HDR + depth
const canvas=$('c'),R=new T.WebGLRenderer({canvas,antialias:false,powerPreference:'high-performance'});
R.shadowMap.enabled=true;R.shadowMap.type=T.PCFShadowMap;
const scene=new T.Scene(),cam=new T.PerspectiveCamera(24,9/16,.1,40);
const rt=new T.WebGLRenderTarget(4,4,{type:T.HalfFloatType,samples:4,depthTexture:new T.DepthTexture(4,4,T.UnsignedIntType)});
const ctl=new OrbitControls(cam,canvas);ctl.enableDamping=true;ctl.dampingFactor=.08;ctl.minDistance=.7;ctl.maxDistance=7.5;ctl.maxPolarAngle=1.62;ctl.minPolarAngle=.7;ctl.enablePan=false;

// ---------- post: depth of field + tone mapping
const post=new T.ShaderMaterial({depthTest:false,depthWrite:false,uniforms:{tC:{value:rt.texture},tD:{value:rt.depthTexture},px:{value:new T.Vector2()},focus:{value:2},ap:{value:0},near:{value:.1},far:{value:40},raw:{value:0},exp:{value:1}},
vertexShader:'varying vec2 u;void main(){u=uv;gl_Position=vec4(position.xy,0.,1.);}',
fragmentShader:`varying vec2 u;uniform sampler2D tC,tG;uniform vec2 px;uniform float focus,ap,raw,exp;
float coc(float z){return clamp(ap*(z-focus)/z,-1.,1.)*26.;}               // lingkar blur lensa tipis, px @ tinggi 1000
vec3 agx(vec3 c){c=max(c*exp,0.);                                         // filmic (ACES fit, Hill)
 c=mat3(.59719,.076,.0284,.35458,.90834,.13383,.04823,.01566,.83777)*c;vec3 a=c*(c+.0245786)-.000090537,b=c*(.983729*c+.4329510)+.238081;c=a/b;
 return clamp(mat3(1.60475,-.10208,-.00327,-.53108,1.10813,-.07276,-.07367,-.00605,1.07602)*c,0.,1.);}
void main(){vec3 c=texture2D(tC,u).rgb;
 if(ap>0.){float z=texture2D(tG,u).a,cc=abs(coc(z)),s=1./px.y*px.y/1000.;vec3 sum=c;float tot=1.;
  for(int i=1;i<TAPS;i++){float r=sqrt(float(i)/float(TAPS))*26.,a=float(i)*2.39996;vec2 p=u+vec2(cos(a),sin(a))*r*px.y/1000./px;
   vec4 q4=texture2D(tG,p);vec3 q=q4.rgb;float zq=q4.a,cq=abs(coc(zq));if(zq>z)cq=clamp(cq,0.,cc*2.);float w=smoothstep(r-1.5,r+1.5,cq);sum+=mix(sum/tot,q,w);tot+=1.;}
  c=sum/tot;}
 if(raw<.5){c=agx(c);c=mix(c*12.92,1.055*pow(c,vec3(1./2.4))-.055,step(.0031308,c));vec2 v=u-.5;c*=1.-.28*dot(v,v);c+=(fract(sin(dot(gl_FragCoord.xy,vec2(12.9898,78.233)))*43758.5453)-.5)/200.;}
 gl_FragColor=vec4(c,1.);}`,defines:{TAPS:phone.matches?56:90}});
const quad=new T.Mesh(new T.PlaneGeometry(2,2),post),pscene=new T.Scene(),pcam=new T.Camera();quad.frustumCulled=false;pscene.add(quad);

const pre=new T.ShaderMaterial({depthTest:false,depthWrite:false,uniforms:{tC:post.uniforms.tC,tD:post.uniforms.tD,px:post.uniforms.px,near:post.uniforms.near,far:post.uniforms.far},vertexShader:post.vertexShader,
fragmentShader:`varying vec2 u;uniform sampler2D tC,tD;uniform vec2 px;uniform float near,far;void main(){float d=1.;for(int i=-1;i<2;i++)for(int j=-1;j<2;j++)d=min(d,texture2D(tD,u+vec2(i,j)/px).x);gl_FragColor=vec4(min(texture2D(tC,u).rgb,vec3(14.)),near*far/(far-d*(far-near)));}`}); // warna + kedalaman terdekat
const rt2=new T.WebGLRenderTarget(4,4,{type:T.HalfFloatType,depthBuffer:false});post.uniforms.tG={value:rt2.texture};

// ---------- studio
const cycMat=new T.MeshStandardMaterial({color:S.bg,roughness:.92,side:T.DoubleSide,emissive:S.bg,emissiveIntensity:.32});
{const pts=[];for(let i=0;i<=16;i++){const a=i/16*Math.PI/2;pts.push([-2.6-1.4*Math.sin(a),1.4-1.4*Math.cos(a)])}
 const prof=[[7,0],...pts,[-4,9]],pos=[],idx=[];prof.forEach(([z,y])=>pos.push(-14,y,z,14,y,z));for(let i=0;i<prof.length-1;i++){const a=2*i;idx.push(a,a+1,a+3,a,a+3,a+2)}
 const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(pos,3));g.setIndex(idx);g.computeVertexNormals();const m=new T.Mesh(g,cycMat);m.receiveShadow=true;m.name='cyc';scene.add(m);S.cyc=m}
const bokeh=new T.Group();scene.add(bokeh);
{const r=(i)=>{const x=Math.sin(i*127.1)*43758.5;return x-Math.floor(x)},g=new T.SphereGeometry(.035,12,8);
 for(let i=0;i<34;i++){const m=new T.Mesh(g,new T.MeshBasicMaterial({color:new T.Color().setHSL([.09,.12,.95,.6][i%4],.75,.62).multiplyScalar(2.2+r(i)*3)}));m.position.set((r(i+50)-.5)*5.2,.5+r(i+90)*2.5,-3.1+r(i+20)*.5);bokeh.add(m)}}
{const e=new T.Scene(),box=(x,y,z,w,h,c)=>{const m=new T.Mesh(new T.PlaneGeometry(w,h),new T.MeshBasicMaterial({color:new T.Color(...c),side:2}));m.position.set(x,y,z);m.lookAt(0,0,0);e.add(m)};
 e.background=new T.Color(.20,.21,.25);box(-4,3,4,3,3,[7,6.6,6]);box(5,1.5,3,2.5,4,[1.6,1.8,2.2]);box(3,3.5,-5,2,4,[5,5,5.6]);box(-5,1,-4,1.5,5,[3,3,3.4]);box(0,6,0,5,5,[1.6,1.6,1.7]);box(0,-4,0,12,12,[.16,.14,.14]);
 const p=new T.PMREMGenerator(R);scene.environment=p.fromScene(e,.03).texture;scene.environmentIntensity=.5}
// three-point lighting
const spot=(c,a,pen)=>{const l=new T.SpotLight(c,1,0,a,pen,2);scene.add(l,l.target);l.target.position.set(0,1.25,0);return l};
const keyL=spot('#fff1e2',.42,.6),fillL=spot('#dbe5ff',.6,1),rimL=spot('#ffffff',.42,.7);
rimL.castShadow=true;rimL.shadow.mapSize.set(1024,1024);rimL.shadow.camera.near=1;rimL.shadow.camera.far=7;rimL.shadow.bias=-.0004;rimL.shadow.normalBias=.015;
keyL.castShadow=true;keyL.shadow.mapSize.set(2048,2048);keyL.shadow.camera.near=1.2;keyL.shadow.camera.far=8;keyL.shadow.bias=-.00025;keyL.shadow.normalBias=.012;
fillL.position.set(2.4,1.7,2.6);rimL.position.set(1.5,2.6,-2.1);
function lights(){const a=S.angle*Math.PI/180;keyL.position.set(Math.sin(a)*3.3,2.75,Math.cos(a)*3.3);keyL.intensity=S.keyOn?S.key*62:0;fillL.intensity=S.fillOn?S.fill*11:0;rimL.intensity=S.rimOn?S.rim*60:0;keyL.castShadow=S.shadow!=='off'&&S.keyOn;keyL.shadow.radius=S.soft;rimL.castShadow=S.shadow!=='off'&&S.rimOn&&!S.lite;rimL.shadow.radius=2;
 const t=S.shadow==='pcf'?T.PCFShadowMap:T.BasicShadowMap;if(R.shadowMap.type!==t){R.shadowMap.type=t;for(const l of[keyL,rimL]){l.shadow.map?.dispose();l.shadow.map=null}scene.traverse(o=>o.material&&(o.material.needsUpdate=true))}}

// ---------- material
const uRough={value:0},uSSS={value:1},meshes=[],M={};
const LP=T.ShaderChunk.lights_physical_pars_fragment;
function skin(m){m.onBeforeCompile=s=>{s.uniforms.uRough=uRough;s.uniforms.uSSS=uSSS;s.fragmentShader='uniform float uRough,uSSS;\n'+s.fragmentShader
  // subsurface scattering pendekatan: terminator cahaya melebar & memerah
  .replace('#include <lights_physical_pars_fragment>',LP.replace('reflectedLight.directDiffuse += irradiance * diffuseBRDF * ( 1.0 - F );',
  `float rawNL=dot(geometryNormal,directLight.direction);vec3 wr=vec3(.26,.10,.05)*uSSS;vec3 ss=clamp((rawNL+wr)/((1.+wr)*(1.+wr)),0.,1.);reflectedLight.directDiffuse += ss*directLight.color*diffuseBRDF*(1.0-F);`))
  .replace('#include <roughnessmap_fragment>','#include <roughnessmap_fragment>\nroughnessFactor=clamp(roughnessFactor+uRough,.04,1.);')}}
function rough(m,extra){m.onBeforeCompile=s=>{s.uniforms.uRough=uRough;s.fragmentShader='uniform float uRough;\n'+s.fragmentShader.replace('#include <roughnessmap_fragment>','#include <roughnessmap_fragment>\nroughnessFactor=clamp(roughnessFactor+uRough,.04,1.);');extra?.(s)}}
function setup(mesh){const o=mesh.material,n=o.name,p=new T.MeshPhysicalMaterial();T.MeshStandardMaterial.prototype.copy.call(p,o);p.defines={STANDARD:'',PHYSICAL:''};p.name=n;p.vertexColors=true;p.polygonOffset=true;p.polygonOffsetFactor=1;p.polygonOffsetUnits=1;
 const an=R.capabilities.getMaxAnisotropy();[p.map,p.normalMap].forEach(t=>t&&(t.anisotropy=Math.min(8,an)));
 if(n.startsWith('Kulit')){skin(p);p.normalScale.set(.8,.8);p.specularIntensity=.75;p.sheen=.05;p.sheenRoughness=.45;p.sheenColor.set('#ffd9c4')}
 else if(n==='Mata'){rough(p);p.roughness=.3;p.clearcoat=1;p.clearcoatRoughness=.03;p.envMapIntensity=1.3}
 else if(n==='Rambut'){p.roughness=.4;p.anisotropy=.8;p.specularIntensity=.55;p.alphaTest=.24;p.alphaToCoverage=true;p.map.anisotropy=4;
  rough(p,s=>{s.fragmentShader=s.fragmentShader.replace('#include <map_fragment>','#include <map_fragment>\n{vec2 ts=vMapUv*1024.;float lv=max(0.,.5*log2(max(dot(dFdx(ts),dFdx(ts)),dot(dFdy(ts),dFdy(ts)))));diffuseColor.a*=1.+lv*.28;}').replace('#include <opaque_fragment>','outgoingLight=min(outgoingLight,vec3(1.1))*mix(.12,1.,smoothstep(.2,.85,vColor.r));\n#include <opaque_fragment>')})}
 else{rough(p);if(['Atasan','Celana','Blazer'].includes(n)){p.sheen=n==='Blazer'?.45:.25;p.sheenRoughness=.6;p.sheenColor.copy(p.color).lerp(new T.Color('#fff'),.35);p.normalScale.setScalar(n==='Atasan'?.8:.55)}}
 M[n]=p;return p}
const checkTex=(()=>{const c=document.createElement('canvas');c.width=c.height=1024;const x=c.getContext('2d');x.font='500 44px system-ui';x.textAlign='center';x.textBaseline='middle';
 for(let i=0;i<16;i++)for(let j=0;j<16;j++){const d=(i+j)%2;x.fillStyle=d?`hsl(${i*22} 72% 58%)`:'#f3f3f3';x.fillRect(i*64,j*64,64,64);x.fillStyle=d?'#fff':'#333';x.font='500 24px system-ui';x.fillText('ABCDEFGHIJKLMNOP'[j]+(i+1),i*64+32,j*64+33)}
 const t=new T.CanvasTexture(c);t.colorSpace=T.SRGBColorSpace;t.wrapS=t.wrapT=T.RepeatWrapping;t.anisotropy=8;return t})();
const checkFab=checkTex.clone();checkFab.repeat.set(.2,.2);
const alt={};
function altMat(mesh,mode){const b=mesh.userData.mat,k=mode+b.name;if(alt[k])return alt[k];let m;const hair=b.name==='Rambut',po={polygonOffset:true,polygonOffsetFactor:1,polygonOffsetUnits:1,side:b.side};
 if(mode==='clay'||mode==='uv'){m=new T.MeshStandardMaterial({color:mode==='uv'?'#fff':'#b9b4ae',map:mode==='uv'?(['Atasan','Celana','Blazer'].includes(b.name)?checkFab:checkTex):null,normalMap:b.normalMap,roughness:.6,vertexColors:mode==='clay',...po});m.normalScale.copy(b.normalScale);rough(m)}
 else if(mode==='normal'){m=new T.MeshBasicMaterial({map:b.normalMap,color:b.normalMap?'#fff':new T.Color(.5,.5,1),...po})}
 else if(mode==='rough'){m=new T.MeshBasicMaterial({map:b.roughnessMap,color:new T.Color().setScalar(b.roughnessMap?1:b.roughness),...po});m.onBeforeCompile=s=>{s.uniforms.uRough=uRough;s.fragmentShader='uniform float uRough;\n'+s.fragmentShader.replace('#include <map_fragment>',b.roughnessMap?'diffuseColor.rgb=vec3(clamp(texture2D(map,vMapUv).g+uRough,.04,1.));':'diffuseColor.rgb=clamp(diffuseColor.rgb+uRough,.04,1.);')};m.customProgramCacheKey=()=>'r'+!!b.roughnessMap}
 else m=new T.MeshBasicMaterial({vertexColors:true,...po});
 return alt[k]=m}
function mode(){const raw=!['final','clay','uv'].includes(S.mode);post.uniforms.raw.value=+raw;S.cyc.visible=!raw;scene.background=raw?new T.Color(.13,.135,.16):null;bokeh.visible=S.bokeh&&!raw&&S.bg!=='#00b140';
 for(const m of meshes){m.material=S.mode==='final'?m.userData.mat:altMat(m,S.mode);m.geometry.setAttribute('color',S.mode==='weights'?m.userData.wcol:m.userData.ao);m.userData.wire.visible=S.wire}
 if(rig.helper)rig.helper.visible=S.bones;handles.visible=S.ik}

// ---------- rig: linear blend skinning (GPU) + two-bone IK
const rig={b:{},bind:{},len:{}},handles=new T.Group();scene.add(handles);
const Q=()=>new T.Quaternion(),q1=Q(),q2=Q(),m1=new T.Matrix4(),m2=new T.Matrix4();
const basis=(d,n)=>{const x=d.clone().normalize(),z=n.clone().addScaledVector(x,-n.dot(x)).normalize();return new T.Matrix4().makeBasis(x,V().crossVectors(z,x),z)};
const rotFrom=(d0,n0,d1,n1)=>Q().setFromRotationMatrix(basis(d1,n1).multiply(basis(d0,n0).transpose()));
const wq=b=>b.getWorldQuaternion(Q()),wp=b=>b.getWorldPosition(V());
function setWorldQ(b,q){b.quaternion.copy(wq(b.parent).invert().multiply(q));b.updateMatrixWorld(true)}
function twoBoneIK(A,B,C,target,pole,axis0){ // solusi analitik: hukum kosinus + arah pole
 const P0=rig.bind,a=wp(A),d1=P0[B.name].clone().sub(P0[A.name]),d2=P0[C.name].clone().sub(P0[B.name]),l1=d1.length(),l2=d2.length();
 const to=target.clone().sub(a);let L=clamp(to.length(),Math.abs(l1-l2)+.02,(l1+l2)*.9985);const dir=to.normalize();
 const cosA=clamp((l1*l1+L*L-l2*l2)/(2*l1*L),-1,1),up=pole.clone().addScaledVector(dir,-pole.dot(dir)).normalize();
 const mid=a.clone().addScaledVector(dir,l1*cosA).addScaledVector(up,l1*Math.sqrt(1-cosA*cosA)),end=a.clone().addScaledVector(dir,L);
 const n1=V().crossVectors(up,dir).normalize(),n0=axis0;                   // poros engsel siku/lutut
 setWorldQ(A,rotFrom(d1,n0,mid.clone().sub(a),n1));setWorldQ(B,rotFrom(d2,n0,end.sub(mid),n1))}

// pose: target IK tangan/kaki, arah jari (f), arah telapak (n), tekukan jari (c), telunjuk (i)
const REL=s=>({p:[s*.245,.955,.055],o:[s*.45,0,-1],f:[s*.05,-1,.16],n:[-s,-.05,-.1],c:.32,i:.22});
const POSES={
 santai:{name:'Santai',hip:[.028,-.012,0],hr:[0,.10,.045],sp:[.02,-.04,-.05],hd:[.02,-.05,.05],L:{p:[.212,1.10,.045],o:[1,.05,-.55],f:[-.55,-.55,.62],n:[-.75,.05,-.65],c:.5,i:.36},R:REL(-1),fL:[.085,0,-.01,.12],fR:[-.12,0,.05,-.38]},
 nyapa:{name:'Nyapa',hip:[-.012,-.006,0],hr:[0,-.08,-.02],sp:[.0,.05,.02],hd:[.0,.05,.09],L:REL(1),R:{p:[-.185,1.47,.27],o:[-.5,-1,-.25],f:[-.12,1,.05],n:[.12,-.05,1],c:.08,i:.04,wave:1},fL:[.095,0,.03,.2],fR:[-.09,0,-.01,-.16]},
 jelasin:{name:'Jelasin',hip:[0,-.008,0],hr:[0,.04,0],sp:[.04,-.02,0],hd:[.03,-.02,-.03],L:{p:[.15,1.21,.315],o:[.9,-.7,-.5],f:[.12,.45,.9],n:[-.45,.75,-.25],c:.22,i:.1,talk:1},R:{p:[-.135,1.18,.31],o:[-.9,-.7,-.5],f:[-.05,.4,.9],n:[.75,.6,-.2],c:.26,i:.14,talk:1.6},fL:[.095,0,.03,.16],fR:[-.095,0,-.01,-.2]},
 nunjuk:{name:'Nunjuk',hip:[.02,-.01,0],hr:[0,-.06,.03],sp:[0,-.03,-.03],hd:[0,-.10,.05],L:{p:[.212,1.10,.045],o:[1,.05,-.55],f:[-.55,-.55,.62],n:[-.75,.05,-.65],c:.5,i:.36},R:{p:[-.19,1.455,.275],o:[-.5,-1,-.2],f:[-.38,.92,.08],n:[.25,.05,1],c:1.35,i:.03},fL:[.09,0,-.01,.14],fR:[-.11,0,.05,-.3]},
 mikir:{name:'Mikir',hip:[.02,-.01,0],hr:[0,.08,.03],sp:[.03,-.02,-.03],hd:[.07,.06,-.07],L:{p:[-.035,1.165,.235],o:[1,-.6,.1],f:[-1,.08,-.05],n:[0,.25,-1],c:.3,i:.25},R:{p:[-.066,1.452,.222],o:[-.45,-1,.2],f:[.30,.85,-.32],n:[.55,-.05,-.8],c:1.15,i:.75},fL:[.085,0,-.01,.12],fR:[-.115,0,.05,-.35]},
 rig:{name:'A-pose',bind:1}};
const limb={};let cur=null;const custom={};
const flat=p=>{const o={hip:V(...p.hip),hr:V(...p.hr),sp:V(...p.sp),hd:V(...p.hd),fL:new T.Vector4(...p.fL),fR:new T.Vector4(...p.fR),bind:0};for(const s of'LR'){const h=p[s];o[s]={p:V(...h.p),o:V(...h.o).normalize(),f:V(...h.f).normalize(),n:V(...h.n).normalize(),c:h.c,i:h.i,wave:h.wave||0,talk:h.talk||0}}return o};
function mixPose(c,t,k){for(const x of['hip','hr','sp','hd','fL','fR'])c[x].lerp(t[x],k);for(const s of'LR'){for(const x of['p','o','f','n'])c[s][x].lerp(t[s][x],k);for(const x of['c','i','wave','talk'])c[s][x]=lerp(c[s][x],t[s][x],k)}}
const FING=['index','middle','ring','pinky'];
function solve(t,dt){const b=rig.b;if(!b.head)return;
 for(const k in b)b[k].quaternion.identity();b.pelvis.position.copy(rig.pel);
 if(POSES[S.pose].bind&&!Object.keys(custom).length){b.Root.updateMatrixWorld(true);cur=null;return}
 const tg=flat(POSES[S.pose].bind?POSES.santai:POSES[S.pose]);if(!cur)cur=tg;else mixPose(cur,tg,1-Math.exp(-dt*5.5));
 const c=cur,id=S.idle?1:0,br=Math.sin(t*1.55)*id,sw=Math.sin(t*.55)*id,sw2=Math.sin(t*.37+1)*id,E=(x,y,z)=>Q().setFromEuler(new T.Euler(x,y,z));
 b.pelvis.position.add(c.hip).add(V(sw*.006,br*.0012,sw2*.004));b.pelvis.quaternion.copy(E(c.hr.x,c.hr.y+sw2*.015,c.hr.z+sw*.008));
 b.spine_01.quaternion.copy(E(c.sp.x*.4,c.sp.y*.3,c.sp.z*.6-sw*.004));b.spine_02.quaternion.copy(E(c.sp.x*.3-br*.006,c.sp.y*.4,c.sp.z*.7));b.spine_03.quaternion.copy(E(c.sp.x*.3-br*.010,c.sp.y*.4+sw*.01,c.sp.z*.5));
 b.neck_01.quaternion.copy(E(c.hd.x*.4+br*.005,c.hd.y*.4,c.hd.z*.45));b.head.quaternion.copy(E(c.hd.x*.6+Math.sin(t*.9)*.012*id,c.hd.y*.6+Math.sin(t*.43)*.03*id,c.hd.z*.55+Math.sin(t*.61+2)*.012*id));
 b.Root.updateMatrixWorld(true);
 // kepala ikut kamera sedikit
 if(S.gaze){const h=b.head,l=h.parent.worldToLocal(cam.position.clone()).sub(h.position),y=clamp(Math.atan2(l.x,l.z),-.75,.75),x=clamp(Math.atan2(l.y-.05,Math.hypot(l.x,l.z)),-.35,.35);rig.hy=lerp(rig.hy||0,y,1-Math.exp(-dt*4));rig.hx=lerp(rig.hx||0,x,1-Math.exp(-dt*4));h.quaternion.premultiply(E(-rig.hx*.45,rig.hy*.5,0));h.updateMatrixWorld(true)}
 for(const s of'LR'){const e=s.toLowerCase(),sg=s==='L'?1:-1,h=c[s],hand=b['hand_'+e];
  const tp=custom['h'+s]?custom['h'+s].clone():h.p.clone();const f=h.f.clone(),n=h.n.clone();
  if(!custom['h'+s]){tp.x+=c.hip.x*.6;tp.y+=br*.002;
   if(h.wave>.01){const w=Math.sin(t*6.2)*id*h.wave;tp.x+=w*.03;f.x+=w*.26}
   if(h.talk>.01){const p=s==='L'?0:1.7;tp.add(V(Math.sin(t*1.3+p)*.018,Math.sin(t*2.1+p)*.022,Math.sin(t*1.7+p)*.016).multiplyScalar(h.talk*id));f.y+=Math.sin(t*2.1+p+.6)*.14*h.talk*id}}
  const cl=b['clavicle_'+e];cl.quaternion.copy(E(0,0,sg*clamp((tp.y-1.32)*.75,0,.22)));cl.updateMatrixWorld(true);
  const ua=b['upperarm_'+e],la=b['lowerarm_'+e];twoBoneIK(ua,la,hand,tp,h.o,rig.elbow[s]);
  // tangan: arah jari + telapak; puntiran dibagi ke lengan bawah
  const want=rotFrom(rig.hf[s],rig.hn[s],f,n),laQ=wq(la),ax=rig.bind[hand.name].clone().sub(rig.bind[la.name]).normalize(),rel=laQ.clone().invert().multiply(want),pr=ax.dot(V(rel.x,rel.y,rel.z)),tw=new T.Quaternion(ax.x*pr,ax.y*pr,ax.z*pr,rel.w).normalize();if(tw.w<0)tw.set(-tw.x,-tw.y,-tw.z,-tw.w);
  setWorldQ(la,laQ.multiply(Q().slerp(tw,.6)));setWorldQ(hand,want);
  const cx=V().crossVectors(rig.hf[s],rig.hn[s]).normalize();
  FING.forEach((g,gi)=>{const k=g==='index'?h.i:h.c*(1+gi*.05);[.85,1,.65].forEach((w,j)=>{const x=b[`${g}_0${j+1}_${e}`];x.quaternion.setFromAxisAngle(cx,k*w+.06);if(!j)x.quaternion.premultiply(Q().setFromAxisAngle(rig.hn[s],sg*(1.4-gi)*-.045*(1-Math.min(1,h.c))))})});
  const tc=Math.min(h.c,1);b['thumb_01_'+e].quaternion.setFromAxisAngle(cx,tc*.35).premultiply(Q().setFromAxisAngle(rig.hf[s],-sg*tc*.35));b['thumb_02_'+e].quaternion.setFromAxisAngle(cx,tc*.3);b['thumb_03_'+e].quaternion.setFromAxisAngle(cx,tc*.4);
  // kaki
  const ft=c['f'+s],foot=b['foot_'+e],ap=custom['f'+s]?custom['f'+s].clone():V(ft.x,rig.bind['foot_'+e].y+ft.y,rig.bind['foot_'+e].z+ft.z);
  twoBoneIK(b['thigh_'+e],b['calf_'+e],foot,ap,V(Math.sin(ft.w)*.6,0,1),V(1,0,0));setWorldQ(foot,E(0,ft.w-sg*.18,0));
 }
 b.Root.updateMatrixWorld(true)}
const HK={hL:'hand_l',hR:'hand_r',fL:'foot_l',fR:'foot_r'};
for(const k in HK){const m=new T.Mesh(new T.SphereGeometry(.026,20,14),new T.MeshBasicMaterial({color:k[0]==='h'?'#ffd23f':'#ff5a7a',depthTest:false,transparent:true,opacity:.9}));m.renderOrder=20;m.name=k;handles.add(m)}
const ray=new T.Raycaster(),mp=new T.Vector2();let drag=null;
const ptr=e=>{const r=canvas.getBoundingClientRect();mp.set((e.clientX-r.left)/r.width*2-1,1-(e.clientY-r.top)/r.height*2);cam.updateMatrixWorld();ray.setFromCamera(mp,cam)};
canvas.addEventListener('pointerdown',e=>{if(!S.ik)return;ptr(e);let best=null,bd=.075;for(const h of handles.children){const d=ray.ray.distanceToPoint(h.position);if(d<bd){bd=d;best=h}}
 if(best){drag=best;ctl.enabled=false;canvas.setPointerCapture(e.pointerId);drag.pl=new T.Plane().setFromNormalAndCoplanarPoint(cam.getWorldDirection(V()),best.position)}},true);
canvas.addEventListener('pointermove',e=>{if(!drag)return;ptr(e);const p=ray.ray.intersectPlane(drag.pl,V());if(p){if(drag.name[0]==='f')p.y=Math.max(p.y,rig.bind.foot_l.y);custom[drag.name]=p}});
for(const x of['pointerup','pointercancel'])canvas.addEventListener(x,()=>{drag=null;ctl.enabled=true});

// ---------- wajah: morph target
const EXPR={netral:{name:'Netral',v:{}},senyum:{name:'Senyum',v:{smile:.55,squint:.07,browInnerUp:.08}},ketawa:{name:'Ketawa',v:{smile:.85,jawOpen:.28,squint:.4,browUp:.15,upperUp:.45}},kaget:{name:'Kaget',v:{eyesWide:.8,browUp:.9,jawOpen:.5,funnel:.15}},
 pede:{name:'Pede',v:{smile:.34,browOuterUpL:.75,squint:.3,press:.12}},serius:{name:'Serius',v:{browDown:.5,squint:.2,press:.25}},sedih:{name:'Sedih',v:{browInnerUp:.9,frown:.55,squint:.12}},cium:{name:'Manyun',v:{pucker:.8,browUp:.15}}};
const SH={jawOpen:'Buka mulut',smile:'Senyum',lipsPart:'Bibir terbuka',pucker:'Monyong',funnel:'Corong (U/O)',press:'Bibir rapat',frown:'Cemberut',blinkL:'Kedip kiri',blinkR:'Kedip kanan',squint:'Mata menyipit',eyesWide:'Mata melebar',browUp:'Alis naik',browInnerUp:'Alis dalam naik',browOuterUpL:'Alis luar kiri naik',browDown:'Alis turun',upperUp:'Bibir atas naik',sneer:'Hidung mengerut'};
const face={},faceT={};for(const k in SH)face[k]=faceT[k]=0;
let nextBlink=2.5,bt=-1,sac=V(),sacN=0;
function faceStep(t,dt){const k=1-Math.exp(-dt*9);for(const n in face)face[n]=lerp(face[n],faceT[n],k);
 let bl=0;if(S.blink){if(bt<0&&t>nextBlink)bt=t;if(bt>=0){const x=(t-bt)/.17;bl=x<1?Math.sin(Math.min(1,x)*Math.PI):0;if(x>=1){bt=-1;nextBlink=t+1.6+Math.random()*3.6}}}
 for(const m of meshes){const d=m.morphTargetDictionary;if(!d)continue;for(const n in d){let v=face[n]??0;if(n==='blinkL'||n==='blinkR')v=Math.max(v,bl);m.morphTargetInfluences[d[n]]=v}}
 // bola mata menatap kamera + sakade kecil
 if(t>sacN){sacN=t+.7+Math.random()*1.9;sac.set((Math.random()-.5)*.045,(Math.random()-.5)*.025,0)}
 for(const e of'lr'){const b=rig.b['eye_'+e];if(!b)continue;let x=0,y=0;if(S.gaze){const l=b.parent.worldToLocal(cam.position.clone()).sub(b.position);y=clamp(Math.atan2(l.x,l.z),-.5,.5);x=-clamp(Math.atan2(l.y,Math.hypot(l.x,l.z)),-.32,.3)}
  if(S.idle){x+=sac.y;y+=sac.x}b.quaternion.setFromEuler(new T.Euler(x,y,0,'YXZ'));b.updateMatrixWorld(true)}}
const setExpr=n=>{S.expr=n;for(const k in faceT)faceT[k]=EXPR[n].v[k]||0};

// ---------- kamera
const FR={face:{name:'Wajah',y:1.555,h:.50},half:{name:'Setengah badan',y:1.30,h:1.10},full:{name:'Full body',y:.885,h:2.02}};
let fly=null;
function frame(n,now){S.frame=n;const f=FR[n],dir=now?V(-.10,.03,1).normalize():cam.position.clone().sub(ctl.target).normalize();if(!now)dir.y=clamp(dir.y,-.1,.2),dir.normalize();const d=f.h/2/Math.tan(cam.fov*Math.PI/360),t=V(0,f.y,.02);fly={t,p:t.clone().addScaledVector(dir,d)};if(now){ctl.target.copy(fly.t);cam.position.copy(fly.p);fly=null}}
function lens(mm){const old=Math.tan(cam.fov*Math.PI/360);S.lens=mm;cam.fov=2*Math.atan(24*.75/mm)*180/Math.PI*.62;const k=old/Math.tan(cam.fov*Math.PI/360),d=cam.position.clone().sub(ctl.target).multiplyScalar(k);cam.position.copy(ctl.target).add(d);cam.updateProjectionMatrix()}
let dpr=Math.min(devicePixelRatio||1,phone.matches?1.75:2),fixed=null;
function size(){let w,h;const r=$('wrap').getBoundingClientRect();if(fixed){[w,h]=fixed}else{w=Math.max(2,Math.round(r.width*dpr));h=Math.max(2,Math.round(r.height*dpr))}
 R.setPixelRatio(1);R.setSize(w,h,false);rt.setSize(w,h);rt2.setSize(w,h);post.uniforms.px.value.set(w,h);cam.aspect=w/h;
 const pane=phone.matches&&!fixed?$('ui').getBoundingClientRect().height*(h/r.height):0;if(pane)cam.setViewOffset(w,h,0,Math.round(pane/2),w,h);else cam.clearViewOffset();
 cam.zoom=pane?Math.max(.55,1-pane/h*.95):1;cam.updateProjectionMatrix()}
addEventListener('resize',size);

// ---------- UI
const ico={},UI={tampil:'Tampilan',wajah:'Wajah',pose:'Pose',cahaya:'Cahaya',kamera:'Kamera',gaya:'Gaya'};
const el=(t,p={},...k)=>{const e=document.createElement(t);for(const x in p)x in e?e[x]=p[x]:e.setAttribute(x,p[x]);e.append(...k);return e};
const chips=(o,get,set,id)=>{const d=el('div',{className:'chips'}),up=()=>[...d.children].forEach(b=>b.setAttribute('aria-pressed',get()===b.dataset.k));for(const k in o){const b=el('button',{type:'button',textContent:o[k],id:`${id}-${k}`,onclick(){set(k);up()}});b.dataset.k=k;d.append(b)}up();d.up=up;return d};
const swat=(list,get,set,id)=>{const d=el('div',{className:'chips'}),up=()=>[...d.children].forEach(b=>b.setAttribute('aria-pressed',get()===b.dataset.k));for(const [c,n] of list){const b=el('button',{type:'button',className:'sw',ariaLabel:n,title:n,id:`${id}-${c.slice(1)}`,onclick(){set(c);up()}});b.style.background=c;b.dataset.k=c;d.append(b)}up();return d};
const tog=(n,get,set,id)=>{const i=el('input',{type:'checkbox',id,checked:get(),onchange(){set(i.checked)}});const l=el('label',{className:'t'},n,i);l.up=()=>i.checked=get();return l};
const sl=(n,a,b,st,get,set,id)=>{const i=el('input',{type:'range',id,min:a,max:b,step:st,value:get(),oninput(){set(+i.value)}});const l=el('label',{},n,i);l.up=()=>i.value=get();return l};
const H=t=>el('h2',{textContent:t}),Pg=t=>el('p',{textContent:t}),names=o=>Object.fromEntries(Object.entries(o).map(([k,v])=>[k,v.name]));
const bind=k=>v=>{S[k]=v;mode();lights()};
const fs={};for(const k in SH)fs[k]=sl(SH[k],0,1,.01,()=>faceT[k],v=>{faceT[k]=v;S.expr='';ec.up()},'m-'+k);
const ec=chips(names(EXPR),()=>S.expr,k=>{setExpr(k);for(const x in fs)fs[x].up()},'ex');
const info=Pg(''),INFO={final:'Hasil akhir: kulit GGX + subsurface, rambut anisotropik, kain.',clay:'Bentuk mesh polos tanpa warna.',uv:'Kotak UV checker nempel di UV asli tiap bagian.',normal:'Peta normal tangent-space: pori, garis bibir, tenunan kain.',rough:'Peta roughness GGX. Makin gelap makin mengilap.',weights:'Bobot linear blend skinning. Tiap warna = satu tulang.',ao:'Ambient occlusion per vertex.'};info.textContent=INFO.final;
const panes={tampil:[H('Mode render'),chips({final:'Final',clay:'Clay',uv:'UV checker',normal:'Normal map',rough:'Roughness',weights:'Bobot tulang',ao:'AO'},()=>S.mode,k=>{S.mode=k;info.textContent=INFO[k];mode()},'md'),info,tog('Wireframe overlay',()=>S.wire,bind('wire'),'t-wire'),tog('Rangka tulang',()=>S.bones,bind('bones'),'t-bones'),sl('Roughness GGX',-.4,.4,.01,()=>S.rough,v=>{uRough.value=S.rough=v},'r-rough'),sl('Subsurface kulit',0,1.6,.01,()=>S.sss,v=>{uSSS.value=S.sss=v},'r-sss')],
 wajah:[H('Ekspresi'),ec,tog('Kedip otomatis',()=>S.blink,bind('blink'),'t-blink'),tog('Tatap kamera',()=>S.gaze,bind('gaze'),'t-gaze'),H('Blendshape'),...Object.values(fs)],
 pose:[H('Pose'),chips(names(POSES),()=>S.pose,k=>{S.pose=k;for(const x in custom)delete custom[x]},'ps'),tog('Gerak idle',()=>S.idle,bind('idle'),'t-idle'),tog('Titik IK (geser di layar)',()=>S.ik,bind('ik'),'t-ik'),Pg('Kuning = tangan, merah = kaki. Siku dan lutut dihitung otomatis pakai two-bone IK. Pilih pose lagi buat reset.')],
 cahaya:[H('Three-point lighting'),tog('Key light',()=>S.keyOn,bind('keyOn'),'t-key'),sl('Kuat key',0,2,.01,()=>S.key,bind('key'),'r-key'),sl('Arah key',-85,85,1,()=>S.angle,bind('angle'),'r-ang'),tog('Fill light',()=>S.fillOn,bind('fillOn'),'t-fill'),sl('Kuat fill',0,3,.01,()=>S.fill,bind('fill'),'r-fill'),tog('Rim light',()=>S.rimOn,bind('rimOn'),'t-rim'),sl('Kuat rim',0,3,.01,()=>S.rim,bind('rim'),'r-rim'),H('Bayangan'),chips({pcf:'PCF (halus)',basic:'Tanpa PCF',off:'Mati'},()=>S.shadow,bind('shadow'),'sd'),sl('Kelembutan PCF',0,10,.1,()=>S.soft,bind('soft'),'r-soft')],
 kamera:[H('Framing 9:16'),chips(names(FR),()=>S.frame,k=>frame(k),'fr'),sl('Lensa (mm)',35,120,1,()=>S.lens,lens,'r-lens'),H('Depth of field'),tog('Latar blur, fokus di mata',()=>S.dof,bind('dof'),'t-dof'),sl('Bukaan lensa',.05,1.5,.01,()=>S.aperture,bind('aperture'),'r-ap'),el('div',{id:'cap',hidden:true},H('Simpan'),el('div',{className:'chips'},el('button',{type:'button',id:'shot',textContent:'Foto 1080×1920'}),el('button',{type:'button',id:'vid',textContent:'Rekam video'})),el('p',{id:'capmsg',role:'status'}))],
 gaya:[tog('Pakai blazer',()=>S.blazer,v=>{S.blazer=v;for(const m of meshes)if(m.userData.mat.name==='Blazer')m.visible=v},'t-blz'),H('Warna blazer'),swat([['#cbbca4','Krem'],['#1d1e24','Hitam'],['#8b2f3c','Merah anggur'],['#7f93b8','Biru'],['#e9e7e4','Putih']],()=>S.cb||'#cbbca4',c=>{S.cb=c;tint('Blazer',c)},'cb'),H('Warna atasan'),swat([['#18181c','Hitam'],['#f0ece6','Putih'],['#a8465a','Rose'],['#5b6b8e','Denim']],()=>S.ct||'#18181c',c=>{S.ct=c;tint('Atasan',c)},'ct'),H('Warna celana'),swat([['#262a36','Navy'],['#101013','Hitam'],['#cfc4b2','Krem'],['#6d7078','Abu']],()=>S.cc||'#262a36',c=>{S.cc=c;tint('Celana',c)},'cc'),H('Latar studio'),swat([['#8e9fd2','Periwinkle'],['#e0785c','Koral'],['#c9cbd2','Abu terang'],['#23242e','Gelap'],['#00b140','Green screen']],()=>S.bg,c=>{S.bg=c;cycMat.color.set(c);const g=c==='#00b140';cycMat.emissive.set(c);cycMat.emissiveIntensity=g?.45:.32;mode()},'bg'),tog('Lampu bokeh di latar',()=>S.bokeh,bind('bokeh'),'t-bok')]};
const tint=(n,c)=>{M[n].color.set(c);M[n].sheenColor.set(c).lerp(new T.Color('#fff'),.35)};
let open=phone.matches?null:'tampil';
function tab(k){open=(open===k&&phone.matches)?null:k;for(const x in UI){$('p-'+x).hidden=x!==open;$('n-'+x).setAttribute('aria-expanded',x===open)}size()}
for(const k in UI){$('nav').append(el('button',{type:'button',id:'n-'+k,textContent:UI[k],onclick:()=>tab(k)}));$('panes').append(el('section',{id:'p-'+k,ariaLabel:UI[k],hidden:true},...panes[k]))}
$('panes').style.cssText=phone.matches?'':'flex:1;min-height:0;display:flex;flex-direction:column';
if(open){const o=open;open=null;tab(o)}

// ---------- simpan foto/video (izin unduhan milik halaman)
let dl=null,recd=null;window.claude?.use?.('downloads').then(d=>{if(d){dl=d;$('cap').hidden=false}}).catch(()=>{});
const say=t=>$('capmsg').textContent=t,save=async(blob,f)=>{try{await dl.save({filename:f,data:blob});say('Tersimpan: '+f)}catch(e){say('Belum tersimpan. Coba lagi ya.')}};
const fix=(w,h)=>{fixed=w?[w,h]:null;size()};
$('shot').onclick=()=>{fix(1080,1920);const hv=handles.visible;handles.visible=false;draw();handles.visible=hv;canvas.toBlob(b=>{fix();b?save(b,'arya.jpg'):say('Foto gagal dibuat di browser ini.')},'image/jpeg',.94)};
$('vid').onclick=()=>{if(recd){recd.stop();return}
 const ty=['video/mp4;codecs=avc1.42E01F','video/mp4','video/webm;codecs=vp9','video/webm'].find(x=>window.MediaRecorder?.isTypeSupported(x));if(!ty||!canvas.captureStream){say('Browser ini belum bisa merekam.');return}
 fix(720,1280);const ch=[],st=canvas.captureStream(30),t0=performance.now();recd=new MediaRecorder(st,{mimeType:ty,videoBitsPerSecond:9e6});recd.ondataavailable=e=>e.data.size&&ch.push(e.data);
 const tick=setInterval(()=>{const s=Math.floor((performance.now()-t0)/1000);$('rec').textContent=`Merekam ${s} dtk`;if(s>=60)recd?.stop()},250);
 recd.onstop=()=>{clearInterval(tick);st.getTracks().forEach(x=>x.stop());recd=null;$('rec').hidden=true;$('vid').textContent='Rekam video';fix();const b=new Blob(ch,{type:ty.split(';')[0]});b.size?save(b,ty.includes('mp4')?'arya.mp4':'arya.webm'):say('Rekaman kosong. Coba lagi ya.')};
 recd.start(500);$('rec').hidden=false;$('vid').textContent='Stop dan simpan';say('Ganti pose atau ekspresi sambil merekam. Maksimal 60 detik.')};

// ---------- loop
let last=0,slow=0,n=0;const eyeW=V();
function draw(){post.uniforms.near.value=cam.near;post.uniforms.far.value=cam.far;if(rig.b.eye_l){rig.b.eye_l.getWorldPosition(eyeW).add(wp(rig.b.eye_r)).multiplyScalar(.5);const f=eyeW.clone().applyMatrix4(cam.matrixWorldInverse);post.uniforms.focus.value=Math.max(.2,-f.z-.012)}
 const eq=1/(2*Math.tan(cam.fov*Math.PI/360));post.uniforms.ap.value=S.dof&&!post.uniforms.raw.value?S.aperture*eq*.42/Math.max(.6,post.uniforms.focus.value*.45):0;
 R.setRenderTarget(rt);R.render(scene,cam);if(post.uniforms.ap.value>0){quad.material=pre;R.setRenderTarget(rt2);R.render(pscene,pcam);quad.material=post}R.setRenderTarget(null);R.render(pscene,pcam)}
function loop(ms){requestAnimationFrame(loop);if(document.hidden)return;const raw=(ms-last)/1000,dt=Math.min(.05,raw),t=ms/1000;last=ms;
 if(fly){const k=1-Math.exp(-dt*6);ctl.target.lerp(fly.t,k);cam.position.lerp(fly.p,k);if(cam.position.distanceTo(fly.p)<.004)fly=null}
 ctl.update();cam.updateMatrixWorld();{const a=ctl.getAzimuthalAngle(),r=a-clamp(a,-.8,.8);S.cyc.rotation.y=bokeh.rotation.y=r}solve(t,dt);faceStep(t,dt);
 if(S.ik)for(const h of handles.children)h.position.copy(wp(rig.b[HK[h.name]]));
 draw();
 // jaga kelancaran di HP: turunkan resolusi kalau lambat
 if(!fixed&&raw<.5){slow+=raw;if(++n===45){const a=slow/n;n=slow=0;if(a>.036&&dpr>.9){dpr=Math.max(.9,dpr*.85);size()}else if(a>.036&&!S.lite){S.lite=1;lights();post.defines.TAPS=34;post.needsUpdate=true}}}}
canvas.addEventListener('pointerdown',()=>fly=null);

// ---------- muat model
// tekstur lewat <img>, bukan fetch(blob:), supaya aman di halaman dengan CSP ketat
new GLTFLoader().register(p=>{p.textureLoader=new T.TextureLoader(p.options.manager);return{name:'img-textures'}}).load('arya-web.glb',g=>{const root=g.scene;scene.add(root);root.updateMatrixWorld(true);root.traverse(o=>{if(o.isBone)rig.b[o.name]=o});
 for(const k in rig.b)rig.bind[k]=wp(rig.b[k]);rig.pel=rig.b.pelvis.position.clone();rig.elbow={};rig.hf={};rig.hn={};
 for(const s of'LR'){const e=s.toLowerCase(),B=rig.bind,sg=s==='L'?1:-1,w=B['hand_'+e];rig.elbow[s]=V().crossVectors(V(sg*.35,-.2,-1).normalize(),B['hand_'+e].clone().sub(B['upperarm_'+e])).normalize();
  rig.hf[s]=B['middle_01_'+e].clone().sub(w).normalize();const nn=V().crossVectors(B['index_01_'+e].clone().sub(w),B['pinky_01_'+e].clone().sub(w)).normalize();if(nn.dot(V(-sg,-.6,0))<0)nn.negate();rig.hn[s]=nn}
 const list=[];root.traverse(o=>o.isSkinnedMesh&&list.push(o));
 for(const m of list){m.frustumCulled=false;m.castShadow=m.material.name!=='BuluMata'&&m.material.name!=='Mata';m.receiveShadow=true;m.material=m.userData.mat=M[m.material.name]||setup(m);const geo=m.geometry,si=geo.attributes.skinIndex,sw=geo.attributes.skinWeight,c=new Float32Array(si.count*3),col=new T.Color(),pal={};
  for(let i=0;i<si.count;i++)for(let j=0;j<4;j++){const w=sw.getComponent(i,j);if(!w)continue;const b=si.getComponent(i,j),q=pal[b]||=col.setHSL((b*.381966)%1,.78,.36+.22*((b*7)%3)/2).toArray();c[i*3]+=q[0]*w;c[i*3+1]+=q[1]*w;c[i*3+2]+=q[2]*w}
  m.userData.wcol=new T.BufferAttribute(c,3);m.userData.ao=geo.attributes.color;
  const w=new T.SkinnedMesh(geo,new T.MeshBasicMaterial({color:m.material.name==='Rambut'?'#7fd4ff':'#ffffff',wireframe:true,transparent:true,opacity:m.material.name==='Rambut'?.16:m.material.name.startsWith('Kulit')?.2:.32,depthWrite:false}));w.bind(m.skeleton,m.bindMatrix);w.morphTargetInfluences=m.morphTargetInfluences;w.morphTargetDictionary=m.morphTargetDictionary;w.frustumCulled=false;w.visible=false;w.position.copy(m.position);w.quaternion.copy(m.quaternion);w.scale.copy(m.scale);w.renderOrder=5;m.parent.add(w);w.userData.isWire=1;m.userData.wire=w;meshes.push(m);const bl=m.userData.mat.name==='Blazer';if(bl)Object.defineProperty(w,'visible',{get:()=>S.wire&&S.blazer,set(){}})}
 rig.helper=new T.SkeletonHelper(rig.b.Root);rig.helper.material.depthTest=false;rig.helper.material.linewidth=2;rig.helper.renderOrder=19;scene.add(rig.helper);
 setExpr('senyum');for(const x in fs)fs[x].up();lens(S.lens);size();frame(S.frame,true);lights();mode();$('load').remove();last=performance.now();requestAnimationFrame(loop);window.ARYA={settle(){for(let i=0;i<6;i++){solve(1,5);faceStep(1,5)}},S,faceT,mode,lights,frame,custom,rig,cam,ctl,setExpr,draw,meshes,M};
},p=>{const k=Math.min(99,p.loaded/9000000*100);$('lp').value=k;$('lt').textContent=`Memuat Arya… ${(p.loaded/1048576).toFixed(1)} MB`},e=>{console.error(e);$('lt').textContent='Model gagal dimuat. Cek koneksi, lalu buka ulang halaman ini.'});
