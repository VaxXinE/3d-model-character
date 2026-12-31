import sys;sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import mh_paths
import pickle,numpy as np,json,struct,io,trimesh
from geo import *
from scipy.ndimage import map_coordinates,gaussian_filter
from PIL import Image,ImageDraw
rs=np.random.RandomState(11)
D=pickle.load(open(mh_paths.w('geo.pkl'),'rb'));globals().update({k:D[k] for k in('P','N','WW','MM','NM','lips','scalp','B','order','par','J','eyeC','OUT','neckY','SOLE','arm','hand')})
nb=len(order);Q=D['Q'][D['KEEP']];UQ=D['UQ'][D['KEEP']];VO=D['v'];FO=D['F'];GO=D['G'];FTO=D['FT'];vt=D['vt'];MO=D['M'];WO=D['W']
PARTS=[] # dict(name,P,N,UV,W,T,mat,col,morph)
def noise(p,f,seed,oct=1):
    r=np.random.RandomState(seed);o=np.zeros(p.shape[:-1],np.float32);a=1
    for i in range(oct):
        g=r.rand(48,48,48).astype(np.float32);o+=a*(map_coordinates(g,(p*f*2**i+17.3).reshape(-1,3).T,order=1,mode='grid-wrap').reshape(o.shape)-.5);a*=.5
    return o
# ---------- UV kepala: warp radial supaya wajah dapat banyak texel
c=UQ.mean(1);head=(c[:,0]>.63)&(c[:,1]>.135)&(c[:,1]<.84);inm=(c[:,0]>.75)&(c[:,1]<=.135);ear=(c[:,0]<.16)&(c[:,1]>.54)&(c[:,1]<.64)
S0=.06;RM=np.arcsinh(.41/S0)
def warp(uv):
    q=uv-np.array([.872,.5]);r=np.linalg.norm(q,axis=-1,keepdims=True);r2=np.arcsinh(r/S0)/RM*.5
    q=q/np.maximum(r,1e-9)*r2;return np.stack([.5-q[...,1],.40+q[...,0]],-1) # wajah tegak, v ke bawah
U2=np.zeros_like(UQ);U2[head]=warp(UQ[head])
def box(m,x0,y0,s,sub=None):
    u=UQ[m];lo=u.reshape(-1,2).min(0);hi=u.reshape(-1,2).max(0);U2[m]=(u-lo)/(hi-lo).max()*s+np.array([x0,y0])
ec=c[:,0]
box(ear&(ec<.082),.02,.83,.15);box(ear&(ec>=.082),.18,.83,.15);box(inm,.80,.81,.18)
isH=head|inm|ear;U2[~isH]=np.stack([UQ[~isH][...,0],1-UQ[~isH][...,1]],-1)
print('head uv',U2[head].reshape(-1,2).min(0),U2[head].reshape(-1,2).max(0))
def uniq(q,u,extra=None):
    k=np.c_[q.ravel(),np.round(u.reshape(-1,2)*1e5).astype(np.int64)];un,ix,inv=np.unique(k,axis=0,return_index=True,return_inverse=True)
    return q.ravel()[ix],u.reshape(-1,2)[ix],tris(inv.reshape(-1,4))
HV,HU,HT=uniq(Q[isH],U2[isH]);BV,BU,BT=uniq(Q[~isH],U2[~isH])
# ---------- landmark
eL,rE=eyeC['l'];eR,_=eyeC['r'];lipv=lips>.5;lc=P[lipv].mean(0);nose=P[np.argmax(P[:,2]*(P[:,1]>neckY+.06)*(P[:,1]<eL[1]))]
print('eye',eL,rE,'lip',lc,P[lipv].min(0),P[lipv].max(0),'nose',nose)
lash={}
for e in 'lr':
    for w in (1,2):
        f=np.where(GO==f'helper-{e}-eyelashes-{w}')[0];lash[e,w]=f
root=[]
sk=cKDTree(P)
for (e,w),f in lash.items():
    vi=np.unique(FO[f]);d=np.linalg.norm(VO[vi]-eyeC[e][0],axis=1);q_=VO[vi][d<np.percentile(d,30)];q_=q_[np.argsort(q_[:,0])];q_=q_[np.r_[True,np.diff(q_[:,0])>1e-4]];xs=np.linspace(q_[0,0],q_[-1,0],160);root.append(np.stack([xs]+[gaussian_filter(np.interp(xs,q_[:,0],q_[:,i]),3,mode='nearest') for i in(1,2)],1))
