import sys;sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import mh_paths
import mh,geo,numpy as np,json,gzip,pickle
from geo import *
np.random.seed(7)
mh.MACRO['macrodetails/height/'+mh.U+'-maxheight']=.25
v,vt,F,FT,G=mh.human();nv=len(v)
isb=G=='body';y0=v[np.unique(F[isb])][:,1].min();v[:,1]-=y0;v*=.1
g=json.load(open(mh.D+'mesh_metadata/basemesh_vertex_groups.json'))
rig=json.load(open(mh.D+'rigs/standard/rig.game_engine.json'));rig=rig.get('bones',rig)
def jp(h):
    if h['strategy']=='CUBE': return v[np.concatenate([np.arange(a,c+1) for a,c in g[h['cube_name']]])].mean(0)
    return v[h['vertex_indices']].mean(0)
order=[];
def add(n):
    if n in order: return
    if rig[n]['parent']: add(rig[n]['parent'])
    order.append(n)
for n in rig: add(n)
J=np.array([jp(rig[n]['head']) for n in order]);J[order.index('Root')]=0
par=[order.index(rig[n]['parent']) if rig[n]['parent'] else -1 for n in order]
ends={n:jp(rig[n]['tail']) for n in order}
B={n:i for i,n in enumerate(order)}
eyeC={}
for e in 'lr':
    p=v[np.unique(F[G==f'helper-{e}-eye'])];s=np.linalg.lstsq(np.c_[2*p,np.ones(len(p))],(p**2).sum(1),rcond=None)[0];rr=np.sqrt(s[3]+(s[:3]**2).sum());eyeC[e]=(s[:3],rr)
    B['eye_'+e]=len(order);order.append('eye_'+e);par.append(B['head']);J=np.r_[J,[s[:3]]]
W=np.zeros((nv,len(order)))
for n,l in json.load(open(mh.D+'rigs/standard/weights.game_engine.json'))['weights'].items():
    for i,w in l: W[i,B[n]]=w
W[W.sum(1)==0,B['pelvis']]=1;W/=W.sum(1,keepdims=True)
# ---------- blendshapes (CC0 expression units)
X=lambda n:mh.tgt('expression/units/asian/'+n)*.1
SHAPES={'blinkL':{'eye-left-closure':1},'blinkR':{'eye-right-closure':1},
 'squint':{'eye-left-slit':1,'eye-right-slit':1},'eyesWide':{'eye-left-opened-up':1,'eye-right-opened-up':1},
 'browUp':{'eyebrows-left-up':1,'eyebrows-right-up':1},'browInnerUp':{'eyebrows-left-inner-up':1,'eyebrows-right-inner-up':1},
 'browDown':{'eyebrows-left-down':1,'eyebrows-right-down':1},'browOuterUpL':{'eyebrows-left-extern-up':1},
 'smile':{'mouth-corner-puller':1},'jawOpen':{'mouth-open':1},'lipsPart':{'mouth-parling':1},'pucker':{'mouth-pursing':1},
 'funnel':{'mouth-eversion':1},'frown':{'mouth-depression':1},'press':{'mouth-compression':1},'upperUp':{'mouth-upward-retraction':1},'sneer':{'nose-left-elevation':1,'nose-right-elevation':1}}
M={k:sum(w*X(n) for n,w in d.items()) for k,d in SHAPES.items()}
# ---------- subdivisi body
Fb=F[isb];FTb=FT[isb];fid=np.arange(isb.sum())
S,Q=catmull(Fb,nv);UQ=uvsub(vt[FTb]);src=np.repeat(fid,4)
P=S@v;WW=S@W;MM={k:S@m for k,m in M.items()};T=tris(Q);N=vnormals(P,T)
NM={}
for k,m in MM.items(): NM[k]=vnormals(P+m,T)-N
def fmask(n):
    ks=json.load(gzip.open(mh.D+f'uv_layers/{n}.json.gz'));f=np.zeros(len(fid));f[[int(k) for k in ks]]=1
    w=np.zeros(nv);c=np.zeros(nv);np.add.at(w,Fb.ravel(),np.repeat(f,4));np.add.at(c,Fb.ravel(),1);return S@(w/np.maximum(c,1))
