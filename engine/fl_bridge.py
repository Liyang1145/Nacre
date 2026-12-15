"""Nacre / FL Studio interchange. Projects are data, never plugin hosts on import."""
from __future__ import annotations
import collections, math, hashlib, io, json, re, struct, zipfile
from pathlib import Path
import numpy as np
import soundfile as sf
import soxr
from . import CACHE, MEDIA, RATE
from .project import Project,Track,Tempo,Master,slug,uid,save_atomic
from .bank import bank,lookup
from .voices import voice,synth,media_path
from .flp_binary import PPQ,NOTE,CLIP,MAX_FILE,decode,build,enc,txt,LE,color,pack_note,make_clip,read_template

EVENT=struct.Struct('<IIi')
SPEED=0x40000005
MAX_EVENTS=180000
BOOK=CACHE/'flbridge'/'receipts'
def clamp(x,lo,hi):return max(lo,min(hi,x))
def tick(b):return max(0,round(b*PPQ))
def json_bytes(v):return json.dumps(v,ensure_ascii=False,separators=(',',':')).encode('utf8')
def ctrl(ch,param):return (ch<<16)|param
def knob(dB):return round(clamp(10000*10**(dB/48.),0,12800))
def pan(x):return round(6400*(x+1))
def untune(n):return 1200*math.log2(max(1.e-6,n))
def ident(v):return hashlib.sha256(v).hexdigest()

def representative(tr,clock,out,held=False):
    """One short playable attack per rack entry, to audition the notation.
    The mix/printing project uses independent full-resolution tracks."""
    if tr.instrument.startswith('audio:'):
        import shutil
        with sf.SoundFile(media_path(tr.instrument[6:]))as src:
            src.seek(min(len(src),round(tr.offset*RATE)))
            y=src.read(dtype='float32',always_2d=True)
        if tr.reverse:y=y[::-1]
        if not len(y):raise ValueError('导入音频超出范围')
        sf.write(out,y,RATE,subtype='PCM_24')
        return 60
    key=int(np.median([k for _,k,_,_ in tr.notes])) if tr.notes else 60
    if tr.instrument.startswith('vst:'):
        return None
    p=lookup(tr.instrument)
    dur=(3.6 if held else .67) if p.style=='sustain' else 1.35
    note=(0,key,clock.beat(dur),80)
    tmp=tr.model_copy(update={'notes':[note],'pitchBends':[],'variationOffsets':[],'pedal':[]})
    x=synth(voice(tmp,note,0,clock))[:round(RATE*dur)].copy()
    if not len(x):return None
    if held:
        # The renderer may place attack preparation before a scheduled note.
        # Trim only leading near silence for a piano-roll preview.
        mono=np.max(np.abs(x),axis=1)
        attack=np.flatnonzero(mono>max(mono)*.13)
        if len(attack):x=x[max(0,int(attack[0]) - int(.005*RATE)):].copy()
    x*=(.31 if held else .48)/max(.03,float(np.max(abs(x))))
    m=min(len(x),int(RATE*min(.18,dur*.32)))
    x[-m:]*=np.linspace(1,0,m,dtype='f')[:,None]
    sf.write(out,x,RATE,subtype='PCM_16')
    return key

def controls(tr,ch,clock,base,stop):
    points={}
    def add(t,k,v):
        if base<=t<stop:points[t-base,k]=int(v)
    for param,code,convert in [('gain',0,knob),('pan',1,pan)]:
        lane=tr.auto.get(param,[])
        if not lane:continue
        x,y=zip(*lane);start=base/PPQ
        add(base,ctrl(ch,code),convert(float(np.interp(start,x,y))))
        for (t,v),(u,w)in zip(lane,lane[1:]):
            if u<start or t>=stop/PPQ:continue
            count=clamp(round((u-t)*8),1,160)
            for j in range(count):
                add(tick(t+(u-t)*j/count),ctrl(ch,code),convert(v+(w-v)*j/count))
        add(tick(x[-1]),ctrl(ch,code),convert(y[-1]))
    spans={(tick(t),k):d for t,k,d,v in tr.notes}
    for t,k,vec in tr.pitchBends:
        d=spans.get((tick(t),k))
        if d is None:continue
        begin=clock.seconds(t);length=clock.seconds(t+d)-begin
        for (r,a),(s,b) in zip(vec,vec[1:]):
            count=clamp(round(length*(s-r)/.009),1,500)
            for j in range(count+1):
                pos=clock.beat(begin+(r+(s-r)*j/count)*length)
                add(min(tick(t+d)-1,tick(pos)),ctrl(ch,4),round(a+(b-a)*j/count))
        add(tick(t+d),ctrl(ch,4),0)
    return points