rootT=cKDTree(np.concatenate(root))
ZC=eL[2]-.068
def hairline(p):
    ph=np.degrees(np.arctan2(np.abs(p[...,0]),p[...,2]-ZC));return p[...,1]-(eL[1]+np.interp(ph,[0,25,42,55,66,76,84,98,112,135,180],[.066,.064,.054,.040,.014,-.012,.004,.022,.004,-.045,-.062]))
_l=lips>.6;_d=MM['lipsPart'][:,1];SEAMX=np.linspace(0,.026,9);SEAMY=[]
for x0 in SEAMX:
    m=_l&(np.abs(np.abs(P[:,0])-x0)<.003)&(P[:,2]>P[_l][:,2].max()-.03);u_=P[m&(_d>.0001)][:,1];d_=P[m&(_d<-.0001)][:,1]
    SEAMY.append((u_.min()+d_.max())/2 if len(u_) and len(d_) else (SEAMY[-1] if SEAMY else P[_l][:,1].mean()))
SEAMY=gaussian_filter(np.array(SEAMY),1,mode='nearest');print('seam',SEAMY.round(4))
def srgb(*c): return (np.array(c)/255.)
def skin_tex(V,U,T,res,isface):
    I,Bc,dist=raster(U,T,res);tv=V[T[I]];mixv=lambda a:np.einsum('ijk,ijk...->ij...',Bc,a[tv]).astype(np.float32)
    p=mixv(P);n=nrm(mixv(N));lp=mixv(lips);sc=mixv(scalp);hd=mixv(hand)
    x,y,z=p[...,0],p[...,1],p[...,2];ax=np.abs(x);g=lambda cx,cy,sx,sy:np.exp(-((ax-cx)/sx)**2-((y-cy)/sy)**2)*np.clip((z-.03)/.03,0,1)
    n1=noise(p,14,1,3);n2=noise(p,90,2,3);n3=noise(p,520,3,2)
    col=np.ones(p.shape)*srgb(224,178,149);col*=(1+.05*n1+.045*n2+.05*n3)[...,None]
    red=np.zeros_like(x);fc=y>neckY+.02
    ey,ex=eL[1],eL[0]
    red+=.42*g(ex+.017,lc[1]+.033,.021,.017)*fc           # blush
    red+=.35*g(0,nose[1],.014,.012)*fc+.18*g(0,lc[1]-.028,.016,.010)*fc
    red+=.35*hd*np.clip(noise(p,60,9,2)+.45,0,1)
    earm=((ax>.069)&(np.abs(y-nose[1]-.01)<.04)&fc)*1.;red+=.35*gaussian_filter(earm,6)
    col*=1-np.clip(red+.05*n2,0,1)[...,None]*np.array([.03,.20,.17])
    und=g(ex-.003,ey-.017,.015,.006)*fc;col*=1-.10*und[...,None]*np.array([.6,1,.9])
    # riasan mata
    if isface:
        dr,_=rootT.query(p.reshape(-1,3),distance_upper_bound=.02);dr=np.minimum(dr.reshape(x.shape),.02)
        up=np.clip((y-ey+.001)/.004,0,1)
        sh=np.exp(-(dr/.0068)**2)*(.25+.75*up)*fc;col=col*(1-.42*sh[...,None]*np.array([.55,.85,.95]))
        ln=np.exp(-(dr/.0013)**2)*(.35+.65*up)*fc;col=col*(1-.86*ln[...,None])
    # bibir
    sxm=np.interp(ax,SEAMX,SEAMY);hw=.0252;q=np.clip(1-(ax/hw)**2,0,1);upl=.0088*q**.75*(1-.20*np.exp(-(ax/.0042)**2)+.06*np.exp(-((ax-.008)/.004)**2));lol=.0104*q**.62
    dl_=np.where(y>sxm,upl-(y-sxm),lol-(sxm-y))+.0006*n2
    lm=np.clip(dl_/.0016+.35,0,1)*fc*(z>.09)*(ax<hw);lm=lm*lm*(3-2*lm)
    lines=noise(np.stack([x*1,y*.12,z*.12],-1),1500,5,2);dcen=np.clip(np.abs(y-lc[1])/.011,0,1)
    lcol=srgb(178,92,90)*(1-.16*dcen[...,None])*(1+.10*lines[...,None]);col=col*(1-lm[...,None]*.88)+lcol*lm[...,None]*.88
    # alis: goresan rambut
    br=np.zeros_like(x);t=(ax-(ex-.0165))/.0385
    yb=ey+.0226+.0030*np.sin(np.clip(t,0,1)*np.pi*.66)-.0075*np.clip(t-.6,0,1)**1.5*2.2;th=.0058*np.clip(1.10-t*.75,0.2,1)*np.clip(t*7+.35,0,1)
    dy=(y-yb)/np.maximum(th,1e-4);sm=lambda a:a*a*(3-2*a);env=sm(np.clip(1.25-np.abs(dy),0,1))*np.clip(t*9,0,1)*np.clip((1.02-t)*9,0,1)*fc*(z>.04)
    ang=(ax*np.interp(t,[0,.25,1],[1.0,.55,.25])-(y-yb)*np.interp(t,[0,.25,1],[.25,.75,.95]))
    st=noise(np.stack([ang,ang*0+.3,ang*0+np.sign(x)*.1],-1),2600,8,2);br=env*np.clip(.78+1.3*st,.30,1)
    col=col*(1-.80*br[...,None])+srgb(44,31,26)*.80*br[...,None]
    # kulit kepala + anak rambut
    hl=hairline(p);hm=np.clip((hl+.006*noise(p,260,12,2)+.001)/.009,0,1)*(y>neckY+.01);col=col*(1-hm[...,None]*.93)+srgb(15,11,10)*.93*hm[...,None]
    # tahi lalat kecil
    for mx,my,mr in((-.047,ey-.024,.0008),(.052,neckY-.045,.0009)):
        m=np.exp(-(((x-mx)**2+(y-my)**2)/mr**2)**2)*(z>.03);col*=1-.55*m[...,None]
    # rongga mulut/hidung dalam
    # tinggi (pori, garis bibir)
    por=noise(p,1150,21,2);cre=np.abs(noise(p,420,22,2));h=(-.00010*np.clip(-por-.08,0,1)*2.2+.00006*cre)*(1-lm)+lm*lines*.00016+br*.00012
    if not isface: h*=1.3;h+=hd*.00006*noise(p,300,31,2)
    h=gaussian_filter(h,.7)
    pu=np.linalg.norm(np.gradient(p,axis=1),axis=-1);pv=np.linalg.norm(np.gradient(p,axis=0),axis=-1);pu=np.clip(gaussian_filter(pu,2),2e-5,1);pv=np.clip(gaussian_filter(pv,2),2e-5,1)
    nx=-np.gradient(h,axis=1)/pu;ny=np.gradient(h,axis=0)/pv;nm=nrm(np.stack([nx,ny,np.ones_like(nx)],-1))
    ro=.50+.10*n2+.07*por;tz=g(0,ey+.03,.03,.02)+g(0,nose[1]+.012,.010,.022)+.5*g(0,lc[1]-.03,.016,.010)+.45*g(ex+.018,lc[1]+.04,.018,.014);ro-=.12*np.clip(tz,0,1)*fc
    ro=ro*(1-lm)+lm*(.33+.12*lines);ro=ro*(1-br*.2)+.1*hm
    return np.clip(col,0,1),nm,np.clip(ro,.15,1),h
