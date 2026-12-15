"""Measure finger vibrato from individual, player-recorded VSCO CE tones.
No soundtrack, melodic phrase or reference mix is an input.
"""
from pathlib import Path
import sys,numpy as np
from scipy import signal,ndimage
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from engine import RATE,LIB
from engine.voices import load_audio
from engine.bank import lookup
from engine.project import save_atomic
def extract(x,root):
    hz=440*2**((root-69)/12)
    # Phase difference around the strongest four partials, pitch-synchronous
    # correlation across harmonics. Filter out slow detune and attack noise.
    f=np.arange(len(x))/RATE
    estimates=[]
    for i in (1,2,3,4):
        v=x*np.exp(-2j*np.pi*f*i*hz)
        b=signal.sosfiltfilt(signal.butter(4,min(83,hz*.29),'lowpass',fs=RATE,output='sos'),v)[::480]
        power=abs(b)**1.25
        diff=np.gradient(np.unwrap(np.angle(b)))*(100/(2*np.pi*i*hz))
        cents=1200*np.log2(1+np.clip(diff,-.20,.20))
        estimates.append((cents,power))
    a,w=np.array(estimates).transpose(1,0,2)
    bend=(w*a).sum(axis=0)/np.maximum(w.sum(axis=0),1e-9)
    out=signal.sosfiltfilt(signal.butter(3,[3.55,8.1],btype='bandpass',fs=100,output='sos'),bend)
    choices=[]
    for t in range(100,len(out)-410,50):
        y=out[t:t+400]
        sz=np.std(y)
        peaks=signal.find_peaks(y,prominence=sz*.65,distance=10)[0]
        if len(peaks)<17 or len(peaks)>29 or sz<4 or sz>40:continue
        agreement=float(np.mean(np.median(np.abs(a[:,t:t+400]-bend[t:t+400]),axis=0)))
        fluct=np.std(y.reshape(8,50).std(1))/sz
        if fluct>.5:continue
        score=np.std(np.diff(peaks))*.13+agreement*.11+fluct
        choices.append((score,t,sz,len(peaks)/4))
    if not choices:return
    score,t,sz,rate=min(choices)
    z=out[t:t+400]/sz
    return dict(quality=round(score,3),start=t/100,depth=round(float(sz),2),hz=rate,cents=np.round(z,4).tolist())
def main():
    items=[]
    for r in lookup('SViolinVib').regions:
        if r.root<59 or r.root>85:continue
        curve=extract(load_audio(r.file).mean(1),r.root)
        if curve:items.append(dict(source=r.file.relative_to(LIB).as_posix(),note=r.root,**curve))
    items=sorted(items,key=lambda x:x['quality'])[:12]
    print('Measured',len(items),'bows',[(q['note'],q['hz'],q['depth'],q['quality'])for q in items])
    assert len(items)>2
    save_atomic(LIB/'recitals/bow.json',items)
if __name__=='__main__':main()

