// Presenter virtual: foto referensi digerakkan di GPU. Semua gerak = fungsi murni dari waktu, jadi pratinjau dan hasil render sama.
import {at} from './lipsync.js';
const clamp=(x,a=0,b=1)=>Math.min(b,Math.max(a,x)),ss=(a,b,x)=>{const t=clamp((x-a)/(b-a));return t*t*(3-2*t)};
const VS='attribute vec2 p;varying vec2 u;void main(){u=p*.5+.5;u.y=1.-u.y;gl_Position=vec4(p,0.,1.);}';
const FS=`precision highp float;varying vec2 u;
uniform sampler2D tI,tB,tM,tT;uniform vec2 S;uniform vec4 view;            // view: x,y,w,h dalam px foto
uniform vec4 head;uniform vec2 body;uniform vec2 neck;                      // head: yaw,pitch,roll,angguk
uniform vec4 mF;uniform float mH;uniform vec4 seam;                         // mulut: pusat+arah, setengah lebar, garis bibir
uniform vec4 mP;                                                           // buka, lebar, angkat bibir atas, senyum
uniform vec4 eF[2];uniform vec3 eU[2],eL[2];uniform float eH[2];uniform vec2 eyeP;uniform vec2 gaze; // eyeP: kedip, alis
uniform vec4 brow;uniform vec2 TS;uniform vec3 tE;
float sm(float a,float b,float x){float t=clamp((x-a)/(b-a),0.,1.);return t*t*(3.-2.*t);}
float seamY(float t){return (1.-t*t)*(seam.x+t*(seam.y+t*(seam.z+t*seam.w)));}
vec2 headWarp(vec2 q){                                                      // balik: keluaran -> foto
 vec2 s=q;for(int i=0;i<3;i++){vec3 m=texture2D(tM,s/S).rgb;vec2 r=s-neck;
  vec2 d=vec2(-r.y*head.z,r.x*head.z)*m.g+vec2(head.x,head.y)*(m.b*1.25-.25)*m.g+vec2(0.,head.w)*m.g;
  float b=1.-sm(820.,1210.,s.y);d+=body*b;s=q-d;}return s;}
vec3 photo(vec2 s){return texture2D(tI,s/S).rgb;}
vec2 eyes(vec2 q){
 for(int k=0;k<2;k++){vec4 f=eF[k];vec2 r=q-f.xy,l=vec2(dot(r,f.zw),dot(r,vec2(-f.w,f.z)));float t=l.x/(eH[k]*1.12);if(abs(t)>1.||l.y<-50.||l.y>24.)continue;
  float w=1.-t*t,U=w*(eU[k].x+t*(eU[k].y+t*eU[k].z)),L=w*(eL[k].x+t*(eL[k].y+t*eL[k].z)),d=eyeP.x*(L-U)*.97,lid=U-1.,y=l.y;
  if(y<lid+d){float lo=y-d-1.,hi=y;for(int i=0;i<9;i++){float s=(lo+hi)*.5;if(s+d*sm(lid-32.,lid-2.,s)<y)lo=s;else hi=s;}l.y=(lo+hi)*.5;}
  else{float a=sm(0.,5.,y-lid-d)*sm(0.,4.,L-y)*sm(1.,.55,abs(t));l-=gaze*a;}
  q=f.xy+l.x*f.zw+l.y*vec2(-f.w,f.z);}
 float g=exp(-dot(q-brow.xy,q-brow.xy)/1900.)+exp(-dot(q-brow.zw,q-brow.zw)/1900.);q.y+=eyeP.y*g;return q;}
vec3 face(vec2 q){
 q=eyes(q);vec2 r=q-mF.xy,n=vec2(-mF.w,mF.z),l=vec2(dot(r,mF.zw),dot(r,n));
 if(abs(l.x)>190.||l.y<-75.||l.y>250.)return photo(q);
 float gx=exp(-l.x*l.x/9000.-l.y*l.y/3600.);l.x/=1.+mP.y*gx;                 // lebar / bulat
 float cx=(abs(l.x)-mH)/26.;l.y+=mP.w*exp(-cx*cx-l.y*l.y/1100.);             // sudut bibir
 float t=l.x/mH,at=abs(t),p=at<1.?pow(1.-t*t,.72):0.,sy=at<1.?seamY(t):0.,G=exp(-l.x*l.x/8200.);
 float dl=mP.x*p,up=mP.z*p,v=l.y-sy;
 if(v>-up&&v<dl&&at<1.){                                                    // rongga mulut
  float gap=up+dl,e=min(v+up,dl-v);
  vec3 c=mix(vec3(.20,.055,.06),vec3(.07,.018,.022),sm(0.,16.,gap));
  float to=sm(.95,.25,at)*sm(dl-15.,dl-3.,v)*sm(9.,20.,gap);c=mix(c,vec3(.50,.20,.20),to*.75); // lidah
  float edge=tE.x+t*(tE.y+t*tE.z);
  vec2 tc=vec2(l.x/.93,edge-2.6-(7.-v)*.95);vec3 T=texture2D(tT,vec2(tc.x/TS.x+.5,tc.y/TS.y+.5)).rgb;
  float cut=sm(7.6,6.2,v+.5*at),a=max(sm(.12,.5,T.g),.62*sm(.8,.66,at))*cut;vec3 tk=max(T,vec3(.60,.53,.51));float sh=mix(1.,.5,sm(.35,.95,at))*mix(.52,.93,sm(0.,6.,v+up));
  c=mix(c,tk*vec3(.97,.94,.92)*sh,a*sm(1.,.8,at));
  c*=mix(.55,1.,sm(0.,3.,v+up));
  vec3 lip=photo(mF.xy+l.x*mF.zw+(sy+(v<dl*.5?-.8:1.2))*n);return mix(lip,c,sm(0.,1.5,e));}
 float o;if(v>=dl){o=v;for(int i=0;i<9;i++){float k=sm(0.,42.,o),D=(dl*(1.-k)+mP.x*.86*G*k)*(1.-sm(78.,205.,o));o=v-D;}}
 else{o=v;for(int i=0;i<4;i++)o=v+up*(1.-sm(4.,44.,-o));}
 l.y=sy+o;return photo(mF.xy+l.x*mF.zw+l.y*n);}
void main(){vec2 q=view.xy+u*view.zw;vec2 s=headWarp(q);float a=texture2D(tM,s/S).r,a0=texture2D(tM,q/S).r;
 vec3 B=texture2D(tB,q/S).rgb,b=texture2D(tB,s/S).rgb;
 vec3 c=face(s)-(1.-a)*b+(1.-a)*B;c=mix(photo(q),c,step(.002,max(a,a0)));gl_FragColor=vec4(clamp(c,0.,1.),1.);}`;

