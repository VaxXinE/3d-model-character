// Lip-sync dari audio apa pun: energi + formant (LPC) -> bentuk mulut. Tanpa transkrip, tanpa server.
const SR=11025,WIN=300,HOP=110,ORD=12,clamp=(x,a=0,b=1)=>Math.min(b,Math.max(a,x));
const smooth=(x,s)=>{const r=Math.ceil(s*3),w=[];let t=0;for(let i=-r;i<=r;i++){w.push(Math.exp(-i*i/(2*s*s)));t+=w[i+r]}return x.map((_,i)=>{let a=0;for(let j=-r;j<=r;j++)a+=w[j+r]*x[clamp(i+j,0,x.length-1)];return a/t})};
function resample(x,sr,to){ // rata-rata kotak = anti-alias sederhana
  const k=sr/to,n=Math.floor(x.length/k),o=new Float32Array(n);
  for(let i=0;i<n;i++){const a=Math.floor(i*k),b=Math.max(a+1,Math.floor((i+1)*k));let s=0;for(let j=a;j<b;j++)s+=x[j];o[i]=s/(b-a)}return o}
function lpcPeaks(f){
  const r=new Float64Array(ORD+1);for(let k=0;k<=ORD;k++)for(let i=k;i<f.length;i++)r[k]+=f[i]*f[i-k];
  if(r[0]<1e-9)return null;r[0]*=1.0005;const a=new Float64Array(ORD+1);a[0]=1;let e=r[0];
  for(let i=1;i<=ORD;i++){let s=r[i];for(let j=1;j<i;j++)s+=a[j]*r[i-j];const k=-s/e,b=a.slice();for(let j=1;j<i;j++)a[j]=b[j]+k*b[i-j];a[i]=k;e*=1-k*k}
  const N=160,m=[];for(let i=0;i<N;i++){const w=Math.PI*i/N;let x=0,y=0;for(let j=0;j<=ORD;j++){x+=a[j]*Math.cos(w*j);y-=a[j]*Math.sin(w*j)}m.push(1/(x*x+y*y))}
  const p=[];for(let i=1;i<N-1;i++)if(m[i]>m[i-1]&&m[i]>=m[i+1])p.push(i/N*SR/2);return p}
/** pcm mono -> {fps, open, wide, close, level}; open 0..1, wide -1 (bulat) .. 1 (lebar) */
export function analyse(pcm,sampleRate){
  const x=resample(pcm,sampleRate,SR),n=Math.max(1,Math.floor(x.length/HOP)),E=[],V=[],F1=[],F2=[],Z=[];
  const f=new Float64Array(WIN);let f1=500,f2=1700;
  for(let i=0;i<n;i++){const o=i*HOP-WIN/2;let e=0,d=0;
    for(let j=0;j<WIN;j++){const a=x[o+j]||0,b=x[o+j-1]||0,w=.5-.5*Math.cos(2*Math.PI*j/(WIN-1)),h=a-.95*b;f[j]=h*w;e+=a*a*w;d+=h*h*w}
    E.push(10*Math.log10(e/WIN+1e-9));V.push(10*Math.log10(d/WIN+1e-9));Z.push(d/(e+1e-9));
    const p=lpcPeaks(f);if(p&&p.length){const a=p.find(q=>q>230&&q<1150),b=p.find(q=>q>Math.max(800,(a||0)+250)&&q<3200);if(a)f1=a;if(b)f2=b}F1.push(f1);F2.push(f2)}
  const top=[...E].sort((a,b)=>a-b)[Math.floor(n*.95)],s1=smooth(F1,2),s2=smooth(F2,3),v=smooth(V,1);
  // normalisasi per suara: kuantil formant pada bagian bersuara
  const on=E.map(e=>e>top-22),q=(a,k)=>{const b=a.filter((_,i)=>on[i]).sort((x,y)=>x-y);return b.length?b[Math.floor((b.length-1)*k)]:0};
  const a0=q(s1,.12),a1=q(s1,.9)+1,b0=q(s2,.1),b1=q(s2,.9)+1,open=[],wide=[],close=[],level=[];
  for(let i=0;i<n;i++){let mx=-99;for(let j=-16;j<=16;j++)mx=Math.max(mx,v[clamp(i+j,0,n-1)]);
    const loud=clamp((E[i]-(top-26))/20),f=clamp((s1[i]-a0)/(a1-a0)),hiss=clamp((Z[i]-.9)/.6);
    const dip=clamp((mx-v[i]-9)/7)*(mx>top-34?1:0)*(1-hiss);            // m, b, p: energi menengah-tinggi jatuh sesaat
    level.push(loud);close.push(dip);
    open.push(loud*(.22+.78*f)*(1-.65*hiss)*(1-.9*dip));
    wide.push(loud*clamp((s2[i]-b0)/(b1-b0)*2-1,-1,1)*(1-.5*hiss)+.35*hiss*loud)}
  return{fps:SR/HOP,duration:pcm.length/sampleRate,open:smooth(open,2.4),wide:smooth(wide,4),close:smooth(close,1.6),level:smooth(level,7)}}
export function at(tr,k,t){const a=tr[k],p=t*tr.fps;if(p<0||p>a.length-1)return 0;const i=Math.floor(p),j=Math.min(i+1,a.length-1);return a[i]+(a[j]-a[i])*(p-i)}