lips=fmask('lips_solid');scalp=fmask('scalp_solid')
grp=lambda *p:WW[:,[B[n] for n in B if any(n.startswith(q) for q in p)]].sum(1)
arm=grp('upperarm','lowerarm','hand','index','middle','ring','pinky','thumb')
hand=grp('hand','index','middle','ring','pinky','thumb');leg=grp('thigh','calf','foot','ball')
sx=np.sign(P[:,0]);sx[sx==0]=1
sh,el,wr=(J[B[n]] for n in('upperarm_l','lowerarm_l','hand_l'))
def armcoord(p):
    q=p*np.c_[np.sign(p[:,0]+1e-9),np.ones((len(p),2))];d1=nrm(el-sh);d2=nrm(wr-el);L1=np.linalg.norm(el-sh)
    s1=(q-sh)@d1;s2=(q-el)@d2;use=(s1>L1)|(s2>0);s=np.where(use,L1+s2,s1);ax=np.where(use[:,None],el+np.outer(s2,d2),sh+np.outer(s1,d1))
    return s,ax*np.c_[np.sign(p[:,0]+1e-9),np.ones((len(p),2))]
LA=np.linalg.norm(el-sh)+np.linalg.norm(wr-el)
k=B['neck_01'];neckY=J[k][1];waist=J[B['spine_03']][1]-.02
print('neck',neckY,'waist',waist,'top',P[:,1].max(),'LA',LA)
A0=np.c_[P,N,WW,arm,leg,scalp] # atribut sumber pakaian
nb=len(order)
class Gm:pass
def region(mask):
    t=T[mask[T].all(1)];return compact(A0,t)
def split(A): return A[:,:3].copy(),A[:,3:6].copy(),A[:,6:6+nb].copy(),A[:,6+nb],A[:,6+nb+1]
pk=lambda P,N,W,a,l:np.c_[P,N,W,a,l]
tree=cKDTree(P)
def pushout(p,tP,tN,tr,d,it=2):
    for _ in range(it):
        dd,i=tr.query(p,k=4);w=1/(dd+1e-5);w/=w.sum(1,keepdims=True);n=nrm((tN[i]*w[...,None]).sum(1));c=(tP[i]*w[...,None]).sum(1);s=((p-c)*n).sum(1);p=p+n*np.maximum(d-s,0)[:,None]
    return p
s_all,_=armcoord(P)
PB=P.copy()
apx=S@(np.linalg.norm(mh.tgt('breast/nipple-size-incr'),axis=1));apx[P[:,1]<1]=0
for sg_ in(1,-1):
    q_=apx*(P[:,0]*sg_>0);ap=(P*q_[:,None]).sum(0)/q_.sum();dn=nrm((N*q_[:,None]).sum(0));e1=nrm(np.cross([0,1,0],dn));e2=np.cross(dn,e1)
    rel=P-ap;x_=rel@e1;y_=rel@e2;z_=rel@dn;rad=np.linalg.norm(rel,axis=1)
    ft=(rad>.034)&(rad<.068)&(N@dn>.3);Qf=lambda x_,y_:np.c_[np.ones_like(x_),x_,y_,x_*x_,x_*y_,y_*y_]
    co=np.linalg.lstsq(Qf(x_[ft],y_[ft]),z_[ft],rcond=None)[0];bl=np.clip((.056-rad)/.022,0,1);bl=bl*bl*(3-2*bl)*(N@dn>-.2)
    zz=Qf(x_,y_)@co;PB+=np.outer((zz-z_)*bl,dn)
    inb=rad<.03;xy=np.c_[x_,y_]
_m=np.exp(-((P[:,1]-1.25)/.12)**4)*(P[:,2]>.02)*(arm<.35)
PB=smooth(PB,T,45,.6,np.clip(_m*1.2,0,1))
NB=vnormals(PB,T);treeB=cKDTree(PB)
OUT={}
# ===== TEE ketat, scoop neck, lengan pendek
mk=(P[:,1]>.86)&(P[:,1]<neckY+.07)&((arm<.5)|(s_all<.16))&(hand<.1)&(leg<.95)
A,t=region(mk);p,n,w,a,l=split(A)
_,ii=treeB.query(p);p=PB[tree.query(p)[1]]
p=smooth(p,t,3,.4);p=pushout(p,PB,NB,treeB,.0035,3)
p=smooth(p,t,2,.4);p=pushout(p,PB,NB,treeB,.0035,3);n=vnormals(p,t);teeA=pk(p,n,w,a,l)
def neckline(p,*_):
    e=1-(p[:,0]/.104)**2-((p[:,1]-neckY)/.104)**2-((p[:,2]-.028)/.112)**2
    return np.maximum(e*.045,p[:,1]-(neckY+.03))