def write_score(project,out,*,template=None):
    """Write native sampler channels and piano rolls plus the Nacre performance
    snapshot used solely to restore properties unsupported in an FL sampler."""
    if not project.tracks:raise ValueError('空工程没有可交换的音轨')
    template=read_template(template)
    out=Path(out);out.mkdir(exist_ok=True,parents=True)
    meta=project.model_dump_json().encode('utf8')
    digest=ident(meta);clock=project.clock()
    channels=[];patterns=[];clips=[];files=[];warnings=[]
    if any(t.instrument.startswith('vst:')for t in project.tracks):
        warnings.append('VST 乐器仅转写音符，回放请使用分轨版或在 FL 指定插件')
    for j,tr in enumerate(project.tracks):
        fname='NA_'+digest[:8]+'_%02d.wav'%(j+1)
        sample=out/fname;key=representative(tr,clock,sample)
        if key is not None:files.append(sample)
        channels.append(dict(name=tr.name,color=tr.color,path=fname if key is not None else '',
            root=60 if key is None else key,level=knob(tr.gain),pan=pan(tr.pan),on=not tr.mute and (not any(x.solo for x in project.tracks) or tr.solo)))
        begin=max(0,int(min((n[0]for n in tr.notes),default=0)/project.bar)*project.bar)
        start=0 if j==0 else tick(begin)
        last=tick(project.end) if j==0 else max([start+1]+[tick(t+d)for t,n,d,v in tr.notes])
        notes=b''.join(pack_note(tick(t)-start,j,tick(t+d)-tick(t),n,v)for t,n,d,v in tr.notes)
        ctl=controls(tr,j,clock,start,last)
        if j==0 and project.tempo:
            for t,bpm in [(0,project.bpm),*project.tempo]:
                if tick(t)<last:ctl[tick(t),SPEED]=round(bpm*1000)
        events=b''.join(EVENT.pack(pos,id,val)for (pos,id),val in sorted(ctl.items()))
        patterns.append(dict(name=tr.name,color=tr.color,notes=notes,controllers=events))
        if tr.notes or j==0:clips.append(make_clip(start,j+1,last-start,j))
    clips.sort(key=lambda c:LE(c[:4]))
    native=build(project.title,project.bpm,project.meter,channels,patterns,clips,[(tick(t),s) for t,s in project.marks],
                 'Nacre/1 '+digest+'\r\nNative notes and tempo. Samplers are guide sounds. Keep the accompanying samples.',template=template)
    name='Nacre_Notes.flp'
    (out/name).write_bytes(native)
    BOOK.mkdir(exist_ok=True,parents=True)
    book=BOOK/(digest+'.nacre')
    if not book.exists():save_atomic(book,project)
    with zipfile.ZipFile(out/'Nacre_Notes.zip','w',compression=zipfile.ZIP_DEFLATED,compresslevel=3) as z:
        z.writestr(name,native);z.writestr('Nacre.source.nacre',meta)
        for f in files:z.write(f,f.name)
    return dict(file=name,channels=len(channels),notes=sum(len(t.notes) for t in project.tracks),
        patterns=len(patterns),samples=len(files),warnings=warnings,receipt=digest)

def extract(data):
    ppq,nch,items=decode(data)
    version=next((v.decode('ascii','ignore').strip(chr(0))for k,v in items if k==199),'')
    try:major=int(version.split('.')[0])
    except ValueError:raise ValueError('缺少 FL Studio 版本')
    unicode=major>=12
    patterns={};controllers=collections.defaultdict(list);names={};channels={};arrs={};ar=0
    pat=0;channel=None;project={};nnotes=0;lastmark=None;marks=[]
    for k,v in items:
        if k==65:pat=LE(v);channel=None
        elif k==64:
            channel=LE(v)
            channels[channel]=dict(name='',instrument='',path='',kind=0,level=10000,pan=6400,on=True,root=60,color='',route=0)
        elif k==99:channel=None;ar=LE(v)
        elif k==236:channel=None
        elif k==224:
            if len(v)%24:raise ValueError('不支持此旧版 FLP 的音符格式')
            nnotes+=len(v)//24
            if nnotes>MAX_EVENTS:raise ValueError('FLP 乐谱过大')
            patterns[pat]=list(NOTE.iter_unpack(v))
        elif k==223:
            if len(v)%12 or len(v)>12000000:raise ValueError('不支持此控制器格式')
            controllers[pat].extend(EVENT.iter_unpack(v))
        elif k==193:names[pat]=txt(v,unicode)
        elif k==233:
            if not v:arrs[ar]=[];continue
            strides=(60,32) if major>20 else (32,60)
            stride=next((s for s in strides if len(v)%s==0 and all(LE(v[i+4:i+6])==20480 for i in range(0,min(len(v),s*32),s))),None)
            if not stride or len(v)//stride>100000:raise ValueError('未知的 FLP 播放列表格式')
            arrs[ar]=[CLIP.unpack_from(v,i)for i in range(0,len(v),stride)]
        elif k==148:lastmark=LE(v)&0x7ffffff
        elif k==205 and lastmark is not None:
            if v and ar==next(iter(arrs),ar):marks.append((lastmark/ppq,txt(v,unicode)[:96]))
            lastmark=None
        elif k in (17,18,67,156):project[k]=LE(v)
        elif k in (194,195,207):project[k]=txt(v,unicode)
        elif channel is not None:
            z=channels[channel]
            if k==21:z['kind']=LE(v)
            elif k==0:z['on']=bool(LE(v))
            elif k==22:z['route']=LE(v)
            elif k==135:z['root']=LE(v)
            elif k==128:z['color']='#'+v[:3].hex()
            elif k==219 and len(v)>=8:z['pan'],z['level']=struct.unpack_from('<II',v)
            elif k in (192,203):z['name']=txt(v,unicode)
            elif k==201:z['instrument']=txt(v,unicode)
            elif k==196:z['path']=txt(v,unicode)
            elif k==213 and z['instrument'].casefold()=='fruity wrapper':
                from .fl_live import read_slot
                slot=read_slot(v)
                if slot:z['live_slot']=slot
    if len(channels)!=nch or nch>4096:raise ValueError('FLP 通道表不完整')
    return ppq,version,project,channels,patterns,controllers,names,arrs,marks

