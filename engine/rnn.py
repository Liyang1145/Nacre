"""Native float32 inference for Magenta's chord_pitches_improv MusicRNN.

Matches magenta-js PitchChordEncoder, MelodyConverter, basicLSTMCell and
control alignment. Each input step sees the chord of the NEXT event.
"""
from functools import lru_cache
from dataclasses import dataclass
import json, math
from . import LIB
from .music import chord,octave,nearest,Chord
import numpy as np
from scipy.special import expit,softmax

MODEL='Magenta · chord_pitches_improv'
@lru_cache(512)
def pitch_chord(symbol):
    x=np.zeros(37,np.float32)
    if symbol=='N.C.':x[0]=1
    else:
        c=chord(symbol)
        x[1+c.root]=1
        for j in c.tones:x[13+j]=1
        # The published model uses root in the bass one-hot.
        x[25+c.root]=1
    return x

@lru_cache(1)
def weights():
    path=LIB/'improv'
    spec=json.loads((path/'config.json').read_bytes())
    assert spec['chordEncoder']=='PitchChordEncoder' and spec['dataConverter']['args']=={'minPitch':48,'maxPitch':83}
    group,=json.loads((path/'weights_manifest.json').read_bytes())
    data=b''.join((path/f).read_bytes() for f in group['paths'])
    table={};pos=0
    for item in group['weights']:
        assert item['dtype']=='float32'
        n=math.prod(item['shape'])
        x=np.frombuffer(data,'<f4',count=n,offset=pos).reshape(item['shape'])
        if not np.isfinite(x).all():raise ValueError('模型权重异常')
        table[item['name']]=x
        pos+=n*4
    if pos!=len(data):raise ValueError('模型权重不完整')
    return table

class MusicRNN:
    def __init__(self):
        w=weights()
        self.layers=[]
        for i in range(3):
            prefix=f'rnn/multi_rnn_cell/cell_{i}/basic_lstm_cell/'
            self.layers.append((w[prefix+'kernel'],w[prefix+'bias']))
        self.W=w['fully_connected/weights']
        self.b=w['fully_connected/biases']
        self.c=np.zeros((3,256),np.float32)
        self.h=np.zeros_like(self.c)
        self.steps=0
    def step(self,event:int,next_chord:str):
        z=np.zeros(75,np.float32)
        z[:37]=pitch_chord(next_chord)
        z[37+event]=1
        for idx,(k,b) in enumerate(self.layers):
            gates=np.concatenate((z,self.h[idx]))@k+b
            i,j,f,o=gates.reshape(4,-1)
            self.c[idx]=self.c[idx]*expit(f+1)+expit(i)*np.tanh(j)
            self.h[idx]=z=expit(o)*np.tanh(self.c[idx])
        self.steps+=1
        return z@self.W+self.b

def events(notes,steps):
    ev=[0]*steps
    for t,p,d,v in sorted(notes,key=lambda n:(n[0],n[1])):
        on=round(t*4)
        off=max(on+1,round((t+d)*4))
        if 0<=on<steps:ev[on]=octave(p)-46
        if 0<=off<steps and not ev[off]:ev[off]=1
    return ev

class Decoder:
    """Sample from the neural distribution with voice-leading and metric constraints."""
    def __init__(self,seed,temperature=.92):
        self.rng=np.random.default_rng(seed)
        self.temperature=max(.08,temperature)
        self.steps=0
    def phrase(self,changes,bar,mode,primer=(),register=(59,81),density=.52,contour=None,prior_chord=None):
        model=MusicRNN()
        width=round(bar*4)
        primer=list(primer)
        count=width*len(changes)
        lead=round(max([t+d for t,p,d,v in primer]+[bar])*4)
        lead=min(lead,width*8)
        pre=events(primer,lead)
        prev=octave(primer[-1][1]) if primer else nearest(chord(changes[0]).tones,sum(register)/2)
        for i,e in enumerate(pre):
            logits=model.step(e,(prior_chord or changes[0]) if i+1<len(pre) else changes[0])
        out=[];live=False
        pitches=np.arange(48,84)
        pcs=pitches%12
        last_on=-32
        held=0
        for n in range(count):
            bi=n//width;sub=n%width
            symbol=changes[bi]
            c=chord(symbol)
            strong=sub==0 or (bar==3 and sub==6 and n%2==0)
            target=contour[n] if contour is not None and n in contour else None
            if contour is not None and not target:
                token=1 if live and n>=held else 0
            else:
                permitted=c.tones if strong or target and target[3] else tuple(set(mode)|set(c.tones))
                if not strong and not (target and target[3]):
                    # Avoid a minor/major third clash with a secondary dominant.
                    permitted=[q for q in permitted if q in c.tones or ((q-c.root)%12 not in (3,4,6,8,11))]
                valid=np.isin(pcs,permitted)&(pitches>=register[0])&(pitches<=register[1])
                center=target[0] if target else sum(register)/2+3*math.sin(2*math.pi*n/count-.8)
                pitchlog=logits[2:].astype(float)/self.temperature
                pitchlog+=np.isin(pcs,c.tones)*(.95 if strong else .40)
                pitchlog-=.074*abs(pitches-prev)+.19*np.maximum(abs(pitches-prev)-6,0)
                pitchlog-=abs(pitches-center)*(.37 if target else .10)
                pitchlog-=np.where(pitches==prev,1.55,.0)
                pitchlog[~valid]=-np.inf
                if not valid.any():raise ValueError('音域过窄，无法生成旋律')
                if target or sub==0 and not live or n-last_on>=width:
                    token=2+int(self.rng.choice(36,p=softmax(pitchlog)))
                else:
                    prob=softmax(logits/self.temperature)
                    attack=np.clip(prob[2:].sum()*(.66+1.3*density),.025,.96)
                    if sub%2:attack*=.06
                    elif sub%4==0:attack=max(attack,density*.46)
                    if n-last_on<2:attack=0
                    if self.rng.random()<attack:token=2+int(self.rng.choice(36,p=softmax(pitchlog)))
                    elif live and n-last_on>=2 and self.rng.random()<prob[1]+.03:token=1
                    else:token=0
            if token and live:
                out[-1][2]=round(max(.13,min(out[-1][2],(n-last_on)/4-.022)),4)
                live=False
            if token>1:
                prev=token+46
                last_on=n
                vel=target[2] if target else round((83 if strong else 70)+self.rng.normal(0,5))
                dur=target[1] if target else (count-n)/4
                out.append([n/4,prev,dur,int(np.clip(vel,8,124))])
                held=n+round(dur*4);live=True
            if n+1<count:logits=model.step(token,changes[(n+1)//width])
        self.steps+=model.steps
        return out

