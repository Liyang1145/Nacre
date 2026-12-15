"""Prepare Iowa's multi-note recordings. Measure pitch rather than trusting
range labels. Keep source intervals, deviations, quality flags and hashes.
No part of a reference composition is used to create a virtual instrument.
"""
from pathlib import Path
import sys,os,math,re,json
for name in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS'):os.environ[name]='1'
import numpy as np
import soundfile as sf
from scipy import signal,fft,ndimage as ndi
from collections import Counter,defaultdict
import soxr
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from engine.bank import midi
from engine.project import save_atomic
D=ROOT/'library/recitals'
STOPS={'violin':dict(G=55,D=62,A=69,E=76),'viola':dict(C=48,G=55,D=62,A=69),
      'cello':dict(C=36,G=43,D=50,A=57),'doublebass':dict(E=28,A=33,D=38,G=43)}
LIMS={'violin':(55,108),'viola':(48,100),'cello':(36,88),'doublebass':(28,77),
      'oboe':(58,94),'Bbclarinet':(50,99),'bassoon':(34,79),'flute':(59,101),'Frenchhorn':(34,84)}
def segments(x,s):
    n=int(s*.01);shape=(-1,n)
    rms=np.sqrt(np.mean(x[:len(x)//n*n].reshape(shape)**2,axis=1))
    db=20*np.log10(np.maximum(1.e-9,rms))
    top=np.percentile(db,94);floor=max(-91,np.percentile(db,1.5))
    env=ndi.median_filter(db,3)
    # Some recordings include gaps with backing noise. Merge short
    # troughs within one bowed note before finding the final boundaries.
    cand=[]
    for threshold in [top-24,top-18,top-14,top-29,top-34,top-41]:
        mask=ndi.binary_closing(env>threshold,np.ones(3,dtype=bool))
        raw=np.flatnonzero(np.diff(np.r_[0,mask,0])).reshape(-1,2)
        take=[(a,b)for a,b in raw if b-a>60]
        if not take:continue
        lengths=np.array([b-a for a,b in take])
        # Maximise the time in clean non-merged spans. The breaks between
        # notes are much longer than an individual dip in the envelope.
        duration=np.median(lengths)
        weight=(len(take)-np.sum(lengths>duration*1.56)-np.sum(lengths<duration*.44)*1.12
            -.10*np.std(lengths)/duration-.013*abs(top-22-threshold))
        cand.append((weight,take))
    if not cand:return []
    take=max(cand,key=lambda x:x[0])[1];out=[]
    for i,(a,b) in enumerate(take):
        ceiling=np.percentile(db[a:b],82)
        cut=ceiling-29
        hits=np.flatnonzero(db[a:b]>cut)
        if not len(hits):continue
        lo=a+int(hits[0]);hi=a+int(hits[-1])
        while lo>1 and db[lo-1]>cut:lo-=1
        while hi+1<len(db)and db[hi+1]>cut:hi+=1
        boundL=(take[i-1][1]+a)//2 if i else 0
        boundR=(take[i+1][0]+b)//2 if i+1<len(take)else len(db)
        out.append((max(boundL,lo-8)*n,min(boundR,hi+19)*n,float(ceiling-floor)))
    return out
def harmonics(x,s,limits):
    # Median per-window evidence resists room noise, a strong second
    # partial and a short note discontinuity near the bow change.
    f0=np.arange(limits[0]-1,limits[1]+1,.025)
    hz=440*2**((f0-69)/12)
    h=np.arange(1,11)
    levels=hz[:,None]*h[None,:]
    k=min(round(s*.47),len(x)//3)
    length=fft.next_fast_len(max(s,2*k))
    spectra=[]
    for frac in [.27,.43,.57,.71]:
        j=max(0,round(len(x)*frac)-k//2)
        z=x[j:j+k];a=abs(fft.rfft(z*np.hanning(len(z)),length))
        spectra.append(a)
    spect=np.array(spectra)
    freq=fft.rfftfreq(length,1/s)
    power=[]
    for a in spect:
        hpk=np.interp(levels,freq,a,right=0)
        hpk/=max(float(np.max(a)),1e-12)
        p=np.sum(hpk**.82/np.sqrt(h[None,:]),axis=1)
        power.append(p)
    p=np.asarray(power);consensus=np.mean(p,axis=0)
    # Broad vibrato may contain two equally strong sidebands.
    peak=int(np.argmax(ndi.gaussian_filter1d(consensus,5.)))
    ix=max(0,peak-21);jx=min(len(f0),peak+22)
    w=p[:,ix:jx]**2.35
    positions=np.sum(w*f0[ix:jx],1)/np.maximum(np.sum(w,1),1.e-12)
    center=float(np.median(positions))
    note=round(center);dev=100*(center-note)
    v=float(np.ptp(positions))*100
    centroid=float(np.median((spect**2@freq)/np.maximum(1e-10,(spect**2).sum(axis=1))))
    content=float(np.mean(((spect[:,freq>4600])**2).sum(axis=1)/np.maximum(1e-10,(spect**2).sum(axis=1))))
    return note,round(dev,1),round(v,1),round(centroid),round(10*math.log10(max(content,1.e-9)),1)
def split(f):
    part=f.parent.name
    vel=re.search(r'\.(ff|mf|pp|f|p|mp)\.',f.name,re.I)
    if not vel:return [],[]
    vol=vel[1].lower()
    timbre='vib' if '.vib.'in f.name else 'nonvib' if '.nonvib.'in f.name else 'ord'
    string=re.search(r'sul([A-G])',f.name)
    lane=string[1] if string else ''
    limit=LIMS[part]
    if lane and part in STOPS:limit=(STOPS[part][lane],min(limit[1],STOPS[part][lane]+32))
    x,s=sf.read(f,dtype='float32')
    if x.ndim>1:x=x.mean(1)
    sos=signal.butter(2,max(28,min(96,440*2**((limit[0]-69)/12)*.43)),'highpass',fs=s,output='sos')
    x=signal.sosfilt(sos.astype('f'),x)
    out=[];bad=[]
    pieces=segments(x,s)
    tokens=re.findall(r'[A-G][b#]?\d',f.stem.split('.')[-1])
    bounds=[midi(k) for k in tokens]
    for i,(a,b,snr)in enumerate(pieces):
        y=x[a:b].copy()
        narrow=limit
        if bounds and bounds[0]<=bounds[-1] and (len(pieces)>=2 or bounds[0]==bounds[-1]):
            expected=bounds[0]+(bounds[-1]-bounds[0])*i/max(1,len(pieces)-1)
            wide=max(2,round((bounds[-1]-bounds[0])*.19))
            if part=='Frenchhorn'and abs((bounds[-1]-bounds[0])+1-len(pieces))>3:wide=10
            narrow=(max(limit[0],math.floor(expected-wide)),min(limit[1],math.ceil(expected+wide)))
            if narrow[1]<=narrow[0]:narrow=limit
        note,dev,spread,col,hi=harmonics(y,s,narrow)
        # Reject bad pitches or clicks instead of matching them by file order.
        row=dict(source=f.name,start=int(a),stop=int(b),rate=s,part=part,layer=vol,colour=timbre,string=lane,
                 note=note,cents=dev,spread=spread,centroid=col,high=hi,snr=round(snr,1),
                 length=round(len(y)/s,4),rms=round(20*math.log10(max(1.e-9,float(y.std()))),1))
        if note<limit[0] or note>limit[1]or spread>81 or snr<12 or len(y)<.74*s or abs(dev)>49:
            bad.append(row);continue
        if out and note!=out[-1]['note']+1:row['nonSequential']=True
        # A soft edge contains the mechanical lead-in. A separate measured
        # offset later chooses an onset or a stable portion for each gesture.
        y[:int(.008*s)]*=np.sin(np.linspace(0,np.pi/2,int(.008*s)))**2
        y[-int(.11*s):]*=np.cos(np.linspace(0,np.pi/2,int(.11*s)))**2
        # Normalize the file's peak only to maximise integer precision. A
        # gain-controlled velocity curve is applied by Nacre on playback.
        y=soxr.resample(y,s,48000,quality='VHQ')
        peak=float(abs(y).max())
        y*=.87/max(1.e-9,peak)
        dest=D/'samples'/part/(f.stem+f'-{i+1:02}-{note:03}.flac')
        dest.parent.mkdir(exist_ok=True,parents=True)
        sf.write(dest,y,48000,subtype='PCM_24')
        row['sample']=dest.relative_to(D).as_posix()
        row['open']=STOPS.get(part,{}).get(lane)
        out.append(row)
    return out,bad
def process(part):
    rows=[];rej=[]
    items=sorted((D/'raw'/part).glob('*.aif*'))
    if not items:raise ValueError(part+' missing')
    for f in items:
        res,failed=split(f)
        rows.extend(res);rej.extend(failed)
    rows.sort(key=lambda e:(e['note'],e['layer'],e['string'],e['colour']))
    assert rows,part
    save_atomic(D/(part+'-notes.json'),rows)
    save_atomic(D/(part+'-excluded.json'),rej)
    print(part,len(items),'takes',len(rows),'excluded',len(rej),'skips',sum(q.get('nonSequential',False)for q in rows),flush=True)
    for layer in ['pp','mf','ff']:
        bylayer=[r for r in rows if r['layer']==layer]
        if not bylayer:continue
        notes=set(q['note']for q in bylayer)
        missing=sorted(set(range(min(notes),max(notes)+1))-notes)
        print(layer,len(bylayer),'zones',len(notes),'range',(min(notes),max(notes)), 'holes',missing[:12], 'detune p90',round(np.percentile([abs(q['cents'])for q in bylayer],90),1),flush=True)
if __name__=='__main__':
    for part in sys.argv[1:]:process(part)

