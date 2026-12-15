"""Optional 16-layer C5. The source library is installed by music/get_piano.py."""
import re,math
from functools import lru_cache
from . import LIB,RATE
from .bank import Patch,Region
import numpy as np
import soundfile as sf
BASE=LIB/'salamander'
KEY='holm-c5'
DYNAMICS=(26,34,36,43,46,50,56,64,72,80,88,96,104,112,120,127)
@lru_cache(18)
def numbers(name):
    rows=re.findall(r'\d\d\s+(-?\d+)',(BASE/'Data'/(name+'.txt')).read_text(encoding='utf8'))
    if len(rows)!=30:raise ValueError('Salamander 映射不完整')
    return tuple(map(int,rows))
def name(p):return ('C','D#','F#','A')[p%12//3]+str(p//12-1)
def file(p,layer):return BASE/'Samples'/f'{name(p)}v{layer}.flac'
def patches():
    if not (BASE/'Data/tune_ret.txt').is_file():return
    regs=[]
    for j,root in enumerate(range(21,109,3)):
        for level,limit in enumerate(DYNAMICS):
            path=file(root,level+1)
            if not path.exists():return
            regs.append(Region(path,root,max(root-1,21),min(root+1,108),1 if level==0 else DYNAMICS[level-1]+1,limit,
                               .85*numbers('tune_ret')[j]))
    yield Patch(KEY,'Yamaha C5 · 三角钢琴','键盘','Salamander Grand Piano V3','piano',0,regs)
def start(root,layer):
    return numbers(f'vel_{layer:02}')[(root-21)//3]
@lru_cache(30)
def voicing(root):
    x,sr=sf.read(file(root,5),start=start(root,5),frames=21120,dtype='float32')
    level=10*math.log10(max(1e-10,float((x*x).mean())))
    goal=float(np.interp(root,[21,36,48,60,72,84,108],[-22,-22,-23,-24.6,-25.4,-26.2,-28]))
    return float(np.clip(.71*(goal-level),-3.8,3.8))
def plan(track,nt,i,clock,patch):
    from .voices import file_id
    t,p,d,v=nt
    r=patch.choose(p,v);layer=DYNAMICS.index(r.v1)+1
    a=clock.seconds(t);up=clock.seconds(t+d);down=up
    # A pedal catch is determined at physical key-up. A repeated note
    # damps the old vibration even if both notes are on the same pedal.
    for beg,end in track.pedal:
        if beg>t+d:break
        if t+d<end:down=clock.seconds(end);break
    again=next((clock.seconds(b)for b,q,_,_ in track.notes[i+1:]if q==p and b>t),1e9)
    if p>=89:down=max(down,a+2.8)
    damp=max(.012,min(down,again-.013)-a)
    release=float(np.interp(p,[21,36,48,60,72,82,90],[.54,.425,.329,.26,.239,.33,1.42]))
    release=max(.01,min(release,again-a-damp+.096))
    gain=10**((voicing(r.root)-1.85)/20)*(v/54)**.64
    rate=2**((p-r.root+r.tune/100)/12)
    env=[[0.,0.],[.00075,1.],[damp,1.]]
    for frac in (.08,.18,.32,.48,.63,.82,1.):
        env.append([damp+release*frac,math.exp(-5.62*frac**1.29)*math.cos(frac*math.pi/2)**2 if frac<1 else 0.])
    return dict(k=file_id(r.file),amp=gain,start=a,rate=rate,loop=False,env=env,duration=damp+release,
                offset=start(r.root,layer)/RATE,layer=layer,root=r.root,physicalUp=up,damper=a+damp)

