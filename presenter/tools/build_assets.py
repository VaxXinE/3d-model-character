"""Siapkan aset presenter dari gambar referensi.

python build_assets.py <foto_utama.png> <lembar_pose.png> <folder_model> <folder_keluaran>
folder_model berisi face.task dan seg.tflite (MediaPipe, lihat presenter/README.md).
"""
import sys,json,os,cv2,numpy as np,mediapipe as mp
from mediapipe.tasks.python import vision,BaseOptions as BO
photo,sheet,models,out=sys.argv[1:5]
im=cv2.imread(photo);H,W=im.shape[:2]
sm=cv2.imread(sheet)[516:1020,516:1020]                       # panel senyum lebar: sumber gigi
mpi=lambda i:mp.Image(image_format=mp.ImageFormat.SRGB,data=cv2.cvtColor(i,cv2.COLOR_BGR2RGB).copy())
FL=vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(base_options=BO(model_asset_path=os.path.join(models,'face.task'))))
def lm(i):
    h,w=i.shape[:2];return np.array([[p.x*w,p.y*h,p.z*w] for p in FL.detect(mpi(i)).face_landmarks[0]])
SG=vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(base_options=BO(model_asset_path=os.path.join(models,'seg.tflite')),output_confidence_masks=True))
bgc=SG.segment(mpi(im)).confidence_masks[0].numpy_view().astype(np.float32).reshape(H,W)
a,b=lm(im),lm(sm)
yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
ss=lambda e0,e1,x:(lambda t:t*t*(3-2*t))(np.clip((x-e0)/(e1-e0),0,1))

# ---------- latar tanpa orang (hanya pinggiran tipis yang pernah terlihat)
person=(bgc<.9).astype(np.uint8);grow=cv2.dilate(person,np.ones((31,31)))>0
I=im.astype(np.float32);known=~grow;fill=I.copy()
for y in range(H):                                             # isi mendatar dari tepi terdekat
    k=np.where(known[y])[0]
    if len(k):
        for c in range(3): fill[y,:,c]=np.where(known[y],I[y,:,c],np.interp(np.arange(W),k,I[y,k,c]))
top=cv2.GaussianBlur(I[4:30].mean(0)[None],(1,1),0)[0]         # panel dinding = kolom tegak
ratio=cv2.GaussianBlur(fill,(0,0),40)/(cv2.GaussianBlur(np.repeat(top[None],H,0),(0,0),40)+1)
wall=top[None]*ratio;k=(1-ss(700,780,yy))[...,None]
plate=np.where(grow[...,None],wall*k+fill*(1-k),I)
soft=cv2.GaussianBlur(grow.astype(np.float32),(0,0),5)[...,None];plate=np.clip(I*(1-soft)*(~grow[...,None])+plate*np.where(grow[...,None],1,soft),0,255)

# ---------- matte: segmentasi + perkiraan warna di tepi rambut
fg=1-bgc;sure=(cv2.erode((fg>.95).astype(np.uint8),np.ones((15,15)))>0).astype(np.float32)
F=cv2.GaussianBlur(I*sure[...,None],(0,0),14)/(cv2.GaussianBlur(sure,(0,0),14)[...,None]+1e-4)
d=F-plate;col=np.clip(((I-plate)*d).sum(-1)/((d*d).sum(-1)+60),0,1)
near=cv2.dilate((fg>.5).astype(np.uint8),np.ones((41,41)))>0
hair=(1-ss(620,700,yy))
alpha=np.where(sure>0,1,np.where(near,np.maximum(col*hair,fg*(1-hair)+fg*.0),0))
alpha=np.maximum(alpha,ss(.5,.95,cv2.GaussianBlur(fg,(0,0),3))*hair);alpha=np.where(yy>1180,1,alpha)
alpha=np.clip(alpha,0,1)

# ---------- kedalaman kepala dari landmark 3D + bobot gerak kepala
from functools import reduce
z=a[:,2];pts=a[:,:2];zz=np.zeros((H,W),np.float32);ww=np.zeros((H,W),np.float32)
for (x,y),q in zip(pts,z):
    xi,yi=int(round(x)),int(round(y));zz[yi,xi]+=q-120;ww[yi,xi]+=1
