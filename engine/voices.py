"""Shared voice selection, dynamics and timing for the live sampler and offline bounce."""
from . import LIB,RATE,MEDIA
from .bank import lookup,bank,Region
from .plugins import LOCK,open_vst,render_midi
from collections import OrderedDict
from functools import lru_cache
from threading import RLock
from dataclasses import dataclass
from pathlib import Path
import hashlib, io, json, re, zlib, math
import numpy as np
import soundfile as sf
import soxr
from scipy.signal import butter,sosfilt

def db(g):return 10**(g/20)
def file_id(f):return hashlib.blake2s(f.relative_to(LIB).as_posix().encode(),digest_size=10).hexdigest()

@lru_cache(1)
def index():
    return {file_id(r.file):r.file for p in bank().values() for r in p.regions}
@lru_cache(1)
def tuning():
    f=LIB/'tuning.json'
    return json.loads(f.read_bytes()) if f.exists() else {}

@lru_cache(8192)
def tuned(r:Region,patch):
    measured=tuning().get(r.file.relative_to(LIB).as_posix()+'@'+str(r.root))
    if not measured:return r.tune
    cents,peak,level=measured
    if patch=='Glockenspiel' and 1130<peak<1270:return -peak
    if patch in ('glass','glass-slow','Timpani','TimpaniRolls') and abs(cents)<87 and level>-23:return -cents
    if patch in ('bells','TubularBells'):return r.tune
    if abs(cents)>49 or level<-27:return r.tune
    amount=.55 if patch.startswith('steinway') else .82 if patch.startswith('mis-') or 'harp' in patch.lower() else .64
    return float(r.tune-amount*(cents+r.tune))

class AudioCache:
    def __init__(self,limit):
        self.data=OrderedDict()
        self.limit=limit
        self.size=0
        self.lock=RLock()
    def __call__(self,key,load):
        with self.lock:
            if key in self.data:
                self.data.move_to_end(key)
                return self.data[key]
        x=load()
        if x.nbytes>self.limit//3:return x
        with self.lock:
            if key in self.data:return self.data[key]
            self.data[key]=x
            self.size+=x.nbytes
            while self.size>self.limit:self.size-=self.data.popitem(last=False)[1].nbytes
        return x
    def clear(self):
        with self.lock:
            self.data.clear()
            self.size=0

buffers=AudioCache(148*1024*1024)
def clear_audio():buffers.clear()

