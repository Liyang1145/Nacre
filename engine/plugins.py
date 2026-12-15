"""VST3 host. Only local modules under the explicit plug-in directory are eligible."""
from functools import lru_cache
from pathlib import Path
from threading import RLock
import hashlib, json
import numpy as np
import pedalboard as pb
from . import LIB, RATE

PLUGINS=LIB/'plugins'
LOCK=RLock()
def locations():
    result={}
    for path in PLUGINS.rglob('*.vst3'):
        if path.is_file() and path.resolve().is_relative_to(PLUGINS) and 'x86-win' not in path.parts:
            result[path.stem]=path.absolute()
    return result

def open_vst(name, controls=None):
    if name not in locations(): raise ValueError('未找到 VST3 模块 '+name)
    p=pb.load_plugin(str(locations()[name]))
    for k,v in (controls or {}).items():
        if k in p.parameters:
            p.parameters[k].raw_value=float(np.clip(v,0.,1.))
    return p

def describe(name):
    with LOCK:
        p=open_vst(name)
        return {'name':name,'instrument':p.is_instrument,'parameters':{
            k:dict(value=round(v.raw_value,6),name=v.name,label=v.label,display=str(getattr(p,k,'')))
            for k,v in p.parameters.items()}}

def hall(rt=2.65,delay=27.,algorithm='Hall'):
    from .rooms import ROOMS,MeasuredRoom
    if algorithm in ROOMS:
        try:return MeasuredRoom(rt,delay,algorithm)
        except (OSError,RuntimeError,ValueError):
            return MeasuredRoom(rt,delay,algorithm,preview=True)
    if 'ArSonVerb' not in locations():
        return MeasuredRoom(rt,delay,algorithm,preview=True)
    p=open_vst('ArSonVerb')
    p.mix=1.0
    p.algorithm=algorithm
    p.decay_rt60_s=float(rt)
    p.pre_delay_ms=float(delay)
    p.size=1.17
    p.diffusion=0.81
    p.wet_low_cut_hz=148.
    p.wet_high_cut_hz=9600.
    p.hf_damping_hz=5450.
    p.early_level=0.32
    p.wet_width=1.16
    p.duck_amount=0.
    return p

def render_midi(p,notes,duration,sr=RATE):
    events=[]
    for start,pitch,length,vel in notes:
        events.append(([144,pitch,vel],max(0.,start)))
        events.append(([128,pitch,0],start+length))
    events.sort(key=lambda e:(e[1],e[0][0]))
    return p(events,duration=duration,sample_rate=sr,num_channels=2,buffer_size=512).T.copy()

def probe(name):
    with LOCK:
        path=locations()[name]
        p=open_vst(name)
        if p.is_instrument:
            y=render_midi(p,[(.02,67,.68,90)],1.5)
        else:
            x=np.zeros((2,RATE*2),dtype=np.float32)
            x[:,0]=.8
            y=p(x,RATE).T
        tail=float(np.max(np.abs(y[int(.15*RATE):])))
        if not np.isfinite(y).all() or (name in ('ArSonVerb','Dexed') and tail<1e-7): raise ValueError('VST3 输出异常 '+name)
        return dict(parameters=len(p.parameters),kind='instrument' if p.is_instrument else 'effect',
            peak=float(np.abs(y).max()),after150ms=tail,sha256=hashlib.sha256(path.read_bytes()).hexdigest())