den=cv2.GaussianBlur(ww,(0,0),16)+1e-5;dep=cv2.GaussianBlur(zz,(0,0),16)/den
hull=cv2.fillConvexPoly(np.zeros((H,W),np.uint8),cv2.convexHull(pts.astype(np.int32)),1).astype(np.float32)
dep=np.clip(-dep/220,0,1)*hull;dep=cv2.GaussianBlur(dep,(0,0),15)
chin=a[152];head=1-ss(chin[1]-20,chin[1]+230,yy)
maps=np.stack([dep,head,alpha],-1)                             # BGR -> shader .b=depth .g=head .r=alpha
cv2.imwrite(f'{out}/maps.png',(maps*255+.5).astype(np.uint8))
cv2.imwrite(f'{out}/photo.jpg',im,[1,95]);cv2.imwrite(f'{out}/plate.jpg',plate.astype(np.uint8),[1,90])

# ---------- rig mulut & mata dalam koordinat lokal (diputar searah bibir/mata)
def frame(p,q):
    c=(p+q)/2;d=q-p;h=np.linalg.norm(d)/2;return c,h,d/(2*h)
def loc(P,c,e): r=P[:,:2]-c;return np.c_[r@e,r@np.array([-e[1],e[0]])]
def poly(P,h,n): # y = poly(t), dipaksa 0 di sudut
    t=P[:,0]/h;B=np.stack([(1-t*t)*t**i for i in range(n)],1);return np.linalg.lstsq(B,P[:,1],rcond=None)[0].tolist()
c,h,e=frame(a[61,:2],a[291,:2]);seam=loc(a[[78,95,88,178,87,14,317,402,318,324,308]],c,e)
rig=dict(size=[W,H],mouth=dict(c=c.tolist(),e=e.tolist(),h=h,seam=poly(seam,h,4)),eyes=[])
for (o,i,U,L) in((33,133,[246,161,160,159,158,157,173],[7,163,144,145,153,154,155]),(362,263,[466,388,387,386,385,384,398],[249,390,373,374,380,381,382])):
    ce,he,ee=frame(a[o,:2],a[i,:2]);rig['eyes'].append(dict(c=ce.tolist(),e=ee.tolist(),h=he,up=poly(loc(a[U],ce,ee),he,3),lo=poly(loc(a[L],ce,ee),he,3)))
rig['brows']=[a[[70,63,105,66,107],:2].mean(0).tolist(),a[[300,293,334,296,336],:2].mean(0).tolist()]
rig['neck']=[float(chin[0]),float(chin[1]+70)]
# ---------- gigi: potong dari panel senyum, luruskan, skala ikut jarak mata
iod=lambda q:np.linalg.norm(q[33,:2]-q[263,:2]);S=iod(a)/iod(b)
cs,hs,es=frame(b[61,:2],b[291,:2]);TW,TH,Z=160,88,3            # px foto, Z = oversampling
u,v=np.meshgrid((np.arange(TW*Z)+.5)/Z-TW/2,(np.arange(TH*Z)+.5)/Z-TH/2);n=np.array([-es[1],es[0]])
mx=(cs[0]+(u*es[0]+v*n[0])/S).astype(np.float32);my=(cs[1]+(u*es[1]+v*n[1])/S).astype(np.float32)
T=cv2.remap(sm,mx,my,cv2.INTER_LANCZOS4).astype(np.float32)
inn=b[[78,191,80,81,82,13,312,311,310,415,308,324,318,402,317,14,87,178,88,95]]
pl=loc(inn,cs,es)*S;pm=cv2.fillPoly(np.zeros((TH*Z,TW*Z),np.uint8),[((pl+[TW/2,TH/2])*Z).astype(np.int32)],1)
g=T[...,1];sat=(T.max(-1)-T.min(-1))/(T.max(-1)+1);tm=ss(85,125,g)*(1-ss(.26,.36,sat))*pm
tm=cv2.GaussianBlur(tm.astype(np.float32),(0,0),1.2);T=T*tm[...,None]
cv2.imwrite(f'{out}/teeth.png',np.clip(T,0,255).astype(np.uint8))
cols=np.where(tm.max(0)>.5)[0];bot=[(TH*Z-1-np.argmax(tm[::-1,i]>.5))/Z-TH/2 for i in cols]
tt=((cols+.5)/Z-TW/2);rig['teeth']=dict(size=[TW,TH],edge=np.polyfit(tt/h,bot,2)[::-1].tolist(),top=float(pl[:,1].min()))
json.dump(rig,open(f'{out}/rig.json','w'),indent=1);print(json.dumps(rig))