RH=2048
from multiprocessing import get_context
_job=lambda i:None
def _run(i): return skin_tex(HV,HU,HT,RH,True)[:3] if i==0 else skin_tex(BV,BU,BT,1024,False)[:3]
with get_context('fork').Pool(2) as pl: (colH,nmH,roH),(colB,nmB,roB)=pl.map(_run,[0,1])
# mulut dalam: gelapkan
I,_,_=raster(HU,HT,256)
bx=(slice(int(.80*RH),RH),slice(int(.79*RH),RH));colH[bx]=colH[bx]*.0+srgb(120,48,46)*(.9+.2*rs.rand())
def png(a,mode='RGB',q=92,fmt='JPEG'):
    im=Image.fromarray((np.clip(a,0,1)*255+.5).astype(np.uint8),mode if a.ndim==3 else 'L');b=io.BytesIO();im.save(b,fmt,quality=q);return b.getvalue(),('image/jpeg' if fmt=='JPEG' else 'image/png' if fmt=='PNG' else 'image/webp')
def orm(ro): return np.stack([np.ones_like(ro),ro,np.zeros_like(ro)],-1)
TEX={'headC':png(colH),'headN':png(nmH*.5+.5),'headR':png(orm(roH),q=85),'bodyC':png(colB),'bodyN':png(nmB*.5+.5,q=85),'bodyR':png(orm(roB),q=80)}
def morph(V): return {k:(MM[k][V],NM[k][V]) for k in MM}
PARTS.append(dict(name='Kepala',P=P[HV],N=N[HV],UV=HU,W=WW[HV],T=HT,mat='head',morph=morph(HV)))
PARTS.append(dict(name='Kulit',P=P[BV],N=N[BV],UV=BU,W=WW[BV],T=BT,mat='body'))
# ---------- mata
def eye(e):
    ce,r=eyeC[e];nr,ns=26,40;th=np.r_[np.linspace(0,.62,14),np.linspace(.70,2.2,nr-14)];ph=np.linspace(0,2*np.pi,ns,endpoint=False);TH,PH=np.meshgrid(th,ph,indexing='ij')
    d=np.stack([np.sin(TH)*np.cos(PH),np.sin(TH)*np.sin(PH),np.cos(TH)],-1).reshape(-1,3);bul=.0011*np.clip(1-(TH.ravel()/.50)**2,0,1);p=ce+d*(r-.0004+bul)[:,None]
    uv=np.stack([.5+TH*np.cos(PH)/4.4,.5-TH*np.sin(PH)/4.4],-1).reshape(-1,2);i=np.arange(nr*ns).reshape(nr,ns);j=np.roll(i,-1,1);q=np.stack([i[:-1],i[1:],j[1:],j[:-1]],-1).reshape(-1,4);T=tris(q);W=np.zeros((len(p),nb));W[:,B['eye_'+e]]=1
    n=vnormals(p,T);n[:ns]=[0,0,1]
    if (n*d).sum()<0:T=T[:,::-1];n=vnormals(p,T);n[:ns]=[0,0,1]
    return dict(name='Mata_'+e.upper(),P=p,N=n,UV=uv,W=W,T=T,mat='eye')
