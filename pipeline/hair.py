import sys;sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import mh_paths
import pickle,numpy as np,io
from geo import *
from PIL import Image,ImageDraw,ImageFilter
rs=np.random.RandomState(5)
D=pickle.load(open(mh_paths.w('geo.pkl'),'rb'));P,N,Q,B,OUT,neckY=(D[k] for k in('P','N','Q','B','OUT','neckY'));nb=len(D['order']);WW=D['WW']
_,_,L=pickle.load(open(mh_paths.w('parts.pkl'),'rb'));eL,ZC,hl,nose=L['eL'],L['ZC'],L['hl'],L['nose']
ey=eL[1];PART=.020
earv=(np.abs(P[:,0])>.066)&(np.abs(P[:,1]-nose[1])<.05)
bz=OUT['blazer'][0];lp=OUT['lapel'][0]
near=(P[:,1]>neckY-.12)&~earv
colP=np.r_[P[near],lp[:,:3][lp[:,1]>1.3],bz[:,:3][bz[:,1]>1.3]];colN=np.r_[N[near],nrm(lp[:,3:6][lp[:,1]>1.3]),nrm(bz[:,3:6][bz[:,1]>1.3])]
tr=cKDTree(colP);HC=np.array([0,ey+.030,ZC-.012])
def sd(p):
    d,i=tr.query(p,k=5);w=1/(d+1e-4);w/=w.sum(-1,keepdims=True);n=nrm((colN[i]*w[...,None]).sum(-2));return ((p-(colP[i]*w[...,None]).sum(-2))*n).sum(-1),n
# akar
Tq=tris(Q);ok=(hl[Tq]>-.001).all(1)&(P[Tq][...,1].min(1)>neckY+.03)&~earv[Tq].any(1);T=Tq[ok]
ar=np.linalg.norm(np.cross(P[T[:,1]]-P[T[:,0]],P[T[:,2]]-P[T[:,0]]),axis=1);ar/=ar.sum()
def sample(n,sel=None,m=12):
    w=ar if sel is None else ar*sel;w=w/w.sum();k=rs.choice(len(T),n*m,p=w);b=rs.dirichlet([1,1,1],n*m);c=(P[T[k]]*b[...,None]).sum(1);nn=nrm((N[T[k]]*b[...,None]).sum(1));h=(hl[T[k]]*b).sum(1)
    out=[0];d=np.linalg.norm(c-c[0],axis=1)
    for _ in range(n-1): j=int(np.argmax(d));out.append(j);d=np.minimum(d,np.linalg.norm(c-c[j],axis=1))
    return c[out],nn[out],h[out]