// derau halus deterministik
const h=(i,s)=>{const x=Math.sin(i*127.1+s*311.7)*43758.5453;return x-Math.floor(x)},noise=(t,s)=>{const i=Math.floor(t),f=t-i,k=f*f*f*(f*(f*6-15)+10);return (h(i,s)*(1-k)+h(i+1,s)*k)*2-1};
function blinkAt(t){let b=0;for(let i=Math.floor(t/3.1)-1;i<=t/3.1+1;i++){const c=i*3.1+1.2+h(i,9)*1.5,n=h(i,4)>.82?2:1;for(let j=0;j<n;j++){const d=t-c-j*.3;if(d>-.08&&d<.2)b=Math.max(b,d<0?ss(-.08,0,d):1-ss(.035,.2,d))}}return b}

export const VIEWS={'9:16':[136,0,814.5,1448,1080,1920],'3:4':[0,0,1086,1448,1080,1440],'1:1':[93,20,900,900,1080,1080],'16:9':[0,30,1086,610.9,1920,1080]};
export async function createPresenter(canvas,base='assets/'){
  const gl=canvas.getContext('webgl',{preserveDrawingBuffer:true,antialias:false});if(!gl)throw Error('WebGL tidak tersedia di browser ini');
  const rig=await (await fetch(base+'rig.json')).json(),load=s=>new Promise((ok,no)=>{const i=new Image();i.onload=()=>ok(i);i.onerror=()=>no(Error('Gagal memuat '+s));i.src=base+s});
  const im=await Promise.all(['photo.jpg','plate.jpg','maps.png','teeth.png'].map(load));
  const sh=(t,s)=>{const o=gl.createShader(t);gl.shaderSource(o,s);gl.compileShader(o);if(!gl.getShaderParameter(o,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(o));return o};
  const P=gl.createProgram();gl.attachShader(P,sh(gl.VERTEX_SHADER,VS));gl.attachShader(P,sh(gl.FRAGMENT_SHADER,FS));gl.linkProgram(P);if(!gl.getProgramParameter(P,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(P));gl.useProgram(P);
  gl.bindBuffer(gl.ARRAY_BUFFER,gl.createBuffer());gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([-1,-1,3,-1,-1,3]),gl.STATIC_DRAW);const loc=gl.getAttribLocation(P,'p');gl.enableVertexAttribArray(loc);gl.vertexAttribPointer(loc,2,gl.FLOAT,false,0,0);
  const U=n=>gl.getUniformLocation(P,n);gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL,gl.NONE);
  im.forEach((m,i)=>{gl.activeTexture(gl.TEXTURE0+i);gl.bindTexture(gl.TEXTURE_2D,gl.createTexture());gl.texImage2D(gl.TEXTURE_2D,0,gl.RGB,gl.RGB,gl.UNSIGNED_BYTE,m);for(const [k,v] of [[gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE],[gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE],[gl.TEXTURE_MIN_FILTER,gl.LINEAR],[gl.TEXTURE_MAG_FILTER,gl.LINEAR]])gl.texParameteri(gl.TEXTURE_2D,k,v);gl.uniform1i(U(['tI','tB','tM','tT'][i]),i)});
  const m=rig.mouth,E=rig.eyes,f2=(n,a)=>gl.uniform2fv(U(n),a),f4=(n,a)=>gl.uniform4fv(U(n),a),f3=(n,a)=>gl.uniform3fv(U(n),a);
  f2('S',rig.size);f2('neck',rig.neck);f4('mF',[...m.c,...m.e]);gl.uniform1f(U('mH'),m.h);f4('seam',m.seam);f4('eF',E.flatMap(e=>[...e.c,...e.e]));f3('eU',E.flatMap(e=>e.up));f3('eL',E.flatMap(e=>e.lo));gl.uniform1fv(U('eH'),E.map(e=>e.h));f4('brow',rig.brows.flat());f2('TS',rig.teeth.size);f3('tE',rig.teeth.edge);
  const L=Object.fromEntries(['view','head','body','mP','eyeP','gaze'].map(n=>[n,U(n)]));
  /** t = detik; track = hasil analyse() atau null; o = {mouth,motion,view,force} */
  function pose(t,track,o={}){
    const g=o.mouth??1,k=o.motion??1,T=t+.035,open=track?at(track,'open',T):0,w=track?at(track,'wide',T):0,cl=track?at(track,'close',T):0,lv=track?at(track,'level',t):0;
    const beat=track?clamp(at(track,'level',t-.05)-at(track,'level',t-.45),-.6,.8):0;            // penekanan kata -> anggukan
    const talk=.35+.65*lv;
    return{open:24*Math.pow(open,.85)*g,wide:clamp(w*.11-open*.10,-.18,.09)*Math.min(1,lv*2)*g,up:4.2*ss(.15,.8,open)*g,smile:-1.5*lv+1.2*(1-lv),
      yaw:(noise(t*.42,1)*9+noise(t*.95,2)*3.5*talk)*k,pitch:(noise(t*.5,3)*4+beat*4.5)*k,roll:(noise(t*.36,5)*.021+noise(t*.9,6)*.006*talk)*k,nod:(beat*3.2+noise(t*.6,7)*1.4)*k,
      bx:noise(t*.3,8)*3.2*k,by:-Math.sin(t*1.45)*1.7*k,blink:blinkAt(t),brow:(clamp(beat,0,1)*3.4+Math.max(0,noise(t*.5,11))*1.6)*k,gx:noise(Math.floor(t*1.1)+ss(0,.08,(t*1.1)%1)*.999,12)*1.3*k,gy:0,...o.force}}
  function draw(t,track,o={}){const v=VIEWS[o.view||'9:16'];if(canvas.width!==v[4]||canvas.height!==v[5]){canvas.width=v[4];canvas.height=v[5]}
    gl.viewport(0,0,v[4],v[5]);const p=pose(t,track,o);
    gl.uniform4f(L.view,v[0],v[1],v[2],v[3]);gl.uniform4f(L.head,p.yaw,p.pitch,p.roll,p.nod);gl.uniform2f(L.body,p.bx,p.by);gl.uniform4f(L.mP,p.open,p.wide,p.up,p.smile);gl.uniform2f(L.eyeP,p.blink,p.brow);gl.uniform2f(L.gaze,p.gx,p.gy);
    gl.drawArrays(gl.TRIANGLES,0,3);return p}
  return{draw,pose,rig}}