PARTS+=[eye('l'),eye('r')]
yy,xx=np.mgrid[0:1024,0:1024]/1023.-.5;th=np.hypot(xx,yy)*4.4;ph=np.arctan2(yy,xx);iR=.46;q=np.stack([np.cos(ph)*3,np.sin(ph)*3,th*.8],-1)
fib=noise(q,9,41,3)+.6*noise(q,24,42,2);t=th/iR
iris=np.ones((1024,1024,3))*srgb(50,29,18)*(1+.9*fib[...,None]);iris=iris*(1+.9*np.exp(-((t-.48)/.16)**2)[...,None]*np.array([1,.72,.45]))
iris*=(1-.85*np.clip((t-.80)/.2,0,1)**1.5)[...,None];pu=np.clip((t-.33)/.05,0,1)[...,None];iris=iris*pu+.008*(1-pu)
scl=srgb(236,229,224)*(1-.10*np.clip((th-.6)/.8,0,1)[...,None]*np.array([.2,1,1]));ve=np.clip(.05-np.abs(noise(np.stack([xx*2,yy*2,xx*0],-1),16,44,3)),0,1)*20*np.clip((th-.75)/.5,0,1);scl=scl*(1-.22*ve[...,None]*np.array([.1,1,1]))
k=np.clip((t-.95)/.12,0,1)[...,None];k=k*k*(3-2*k);eyeC_=iris*(1-k)+scl*k;TEX['eyeC']=png(eyeC_,q=93)
# ---------- bulu mata (untai asli, ikut blendshape)
def lashes():
    Pv=[];Uv=[];Tt=[];Mv={k:[] for k in MO};o=0
    for (e,w),f in lash.items():
        ut=vt[FTO[f]].reshape(-1,2);lo,hi=ut.min(0),ut.max(0);sz=hi-lo;uv,idx,inv=np.unique(np.c_[FO[f].ravel(),FTO[f].ravel()],axis=0,return_index=True,return_inverse=True)
        uu=(vt[uv[:,1]]-lo)/sz;T=tris(inv.reshape(-1,4));I,Bc,_=raster(uu*.98+.01,T,96);vid=uv[:,0]
        d=np.linalg.norm(VO[vid]-eyeC[e][0],axis=1);cr=np.corrcoef(uu[:,1],d)[0,1];flip=cr<0
        ns=95 if w==2 else 46
        for i in range(ns):
            u0=(i+.5)/ns+rs.uniform(-.004,.004);sg=1 if VO[vid][uu[:,0]>.5][:,0].mean()*(1 if e=='l' else -1)>VO[vid][uu[:,0]<.5][:,0].mean()*(1 if e=='l' else -1) else -1
            out=u0 if sg>0 else 1-u0;L=(.62+.34*out)*rs.uniform(.75,1.05)*(1 if w==2 else .6);sl=.05*(out-.35)*sg+rs.uniform(-.018,.018);wd=.00016 if w==2 else .0001;ks=5
            pts=[];ms={k:[] for k in MO}
            for j in range(ks):
                s=j/(ks-1)*L;vv=(1-s) if flip else s;iu=int(np.clip(u0+sl*s*1.5,0.01,.99)*95);iv=int(np.clip(vv,.01,.99)*95);tr=T[I[iv,iu]];b=Bc[iv,iu];ids=vid[tr];pts.append(b@VO[ids])
                for k in MO: ms[k].append(b@MO[k][ids])
            pts=np.array(pts);dr=nrm(pts[-1:]-pts[:1])[0];sd=nrm(np.cross(dr,pts[0]-eyeC[e][0]))
            for j in range(ks):
                h=wd*(1-j/(ks-1)*.92)
                for sgn in(-1,1):
                    Pv.append(pts[j]+sd*h*sgn);Uv.append([.5,.5])
                    for k in MO: Mv[k].append(ms[k][j])
            for j in range(ks-1): a=o+2*j;Tt+=[[a,a+1,a+3],[a,a+3,a+2]]
            o+=2*ks
    Pv=np.array(Pv);Tt=np.array(Tt);W=np.zeros((len(Pv),nb));W[:,B['head']]=1;n=nrm(Pv-(eL*(Pv[:,:1]>0)+eR*(Pv[:,:1]<=0)))
    return dict(name='BuluMata',P=Pv,N=n,UV=np.array(Uv),W=W,T=Tt,mat='lash',morph={k:(np.array(m),np.zeros((len(m),3))) for k,m in Mv.items()})