f=neckline(p,.092,.075,.02);teeA,t=clip(teeA,t,f);t=max((t[np.isin(l_,[c_])] for l_ in [__import__('scipy.sparse.csgraph',fromlist=['x']).connected_components(adj(t,len(teeA)))[1][t[:,0]]] for c_ in np.unique(l_)),key=len);teeA,t=compact(teeA,t)
s,_=armcoord(teeA[:,:3]);teeA,t=clip(teeA,t,np.where(teeA[:,6+nb]>.02,s-.115,-1.))
teeA,t=clip(teeA,t,waist-.055-teeA[:,1])
OUT['tee']=(teeA,t)
# ===== CELANA high-waist, straight
mk=(P[:,1]<waist+.04)&(P[:,1]>.004)&(arm<.05)&(hand<.01)
A,t=region(mk);p,n,w,a,l=split(A)
p=smooth(p,t,12,.5);p=pushout(p,P,N,tree,.0045,3)
hip,kn,an=(J[B[n_]] for n_ in('thigh_l','calf_l','foot_l'))
def legaxis(y):
    c=np.stack([np.interp(y,[an[1],kn[1],hip[1]],[an[i],kn[i],hip[i]]) for i in range(3)],1);return c
q=p.copy();sg=np.where(p[:,0]>=0,1,-1);c=legaxis(p[:,1]);c[:,0]*=sg;c[:,2]-=.004
d=p-c;d[:,1]=0;r=np.linalg.norm(d,axis=1);u=d/r[:,None];th=np.arctan2(u[:,0]*sg,u[:,2])
crY=hip[1]-.055
R=np.interp(p[:,1],[an[1]-.06,kn[1],crY-.1,crY],[.086,.079,.086,.0])
R=R*(1+.07*np.cos(2*th))
b=np.clip((crY-p[:,1])/.22,0,1);b=b*b*(3-2*b)
rn=np.maximum(r,r*(1-b)+R*b)
rn+=b*(.004*np.exp(-(th/.10)**2)+.003*np.exp(-((np.abs(th)-np.pi)/.10)**2)) # lipatan setrika
yy=p[:,1];rn+=b*.0035*np.sin(yy*38+th*2.1+sg)*np.exp(-((yy-kn[1])/.13)**2)+b*.005*np.sin(yy*70+th*1.3)*np.exp(-((yy-an[1]-.02)/.06)**2)
p=c+u*rn[:,None];p[:,1]=yy
xm=np.minimum(p[:,0]*sg-.004,0);p[:,0]-=xm*sg*(yy<crY-.01)
p=smooth(p,t,14,.5,np.exp(-((p[:,1]-crY)/.05)**2));p=smooth(p,t,60,.6,np.clip((p[:,1]-crY-.03)/.05,0,1)*np.clip((waist+.02-p[:,1])/.02,0,1));p=pushout(p,P,N,tree,.003,2);p=smooth(p,t,3,.4)
pa=pk(p,vnormals(p,t),w,a,l)
pa,t=clip(pa,t,pa[:,1]-(waist));pa,t=clip(pa,t,.030-pa[:,1])
OUT['pants']=(pa,t)
# ===== kerah + lapel dari loop tepi depan
def loops(t):
    e=bedges(t);nx=dict(e.tolist());L=[]
    while nx:
        k0=next(iter(nx));L_=[k0];c_=nx.pop(k0)
        while c_ in nx and c_!=k0: L_.append(c_);c_=nx.pop(c_)
        L.append(L_)
    return sorted(L,key=len,reverse=True)
def resamp(c,n):
    s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(c,axis=0),axis=1))];q=np.linspace(0,s[-1],n);return np.stack([np.interp(q,s,c[:,i]) for i in range(3)],1)
