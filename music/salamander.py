"""Player for the sampled Holm C5. Events retain the score's key/treadle times."""
from reference import *
from bisect import bisect_left
import re
from functools import lru_cache
import soundfile as sf
ROOT_PIANO=here/'piano'
SOURCE='https://github.com/sfzinstruments/SalamanderGrandPiano/tree/3382bf9496bba2486f5ab0de55a264d1dfc38404'
CREDIT=('Salamander Grand Piano V3, Yamaha C5 by Alexander Holm. SFZ mapping by kinwie. '
        +SOURCE+' • CC BY 3.0 https://creativecommons.org/licenses/by/3.0/ '
        '• New performance, key mapping, tuning, resampling, gain, damping, release layers and mixing.')
def values(stem):
    return list(map(int,re.findall(r'\d\d\s+(-?\d+)',(ROOT_PIANO/'Data'/(stem+'.txt')).read_text())))
VELOCITIES=[26,34,36,43,46,50,56,64,72,80,88,96,104,112,120,127]
TUNING=values('tune_ret')
OFF=[values(f'vel_{i:02}') for i in range(1,17)]
assert len(TUNING)==30 and all(len(x)==30 for x in OFF)
def root_name(root):
    return ['C','D#','F#','A'][root%12//3]+str(root//12-1)
def path(name):
    return ROOT_PIANO/'Samples'/(name+'.flac')
def make(name,start,frames,rate=1.):
    x,sr=sf.read(path(name),start=start,frames=math.ceil(frames*rate)+160,dtype='float32',always_2d=True)
    assert sr==RATE and x.shape[1]==2
    if rate!=1.:x=resample(x,RATE*rate,RATE,quality='HQ')
    return x[:frames].copy()
def rms(x):return np.sqrt(max(float(np.mean(x*x)),1e-16))
def fade(x,n1,n2):
    n1=min(n1,len(x)//3);n2=min(n2,len(x)//2)
    if n1:x[:n1]*=np.sin(np.linspace(0,np.pi/2,n1,dtype='f'))[:,None]**2
    if n2:x[-n2:]*=np.cos(np.linspace(0,np.pi/2,n2,dtype='f'))[:,None]**2
@lru_cache(None)
def voicing(root):
    # Preserve continuity over the keyboard. One static trim per recorded
    # root, estimated on a single reference layer, never normalise each hit.
    y=make(root_name(root)+'v5',OFF[4][(root-21)//3],21120)
    db=20*math.log10(rms(y))
    goal=np.interp(root,[21,36,48,60,72,84,108],[-22,-22,-23,-24.6,-25.4,-26.2,-28])
    return float(np.clip(.71*(goal-db),-3.8,3.8))
def take(tr,clock,i,n,prev,nxt,patch,r,spec):
    t,q,d,v=tr.notes[i];on=clock.seconds(t);up=clock.seconds(t+d)
    down=max(clock.seconds(n.hold/960) if n.hold is not None else up,up)
    again=next((clock.seconds(t2) for t2,q2,_,_ in tr.notes[i+1:] if q2==q),1e6)
    root=3*round(q/3);slot=(root-21)//3
    layer=1+bisect_left(VELOCITIES,v)
    note=root_name(root);name=note+'v'+str(layer)
    cents=TUNING[slot]*.85
    rate=2**((q-root+cents/100)/12)
    off=OFF[layer-1][slot]
    # Release time naturally shortens towards the middle and high dampers.
    # An immediately repeated note transfers energy to the same strings.
    relax=float(np.interp(q,[24,36,48,60,72,82,90],[.52,.41,.33,.26,.24,.33,1.45]))
    if '.' in n.art and n.hold is None:relax*=.7
    if q>=89:down=max(down,on+2.8)
    close=min(down,again-.013)
    stop=min(again+.095,close+relax)
    size=round((stop-on)*RATE);x=make(name,off,size,rate)
    end=min(len(x),size);fade(x,30,0)
    b=round((close-on)*RATE)
    if b<end:
        z=np.linspace(0,1,end-b,dtype='f')
        x[b:]*=(np.exp(-5.65*z**1.27)*np.cos(z*np.pi/2)**2)[:,None]
    else:fade(x,0,2300)
    # Keep different real dynamics and timbres, without compounding the
    # existing velocity changes by a second steep software velocity curve.
    gain=10**((voicing(root)-2.35)/20)*(v/54)**.62
    x*=gain
    # Real key return for the physical finger release even under CC64.
    # A very quiet string sound at damper contact uses a separate recording.
    releases=[]
    def layer_at(what,at,relative,ratio,L,offset=0):
        if not path(what).exists():return
        y=make(what,offset,round(L*RATE),ratio)
        if len(y)==0:return
        fade(y,70,1500)
        pos=max(0,round((at-on)*RATE))
        scale=relative*gain
        y*=scale
        releases.append((pos,y,what,scale))
    layer_at('rel'+str(q-20),up,.0028*(.67+.33*min(1,(up-on)/.45)),1.,.43)
    if root<=87 and again>down+.10:
        kind='L' if down-up>.14 else 'S'
        layer_at('harm'+kind+note,down,.14*math.exp(-.64*(down-on)),rate,min(.92,again-down+.05))
    size=max([len(x)]+[pos+len(y) for pos,y,_,_ in releases])
    if size>len(x):x=np.pad(x,((0,size-len(x)),(0,0)))
    for pos,y,_,_ in releases:x[pos:pos+len(y)]+=y
    fade(x,0,290)
    return round(on*RATE),x,dict(file='../piano/Samples/'+name+'.flac',root=root,keyInZone=True,velocityInZone=True,layer=layer,
        rate=round(rate,9),offset=off,playedSecs=round(up-on,6),keyUp=round(up,7),damperDown=round(down,7),pedalUpTick=n.hold,
        releaseMs=round(1000*(stop-close),3),additional=[dict(file='../piano/Samples/'+nm+'.flac',delay=j,gain=round(g,7)) for j,_,nm,g in releases],
        noteRMS=round(float(rms(x)),8))