PARTS.append(lashes())
# ---------- gigi & lidah
for nm,gs,mt in(('Gigi',('helper-upper-teeth','helper-lower-teeth'),'teeth'),('Lidah',('helper-tongue',),'tongue')):
    f=FO[np.isin(GO,gs)];S,q=catmull(f,len(VO));use,inv=np.unique(q,return_inverse=True);S=S[use];T=tris(inv.reshape(-1,4));p=S@VO
    n=vnormals(p,T);W=np.zeros((len(p),nb));W[:,B['head']]=1
    PARTS.append(dict(name=nm,P=p,N=n,UV=np.zeros((len(p),2)),W=W,T=T,mat=mt,morph={k:(S@m,np.zeros((len(p),3))) for k,m in MO.items()}))
# ---------- pakaian
def angUV(p,sx): 
    u=np.arctan2(p[:,0],p[:,2]+.0);return np.c_[u*.14*sx,-p[:,1]*sx]
btree=cKDTree(P)
for nm,k,mt in(('Atasan','tee','tee'),('Celana','pants','pants'),('IkatPinggang','belt','belt'),('Sepatu','shoe','shoe'),('Sol','sole','sole'),('Blazer','blazer','blazer'),('Lapel','lapel','blazer')):
    A,t=OUT[k];p=A[:,:3];n=nrm(A[:,3:6]);w=A[:,6:6+nb]
    # UV: proyeksi silinder; belah segitiga di sambungan belakang
    if k in('tee',):
        u=np.arctan2(p[:,0],p[:,2]);u=u*.115
        ar=A[:,6+nb]>.5
        uv=np.c_[u,-p[:,1]]
    elif k in('blazer','lapel','pants'):
        uv=np.c_[p[:,0]+.5*p[:,2],-p[:,1]+.35*p[:,2]]
    else: uv=np.c_[p[:,0],-p[:,1]+p[:,2]]
    if k=='tee':
        d=np.ptp(u[t],axis=1)>.3
        t2=t.copy();ex=[];m={}
        for i in np.where(d)[0]:
            for j in range(3):
                q=t[i,j]
                if u[q]<0:
                    if q not in m:m[q]=len(p)+len(ex);ex.append(q)
                    t2[i,j]=m[q]
        if ex: ex=np.array(ex);p=np.r_[p,p[ex]];n=np.r_[n,n[ex]];w=np.r_[w,w[ex]];uv=np.r_[uv,uv[ex]+np.array([2*np.pi*.115,0])];t=t2
    PARTS.append(dict(name=nm,P=p,N=n,UV=uv*20,W=w/w.sum(1,keepdims=True),T=t,mat=mt))