def sm1(c,it):
    for _ in range(it): c[1:-1]=c[1:-1]*.5+.25*(c[2:]+c[:-2])
    return c
# ===== ikat pinggang
pa_,pt_=OUT['pants'];lpb=max(loops(pt_),key=lambda x:pa_[x][:,1].mean());c=resamp(np.r_[pa_[lpb][:,:3],pa_[lpb[:1]][:,:3]],97)[:-1]
cc=c.mean(0);nn=c-cc;nn[:,1]=0;nn=nrm(nn);ptree=cKDTree(pa_[:,:3]);rows=[]
for h_,o_ in((.004,.0),(.004,.0035),(-.004,.0045),(-.026,.0045),(-.034,.0035),(-.034,.0)):
    q=c.copy();q[:,1]+=h_
    b_=pa_[ptree.query(np.c_[c[:,0],c[:,1]+min(h_,0),c[:,2]]+nn*.02,k=3)[1]][:,:,:3].mean(1);rad=((b_-cc)*nn).sum(1);q2=cc+nn*(rad+o_)[:,None];q2[:,1]=c[:,1]+h_;rows.append(q2)
g_=np.stack(rows);kr,m_=g_.shape[:2];id_=np.arange(kr*m_).reshape(kr,m_);nxt=np.roll(id_,-1,1);q=np.stack([id_[:-1],nxt[:-1],nxt[1:],id_[1:]],-1).reshape(-1,4);P_=g_.reshape(-1,3);T_=tris(q);N_=vnormals(P_,T_);rd=P_-cc;rd[:,1]=0
if (N_*rd).sum()<0:T_=T_[:,::-1];N_=-N_
OUT['belt']=(np.c_[P_,N_,pa_[ptree.query(P_)[1]][:,6:]],T_)
# ===== BLAZER crop, terbuka
mk=(P[:,1]>.84)&(P[:,1]<neckY+.05)&(hand<.75)&(leg<.98)
A,t=region(mk);p,n,w,a,l=split(A)
tor=np.clip(1-a*2,0,1);p=PB[tree.query(p)[1]];p=smooth(p,t,40,.5,tor*.9);p=smooth(p,t,6,.5)
tp,tt=OUT['tee'];qp,qt=OUT['pants'];be=OUT['belt'][0];cP=np.r_[tp[:,:3],qp[:,:3],be[:,:3]];cN=np.r_[vnormals(tp[:,:3],tt),vnormals(qp[:,:3],qt),be[:,3:6]]
cP=np.r_[cP,PB[arm>.2]];cN=np.r_[cN,NB[arm>.2]];trT=cKDTree(cP)
p=pushout(p,cP,cN,trT,.011,3)
s,ax=armcoord(p);d=p-ax;r=np.linalg.norm(d,axis=1);u=d/r[:,None];ph=np.arctan2(u[:,1],u[:,2])
R=np.interp(s,[0,.06,.14,LA*.55,LA],[.0,.05,.058,.051,.043]);b=np.clip((s-.03)/.1,0,1)*(a>.3)
fold=.0036*np.sin(s*62+2.2*ph)*np.exp(-((s-LA*.55)/.06)**2)+.0022*np.sin(s*95+1.3*ph)*np.clip((s-LA*.75)/.1,0,1)+.002*np.sin(s*40+1.7*ph)*np.exp(-((s-.12)/.05)**2)
rn=np.maximum(r,R)+fold;p=p+u*((rn-r)*b)[:,None]
to=np.clip((.35-a)/.2,0,1);yy=p[:,1];cz=np.array([0,.005]);dv=np.c_[p[:,0],p[:,2]]-cz;rr=np.linalg.norm(dv,axis=1);tht=np.arctan2(dv[:,0],dv[:,1])
RT=1/np.sqrt((np.sin(tht)/.166)**2+(np.cos(tht)/.140)**2);RT*=np.interp(yy,[.90,1.0,1.12,1.22,1.3],[1.08,1.02,.93,.95,.6])
wT=np.clip((1.30-yy)/.10,0,1)*to
rn=rr*(1-wT)+np.maximum(rr,RT+.003*np.sin(tht*7+1)*np.clip((1.05-yy)/.12,0,1))*wT
p[:,0]=cz[0]+dv[:,0]/rr*rn;p[:,2]=cz[1]+dv[:,1]/rr*rn
# bahu terstruktur
pad=np.exp(-((np.abs(p[:,0])-(sh[0]-.01))/.035)**2)*np.clip((p[:,1]-(sh[1]+.02))/.03,0,1);p[:,1]+=.007*pad
p=smooth(p,t,16,.5,np.clip((1.24-p[:,1])/.05,0,1)*to);p=smooth(p,t,4,.4);p=pushout(p,cP,cN,trT,.007,2);p=smooth(p,t,130,.6,(p[:,2]>.03)*to*np.clip((1.33-p[:,1])/.05,0,1));p=pushout(p,cP,cN,trT,.0075,3);p=smooth(p,t,3,.4);bz=pk(p,vnormals(p,t),w,a,l)
HEM=.965
bz,t=clip(bz,t,HEM+.0-bz[:,1])
s,_=armcoord(bz[:,:3]);bz,t=clip(bz,t,np.where(bz[:,6+nb]>.4,s-(LA-.018),-1.))
Yn=neckY-.004
gap=lambda y:np.interp(y,[HEM,1.02,1.12,1.25,Yn-.03,Yn+.02],[.092,.070,.058,.068,.070,.064])
x=bz[:,0];zf=bz[:,2]>.0
bz,t=clip(bz,t,np.where(zf,gap(bz[:,1])-np.abs(x),-1.))
# leher belakang
bz,t=clip(bz,t,bz[:,1]-(Yn+.004-.012*np.clip(bz[:,2]/.05,0,1)))
OUT['blazer']=(bz,t)