cen=P[T].mean(1);hc=hl[T].mean(1)
R=[(sample(330),'in'),(sample(300),'out'),(sample(110,(hc<.010)*1.),'edge'),(sample(170,((np.abs(cen[:,0]-PART)<.010)&(cen[:,2]>ZC-.05)&(cen[:,1]>ey+.05))*1.),'part'),(sample(60),'fly'),(sample(130,((cen[:,2]<ZC-.03))*1.),'out'),(sample(90,((np.abs(cen[:,0]-PART)<.024)&(cen[:,2]>ZC+.035))*1.),'part')]
STR=[]
END=neckY-.030
for (r,n,h),kind in R:
    m=len(r);side=np.where(r[:,0]>PART,1.,-1.);nap=r[:,1]<ey-.01
    off={'in':.004,'out':.011,'edge':.006,'part':.010,'fly':.009}[kind]+rs.uniform(0,.006,m)
    lift=np.clip((r[:,1]-ey-.03)/.06,0,1)
    front=np.clip((r[:,2]-ZC-.03)/.05,0,1);ph=np.arctan2(np.abs(r[:,0]),r[:,2]-ZC);cs=np.interp(ph,[1.3,2.3],[1,.06])
    d=nrm(n*np.interp(ph,[1.3,2.3],[.55,.15])[:,None]+np.c_[side*.9*cs,.10*lift,-.75*front-.1-.8*(1-cs)])
    d=np.where(nap[:,None],nrm(n*.3+np.array([0,-1,0])),d)
    ph=np.arctan2(np.abs(r[:,0]),r[:,2]-ZC)
    end=END+rs.uniform(-.012,.016,m)+np.where(kind=='in',.008,0)-.012*np.clip((ph-1.6)/1.5,0,1)
    p=r-n*.002;path=[p.copy()];step=.0085;K=62;wave=rs.uniform(0,6.28,m)
    for k in range(K):
        s,nn=sd(p);onh=np.clip((p[:,1]-(ey-.03))/.05,0,1)
        # gravitasi + ikut permukaan kepala + arah samping
        g_=np.stack([side*cs*.30*onh*np.clip((ey+.10-p[:,1])/.02,0,1)+side*cs*.5*np.clip((p[:,1]-ey-.075)/.02,0,1),-np.ones(m),-.30*onh*front-.35*(1-cs)*np.clip((p[:,1]-ey-.05)/.03,0,1)],1)
        d=nrm(d*.72+g_*.28+.018*np.stack([np.sin(k*.35+wave),0*wave,np.cos(k*.31+wave)],1))
        # ujung melengkung ke dalam
        rem=p[:,1]-end;cu=np.clip(1-rem/.055,0,1);inn=np.stack([-p[:,0],0*p[:,0],ZC-.02-p[:,2]],1);d=nrm(d+nrm(inn)*(cu*.16)[:,None])
        p2=p+d*step
        t=np.clip((k+1)/np.where(kind=='part',13,8),0,1);s,nn=sd(p2);tg=off*(t*(2-t))*np.interp(p2[:,1],[neckY-.02,neckY+.05],[.55,1]);push=np.maximum(tg-s,0);p2=p2+nn*push[:,None]
        # volume samping di atas telinga & jangan masuk wajah
        lo=(p2[:,1]<ey+.045);xf=np.interp(p2[:,1],[neckY,ey-.075,ey-.035,ey,ey+.03,ey+.045],[.060,.061,.069,.0725,.071,.062]);zf=p2[:,2]>ZC-.0
        x=np.abs(p2[:,0]);need=np.where(lo&zf&(p2[:,1]>neckY),np.maximum(xf+off*.5-x,0),0);p2[:,0]+=np.sign(p2[:,0]+1e-9)*need*.6
        lx=np.interp(p2[:,1],[neckY-.02,ey-.06,ey,ey+.03],[.078,.082,.086,.080])+off*.4;ez=np.abs(p2[:,2]-(ZC-.012))<.04;p2[:,0]=np.where(ez&(x<lx)&(p2[:,1]<ey+.03),p2[:,0]+np.sign(p2[:,0])*(lx-x)*.35,p2[:,0])
        p2[:,2]=np.where((p2[:,1]<ey+.02)&(p2[:,1]>neckY),np.minimum(p2[:,2],ZC+.052),p2[:,2])
        st=(p[:,1]<end);p2=np.where(st[:,None],p,p2);d=nrm(p2-p+1e-9);p=p2;path.append(p.copy())
    path=np.stack(path,1)
    for i in range(m):
        c=path[i];l=np.r_[True,np.linalg.norm(np.diff(c,axis=0),axis=1)>1e-5];c=c[l]
        if len(c)<8: continue
        for _ in range(5): c[1:-1]=.5*c[1:-1]+.25*(c[2:]+c[:-2])
        ns=17;sl=np.r_[0,np.cumsum(np.linalg.norm(np.diff(c,axis=0),axis=1))];q=np.linspace(0,sl[-1],ns);c=np.stack([np.interp(q,sl,c[:,j]) for j in range(3)],1);STR.append((c,kind))
