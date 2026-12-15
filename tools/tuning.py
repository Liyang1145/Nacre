"""Measure near-root tuning. Keep noisy or ambiguous notes untouched."""
from engine.bank import bank,LIB
from engine import ROOT
import numpy as np, soundfile as sf
from concurrent.futures import ThreadPoolExecutor
from collections import defaultdict
import json

def estimate(arg):
    f,n=arg
    with sf.SoundFile(f) as handle:
        sr=handle.samplerate
        audio=handle.read(min(int(sr*2.6),len(handle)),dtype='float32',always_2d=True).mean(1)
    if len(audio)<1600:return None
    audio=audio[np.argmax(np.abs(audio)>.03*max(abs(audio).max(),1e-7)):]
    if len(audio)<1600:return None
    size=2**int(np.ceil(np.log2(len(audio)*1.8)))
    a=abs(np.fft.rfft(audio*np.hanning(len(audio)),n=size))[:size//3]
    peak=np.argmax(a)
    target=440*2**((n-69)/12)*size/sr
    if peak==0:return None
    i=max(1,round(target*.952))
    j=min(len(a)-1,round(target*1.048)+1)
    if j<=i:return None
    k=np.argmax(a[i:j])+i
    offset=np.clip(.5*(a[k-1]-a[k+1])/max(1e-10,2*a[k]-a[k-1]-a[k+1]),-.5,.5)
    return [round(1200*np.log2((k+offset)/target),1),round(1200*np.log2(peak/target),1),round(20*np.log10((a[k]+1e-8)/(a[peak]+1e-8)),1)]

def run():
    out={};summary=defaultdict(list)
    regs={(r.file,r.root) for p in bank().values() for r in p.regions if not r.fixed and p.id!='GM-StylePerc'}
    with ThreadPoolExecutor(3) as pool:
        for (f,n),row in zip(regs,pool.map(estimate,regs)):
            if row:out[f.relative_to(LIB).as_posix()+'@'+str(n)]=row
    for p in bank().values():
        for r in p.regions:
            row=out.get(r.file.relative_to(LIB).as_posix()+'@'+str(r.root))
            if row:summary[p.id].append(row)
    for k,x in summary.items():
        a=np.array(x)
        print(k,len(x), 'cents',round(float(np.median(a[:,0])),1),'peak',round(float(np.median(a[:,1])),1),'rel',round(float(np.median(a[:,2])),1),'outliers',int(np.sum((abs(a[:,0])>50)|(a[:,2]<-29))))
    (ROOT/'library/tuning.json').write_text(json.dumps(out,sort_keys=True,indent=None),encoding='utf8')
if __name__=='__main__':run()

