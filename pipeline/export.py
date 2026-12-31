import sys;sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import mh_paths
import pickle,numpy as np,json,struct,trimesh
from geo import *
PARTS,TEX,L=pickle.load(open(mh_paths.w('parts.pkl'),'rb'));hp,ht=pickle.load(open(mh_paths.w('hair.pkl'),'rb'));PARTS=PARTS+[hp];TEX['hairC']=ht
D=pickle.load(open(mh_paths.w('geo.pkl'),'rb'));order,par,J,SO=D['order'],D['par'],D['J'],D['SOLE']
UP=np.array([0,SO,0])
# AO per vertex (raycast)
sol=[p for p in PARTS if p['mat'] not in('lash',)]
vs=np.concatenate([p['P'] for p in sol]);o=0;ts=[]
for p in sol:ts.append(p['T']+o);o+=len(p['P'])
hs=len(ts[-1]);tm=trimesh.Trimesh(vs,np.concatenate(ts),process=False);rng=np.random.RandomState(1)
from trimesh.ray.ray_pyembree import RayMeshIntersector
rm=RayMeshIntersector(tm,scale_to_box=False);nt=len(tm.faces)
def ao(P,N,n=36,R=.09):
    a=np.zeros(len(P));k=np.arange(n)+.5;z=np.sqrt(1-k/n);r=np.sqrt(k/n);f=k*2.399963
    t=nrm(np.cross(N,np.where(np.abs(N[:,:1])>.9,[[0,1,0]],[[1,0,0]])));b=np.cross(N,t);ph=rng.rand(len(P))*6.28
    for i in range(n):
        d=t*(r[i]*np.cos(f[i]+ph))[:,None]+b*(r[i]*np.sin(f[i]+ph))[:,None]+N*z[i];oo=P+N*.0012+d*.0004;h=rm.intersects_first(oo,d);hit=h>=0
        q=np.zeros(len(P))
        if hit.any():
            c=tm.triangles[h[hit]];nn=np.cross(c[:,1]-c[:,0],c[:,2]-c[:,0]);den=(nn*d[hit]).sum(1);den[np.abs(den)<1e-12]=1e-12;dist=np.abs(((c[:,0]-oo[hit])*nn).sum(1)/den);q[hit]=np.clip(1-dist/R,0,1)*np.where(h[hit]>=nt-hs,.45,1)
        a+=q
    return 1-a/n
for p in PARTS:
    A=ao(p['P'],p['N'],20 if p['mat']=='hair' else 36)
    if p['mat'] not in('hair','lash','eye'): A=.7*A+.3*(adj(p['T'],len(p['P']))@A)
    p['AO']=np.clip(A,.62 if p['mat'] in('body','tongue') else .85 if p['mat']=='teeth' else 0,1)
import io
from PIL import Image
from scipy.ndimage import gaussian_filter
def ntile(h,k):
    nx=(np.roll(h,1,1)-np.roll(h,-1,1))*k;ny=-(np.roll(h,1,0)-np.roll(h,-1,0))*k;n=nrm(np.stack([nx,ny,np.ones_like(h)],-1));b=io.BytesIO();Image.fromarray(((n*.5+.5)*255).round().astype(np.uint8)).save(b,'JPEG',quality=88);return b.getvalue(),'image/jpeg'
yy,xx=np.mgrid[0:512,0:512]/512.;tau=2*np.pi;nz=gaussian_filter(np.random.RandomState(3).rand(512,512),1.2,mode='wrap')-.5
TEX['ribN']=ntile(np.abs(np.sin(xx*tau*8))**.6+.12*np.sin(yy*tau*64)*np.sin(xx*tau*64),2.6)
TEX['twillN']=ntile(.5*np.sin((xx+yy)*tau*36)+.25*np.sin((xx-yy)*tau*36)+1.6*nz,.75)
TEX['woolN']=ntile(np.where((np.floor(xx*56)+np.floor(yy*56))%2>0,np.abs(np.sin(xx*tau*28)),np.abs(np.sin(yy*tau*28)))+3.0*nz,.7)
bufs=[];views=[];acc=[]
def push(b,target=None):
    o=sum(len(x) for x in bufs);pad=(-len(b))%4;bufs.append(b+b'\0'*pad);v=dict(buffer=0,byteOffset=o,byteLength=len(b))
    if target:v['target']=target
    views.append(v);return len(views)-1
def A(a,ct,ty,t=34962,mm=False,norm=False):
    a=np.ascontiguousarray(a);v=push(a.tobytes(),t);d=dict(bufferView=v,componentType=ct,count=len(a),type=ty)
    if mm:d['min']=a.min(0).tolist();d['max']=a.max(0).tolist()
    if norm:d['normalized']=True
    acc.append(d);return len(acc)-1
def SP(a):
    a=np.ascontiguousarray(a.astype(np.float32));i=np.where(np.abs(a).max(1)>2e-6)[0]
    if not len(i): i=np.array([0])
    d=dict(componentType=5126,count=len(a),type='VEC3',min=np.minimum(a.min(0),0).tolist(),max=np.maximum(a.max(0),0).tolist(),sparse=dict(count=len(i),indices=dict(bufferView=push(i.astype(np.uint16).tobytes()),componentType=5123),values=dict(bufferView=push(a[i].tobytes()))));acc.append(d);return len(acc)-1