def load_audio(f):
    from .preview import BASE, waveform
    if f.parent.parent == BASE:
        return waveform(lookup(f.parent.name), int(f.name))
    x,s=sf.read(f,always_2d=True,dtype='float32',frames=48000*24)
    if f.parent.parent==LIB/'salamander':
        # Keep the native layer balance and pre-roll. The score selects
        # measured hammer offsets, which per-file onset trimming would lose.
        if s!=RATE:raise ValueError('C5 采样率错误')
        return x
    # Remove LF handling noise and DC without erasing the body of the basses.
    x=sosfilt(butter(2,24,'highpass',fs=s,output='sos').astype('f'),x,axis=0)
    a=np.max(abs(x),axis=1)
    peak=float(a.max())
    if peak<1e-7:raise ValueError('空白采样 '+f.name)
    block=max(1,int(.004*s))
    n=len(a)//block
    if n>2:
        upper=a[:n*block].reshape(n,block).max(1)
        active=np.flatnonzero(upper>peak*.026)
        if active.size:
            start=max(0,int(active[0]-3)*block)
            if 'cresc_' in f.name.lower() or 'oceandrum' in f.name.lower():start=0
            x=x[start:]
    block=int(.045*s)
    n=len(x)//block
    if n:
        rms=np.sqrt(np.mean(np.square(x[:n*block].reshape(n,-1)),axis=1))
        high=np.partition(rms,max(0,n-max(1,min(7,n//5))))[-max(1,min(7,n//5)):]
        reference=float(np.mean(high))
    else:reference=peak*.37
    # Controlled normalization per recorded layer. Preserve transient headroom.
    x*=min(.135/max(reference,1e-6),.92/peak)
    if s!=RATE:x=soxr.resample(x,s,RATE,quality='HQ')
    fade=min(len(x)//2,480)
    if fade:
        x[-fade:]*=np.linspace(1.,0.,fade,dtype='f')[:,None]
        x[:min(56,fade)]*=np.linspace(0.,1.,min(56,fade),dtype='f')[:,None]
    return np.ascontiguousarray(x,dtype='f')

def recorded(key):
    f=index()[key]
    return buffers(key,lambda:load_audio(f))

def media_path(key):
    if not re.fullmatch(r'[0-9a-f]{24}',key):raise ValueError('无效的音频编号')
    f=MEDIA/(key+'.wav')
    if not f.is_file():raise ValueError('未找到导入的音频 '+key)
    return f

def wav_bytes(x,rate=RATE,subtype='PCM_16'):
    f=io.BytesIO()
    sf.write(f,x,rate,format='WAV',subtype=subtype)
    return f.getvalue()

def audition_vst(name,pitch,velocity,controls,duration=2.6):
    with LOCK:
        p=open_vst(name,controls)
        y=render_midi(p,[(0,pitch,duration,velocity)],duration+1.45)
        return np.nan_to_num(y,copy=False)

def clip01(n):return max(0.,min(1.,n))

def voice(track,note,seq,clock):
    spec=_unbent(track,note,seq,clock)
    if getattr(track,'pitchBends',None):
        t,p,d,_=note
        curve=next((c for b,k,c in track.pitchBends if k==p and abs(b-t)<1e-6),None)
        if curve:
            lead=clock.seconds(t)-spec['start']
            dur=clock.seconds(t+d)-clock.seconds(t)
            spec['bend']=[[lead+dur*u,c] for u,c in curve]
            spec['bendHeadroom']=max(.032,2**(max(c for _,c in curve)/1200.)-1)
    return spec

def _unbent(track,note,seq,clock):
    t,p,d,v=note
    when=clock.seconds(t)
    duration=clock.seconds(t+d)-when
    ident=track.instrument
    if ident.startswith('audio:'):
        return dict(k=ident,start=when,rate=2**((p-60)/12),amp=v/100,env=[[0,0],[min(.005,duration*.2),1],[max(duration*.7,duration-.012),1],[duration,0]],
            duration=duration,loop=False,offset=track.offset,reverse=track.reverse)
    if ident.startswith('vst:'):
        return dict(k=ident,start=when,rate=1.,amp=1.,env=[[0,1],[duration,1],[duration+.64,0]],duration=duration+.64,
            loop=False,pitch=p,velocity=v)
    patch=lookup(ident)
    if not patch.preview and ident=='holm-c5':
        from .grand import plan
        return plan(track,note,seq,clock,patch)
    if not patch.preview and (track.performance=='cantabile' or ident.startswith('recital-')) and patch.style in ('sustain','short','pluck','bell','hit'):
        from .expression import plan
        return plan(track,note,seq,clock,patch)
    r=patch.choose(p,v,seq)
    style=patch.style
    h=zlib.crc32(f'{track.id}/{round(t,4)}/{p}'.encode())
    jitter=((h%1001)*.002-1.)
    pitchvar=(1.7 if patch.family in ('弦乐','木管','铜管') else .45)*jitter
    shift=0 if r.fixed else p-r.root
    speed=2**(min(48,max(-48,shift+(tuned(r,ident)+pitchvar)/100))/12)
    norm=v/100
    amp=norm**1.55
    if style=='sustain':
        choir=patch.family=='人声'
        smooth=patch.family in ('弦乐','铜管','人声')
        pre=min(when,duration*.18,.054 if smooth else .029)
        when-=pre;duration+=pre
        attack=min(duration*.45,(.18 if choir else .097 if smooth else .042)*(1.4-.7*norm))
        release=min(.56,max(.135,duration*.32))
        if choir:release+=.23
        if duration<.28:amp*=1.16
        end=duration+release
        # Slight phrase swell and a shaped breath-off replace hard gating.
        env=[[0,0],[attack*.45,.37],[attack,.87],[attack+(duration-attack)*.49,1.],
             [duration,.83+.06*jitter],[duration+.28*release,.47],[duration+.65*release,.115],[end,0]]
        amp*=.80 if choir else .94
    else:
        release={'short':.30,'pluck':.91,'piano':.44,'bell':1.5,'hit':1.35,'fx':.58}[style]
        if ident in ('concert-harp','folk-harp','Harp','steinway'):release=1.45
        if ident in ('clavecin','steinway-dry'):release=.32
        if style=='hit' and ident in ('cymbal','suspended','gong'):release=3.2
        if style=='short':duration=min(.31,duration)
        if style=='pluck' and patch.family=='弦乐':release=.48
        end=duration+release
        attack=min(.002,duration*.2)
        env=[[0,0],[attack,1],[duration,1],[duration+.38*release,.43],[duration+.76*release,.072],[end,0]]
        amp*={'pluck':1.06,'piano':1.14,'bell':.74,'short':1.06,'hit':1.16,'fx':.94}[style]
    return dict(k=file_id(r.file),start=round(max(0.,when),6),rate=round(speed,8),amp=round(amp,6),
        env=[[round(a,6),round(b,5)] for a,b in env],duration=round(end,6),loop=style=='sustain')

def stretch_tail(x,n):
    if n<=len(x) or len(x)<RATE*.34:return x
    # Equal-power overlapping windows inside the steady part of a long sustain.
    i=int(len(x)*.26);j=int(len(x)*.73)
    sub=x[i:j];overlap=min(int(RATE*.115),len(sub)//4)
    out=np.empty((n,x.shape[1]),np.float32)
    out[:j]=x[:j]
    pos=j
    ramp=np.linspace(0,np.pi/2,overlap,dtype=np.float32)[:,None]
    while pos<n:
        out[pos-overlap:pos]=out[pos-overlap:pos]*np.cos(ramp)+sub[:overlap]*np.sin(ramp)
        k=min(len(sub)-overlap,n-pos)
        out[pos:pos+k]=sub[overlap:overlap+k]
        pos+=k
    return out

def synth(spec):
    key=spec['k']
    rate=spec['rate']
    target=round(spec['duration']*RATE)
    pitch_curve=spec.get('bend')
    length=target+(int(target*spec.get('bendHeadroom',.032))+5 if pitch_curve else 0)
    n=int(length*rate)+80
    if key.startswith('audio:'):
        with sf.SoundFile(media_path(key.split(':')[1])) as source:
            start=min(len(source),int(spec.get('offset',0)*RATE))
            if spec.get('reverse'):
                source.seek(max(0,len(source)-start-n))
                raw=source.read(min(n,len(source)-start),always_2d=True,dtype='float32')[::-1].copy()
            else:
                source.seek(start)
                raw=source.read(n,always_2d=True,dtype='float32')
    else:
        raw=recorded(key)
        if spec.get('offset'):raw=raw[round(spec['offset']*RATE):]
    if spec['loop']:raw=stretch_tail(raw,n)
    if not len(raw):return np.zeros((0,2),'f')
    if abs(rate-1)>1e-5:y=soxr.resample(raw[:n],RATE*rate,RATE,quality='HQ')[:length]
    else:y=raw[:length].copy()
    if pitch_curve and len(y)>4:
        from scipy.ndimage import map_coordinates
        knots,cents=zip(*pitch_curve)
        shift=np.interp(np.arange(target)/RATE,knots,cents)
        position=np.cumsum(2**(shift/1200.))-1.
        y=np.stack([map_coordinates(channel,[position],order=3,mode='constant',cval=0.) for channel in y.T],axis=1)
    if not len(y):return np.zeros((0,2),'f')
    env=np.zeros(len(y),dtype='f')
    for (t0,v0),(t1,v1) in zip(spec['env'],spec['env'][1:]):
        a,b=round(t0*RATE),round(t1*RATE)
        if a>=len(y):break
        if a==b:continue
        stop=min(len(y),b)
        env[a:stop]=np.linspace(v0,v0+(v1-v0)*(stop-a)/(b-a),stop-a,endpoint=False,dtype='f')
    y*=env[:,None]*spec['amp']
    return y

