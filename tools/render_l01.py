#!/usr/bin/env python3
"""Research-only amplitude-driven mouth animation of exact C04. Not neural or phoneme lip sync."""
import argparse, hashlib, json, math, subprocess, wave
from pathlib import Path
import cv2
import numpy as np
from scipy.ndimage import gaussian_filter1d

EXPECTED={'portrait':'b29afc940ef9886396f34100278a94fde47243e2c6a213e6f73ad1f6a62194bf','drive':'da419be940b715ca90f4de3ae42e21b37e0872428747c776537221a04b128411','master':'cd171c5bbfe5f8a0824da43b23b23cf7f6c47324b75c163d2c4bd351b9e7954d'}
FPS=25
# Fixed ROI calibrated only for original C04 1086x1448.
ROI=(438,440,656,586)

def digest(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load_audio(path,rate):
    with wave.open(str(path),'rb') as w:
        if (w.getnchannels(),w.getsampwidth(),w.getframerate(),w.getcomptype())!=(1,2,rate,'NONE'): raise ValueError('Unexpected WAV format')
        a=np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').astype(np.float64)/32768
    if not len(a): raise ValueError('Empty audio')
    return a

def envelope(a,rate):
    count=round(len(a)/rate*FPS)
    if abs(count/FPS-len(a)/rate)>1e-6: raise ValueError('Duration must align with 25 fps')
    rms=[]
    for k in range(count):
        # 40ms window, centered on each frame.
        s=round(k*rate/FPS);e=round((k+1)*rate/FPS)
        rms.append(np.sqrt(np.mean(a[s:e]**2)))
    rms=np.array(rms); db=20*np.log10(np.maximum(rms,1e-8))
    strength=np.clip((db+40)/26,0,1)**1.4
    strength=gaussian_filter1d(strength,.65,mode='nearest')
    strength[strength<.035]=0
    return strength,db

def make_frame(im,amount):
    # Piecewise local inverse warp with an explicit narrow mouth cavity.
    # No synthetic teeth; closed smile is restored exactly at zero.
    if amount==0: return im.copy()
    x0,y0,x1,y1=ROI; patch=im[y0:y1,x0:x1]; h,w=patch.shape[:2]
    y,x=np.mgrid[y0:y1,x0:x1].astype(np.float32)
    # C04 lip seam: traced from original pixels, not a detected 3D mesh.
    xs=np.array([486,496,512,530,546,565,585,604,607],np.float32)
    ys=np.array([500,505,508,511,511,508,502,492,491],np.float32)
    seam=np.interp(x,xs,ys).astype(np.float32)
    shape=np.clip(1-((x-546)/61)**2,0,1)**1.4
    gap=amount*13.0*shape
    upper=gap*.23; lower=gap*.77
    d=y-seam
    # Smooth fade outward; most motion applied to lower lip/chin.
    falloff=np.where(d<0,np.exp(-((d+upper)/22)**2),np.exp(-((d-lower)/35)**2))
    offset=np.where(d< -upper,upper,np.where(d>lower,-lower,0))*falloff
    mapx=(x-x0).astype(np.float32); mapy=(y-y0+offset).astype(np.float32)
    warped=cv2.remap(patch,mapx,mapy,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT_101)
    # Soft cavity shading. This is a graphic approximation, not inferred anatomy.
    inside=(d>=-upper)&(d<=lower)&(gap>0.3)
    edge=np.minimum(d+upper,lower-d)
    alpha=np.where(inside,np.clip(edge/1.6,0,1)*.9,0).astype(np.float32)[...,None]
    cavity=np.zeros_like(warped); cavity[:]=[29,22,48] # BGR dark muted oral cavity
    warped=np.rint(warped*(1-alpha)+cavity*alpha).astype(np.uint8)
    out=im.copy();out[y0:y1,x0:x1]=warped
    return out

def run(args):
    for key in EXPECTED:
        if digest(getattr(args,key))!=EXPECTED[key]: raise ValueError('Baseline mismatch: '+key)
    im=cv2.imread(str(args.portrait),cv2.IMREAD_COLOR)
    if im is None or im.shape!=(1448,1086,3): raise ValueError('Unexpected C04 dimensions')
    a=load_audio(args.drive,16000); master=load_audio(args.master,48000)
    if len(master)!=3*len(a): raise ValueError('Audio duration mismatch')
    strength,db=envelope(a,16000); out=Path(args.out);out.mkdir(parents=True,exist_ok=False)
    dest=out/'Arya_L01_Procedural_Preview.mp4'
    # Native resolution, no crop/upscale; 261 frames for exact 10.44s.
    cmd=['ffmpeg','-nostdin','-v','error','-n','-f','rawvideo','-pix_fmt','bgr24','-s','1086x1448','-r',str(FPS),'-i','pipe:0','-i',str(args.master),'-map','0:v:0','-map','1:a:0','-c:v','libx264','-preset','fast','-crf','19','-threads','4','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-movflags','+faststart',str(dest)]
    maxidx=int(np.argmax(strength)); silentidx=int(np.argmin(strength)); outside_changed=0
    p=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    try:
        for i,v in enumerate(strength):
            frame=make_frame(im,float(v));p.stdin.write(frame.tobytes())
            if i in (maxidx,silentidx):
                cv2.imwrite(str(out/f'frame-{i:03}.png'),frame)
                delta=np.any(frame!=im,axis=2); x0,y0,x1,y1=ROI;delta[y0:y1,x0:x1]=False;outside_changed+=int(delta.sum())
        p.stdin.close();rc=p.wait(timeout=120)
        if rc: raise RuntimeError('FFmpeg render failed')
    except BaseException:
        p.kill();p.wait();raise
    subprocess.run(['ffmpeg','-nostdin','-v','error','-xerror','-i',str(dest),'-f','null','-'],check=True,timeout=60)
    meta=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(dest)]))
    v=next(s for s in meta['streams'] if s['codec_type']=='video');au=next(s for s in meta['streams'] if s['codec_type']=='audio')
    if int(v['nb_frames'])!=len(strength) or abs(float(v['duration'])-len(a)/16000)>.001 or abs(float(au['duration'])-len(master)/48000)>.03: raise RuntimeError('Duration/frame validation failed')
    if outside_changed: raise RuntimeError('Changes outside ROI before encoding')
    report={'stage':'V0.4-L01-P01','status':'procedural_research_preview_not_approved','method':'RMS amplitude-driven 2D lip deformation; no phoneme inference, no neural model','input_sha256':EXPECTED,'video':{'sha256':digest(dest),'width':1086,'height':1448,'fps':FPS,'frames':len(strength),'duration_seconds':float(v['duration']),'audio_duration_seconds':float(au['duration']),'video_codec':v['codec_name'],'audio_codec':au['codec_name']},'roi_xyxy':ROI,'motion':{'active_frames':int(np.count_nonzero(strength)), 'inactive_frames':int(np.count_nonzero(strength==0)), 'max_opening_px':round(float(strength.max()*13),3),'sampled_outside_roi_changed_pixels_before_encoding':outside_changed},'checks':{'baseline_hashes':True,'full_decode':True,'duration_alignment':True,'phoneme_accuracy':False,'naturalness_approved':False},'cost_api_credits':0,'main_merge_authorized':False}
    (out/'L01_report.json').write_text(json.dumps(report,indent=2)+'\n'); print(json.dumps(report,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ['portrait','drive','master','out']:p.add_argument('--'+k,required=True,type=Path)
    run(p.parse_args())
