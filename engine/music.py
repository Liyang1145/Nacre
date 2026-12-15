"""Harmony, scale and pitch helpers used by the score, MIDI and neural decoder."""
from dataclasses import dataclass
from functools import lru_cache
import re
from .bank import PC,midi

NAMES=('C','Db','D','Eb','E','F','F#','G','Ab','A','Bb','B')
QUALITIES={
 '':(0,4,7),'m':(0,3,7),'maj':(0,4,7),'min':(0,3,7),'5':(0,7),
 '6':(0,4,7,9),'m6':(0,3,7,9),'7':(0,4,7,10),'m7':(0,3,7,10),
 'maj7':(0,4,7,11),'M7':(0,4,7,11),'mMaj7':(0,3,7,11),
 'dim':(0,3,6),'dim7':(0,3,6,9),'m7b5':(0,3,6,10),'aug':(0,4,8),
 'sus4':(0,5,7),'7sus4':(0,5,7,10),'sus2':(0,2,7),'add9':(0,4,7,14),'madd9':(0,3,7,14),
 '9':(0,4,7,10,14),'m9':(0,3,7,10,14),'maj9':(0,4,7,11,14),'7b9':(0,4,7,10,13),
 '11':(0,4,7,10,14,17),'m11':(0,3,7,10,14,17),'13':(0,4,7,10,14,21),'6add9':(0,4,7,9,14)}
def pc(s):
    return midi(s+'4')%12
def clean(s):
    return s.strip().replace('♭','b').replace('♯','#').replace('ø7','m7b5').replace('°','dim').replace('Δ','maj')
@dataclass(frozen=True)
class Chord:
    name:str
    root:int
    quality:str
    bass:int
    tones:tuple
    @property
    def minor(self):return 3 in QUALITIES[self.quality]

@lru_cache(1024)
def chord(s:str):
    m=re.fullmatch(r'([a-gA-G][b#]?)([^/]*)(?:/([a-gA-G][b#]?))?',clean(s))
    if not m or m[2] not in QUALITIES:raise ValueError(f'无法识别和弦「{s}」，可用 Dm、G7、Bbmaj7、A7/C# 等')
    root=pc(m[1])
    return Chord(s,root,m[2],pc(m[3]) if m[3] else root,tuple((root+i)%12 for i in QUALITIES[m[2]]))

def scale(key):
    m=re.fullmatch(r'([a-gA-G][b#]?)\s*(minor|minor harmonic|m|major|maj|小调|大调)?',clean(key))
    if not m:raise ValueError('调性格式应为 D minor、Eb major 等')
    tonic=pc(m[1])
    minor=m[2] in ('minor','m','小调','minor harmonic')
    return tuple((tonic+x)%12 for x in ((0,2,3,5,7,8,10) if minor else (0,2,4,5,7,9,11))),minor

def nearest(tones,target,lo=0,hi=127):
    notes=[i for i in range(lo,hi+1) if i%12 in tones]
    if not notes:raise ValueError('所选音域没有合适的和弦音')
    return min(notes,key=lambda i:abs(i-target))

def octave(n,lo=48,hi=83):
    while n<lo:n+=12
    while n>hi:n-=12
    return n

def progress(key,bars,variant=0):
    sc,minor=scale(key)
    major=[['','maj7','m7','7','','m','m7','7'],['maj9','m7','','m7','m7','7','maj7','7']]
    if minor:
        opts=[[(0,'m'),(5,'maj7'),(3,'m7'),(4,'7'),(2,'maj7'),(5,'6'),(1,'m7b5'),(4,'7')],
              [(0,'m9'),(3,'m7'),(6,'7'),(2,'maj7'),(5,'maj7'),(1,'m7b5'),(4,'7'),(0,'m')]]
    else:
        opts=[[(i,q) for i,q in zip(ix,qs)] for ix,qs in zip([[0,3,1,4,0,5,1,4],[0,2,3,5,1,4,3,4]],major)]
    route=opts[variant%2]
    result=[]
    for i in range(bars):
        j,q=route[i%len(route)]
        if i==bars-2 and bars>=3:j,q=4,'7'
        if i==bars-1:j,q=0,'m' if minor else ''
        result.append(NAMES[sc[j]]+q)
    return result