print('strands',len(STR))
V=[];NN=[];UV=[];TT=[];o=0
for c,kind in STR:
    tg=nrm(np.gradient(c,axis=0));rad=nrm(c-np.stack([0*c[:,0],np.minimum(c[:,1],HC[1]),0*c[:,0]+HC[2]],1));sdv=nrm(np.cross(tg,rad));
    for _ in range(3): sdv[1:-1]=nrm(.5*sdv[1:-1]+.25*(sdv[2:]+sdv[:-2]))
    tw=rs.uniform(-.35,.35);fn=nrm(np.cross(sdv,tg));sdv=nrm(sdv*np.cos(tw)+fn*np.sin(tw));ns=len(c);s=np.linspace(0,1,ns)
    w0={'in':.0125,'out':.0105,'edge':.0065,'part':.0085,'fly':.0045}[kind]*rs.uniform(.8,1.2);wd=w0*np.interp(s,[0,.12,.6,1],[.55,1,1,.62])
    col=rs.randint(0,4) if kind!='fly' else 4+rs.randint(0,2);u0,u1=(col/5,(col+1)/5) if col<4 else (.8+(col-4)*.1,.9+(col-4)*.1)
    if rs.rand()<.5:u0,u1=u1,u0
    for j in range(ns):
        for a,(sg,u) in enumerate(((-1,u0),(0,(u0+u1)/2),(1,u1))):
            V.append(c[j]+sdv[j]*wd[j]*sg-(fn[j]*wd[j]*.28 if sg else 0));NN.append(nrm(rad[j]*.92+fn[j]*.08+sdv[j]*sg*.16));UV.append([u,s[j]*.98+.01])
    for j in range(ns-1):
        for a in(0,1): q=o+3*j+a;TT+=[[q,q+1,q+4],[q,q+4,q+3]]
    o+=3*ns
V=np.array(V);NN=np.array(NN);UV=np.array(UV);TT=np.array(TT)
# bobot: kepala, ujung ikut leher/badan sedikit
W=np.zeros((len(V),nb));t=np.clip((neckY+.03-V[:,1])/.09,0,1)*.45;W[:,B['head']]=1-t;W[:,B['neck_01']]=t*.6;W[:,B['spine_03']]=t*.4
# tekstur
S=2;Wd,Ht=1024*S,1024*S;im=Image.new('RGBA',(Wd,Ht),(30,21,19,0));dr=ImageDraw.Draw(im)
def clump(x0,x1,n,dens):
    for i in range(n):
        x=rs.beta(1.25,1.25)*(x1-x0)*.92+x0+.04*(x1-x0);amp=rs.uniform(-1,1)*(x1-x0)*.05;ph_=rs.uniform(0,6);l=rs.uniform(.72,1.0);st=rs.uniform(0,.03);b=rs.uniform(.6,1.5);cl=tuple(int(np.clip(v*b,0,255)) for v in(22,16,15))
        pts=[(np.clip(x+amp*np.sin(t*3+ph_)+(x-(x0+x1)/2)*-.10*t,x0+2,x1-2),(st+t*(l-st))*Ht) for t in np.linspace(0,1,26)]
        for j in range(25): dr.line([pts[j],pts[j+1]],fill=cl+(255,),width=max(1,int(round((3.4 if dens else 2.6)*(1-(j/25)**4*.7)))))
for k in range(4): clump(k/5*Wd,(k+1)/5*Wd,[125,105,95,115][k],1)
clump(.8*Wd,.9*Wd,16,0);clump(.9*Wd,1*Wd,12,0)
im=im.resize((1024,1024),Image.LANCZOS);a=np.array(im);al=a[...,3:]/255.;rgb=np.where(al>.02,a[...,:3],[22,16,15]);a=np.concatenate([rgb,al*255],-1).astype(np.uint8)
b=io.BytesIO();Image.fromarray(a,'RGBA').save(b,'PNG',optimize=True)
pickle.dump((dict(name='Rambut',P=V,N=NN,UV=UV,W=W,T=TT,mat='hair'),(b.getvalue(),'image/png')),open(mh_paths.w('hair.pkl'),'wb'));print(len(V),len(TT),len(b.getvalue()))
