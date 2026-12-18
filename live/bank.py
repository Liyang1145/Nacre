"""Build live/bin from the fixed slot map with the installed Nacre engine.

From the project root run python -B live/bank.py. Installed sample patches
take priority. Missing instruments use the host's procedural preview bank.
No score, FL Studio installation or VST3 binary is needed for this step.
"""
from pathlib import Path
import struct,sys,os,hashlib,json,math
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from engine.bank import lookup
from engine.fl_live import SLOT_COUNTS
from contextlib import ExitStack
from engine.voices import load_audio,tuned
from engine import RATE,LIB

HEAD=struct.Struct('<8s4IQ')
PART=struct.Struct('<4I96s48s')
ZONE=struct.Struct('<QI6ifII')
assert (HEAD.size,PART.size,ZONE.size)==(32,160,48)
folder=ROOT/'live/bin'

SLOTS=Path(__file__).with_name('slots.json')
# The player treats 3 and 4 as one-shots. Pianos must react to key-up
# and damper events without looping the decaying tail like bowed strings.
STYLES={'sustain':1,'pluck':2,'hit':3,'bell':3,'fx':4,'short':5,'piano':6}


def pcm(path,style):
    y=load_audio(path)
    if y.shape[1]==1:y=np.repeat(y,2,axis=1)
    y=np.ascontiguousarray(y[:,:2])
    if style==1:
        # A live attack has no time to play the full pre-roll of each player.
        n=min(len(y)//192,160)
        if n>1:
            env=np.sqrt(np.mean(y[:n*192].reshape(n,-1)**2,axis=1))
            active=np.flatnonzero(env>=env.max()*.24)
            if len(active):y=y[max(0,(int(active[0])-3)*192):]
    elif style!=4:
        n=min(len(y),int(.14*RATE))
        k=np.max(np.abs(y[:n]),axis=1)
        active=np.flatnonzero(k>=k.max()*.18)
        if len(active):y=y[max(0,int(active[0])-140):]
    limit={1:2.35,2:2.70,3:3.85,4:6.35,5:1.3,6:7.5}[style]
    y=y[:round(limit*RATE)]
    if len(y)<320:raise ValueError(str(path))
    start=end=0
    if style==1 and len(y)>5200:
        # Prefer the longest stable body. Crossfades are applied in the player.
        n=len(y)//480
        rms=np.sqrt(np.mean(y[:n*480].reshape(n,-1)**2,axis=1))
        active=np.flatnonzero(rms>=.48*rms.max())
        if len(active)>=7:
            end=min(len(y)-8,max(4800,480*(int(active[-1])+1)))
            start=min(end//3,max(960,480*(int(active[0])+3),end-60500))
            best=float('inf')
            for e in range(end,max(start+3600,end-13200),-480):
                w=min(4400,(e-start)//4)
                aa=y[start:start+w];bb=y[e-w:e]
                cost=float(np.mean((aa-bb)**2)/max(1e-9,np.mean(aa**2+bb**2))+
                     abs(math.log(max(1e-8,float(np.mean(aa**2)))/max(1e-8,float(np.mean(bb**2)))))*.38+(end-e)/82000)
                if cost<best:best=cost;best_end=e
            if best<1e5:end=best_end
            if end<start+1200:start=end=0
    m=min(len(y)//4,2800);y[-m:]*=np.linspace(1,0,m,dtype='f')[:,None]
    a=min(96,len(y)//10);y[:a]*=np.linspace(0,1,a,dtype='f')[:,None]
    return np.rint(np.clip(y,-1,1)*32767).astype('<i2'),start,end


def read_slots():
    rows=json.loads(SLOTS.read_bytes())
    if not isinstance(rows,list) or len(rows)!=SLOT_COUNTS[2]:
        raise ValueError('Nacre Live 需要 144 个槽位')
    for i,row in enumerate(rows,1):
        if (not isinstance(row,dict) or set(row)!={'slot','id','name','patch'}
                or row['slot']!=i or not all(isinstance(row[k],str) and row[k] and '\0' not in row[k]
                                            for k in ('id','name','patch'))
                or len(row['name'].encode('utf-16-le'))>94
                or len(row['patch'].encode('ascii'))>47):
            raise ValueError(f'无效的 Live 槽位 {i}')
    if len({row['id'] for row in rows})!=len(rows):
        raise ValueError('Live 槽位 ID 重复')
    return rows


def pack(f,rows):
    patches=[lookup(row['patch']) for row in rows]
    total=sum(len(p.regions) for p in patches)
    if any(not p.regions for p in patches) or total>100000:
        raise ValueError('Live 音区数量无效')
    start=HEAD.size+PART.size*len(rows)+ZONE.size*total
    f.seek(start)
    parts=[];zones=[];index=[];cache={}
    base=LIB.resolve()
    for row,patch in zip(rows,patches):
        preview=getattr(patch,'preview',False)
        style=STYLES.get(patch.style,3)
        parts.append(PART.pack(len(zones),len(patch.regions),style,row['slot'],
            row['name'].encode('utf-16-le'),row['patch'].encode('ascii')))
        files=set()
        for r in patch.regions:
            # Virtual paths must reach load_audio unchanged, even with a linked library.
            path=r.file
            if not preview:
                files.add(path.resolve().relative_to(base).as_posix())
            key=(path,style)
            if key not in cache:
                y,lo,hi=pcm(path,style)
                cache[key]=(f.tell(),len(y),lo,hi)
                f.write(y.tobytes())
            at,n,lo,hi=cache[key]
            cv=r.tune if preview else tuned(r,patch.id)
            zones.append(ZONE.pack(at,n,r.root,r.lo,r.hi,r.v0,r.v1,int(r.fixed),cv,lo,hi))
        index.append(dict(**row,library=patch.library,preview=preview,
            sample_count=len({r.file for r in patch.regions}),
            key_centers=len({r.root for r in patch.regions}),
            velocity_ranges=len({(r.v0,r.v1) for r in patch.regions}),files=sorted(files)))
        if row['slot']%10==0:print(row['slot'],len(cache),f.tell()//1048576,'MiB',flush=True)
    size=f.tell()
    if size>4_000_000_000:raise ValueError('超出 Live 音色库大小上限')
    f.seek(0)
    f.write(HEAD.pack(b'NACREL01',1,RATE,len(parts),len(zones),size))
    f.write(b''.join(parts));f.write(b''.join(zones))
    assert f.tell()==start
    f.seek(0)
    return dict(version=1,rate=RATE,channels=len(parts),instruments=len({r['patch'] for r in rows}),
        regions=total,recordings=len(cache),bytes=size,sha256=hashlib.file_digest(f,'sha256').hexdigest(),
        preview_slots=sum(r['preview'] for r in index),slots=index)


def make():
    dst=folder/'NacreLive.ncb'
    manifest=folder/'bank.json'
    if any(p.exists() for p in (dst,manifest)):
        raise FileExistsError('请先另存已有的 NacreLive.ncb 和 bank.json')
    rows=read_slots()
    missing=[r['patch'] for r in rows if getattr(lookup(r['patch']),'preview',False)]
    if missing:
        print('注意，以下槽位只能合成预览，缺少实录映射：',', '.join(missing),flush=True)
    folder.mkdir(parents=True,exist_ok=True)
    # Exclusive creation also protects concurrent runs. Remove only files we created.
    with ExitStack() as rollback:
        with dst.open('x+b') as f:
            rollback.callback(dst.unlink,missing_ok=True)
            result=pack(f,rows)
        with manifest.open('x',encoding='utf8') as output:
            rollback.callback(manifest.unlink,missing_ok=True)
            json.dump(result,output,ensure_ascii=False,indent=2)
        rollback.pop_all()
    print({k:v for k,v in result.items() if k!='slots'})


if __name__=='__main__':make()
