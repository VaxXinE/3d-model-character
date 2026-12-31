import json,gzip,numpy as np,os
from mh_paths import DATA as D
def load_obj(p=D+'3dobjs/base.obj'):
    v=[];vt=[];F=[];FT=[];G=[];g=''
    for l in open(p):
        s=l.split()
        if not s: continue
        if s[0]=='v': v.append([float(x) for x in s[1:4]])
        elif s[0]=='vt': vt.append([float(x) for x in s[1:3]])
        elif s[0]=='g': g=s[1]
        elif s[0]=='f':
            a=[x.split('/') for x in s[1:]]
            f=[int(x[0])-1 for x in a]; t=[int(x[1])-1 for x in a]
            if len(f)==3: f.append(f[0]);t.append(t[0])
            F.append(f);FT.append(t);G.append(g)
    return np.array(v),np.array(vt),np.array(F),np.array(FT),np.array(G)
def tgt(name,n=19158):
    d=np.zeros((n,3)); p=D+'targets/'+name+'.target.gz'
    for l in gzip.open(p,'rt'):
        s=l.split()
        if len(s)==4 and s[0]!='#': d[int(s[0])]=[float(x) for x in s[1:]]
    return d
# Arya: karakter orisinal, dewasa 25 tahun
U='female-young-averagemuscle-averageweight'
MACRO={
 'macrodetails/asian-female-young':.80,'macrodetails/caucasian-female-young':.20,
 'macrodetails/universal-'+U:.72,'macrodetails/universal-female-young-averagemuscle-minweight':.28,
 'macrodetails/proportions/'+U+'-idealproportions':.75,
 'macrodetails/height/'+U+'-maxheight':.12,
 'breast/'+U+'-maxcup-averagefirmness':.28,'breast/'+U+'-maxcup-maxfirmness':.12,
}
LR=lambda n,w:{f'{n[0]}/l-{n[1]}':w,f'{n[0]}/r-{n[1]}':w}
FACE={'head/head-oval':.45,'head/head-fat-decr':.15,'chin/chin-width-decr':.45,'chin/chin-triangle':.25,'chin/chin-prominent-incr':.12,
 'nose/nose-scale-horiz-decr':.35,'forehead/forehead-scale-vert-decr':.15,
 **LR(('eyes','eye-scale-incr'),.38),**LR(('eyes','eye-corner2-up'),.25),**LR(('eyes','eye-height2-incr'),.45),
 **LR(('cheek','cheek-bones-incr'),.25),
 'mouth/mouth-upperlip-volume-incr':.12,'mouth/mouth-lowerlip-volume-incr':.18,'mouth/mouth-scale-horiz-decr':.10}
def human(face=FACE,macro=MACRO):
    v,vt,F,FT,G=load_obj()
    for n,w in {**macro,**face}.items():
        if os.path.exists(D+'targets/'+n+'.target.gz'): v=v+w*tgt(n)
        else: print('MISSING',n)
    return v,vt,F,FT,G