# ---------- perhiasan
def torus(ce,R,r,ax,a0=0,a1=2*np.pi,bone='head',name='x',nu=36,nv_=10):
    u=np.linspace(a0,a1,nu);w=np.linspace(0,2*np.pi,nv_,endpoint=False);e1,e2,e3=ax;P_=[];N_=[]
    for a in u:
        d=np.cos(a)*e1+np.sin(a)*e2
        for b in w: nn=np.cos(b)*d+np.sin(b)*e3;P_.append(ce+R*d+r*nn);N_.append(nn)
    i=np.arange(nu*nv_).reshape(nu,nv_);j=np.roll(i,-1,1);q=np.stack([i[:-1],i[1:],j[1:],j[:-1]],-1).reshape(-1,4);T=tris(q);P_=np.array(P_);N_=np.array(N_)
    if (vnormals(P_,T)*N_).sum()<0:T=T[:,::-1]
    W=np.zeros((len(P_),nb));W[:,B[bone]]=1;return dict(name=name,P=P_,N=N_,UV=np.zeros((len(P_),2)),W=W,T=T,mat='gold')
for s,n_ in((1,'AntingL'),(-1,'AntingR')):
    m=(P[:,0]*s>.060)&(np.abs(P[:,1]-nose[1])<.035)&(P[:,2]<eL[2]-.03)&(P[:,2]>eL[2]-.12);q=P[m];lob=q[np.argsort(q[:,1]+ .3*np.abs(q[:,0]))]
    ea=q[(np.abs(q[:,0])>np.percentile(np.abs(q[:,0]),60))];lo=ea[ea[:,1]<np.percentile(ea[:,1],6)].mean(0);print('lobe',lo)
    ce=lo+np.array([s*.0015,-.0085,.0]);PARTS.append(torus(ce,.0105,.0011,(np.array([0,1,0.]),np.array([.35*s,0,.94]),np.array([.94*s,0,-.35])),name=n_))
# kalung tipis: ikuti kulit
ph=np.linspace(-np.pi,np.pi,121);pts=[]
trP=trimesh.Trimesh(P,tris(D['Q']),process=False)
o=[];d=[]
for a in ph: 
    f_=(np.cos(a)+1)/2;o.append([0,neckY+.022-.052*f_**1.6,-.004]);d.append([np.sin(a),-.0,np.cos(a)])
loc,ri,_=trP.ray.intersects_location(np.array(o),np.array(d),multiple_hits=False);cc=np.zeros((121,3));cc[ri]=loc
for _ in range(4): cc[1:-1]=.5*cc[1:-1]+.25*(cc[2:]+cc[:-2])
nn=nrm(N[btree.query(cc)[1]]);cc=cc+nn*.0012;tg=nrm(np.gradient(cc,axis=0));sd=np.cross(tg,nn);w=np.linspace(0,2*np.pi,6,endpoint=False)
p=np.concatenate([[cc[i]+.0007*(np.cos(b)*nn[i]+np.sin(b)*sd[i]) for b in w] for i in range(121)]);i=np.arange(121*6).reshape(121,6);j=np.roll(i,-1,1);T=tris(np.stack([i[:-1],i[1:],j[1:],j[:-1]],-1).reshape(-1,4));n=vnormals(p,T)
PARTS.append(dict(name='Kalung',P=p,N=n,UV=np.zeros((len(p),2)),W=WW[btree.query(p)[1]],T=T,mat='gold'))
pe=cc[60]+np.array([0,-.005,.002]);sp=trimesh.creation.icosphere(2,.0032);PARTS.append(dict(name='Liontin',P=sp.vertices+pe,N=nrm(np.array(sp.vertices)),UV=np.zeros((len(sp.vertices),2)),W=np.repeat(WW[btree.query(pe)[1]][None],len(sp.vertices),0),T=np.array(sp.faces),mat='gold'))
pickle.dump((PARTS,TEX,dict(eL=eL,lc=lc,nose=nose,ZC=ZC,hl=hairline(P))),open(mh_paths.w('parts.pkl'),'wb'))
for k,x in(('colH',colH),('nmH',nmH*.5+.5)): Image.fromarray((x*255).clip(0,255).astype(np.uint8)).resize((900,900)).save(mh_paths.w(k+'.png'))