def write_layers(project,render_dir,out,progress=lambda n,s:None,*,template=None):
    """Bake a common limiter envelope into the dry desks and room return.
    Audio clips use a linear time ruler: 125 BPM, PPQ 960 = 24 frames/tick.
    For tempo-mapped editing use the companion Notes project."""
    template=read_template(template)
    from .render import master_curve,db
    folder=Path(render_dir);out=Path(out);out.mkdir(parents=True,exist_ok=True)
    mix=json.loads((folder/'mix.json').read_bytes())
    inputs=sorted((folder/'Stems').glob('*.flac'))
    scale=4.
    if not inputs:
        inputs=sorted((folder/'Stems').glob('*.wav'));scale=1.
    if len(inputs)!=1+len(mix['tracks']):raise ValueError('缺少交换用分轨，需用 flac 模式导出')
    n=mix['frames'];h=RATE*2;files=[];arr=[];channels=[];rowlabels=[]
    if n>RATE*1200:raise ValueError('FL 分轨交换单次最大 20 分钟')
    # Derive the same linked gain as the normal Nacre bounce, below any
    # optional third-party master inserts. No master recording is used.
    bus=np.zeros((n,3),'f')
    for j,f in enumerate(inputs):
        with sf.SoundFile(f)as src:
            if len(src)!=n or src.samplerate!=RATE or src.channels!=2:raise ValueError('分轨长度或格式不一致')
            for i in range(0,n,h):bus[i:i+h,:2]+=src.read(h,dtype='float32')*scale
        progress(.05+.25*(j+1)/len(inputs),'合计分轨')
    bus[:,2]=1.e-6
    master_curve(bus,project,db(mix['masterTrimDb']))
    gain=bus[:,2].copy()*(scale*1.e6*db(mix.get('safetyTrimDb',0)))
    fade=min(n,int(RATE*.45));gain[-fade:]*=np.linspace(1,0,fade,dtype='f')
    del bus
    tracks={t.id:t for t in project.tracks}
    for j,f in enumerate(inputs):
        row=j-1 if j else len(inputs)-1
        if j:
            t=tracks[mix['tracks'][j-1]['id']];name=t.name;col=t.color
        else:name='空间 · '+mix['space'];col='#579db9'
        rowlabels.append((row,name,col))
        # Trim only digital silence. Avoid loading minutes of empty audio
        # into each sampler, and keep all clips on their own mixer insert.
        x=sf.read(f,dtype='float32')[0]
        x*=gain[:,None]
        valid=[]
        for a in range(0,n,h):
            frames=np.flatnonzero(np.any(x[a:a+h]!=0,axis=1))
            if len(frames):
                l=a+int(frames[0]);r=a+int(frames[-1])+1
                if valid and l-valid[-1][1]<RATE*6:valid[-1][1]=r
                else:valid.append([l,r])
        if len(channels)+len(valid)>3900:raise ValueError('音频片段过多')
        if j==0 and not valid:valid=[(0,n)]
        for m,(l,r)in enumerate(valid,1):
            # 20 ticks = 10 ms, an integral frame at both 44.1 and 48 kHz.
            start=(max(0,l-2400)//480)*20
            stop=min(math.ceil(n/24),math.ceil((r+3600)/480)*20)
            if j==0 and m==len(valid):stop=math.ceil(n/24)
            part=x[start*24:stop*24]
            fname='Print_%02d_%03d.flac'%(row+1,m)
            if np.max(abs(part))>=.99999:
                fname=fname.replace('.flac','.wav')
                sf.write(out/fname,part,RATE,subtype='FLOAT')
            else:sf.write(out/fname,part,RATE,subtype='PCM_24',compression_level=.16)
            files.append(fname)
            arr.append(make_clip(start,len(channels),stop-start,row,True))
            channels.append(dict(name=name+' · '+str(m),color=col,audio=True,path=fname,
                                 route=row+1,level=10000))
        del x
        progress(.31+.63*(j+1)/len(inputs),'分轨封装 '+name)
    arr.sort(key=lambda b:(LE(b[:4]),-LE(b[12:14])))
    clock=project.clock()
    data=build(project.title+' · 分轨',125,'4/4',channels,[],arr,
               [(round(clock.seconds(t)*2000),s)for t,s in project.marks],
               'Nacre printed audio. Fixed real-time grid, 125 BPM. For notation use Nacre_Notes.flp.',labels=sorted(rowlabels),template=template)
    target=out/'Nacre_Stems.flp';target.write_bytes(data)
    with zipfile.ZipFile(out/'Nacre_Stems.zip','w',compression=zipfile.ZIP_STORED,allowZip64=True)as ar:
        ar.write(target,target.name)
        for f in files:ar.write(out/f,f)
    return dict(tracks=len(inputs),clips=len(channels),masterInsertsOmitted=bool(project.master.inserts))


def as_meter(meta):
    m=f"{meta.get(17,4)}/{meta.get(18,4)}"
    return m if m in ('2/4','3/4','4/4','5/4','6/8','7/8','9/8','12/8') else '4/4'

def patch_for(ch,rows):
    s=(ch['name']+' '+ch['instrument']).casefold()
    pairs=[('double bass|contrabass|低音提琴','ContrabassSusVB'),('bassoon|巴松','BassoonSus'),
      ('clarinet|单簧','ClarinetSus'),('piccolo|短笛','PiccoloSus'),('flute|长笛','FluteSusVib'),
      ('oboe|双簧','OboeSusNV'),('trombone|长号','TromboneSus'),('trumpet|小号','TrumpetSus'),
      ('horn|圆号','FHornSus'),('violin|string|提琴群|小提琴','ViolinEnsSusVib'),
      ('cello|大提琴','CelloEnsSusVib'),('viola|中提琴','ViolaEnsSusVib'),('harp|竖琴','concert-harp'),
      ('sitar|西塔尔','raikar-sitar'),('guitar|吉他','spanish-classical'),
      ('kick|bass drum|底鼓|大鼓','bassdrum'),('clap|snare|军鼓','snare'),
      ('hat|shak|tamb|铃鼓','tamb'),('crash|cymbal|镲','cymbal'),('bass|贝斯','mis-DoubleBass-pizz'),
      ('organ|管风琴','OrganQuiet'),('vocal|voice|choir|人声','vpo-choir-MIXED-sustain')]
    return next((key for rule,key in pairs if re.search(rule,s) and key in bank()),'steinway')

def receipt(meta,embedded):
    match=re.search(r'Nacre/[12] ([0-9a-f]{64})',meta.get(195,''))
    if not match:return
    key=match[1];f=BOOK/(key+'.nacre')
    trusted=f.is_file()
    data=f.read_bytes() if trusted else embedded
    if data is None or ident(data)!=key:return
    original=Project.model_validate_json(data)
    # Untrusted archives can supply notation, not a request to load a VST
    # or to look up another project's media.
    if not trusted and (original.master.inserts or any(t.inserts or t.instrument not in bank()for t in original.tracks)):return
    return original

def arranged(ppq,meta,ch,pat,controllers,arrs,warnings):
    clips=next((a for a in arrs.values()if a),[])
    if len(arrs)>1:warnings.append('包含多个编排，使用第一个有内容的播放列表')
    if not clips:
        # Files saved in pattern mode sometimes have no playlist at all.
        t=0
        for k,events in sorted(pat.items()):
            size=max([pos+max(1,length) for pos,_,_,length,*_ in events]or[ppq*4])
            size=((size+4*ppq-1)//(ppq*4))*4*ppq
            clips.append(CLIP.unpack(make_clip(t,k,size,0)));t+=size
        if clips:warnings.append('没有播放列表，已按编号依次排列钢琴卷帘')
    parts=collections.defaultdict(list);audio=[];events={};maxpos=0;count=0;muted=0;work=0
    for pos,base,idx,length,track,group,_,flags,_,begin,end in clips:
        if not length:continue
        if flags&0x1000:muted+=1;continue
        if pos+length>8192*ppq:raise ValueError('播放列表超过可编辑范围')
        maxpos=max(maxpos,pos+length)
        if idx<=base:
            if idx in ch and ch[idx]['kind']==4:audio.append((499-track,idx,pos,length,begin,end))
            continue
        key=idx-base
        offset=begin if begin<ppq*8192 else 0
        work+=len(pat.get(key,()))+len(controllers.get(key,()))
        if work>3500000:raise ValueError('展开的 FL 编排过大')
        for t,fl,c,d,p,g,fp,_,rel,mid,sc,v,x,y in pat.get(key,()):
            if c not in ch or p>127 or v==0:continue
            if d>=0x40000000:d=max(1,ppq//4)
            left=max(offset,t);right=min(offset+length,t+max(1,d))
            if right<=left:continue
            count+=1
            if count>MAX_EVENTS:raise ValueError('展开后音符过多')
            parts[c].append((pos+left-offset,p,right-left,min(v,127),fl,fp))
        for t,num,value in controllers.get(key,()):
            if offset<=t<offset+length:events[(pos+t-offset,num)]=value
    if muted:warnings.append(f'已跳过 {muted} 个静音片段')
    return parts,audio,events,maxpos

def _wave_tracks(audio,channels,project,ppq,archive,files,warnings):
    from .voices import MEDIA
    if not audio:return []
    if archive is None:
        warnings.append(f'{len(audio)} 个音频片段未附采样。请从 FL 导出 Zipped loop package 再导入')
        return []
    grouped=collections.defaultdict(list);lost=0
    for lane,c,pos,length,a,b in audio:
        ch=channels[c];k=Path(ch['path'].replace(chr(92),'/')).name.casefold()
        if k not in files or not k.endswith(('.flac','.wav','.mp3','.aiff','.aif','.ogg')):lost+=1;continue
        grouped[lane,c if lane<0 else 0].append((pos,c,length,a,b,k))
    if lost:warnings.append(f'{lost} 个音频片段缺少可用的归档采样')
    if any(c['kind']==5 for c in channels.values()):warnings.append('音频片段按原速对齐，没有应用 FL 自动化剪辑和时间拉伸')
    if len(grouped)+len(project.tracks)>96:raise ValueError('含音频共超过 96 条轨道，建议在 FL 先做分组整合')
    clock=project.clock();result=[];budget=0
    for group,clips in sorted(grouped.items()):
        first=min(q[0] for q in clips)/ppq;last=max(q[0]+q[2]for q in clips)/ppq
        frames=round((clock.seconds(last)-clock.seconds(first))*RATE)
        if frames<1:continue
        budget+=frames
        if frames>RATE*1800 or budget>RATE*60*540:raise ValueError('音频展开过大')
        digest=hashlib.sha256(json_bytes([clips,project.bpm,project.tempo,ppq,
                [(files[z[5]].CRC,files[z[5]].file_size)for z in clips]])).hexdigest()[:24]
        # Only names explicitly present inside this archive are read.
        target=MEDIA/(digest+'.wav')
        if not target.is_file():
            arr=np.zeros((frames,2),'f')
            for pos,c,length,a,b,k in clips:
                if files[k].file_size>512*1024**2:raise ValueError('归档中单个采样过大')
                with sf.SoundFile(io.BytesIO(archive.read(files[k])))as source:
                    if source.channels>8 or source.frames>source.samplerate*1800 or not 8000<=source.samplerate<=384000:
                        raise ValueError('归档采样规格不支持')
                    start=round((clock.seconds(pos/ppq)-clock.seconds(first))*RATE)
                    until=round((clock.seconds((pos+length)/ppq)-clock.seconds(first))*RATE)
                    # Older audio clips can store a negative floating-point
                    # sentinel. Integer windows in newer files are in ticks.
                    if 0<a<ppq*8192:source.seek(min(len(source),round(clock.seconds(a/ppq)*source.samplerate)))
                    count=max(0,until-start)
                    chunk=source.read(frames=math.ceil(count*source.samplerate/RATE),dtype='float32',always_2d=True)
                    if not len(chunk):continue
                    if len(chunk)>RATE*1800:raise ValueError('音频采样过长')
                    if source.samplerate!=RATE:chunk=soxr.resample(chunk,source.samplerate,RATE)
                    if chunk.shape[1]==1:chunk=np.repeat(chunk,2,axis=1)
                    count=min(count,len(chunk),frames-start)
                    if count>0 and channels[c]['on']:
                        arr[start:start+count]+=chunk[:count,:2]*((channels[c]['level']/10000)**2.4)
            if not np.isfinite(arr).all():raise ValueError('音频含非有限数')
            temp=MEDIA/(uid()+'.wav')
            try:
                sf.write(temp,arr,RATE,subtype='FLOAT');temp.replace(target)
            finally:temp.unlink(missing_ok=True)
            del arr
        result.append(Track(id='flclip-'+str(len(result)),name=(channels[clips[0][1]]['name'] or f'Audio {group[0]+1}')[:96],
                  family='音频',instrument='audio:'+digest,gain=0,send=0,notes=[(first,60,last-first,100)]))
    return result

def load_project(raw,title,archive=None,files=None,embedded=None):
    ppq,version,meta,channels,pat,ct,names,arrs,marks=extract(raw)
    warnings=[];source=receipt(meta,embedded)
    parts,audio,events,last=arranged(ppq,meta,channels,pat,ct,arrs,warnings)
    meter=as_meter(meta);bpm=meta.get(156,120000)/1000
    tempos={t/ppq:v/1000 for (t,k),v in events.items()if k==SPEED and 30000<=v<=300000}
    if 0 in tempos:bpm=tempos.pop(0)
    if not 30<=bpm<=300:raise ValueError('速度须在 30–300 BPM')
    tempo=sorted(tempos.items())
    if source and round(source.bpm,3)==round(bpm,3):bpm=source.bpm
    if source and [(round(t*ppq),round(v*1000))for t,v in source.tempo]==[(round(t*ppq),round(v*1000)) for t,v in tempo]:
        tempo=source.tempo
    p=Project(title=(meta.get(194)or title or 'FL Studio')[:96],bpm=bpm,meter=meter,tempo=tempo,tracks=[],
        bars=1,marks=[(t,s)for t,s in marks if s and 0<=t<=8192][:512],master=Master(reverb=0))
    if source:
        p.author=source.author;p.master=source.master;p.chords=source.chords;p.key=source.key
        p.history=source.history;p.flSource=source.flSource if source.flSource and BOOK.joinpath(ident(source.model_dump_json().encode())+'.nacre').exists() else ''
        if [(round(t*ppq),s)for t,s in source.marks]==[(round(t*ppq),s)for t,s in p.marks]:p.marks=source.marks
    p.bars=max(1,math.ceil(last/ppq/p.bar-1.e-6),source.bars if source else 1)
    if p.bars>512:raise ValueError('播放列表超过当前宿主 512 小节上限')
    clocks=p.clock()
    lane=collections.defaultdict(lambda:collections.defaultdict(list))
    for (t,num),value in sorted(events.items()):
        if num==SPEED:continue
        lane[num>>16][num&65535].append((t/ppq,value))
    from .fl_edit import binding,follow_edits,is_edit,save_binding
    editable=source is not None and is_edit(meta)
    identities=binding(source,channels) if editable else {}
    from . import fl_live
    live=fl_live.catalog()if any(c.get('live_slot')for c in channels.values())else []
    live_count=0
    channels_by_id={}
    original_names={t.name:t for t in source.tracks} if source else {}
    used=set();slides=0
    if not source and parts:warnings.append('已按播放列表展开音符。外部插件、混音器效果及采样音色以本机近似音色代奏')
    if any(c['kind']==5 for c in channels.values()):warnings.append('独立自动化剪辑未转换，仅解析 Pattern 内的速度、音量与声像事件')
    for j,ch in channels.items():
        origin=source.tracks[j] if source and j<len(source.tracks) else None
        if editable:origin=identities.get(j)
        elif ch['name'] in original_names and original_names[ch['name']].id not in used:origin=original_names[ch['name']]
        if origin and origin.id in used:origin=None
        rawnotes=sorted(parts[j],key=lambda n:n[:2])
        if not rawnotes and not origin:continue
        if len(p.tracks)>=96:raise ValueError('活动乐器超过 Nacre 的 96 轨上限')
        if origin:
            tr=origin.model_copy(deep=True);used.add(tr.id)
        else:
            instr=patch_for(ch,rawnotes)
            tr=Track(id='fl-'+str(j),name=(ch['name'] or ch['instrument']or f'Channel {j+1}')[:96],instrument=instr,
                 family=lookup(instr).family,color=ch['color'],performance='cantabile')
        if ch['name']:tr.name=ch['name'][:96]
        if ch['color'] and ch['color'].lower()!=tr.color.lower():tr.color=ch['color']
        if not origin or ch['on']!= (not tr.mute and (not any(t.solo for t in source.tracks)or tr.solo)):
            tr.mute=not ch['on']
        if not origin or knob(tr.gain)!=ch['level']:tr.gain=clamp(48*math.log10(max(1,ch['level'])/10000),-60.,12.)
        if not origin or pan(tr.pan)!=ch['pan']:tr.pan=clamp(ch['pan']/6400-1,-1.,1.)
        old=collections.defaultdict(list)
        for t,key,dyn,v in tr.notes:old[round(t*ppq),key].append((t,dyn,v))
        tr.notes=[];bends=[];retained=set()
        for pos,key,length,v,flags,fp in rawnotes:
            matches=old.get((pos,key))
            start=pos/ppq;dur=length/ppq
            if matches:
                t,d,_=matches.pop(0);start=t
                if max(1,round((t+d)*ppq)-round(t*ppq))==length:dur=d
                retained.add((t,key))
            if fp!=120:bends.append((start,key,[(0,clamp(10*(fp-120),-400,400)),(1,clamp(10*(fp-120),-400,400))]))
            if flags&8:slides+=1
            tr.notes.append((start,key,dur,v))
        tr.pitchBends=[(b,k,c)for b,k,c in tr.pitchBends if (b,k) in retained and not any(abs(b-u)<1e-6 and k==n for u,n,_ in bends)]+bends
        if editable and origin:
            follow_edits(origin,tr,ppq,{(b,k):c[0][1]for b,k,c in bends},warnings)
        channels_by_id[tr.id]=j
        # Compare to the actual FL controller events. Keep native continuous
        # curves when their FL representation has not been changed.
        prior={}
        if origin:
            begin=0 if j==0 else tick(int(min([t for t,k,d,v in origin.notes]or[0])/source.bar)*source.bar)
            stop=tick(source.end) if j==0 else max([begin+1]+[tick(t+d) for t,k,d,v in origin.notes])
            if editable:begin,stop=0,tick(source.end)
            prior=controls(origin,j,source.clock(),begin,stop)
        for code,name in [(0,'gain'),(1,'pan')]:
            values=lane[j][code]
            expected=sorted(((t+begin)/PPQ,v)for (t,key),v in prior.items() if key==ctrl(j,code)) if origin else []
            if expected==values:continue
            if not values:tr.auto.pop(name,None);continue
            if len(values)>4096:
                warnings.append('密集自动化已抽稀至单轨 4096 点')
                values=values[::math.ceil(len(values)/4096)]
            tr.auto[name]=[(t,clamp(v/6400-1,-1.,1.)if code==1 else clamp(48*math.log10(max(v,1)/10000),-60.,12.))for t,v in values]
        pitch=lane[j][4]
        expected=sorted(((t+begin)/PPQ,v)for (t,key),v in prior.items()if key==ctrl(j,4)) if origin else []
        if pitch!=expected:
            # Wheel automation in the FL piano roll uses absolute cents.
            import bisect
            positions=[t for t,v in pitch]
            curves=[]
            for start,k,d,_ in tr.notes:
                a=bisect.bisect_right(positions,start);b=bisect.bisect_left(positions,start+d)
                init=pitch[a-1][1]if a else 0
                if b==a and not init:continue
                points=[(0.,clamp(init,-400,400))]
                dt=clocks.seconds(start+d)-clocks.seconds(start)
                for t,v in pitch[a:b:max(1,math.ceil((b-a)/254))]:
                    u=(clocks.seconds(t)-clocks.seconds(start))/dt
                    if 0<u<1:points.append((u,clamp(v,-400,400)))
                points.append((1.,points[-1][1]))
                curves.append((start,k,points))
                if len(curves)==4096:break
            tr.pitchBends=curves
        if live and fl_live.restore(ch,tr,live):live_count+=1
        p.tracks.append(tr)
    if slides:warnings.append(f'{slides} 个 FL 滑音音符作为普通音符导入，需复核弯音')
    p.tracks.extend(_wave_tracks(audio,channels,p,ppq,archive,files or {},warnings))
    if not p.tracks:raise ValueError('未找到活动音符或可用音频。纯音频工程请导入含采样的 FL ZIP。')
    if editable:save_binding(p,raw,channels_by_id)
    elif source is None and parts:
        p.flSource=ident(raw)
        native=BOOK/'originals'/(p.flSource+'.flp')
        native.parent.mkdir(exist_ok=True,parents=True)
        if not native.exists():
            with native.open('xb')as stream:stream.write(raw)
    result=Project.model_validate_json(p.model_dump_json())
    return result,dict(version=version,ppq=ppq,channels=len(channels),patterns=len(pat),playlist=len(next(iter(arrs.values()),[])),
        notes=sum(len(t.notes)for t in p.tracks),restored=bool(source),editable=editable,live_instances=live_count,warnings=list(dict.fromkeys(warnings)))

def import_project(file,filename):
    name=Path(filename).stem[:80]
    if Path(filename).suffix.lower()=='.flp':
        data=file.read(MAX_FILE+1)
        return load_project(data,name)
    try:
        with zipfile.ZipFile(file)as archive:
            entries=archive.infolist()
            if len(entries)>5000 or sum(t.file_size for t in entries)>4*1024**3:raise ValueError('FL ZIP 解压规模过大')
            projects=[t for t in entries if t.filename.lower().endswith('.flp')]
            if len(projects)!=1 or projects[0].file_size>MAX_FILE:raise ValueError('ZIP 需恰好包含一个有效 FLP')
            files={}
            for t in entries:
                if t.is_dir():continue
                k=t.filename.replace(chr(92),'/').split('/')[-1].casefold()
                if k in files:raise ValueError('ZIP 采样文件重名，无法可靠地对齐')
                files[k]=t
            meta=files.get('nacre.source.nacre')
            data=archive.read(meta)if meta and meta.file_size<12*1024**2 else None
            return load_project(archive.read(projects[0]),name,archive,files,data)
    except (zipfile.BadZipFile,struct.error,EOFError)as exc:raise ValueError('FL ZIP 已损坏')from exc


def save_to_original(project):
    """Edit the FL container's notes, plus linked native bend events.

    Ambiguous simultaneous clips are refused. Reparse the result and require
    that the entire expanded score, including every reuse of a Pattern,
    matches the requested musical edits before making the file available.
    """
    from .flp_binary import serialize
    if not re.fullmatch(r'[a-f0-9]{64}',project.flSource):raise ValueError('没有外部 FL 源工程')
    file=BOOK/'originals'/(project.flSource+'.flp')
    if not file.is_file():raise ValueError('本机没有保留的源工程，请先导入原 FLP')
    raw=file.read_bytes()
    if ident(raw)!=project.flSource:raise ValueError('源工程校验失败')
    ppq,nch,records=decode(raw)
    _,_,meta,channels,patterns,ct,names,arrs,_=extract(raw)
    old,_,_,_=arranged(ppq,meta,channels,patterns,ct,arrs,[])
    from .fl_edit import index_for
    link=index_for(file,project)
    current={}
    for t in project.tracks:
        if t.id.startswith('flclip-'):continue
        if t.id in link:k=link[t.id]
        elif not link and re.fullmatch('fl-[0-9]+',t.id):k=int(t.id[3:])
        else:raise ValueError('存在新轨道，请改用 FL 可编辑工程 ZIP 以导出新的编排')
        if k not in channels:raise ValueError('无法找到原 FL 通道')
        current[k]=[(round(a*ppq),n,max(1,round((a+d)*ppq)-round(a*ppq)),v)for a,n,d,v in t.notes]
    def counts(group):
        return {k:collections.Counter(t[:4]for t in seq)for k,seq in group.items()if seq}
    left=counts(old);right=counts(current)
    from .fl_edit import sync_bends
    bend_update=sync_bends(project,link,meta,names,arrs,ct,patterns,ppq) if link else None
    from .fl_live import changes,change_slot
    live_edits=changes(channels,link,project)
    if left==right and not bend_update and not live_edits:return raw
    if len(arrs)!=1:raise ValueError('多个编排或无播放列表，暂不支持原位写回，请使用 FL 乐谱 ZIP')
    spans=collections.defaultdict(list)
    for start,base,idx,d,_,_,_,flags,_,a,b in next(iter(arrs.values())):
        if idx<=base or flags&0x1000:continue
        pat=idx-base
        offset=a if a<8192*ppq else 0
        for k in set(r[2] for r in patterns.get(pat,())):
            spans[k].append((start,start+d,offset,pat))
    changed={}
    for k in left.keys()|right.keys():
        before=left.get(k,collections.Counter());after=right.get(k,collections.Counter())
        if before==after:continue
        edits=collections.defaultdict(lambda:[[],[]])
        for phase,diff in enumerate((before-after,after-before)):
            for pos,n,d,v in diff.elements():
                matched=[r for r in spans[k]if r[0]<=pos and pos+d<=r[1]]
                if len(matched)!=1:raise ValueError('改动跨越或重叠多个 Pattern，无法唯一定位。请用 FL 乐谱 ZIP')
                start,end,offset,pat=matched[0]
                edits[pat,start][phase].append((pos-start+offset,n,d,v))
        for (pat,start),(drop,add)in edits.items():
            edited=[r for r in patterns.get(pat,[])if r[2]==k]
            saved=[]
            for t,n,d,v in sorted(drop):
                i=next((i for i,r in enumerate(edited) if (r[0],r[4],r[3],r[11])==(t,n,d,v)),None)
                if i is None:raise ValueError('存在裁剪或特殊滑音，请用 FL 乐谱 ZIP')
                saved.append(edited.pop(i))
            for i,(t,n,d,v)in enumerate(sorted(add)):
                r=list(saved[i] if i<len(saved) else NOTE.unpack(pack_note(t,k,d,n,v)))
                r[0]=t;r[4]=n;r[3]=d;r[11]=v
                edited.append(tuple(r))
            changed[pat,k]=edited
    assembled=[];pat=None;channel=None
    for key,v in records:
        if key==64:channel=LE(v)
        if key in (65,99,236):channel=None
        if key==213 and channel in live_edits:v=change_slot(v,live_edits[channel])
        if key==65:pat=LE(v)
        if bend_update:
            if key==223 and pat==bend_update[0]:v=bend_update[1]
            if key==195:v=bend_update[2]
        if key==224 and any(pk==pat for pk,ck in changed):
            events=[r for r in patterns[pat]if (pat,r[2])not in changed]
            for (pk,ch),rows in changed.items():
                if pk==pat:events.extend(rows)
            v=b''.join(NOTE.pack(*r)for r in sorted(events,key=lambda x:(x[0],x[2],x[4])))
        assembled.append((key,v))
    out=serialize(nch,ppq,assembled)
    _,_,meta,ch,pat,ct,_,arrs,_=extract(out)
    test,_,_,_=arranged(ppq,meta,ch,pat,ct,arrs,[])
    if any(ch[j].get('live_slot')!=s for j,s in live_edits.items()):raise ValueError('插件音色写回核对失败')
    if counts(test)!=right:raise ValueError('同一 Pattern 被多次引用且修改不一致，复制工程将影响其他乐段。请用 FL 乐谱 ZIP')
    return out

