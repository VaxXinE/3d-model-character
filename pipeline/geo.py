import numpy as np, scipy.sparse as sp
from scipy.spatial import cKDTree
def nrm(a): return a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-12)
def catmull(F,n):
    """matriks sparse Catmull-Clark untuk quad mesh -> (S, Fbaru). Titik: verts, edges, faces"""
    m=len(F);E=np.stack([F,np.roll(F,-1,1)],-1).reshape(-1,2);Es=np.sort(E,1)
    deg=Es[:,0]==Es[:,1]
    U,inv,cnt=np.unique(Es,axis=0,return_inverse=True,return_counts=True);inv=inv.ravel();ne=len(U)
    Fp=sp.csr_matrix((np.full(m*4,.25),(np.repeat(np.arange(m),4),F.ravel())),(m,n))
    mid=sp.csr_matrix((np.full(ne*2,.5),(np.repeat(np.arange(ne),2),U.ravel())),(ne,n))
    EF=sp.csr_matrix((np.ones(m*4),(inv,np.repeat(np.arange(m),4))),(ne,m))
    inn=cnt==2;D=sp.diags
    Ep=D(np.where(inn,.5,1.))@mid+D(np.where(inn,.25,0.))@EF@Fp
    VF=sp.csr_matrix((np.ones(m*4),(F.ravel(),np.repeat(np.arange(m),4))),(n,m));VF.data[:]=1
    val=np.asarray(VF.sum(1)).ravel()
    VE=sp.csr_matrix((np.ones(ne*2),(U.ravel(),np.repeat(np.arange(ne),2))),(n,ne))
    bE=np.where(inn,0.,1.);bnd=(VE@bE)>0;k=np.maximum(val,1)
    I=sp.identity(n)
    Vi=D((k-3)/k)@I+D(2/k**2)@VE@mid+D(1/k**2)@VF@Fp
    Vb=.5*I+D(.5/np.maximum(VE@bE,1))@VE@D(bE)@mid
    Vp=D(np.where(bnd,0.,1.))@Vi+D(np.where(bnd,1.,0.))@Vb
    S=sp.vstack([Vp,Ep,Fp]).tocsr();ei=(n+inv).reshape(m,4);fi=(n+ne+np.arange(m))[:,None]
    Q=np.stack([np.c_[F[:,j],ei[:,j],fi[:,0],ei[:,(j-1)%4]] for j in range(4)],1).reshape(-1,4)
    return S,Q
def uvsub(uvq):
    """uvq (m,4,2) -> linear subdiv, urutan sama dgn catmull"""
    c=uvq.mean(1);e=(uvq+np.roll(uvq,-1,1))/2
    return np.stack([np.stack([uvq[:,j],e[:,j],c,e[:,(j-1)%4]],1) for j in range(4)],1).reshape(-1,4,2)
def tris(Q): return np.r_[Q[:,[0,1,2]],Q[:,[0,2,3]]]
def vnormals(P,T):
    a,b,c=P[T[:,0]],P[T[:,1]],P[T[:,2]];n=np.cross(b-a,c-a);N=np.zeros_like(P)
    for i in range(3): np.add.at(N,T[:,i],n)
    return nrm(N)
def adj(T,n):
    e=np.r_[T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]];A=sp.csr_matrix((np.ones(len(e)),(e[:,0],e[:,1])),(n,n));A=A+A.T;A.data[:]=1
    return sp.diags(1/np.maximum(np.asarray(A.sum(1)).ravel(),1))@A
def smooth(P,T,it,w=.5,mask=None,fixb=True):
    A=adj(T,len(P));m=np.ones(len(P)) if mask is None else mask.copy()
    if fixb: m[bverts(T)]=0
    m=m[:,None]*w
    for _ in range(it): P=P+m*(A@P-P)
    return P
def bedges(T):
    e=np.r_[T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]];n=T.max()+1;k=e[:,0]*n+e[:,1];r=e[:,1]*n+e[:,0]
    return e[~np.isin(k,r)]
def bverts(T): return np.unique(bedges(T))
def clip(A,T,f):
    """simpan f<0. A atribut (n,k) diinterpolasi"""
    n=len(A);s=f<0;c=s[T].sum(1);out=[T[c==3]];key={};newA=[];
    def cut(i,j):
        k=(min(i,j),max(i,j))
        if k not in key:
            t=f[i]/(f[i]-f[j]);t=min(max(t,1e-3),1-1e-3);key[k]=n+len(newA);newA.append(A[i]*(1-t)+A[j]*t)
        return key[k]
    ex=[]
    for t in T[(c==1)|(c==2)]:
        ins=s[t]
        if ins.sum()==1:
            i=int(np.argmax(ins));a,b,d=t[i],t[(i+1)%3],t[(i+2)%3];ex.append([a,cut(a,b),cut(a,d)])
        else:
            i=int(np.argmin(ins));a,b,d=t[i],t[(i+1)%3],t[(i+2)%3];p,q=cut(a,b),cut(a,d);ex+=[[p,b,d],[p,d,q]]
    if ex: out.append(np.array(ex))
    A=np.r_[A,np.array(newA)] if newA else A
    return compact(A,np.concatenate(out))
def compact(A,T):
    u,i=np.unique(T,return_inverse=True);return A[u],i.reshape(-1,3)
def raster(uv,T,res,pad=6):
    """-> idx tri (-1 kosong), bary"""
    I=np.full((res,res),-1,np.int32);B=np.zeros((res,res,3),np.float32);p=np.c_[uv[:,0]*res-.5,uv[:,1]*res-.5]
    for k,t in enumerate(T):
        a,b,c=p[t];x0,y0=np.floor(np.minimum(np.minimum(a,b),c)).astype(int);x1,y1=np.ceil(np.maximum(np.maximum(a,b),c)).astype(int)
        x0=max(x0,0);y0=max(y0,0);x1=min(x1,res-1);y1=min(y1,res-1)
        d=(b[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b[1]-a[1])
        if x1<x0 or y1<y0 or abs(d)<1e-12: continue
        X,Y=np.meshgrid(np.arange(x0,x1+1),np.arange(y0,y1+1))
        w1=((X-a[0])*(c[1]-a[1])-(c[0]-a[0])*(Y-a[1]))/d;w2=((b[0]-a[0])*(Y-a[1])-(X-a[0])*(b[1]-a[1]))/d;w0=1-w1-w2
        m=(w0>=-.001)&(w1>=-.001)&(w2>=-.001)
        I[Y[m],X[m]]=k;B[Y[m],X[m]]=np.stack([w0[m],w1[m],w2[m]],-1)
    from scipy.ndimage import distance_transform_edt as edt
    d,(yy,xx)=edt(I<0,return_indices=True)
    return I[yy,xx],B[yy,xx],d