bp=bz[:,:3];bt=cKDTree(bp);bN=vnormals(bp,t)
lp=[x for x in loops(t) if (np.abs(bp[x][:,0]).max()<.3)][0];c=bp[lp];up=c[:,1]>HEM+.004
i0=[i for i in range(len(c)) if up[i] and not up[i-1]][0];c=np.roll(c,-i0,0);up=np.roll(up,-i0);c=c[:np.argmax(~up)] if (~up).any() else c
c=sm1(resamp(c,400),6);print('edge',c[0],c[len(c)//2],c[-1])
def strip(ids,wf,hf,nw=7,off=.0065):
    cc=c[ids];tn=nrm(np.gradient(cc,axis=0));dd,ii=bt.query(cc,k=6);n_=nrm(bN[ii].mean(1));o=nrm(np.cross(n_,tn))
    # arah luar = menjauhi bukaan
    chk=bp[bt.query(cc+o*.02)[1]]-cc
    if (np.einsum('ij,ij->i',bp[bt.query(cc+o*.03)[1]]-cc,o).mean()<np.einsum('ij,ij->i',bp[bt.query(cc-o*.03)[1]]-cc,-o).mean()): o=-o
    g=[];prof=[(0,-.1),(-.03,.6),(.06,1.0),(.2,.9),(.5,.35),(.8,.1),(1,.0),(1,-.35)]
    for a_,h_ in prof:
        p_=cc+o*(a_*wf)[:,None]
        if a_>.1:
            for _ in range(3):
                d_,i_=bt.query(p_,k=5);w_=1/(d_+1e-4);w_/=w_.sum(1,keepdims=True);q_=(bp[i_]*w_[...,None]).sum(1);nn=nrm((bN[i_]*w_[...,None]).sum(1));p_=p_-nn*((p_-q_)*nn).sum(1)[:,None]
            p_=p_+nn*(off+np.maximum(h_,-.6)*np.maximum(hf,.006)*(1 if h_>=0 else .8))[:,None]
        else: p_=p_+n_*(h_*hf)[:,None]+np.array([0,1,0])*(np.clip(h_,0,1)*np.clip(hf-.008,0,1))[:,None]
        g.append(p_)
    g=np.stack(g,1);m_,k_=g.shape[:2];P_=g.reshape(-1,3);id_=np.arange(m_*k_).reshape(m_,k_)
    q=np.stack([id_[:-1,:-1],id_[1:,:-1],id_[1:,1:],id_[:-1,1:]],-1).reshape(-1,4);T_=tris(q);N_=vnormals(P_,T_)
    if (N_*bN[bt.query(P_)[1]]).sum()<0: T_=T_[:,::-1];N_=-N_
    W_=bz[bt.query(P_)[1]][:,6:];return np.c_[P_,N_,W_],T_
def join(*L):
    o=0;A=[];Tt=[]
    for a_,t_ in L: A.append(a_);Tt.append(t_+o);o+=len(a_)
    return np.concatenate(A),np.concatenate(Tt)
n=len(c);yc=c[:,1];half=n//2;NOT=1.392;BOT=1.12
def rng(side):
    idx=np.arange(n);z=(idx<half) if side==0 else (idx>=half);fr=c[:,2]>.0;return idx,z&fr
ST=[]
for side in(0,1):
    idx,z=rng(side);ii=idx[z&(yc>BOT)&(yc<NOT)];y=yc[ii];tt_=np.clip((y-BOT)/(NOT-BOT),0,1)
    wf=.076*np.sin(np.clip(tt_*1.02,0,1)*np.pi/2)**1.1+.002;wf=np.where(tt_>.93,wf+.004*(tt_-.93)/.07,wf)
    ST.append(strip(ii,wf,np.full(len(ii),.007)))
fr=(c[:,2]>.0);col=np.where(~(fr&(yc<NOT+.003)))[0];col=np.arange(col.min(),col.max()+1)
q=np.linspace(-1,1,len(col));wf=.046+.012*np.abs(q)**6;hf=.008+.013*np.clip(1-np.abs(q)**3*1.25,0,1);ST.append(strip(col,wf,hf))
# saku flap
trz=None
import trimesh
tm=trimesh.Trimesh(bz[:,:3],t,process=False)
def patch(cx,cy_,w_,h_,sg,off=.004,nx_=14,ny_=5):
    u_,v_=np.meshgrid(np.linspace(-1,1,nx_),np.linspace(-1,1,ny_));u_=u_.ravel();v_=v_.ravel()
    o=np.c_[(cx+u_*w_/2)*sg,cy_+v_*h_/2+.006*u_,np.full(len(u_),1.)];loc,ri,ti=tm.ray.intersects_location(o,np.tile([0,0,-1.],(len(o),1)),multiple_hits=False)
    P_=np.zeros((len(o),3));P_[ri]=loc;print('flap hit',len(np.unique(ri)),len(o));nn=np.zeros_like(P_);nn[ri]=tm.face_normals[ti];nn=nrm(nn);ed=np.maximum(np.abs(u_),np.abs(v_))>.99;P_+=nn*np.where(ed,.0005,off)[:,None]
    id_=np.arange(nx_*ny_).reshape(ny_,nx_);q=np.stack([id_[:-1,:-1],id_[:-1,1:],id_[1:,1:],id_[1:,:-1]],-1).reshape(-1,4);T_=tris(q)
    if sg<0: T_=T_[:,::-1]
    hit=np.zeros(len(o),bool);hit[ri]=1;T_=T_[hit[T_].all(1)]
    P_[~hit]=loc[0]
    return np.c_[P_,vnormals(P_,T_),bz[bt.query(P_)[1]][:,6:]],T_
for sg_ in(): ST.append(patch(.122,1.04,.07,.034,sg_))
OUT['lapel']=join(*ST)
# ketebalan tepi: rim ke dalam
def rim(A,t,d=.004):
    e=bedges(t);P_=A[:,:3]-A[:,3:6]*d;u_,i_=np.unique(e,return_inverse=True);i_=i_.reshape(-1,2);k_=len(A);m_=len(u_)
    outer=A[u_].copy();inner=A[u_].copy();inner[:,:3]=P_[u_];q=np.c_[i_[:,1]+k_,i_[:,0]+k_,i_[:,0]+k_+m_,i_[:,1]+k_+m_];tq=tris(q)
    AA=np.r_[A,outer,inner];nn=vnormals(AA[:,:3],tq);AA[k_:,3:6]=nn[k_:];return AA,np.r_[t,tq]
# ===== sepatu: loft hull
from scipy.spatial import ConvexHull
SOLE=.03;SH=[];SL=[]
raw=v[np.unique(F[isb])]
for sg_ in(1,-1):
    f_=raw[(raw[:,0]*sg_>0)&(raw[:,1]<.16)]
    ax2=nrm((J[B['ball_l']]-J[B['foot_l']])*np.array([sg_,0,1]))
    def ring(h_,ex,n_=56):
        q=f_[f_[:,1]>=h_][:,[0,2]];hl=q[ConvexHull(q).vertices];ce=(hl.min(0)+hl.max(0))/2;a_=np.linspace(0,2*np.pi,n_,endpoint=False);D_=np.c_[np.cos(a_),np.sin(a_)]
        # support-function -> radius halus
        L_=[];a0=hl-ce
        for d_ in D_:
            t_=1e9
            for i in range(len(a0)):
                p1,p2=a0[i],a0[(i+1)%len(a0)];e_=p2-p1;m=np.array([e_[1],-e_[0]]);m=m/np.linalg.norm(m)
                if m@p1<0:m=-m
                k_=m@d_
                if k_>1e-6:t_=min(t_,(m@p1+ex)/k_)
            L_.append(t_)
        L_=np.array(L_)
        for _ in range(3): L_=.5*L_+.25*(np.roll(L_,1)+np.roll(L_,-1))
        return ce+D_*L_[:,None]
    def loft(sp_,cap):
        R_=[np.c_[r_[:,0],np.full(len(r_),y_),r_[:,1]] for y_,r_ in sp_];g_=np.stack(R_);kr,m_=g_.shape[:2];P_=g_.reshape(-1,3);id_=np.arange(kr*m_).reshape(kr,m_);nxt=np.roll(id_,-1,1);q=np.stack([id_[:-1],id_[1:],nxt[1:],nxt[:-1]],-1).reshape(-1,4);T_=tris(q)
        if cap:
            P_=np.r_[P_,[g_[0].mean(0)]];T_=np.r_[T_,np.c_[id_[0],np.roll(id_[0],-1),np.full(m_,len(P_)-1)]]
        return P_,T_
    hs=[.0,.012,.024,.036,.048,.062,.078,.095,.108]
    up_=loft([(h_,ring(max(h_-.002,0),.006+.0015*np.sin(i))) for i,h_ in enumerate(hs)],0)
    so=loft([(-SOLE,ring(0,.006)),(-SOLE+.004,ring(0,.011)),(-SOLE*.5,ring(0,.012)),(-.002,ring(0,.012)),(.006,ring(0,.010)),(.007,ring(0,.004))],1)
    for (P_,T_),L in((up_,SH),(so,SL)):
        N_=vnormals(P_,T_);ce=P_.mean(0)
        if (N_*(P_-ce)).sum()<0:T_=T_[:,::-1];N_=-N_
        W_=WW[tree.query(np.c_[P_[:,0],np.maximum(P_[:,1],.005),P_[:,2]])[1]];L.append((np.c_[P_,N_,W_,np.zeros((len(P_),2))],T_))
OUT['shoe']=join(*SH);OUT['sole']=join(*SL)
for k_ in('tee','pants','blazer'): OUT[k_]=rim(*OUT[k_],d={'tee':.002,'pants':.003,'blazer':.005}[k_])
# ===== kulit: buang yang tertutup baju
f=neckline(P,.092,.075,.02);keep=((f>-.022)&(arm<.5))|((arm>=.3)&(s_all>.092))|(P[:,1]>neckY+.02)
Tq=keep[Q].any(1)
print('skin quads',Tq.sum(),{k_:len(a_[1]) for k_,a_ in OUT.items()})
KEEP=Tq
pickle.dump(dict(v=v,F=F,FT=FT,vt=vt,G=G,W=W,M=M,P=P,Q=Q,UQ=UQ,WW=WW,MM=MM,NM=NM,N=N,T=T,lips=lips,scalp=scalp,arm=arm,hand=hand,leg=leg,B=B,order=order,par=par,J=J,eyeC=eyeC,OUT=OUT,KEEP=KEEP,SOLE=SOLE,ends=ends,neckY=neckY,waist=waist,HEM=HEM,LA=LA,Yn=Yn,sarm=s_all,src=src),open(mh_paths.w('geo.pkl'),'wb'))