G=dict(asset=dict(version='2.0',generator='Arya build',copyright='Base mesh, rig weights & targets: MakeHuman/MPFB (CC0)'),scene=0,images=[],textures=[],samplers=[dict(magFilter=9729,minFilter=9987,wrapS=10497,wrapT=10497)],materials=[],meshes=[],nodes=[],skins=[])
ti={}
for k,(b,m) in TEX.items(): ti[k]=len(G['textures']);G['images'].append(dict(bufferView=push(b),mimeType=m,name=k));G['textures'].append(dict(source=len(G['images'])-1,sampler=0))
def lin(*c): c=np.array(c)/255.;return [float(x) for x in np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)]+[1.]
def M(n,col=None,tex=None,nor=None,mr=None,r=.6,m=0.,**k):
    p=dict(roughnessFactor=1. if mr else r,metallicFactor=m)
    if col:p['baseColorFactor']=lin(*col)
    if tex:p['baseColorTexture']=dict(index=ti[tex])
    if mr:p['metallicRoughnessTexture']=dict(index=ti[mr]);p['metallicFactor']=0.
    d=dict(name=n,pbrMetallicRoughness=p,**k)
    if nor:d['normalTexture']=dict(index=ti[nor])
    return d
MT=dict(head=M('Kulit_Wajah',tex='headC',nor='headN',mr='headR'),body=M('Kulit_Badan',tex='bodyC',nor='bodyN',mr='bodyR'),eye=M('Mata',tex='eyeC',r=.12),lash=M('BuluMata',(14,10,10),r=.6,doubleSided=True),teeth=M('Gigi',(232,222,208),r=.22),tongue=M('Lidah',(176,84,82),r=.4),
 tee=M('Atasan',(24,24,28),nor='ribN',r=.82,doubleSided=True),pants=M('Celana',(38,42,54),nor='twillN',r=.8,doubleSided=True),blazer=M('Blazer',(203,188,164),nor='woolN',r=.85,doubleSided=True),belt=M('IkatPinggang',(22,17,15),r=.38,doubleSided=True),shoe=M('Sepatu',(236,234,229),r=.42,doubleSided=True),sole=M('Sol',(240,238,232),r=.6,doubleSided=True),gold=M('Emas',(236,190,112),r=.22,m=1.),hair=M('Rambut',tex='hairC',r=.42,doubleSided=True,alphaMode='MASK',alphaCutoff=.35))
mi={k:i for i,k in enumerate(MT)};G['materials']=list(MT.values())
nj=len(order)
for i,n in enumerate(order):
    t=J[i]-(J[par[i]] if par[i]>=0 else 0);t=t+(UP if n=='pelvis' else 0);G['nodes'].append(dict(name=n,translation=[float(x) for x in t],children=[j for j in range(nj) if par[j]==i]))
for n in G['nodes']:
    if not n['children']:del n['children']
Jw=J+np.where(np.arange(nj)[:,None]>0,UP,0);ib=np.tile(np.eye(4,dtype=np.float32),(nj,1,1));ib[:,3,:3]=-Jw
G['skins'].append(dict(inverseBindMatrices=A(ib.reshape(nj,16),5126,'MAT4',None),joints=list(range(nj)),skeleton=0));sc=[0]
tot=0
for p in PARTS:
    P=(p['P']+UP).astype(np.float32);k=np.argsort(-p['W'],1)[:,:4];w=np.take_along_axis(p['W'],k,1);w/=w.sum(1,keepdims=True);wq=np.round(w*255).astype(int);wq[:,0]+=255-wq.sum(1);k=np.where(wq>0,k,0)
    n=nrm(p['N']);n[np.linalg.norm(n,axis=1)<.5]=[0,0,1]
    c=np.round(np.c_[p['AO'],p['AO'],p['AO'],np.ones(len(P))]*255).astype(np.uint8)
    at=dict(POSITION=A(P,5126,'VEC3',mm=True),NORMAL=A(n.astype(np.float32),5126,'VEC3'),TEXCOORD_0=A(p['UV'].astype(np.float32),5126,'VEC2'),COLOR_0=A(c,5121,'VEC4',norm=True),JOINTS_0=A(k.astype(np.uint8),5121,'VEC4'),WEIGHTS_0=A(wq.astype(np.uint8),5121,'VEC4',norm=True))
    pr=dict(attributes=at,indices=A(p['T'].astype(np.uint16).ravel(),5123,'SCALAR',34963),material=mi[p['mat']]);me=dict(name=p['name'],primitives=[pr])
    if 'morph' in p:
        pr['targets']=[dict(POSITION=SP(m),NORMAL=SP(np.where(np.abs(q).max(1,keepdims=True)>.004,q,0))) for m,q in p['morph'].values()];me['weights']=[0.]*len(p['morph']);me['extras']=dict(targetNames=list(p['morph']))
    G['meshes'].append(me);G['nodes'].append(dict(name=p['name'],mesh=len(G['meshes'])-1,skin=0));sc.append(len(G['nodes'])-1);tot+=len(p['T'])
G.update(scenes=[dict(name='Arya',nodes=sc)],bufferViews=views,accessors=acc);bb=b''.join(bufs);G['buffers']=[dict(byteLength=len(bb))]
js=json.dumps(G,separators=(',',':')).encode();js+=b' '*((-len(js))%4)
open(mh_paths.GLB,'wb').write(struct.pack('<III',0x46546C67,2,28+len(js)+len(bb))+struct.pack('<II',len(js),0x4E4F534A)+js+struct.pack('<II',len(bb),0x4E4942)+bb)
print('tri',tot,'MB',(len(bb))/1e6)
