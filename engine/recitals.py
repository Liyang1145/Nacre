"""Real chromatic pp/mf/ff performances with phrase-aware string selection.

An optional sound bank, indexed by tools/cut_recitals.py. Old projects retain
their exact original patch IDs. Costs are evaluated over an entire legato
phrase, not greedily at the boundary of a key or dynamic region.
"""
import math,json
from functools import lru_cache
from dataclasses import dataclass
from . import LIB
from .bank import Patch,Region
D=LIB/'recitals'
PARTS={
 'violin':('小提琴',40,55,96),'viola':('中提琴',41,48,88),'cello':('大提琴',42,36,79),
 'doublebass':('低音提琴',43,28,65),'Bbclarinet':('单簧管',71,50,92),
 'flute':('长笛',73,60,95),'oboe':('双簧管',68,58,91),
 'bassoon':('大管',70,35,72),'Frenchhorn':('圆号',60,36,76)}
RANGES={'pp':(1,44),'mf':(45,77),'ff':(78,127)}
@dataclass(frozen=True,slots=True)
class Clip:
    region:Region
    tier:int
    string:str
    position:float
    spectral:float
    air:float
    spread:float
    length:float
    @property
    def pitch(self):return self.region.root
class Recital(Patch):
    def __init__(self,ident,name,family,gm,items):
        self.clips=tuple(items)
        super().__init__(ident,name,family,'Iowa · Recital','sustain',gm,[q.region for q in items])
        self.byNote={}
        for q in self.clips:
            self.byNote.setdefault(q.pitch,[]).append(q)
    def nearby(self,p):
        return [item for k in range(p-1,p+2)for item in self.byNote.get(k,())]or list(sorted(self.clips,key=lambda r:abs(r.pitch-p))[:9])
    def choose(self,p,v,seq=0):
        return min(self.nearby(p),key=lambda q:local(q,p,v)).region
def local(q,p,v):
    low,high=q.region.v0,q.region.v1
    outside=max(0,low-v,v-high)
    return (2.42*abs(q.pitch-p)+.00023*abs(q.region.tune)**2+.021*max(0,q.spread-7)
        +(.085*outside+.0045*(outside**2)+(.28 if outside else 0.))
        +.047*max(0,q.position-6)+.115*max(0,1.22-q.length))
def cost(a,b,joined):
    if not joined:return 0.
    change=1.06 if a.string!=b.string else 0.
    shift=.038*abs(a.position-b.position)
    # Disfavor simultaneous changes in bow force, played string and colour.
    colour=.73*abs(a.spectral-b.spectral)+.014*abs(a.air-b.air)
    return change+shift+colour+1.04*abs(a.tier-b.tier)
@lru_cache(192)
def sequence(patch_id,notes):
    from .bank import lookup
    patch=lookup(patch_id)
    if not notes:return ()
    layers=[];back=[];prev=None
    for t,p,d,v in notes:
        options=patch.nearby(p);sums=[];ancestors=[]
        leg=prev is not None and -.078<=t-(prev[0]+prev[2])<=.065 and abs(prev[1]-p)<=12
        for q in options:
            weight=local(q,p,v)
            if not layers:best=0.;index=0
            else:
                best,index=min((first+cost(a,q,leg),j) for j,(a,first)in enumerate(layers[-1]))
            sums.append((q,weight+best));ancestors.append(index)
        layers.append(sums);back.append(ancestors);prev=(t,p,d)
    ix=min(range(len(layers[-1])),key=lambda i:layers[-1][i][1])
    path=[]
    for layer,parents in zip(reversed(layers),reversed(back)):
        path.append(layer[ix][0].region);ix=parents[ix]
    path.reverse()
    if patch_id=='recital-Frenchhorn':
        # The Iowa pp/mf scales lack C3–B3. Use the matching VSCO
        # level below C4. For the upper octave Iowa provides chromatic
        # soft tones where VSCO samples are fourteen semitones apart.
        companion=lookup('FHornSus')
        start=0
        for j,(t,p,d,v) in enumerate(notes):
            if j+1<len(notes) and -.078<=notes[j+1][0]-(t+d)<=.065:continue
            bad=any(max(path[i].v0-notes[i][3],notes[i][3]-path[i].v1,0)>5
                    or abs(path[i].root-notes[i][1])>1 for i in range(start,j+1))
            if bad:
                for i in range(start,j+1):
                    _,pitch,_,velocity=notes[i]
                    # Prefer appropriate breath pressure when the SFZ
                    # keyboard zones contain only a loud recording.
                    if pitch<60:
                        path[i]=min(companion.regions,key=lambda reg:(
                            1.4*abs(reg.root-pitch)+.16*max(0,reg.v0-velocity,velocity-reg.v1),
                            abs(reg.root-pitch)))
                    else:
                        upper=max(46,min(75,velocity)) if 46<=velocity<=83 else velocity
                        path[i]=patch.choose(pitch,upper)
            start=j+1
    return tuple(path)
def patches():
    for part,(label,gm,lo,hi) in PARTS.items():
        path=D/(part+'-notes.json')
        if not path.is_file():continue
        rows=json.loads(path.read_bytes())
        for colour in (['vib','nonvib']if part=='flute' else ['ord']):
            items=[]
            for q in rows:
                p=q['note'];tier=q['layer'];s=q['open']
                if not lo<=p<=hi or tier not in RANGES or colour!=q['colour']:continue
                if q['spread']>53 or q['length']<.925 or q['snr']<17:continue
                f=D/q['sample']
                if not f.is_relative_to(D) or not f.is_file():continue
                # Keep a small amount of the player's original pitch
                # deviation, with a hard bound on systematic detuning.
                cents=q['cents'];tune=-cents+min(3.,max(-3.,cents*.115))
                r=Region(f,p,p,p,*RANGES[tier],tune)
                colour_index=math.log2(max(1,q['centroid'])/(440*2**((p-69)/12)))
                items.append(Clip(r,list(RANGES).index(tier),q['string'],p-s if s else 0,colour_index,q['high'],q['spread'],q['length']))
            if len(items)<12:continue
            family='弦乐'if gm<50 else '铜管'if gm==60 else '木管'
            tag='-straight'if colour=='nonvib'else ''
            suffix=' · 混合独奏' if part=='Frenchhorn' else ' · 三层独奏'
            yield Recital('recital-'+part+tag,label+(' · 直音'if tag else '')+suffix,family,gm,items)

