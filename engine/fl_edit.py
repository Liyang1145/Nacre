"""Native FL 20 piano rolls with individually editable, non-reused Patterns.

An FL clip boundary may never split a note. All note positions use integer
PPQ ticks relative to the Pattern. Controllers use absolute project ticks.
"""
from __future__ import annotations
from collections import Counter,defaultdict
import math,re,zipfile
from pathlib import Path
from . import fl_bridge as fl
from .flp_binary import build,make_clip,pack_note,LE,PPQ
from .project import save_atomic
from .bank import lookup

LANE='Nacre · Tempo + CC'
MAX_PATTERNS=999

def ranges(notes,bar,block,end):
    """Prefer block edges; skip any cut crossed by a held note or chord."""
    if not notes:return
    start=notes[0][0]//bar*bar
    stop=(start//block+1)*block
    group=[];latest=start
    for row in notes:
        t,key,d,v=row
        if t>=stop and group:
            # Extend the last block as far as necessary to protect ties.
            boundary=max(stop,latest)
            if t>=boundary:
                # Prefer a whole bar, otherwise use the next clear onset.
                # At a dense drum fill, insisting on a whole clear bar
                # can accidentally fuse dozens of Patterns together.
                aligned=math.ceil(boundary/bar)*bar
                boundary=aligned if aligned<=t else t
                yield start,boundary,group
                start=max(boundary,t//block*block)
                stop=(start//block+1)*block
                group=[];latest=start
        group.append(row)
        latest=max(latest,t+d)
    if group:
        yield start,min(end,max(stop,math.ceil(latest/bar)*bar)),group

def plan(project,preferred=4):
    if not project.tracks:raise ValueError('空工程没有可交换的音轨')
    if preferred not in (1,2,4,8,16,32):raise ValueError('请选择 1、2、4、8、16 或 32 小节')
    bar=fl.tick(project.bar)
    stop=fl.tick(project.end)
    data=[]
    for tr in project.tracks:
        data.append(sorted((fl.tick(t),n,max(1,fl.tick(t+d)-fl.tick(t)),v)for t,n,d,v in tr.notes))
    stop=max(stop,max((a+d for rows in data for a,k,d,v in rows),default=1))
    size=preferred
    while True:
        slices=[(a,j,b,events)for j,notes in enumerate(data)for a,b,events in ranges(notes,bar,size*bar,stop)]
        if len(slices)<MAX_PATTERNS:break
        size*=2
    return sorted(slices,key=lambda z:(z[0],z[1])),size,bar,stop

def write_editable(project,out,bars=4,live=False,*,template=None):
    from .fl_live import slots_for,native as connect
    slots=slots_for(project) if live else {}
    template=fl.read_template(template)
    folder=Path(out);folder.mkdir(exist_ok=True,parents=True)
    sections,unit,bar,stop=plan(project,bars)
    meta=project.model_dump_json().encode('utf8');digest=fl.ident(meta)
    clock=project.clock()
    channels=[];patterns=[];clips=[];files=[];alerts=[];controller={}
    if unit!=bars:alerts.append(f'根据 Pattern 数量自动扩展到每 {unit} 小节一段')
    if any(t.instrument.startswith('vst:')for t in project.tracks):
        alerts.append('VST 声部保留钢琴卷帘，在 FL 中重新指定插件')
    solo=any(t.solo for t in project.tracks)
    labels=[]
    for j,tr in enumerate(project.tracks):
        path=folder/f'NM_{digest[:12]}_{j+1:02d}.wav'
        held=not tr.instrument.startswith(('vst:','audio:')) and lookup(tr.instrument).style=='sustain'
        if j in slots:held=False
        root=None if j in slots else fl.representative(tr,clock,path,held=held)
        if root is not None:files.append(path)
        channels.append(dict(name=tr.name,color=tr.color,path=path.name if root is not None else '',
           gate=held,root=60 if root is None else root,level=fl.knob(tr.gain),pan=fl.pan(tr.pan),
           route=j+1,on=not tr.mute and (not solo or tr.solo)))
        labels.append((j,f'{j+1:02d}  {tr.name}',tr.color))
        controller.update(fl.controls(tr,j,clock,0,stop))
    for a,j,b,seq in sections:
        tr=project.tracks[j]
        packets=b''.join(pack_note(t-a,j,d,k,v)for t,k,d,v in seq)
        assert all(a<=t and t+d<=b for t,k,d,v in seq)
        title=f'{j+1:02d} · {tr.name[:48]}  [{a//bar+1}–{math.ceil(b/bar)}]'
        patterns.append(dict(name=title,color=tr.color,notes=packets))
        clips.append(make_clip(a,len(patterns),b-a,j))
    for t,bpm in [(0,project.bpm),*project.tempo]:
        if fl.tick(t)<stop:controller[fl.tick(t),fl.SPEED]=round(bpm*1000)
    ctl=b''.join(fl.EVENT.pack(pos,p,v)for (pos,p),v in sorted(controller.items()))
    if len(ctl)>12000000:raise ValueError('控制器事件超出可回读范围，请减少自动化点或分段导出')
    patterns.append(dict(name=LANE,color='#8ab9bf',controllers=ctl))
    labels.append((len(channels),LANE,'#8ab9bf'))
    clips.append(make_clip(0,len(patterns),stop,len(channels)))
    clips.sort(key=lambda c:(LE(c[:4]),-LE(c[12:14])))
    info='Nacre/2 '+digest+'\r\nNative Piano Roll. The last Pattern carries tempo, levels, pan and pitch. Keep this ID for Nacre import.'
    raw=build(project.title,project.bpm,project.meter,channels,patterns,clips,
        [(fl.tick(t),s)for t,s in project.marks],info,labels=labels,template=template)
    if live:
        raw=connect(raw,slots)
        if len(slots)<len(channels):alerts.append('未收录的乐器保留卷帘与简化试听音色')
    # Verify the expanded FL score directly, without consulting a receipt.
    pp,version,attrs,chs,pat,ct,names,arr,marks=fl.extract(raw)
    parts,audio,cc,last=fl.arranged(pp,attrs,chs,pat,ct,arr,[])
    if any(chs[j].get('live_slot')!=slot for j,slot in slots.items()):raise ValueError('Nacre Live 声部校验失败')
    if audio or cc!=controller or any(z['kind']==4 for z in chs.values()):
        raise ValueError('FL 乐谱控制轨或素材类型校验失败')
    for j,tr in enumerate(project.tracks):
        src=Counter((fl.tick(t),k,max(1,fl.tick(t+d)-fl.tick(t)),v)for t,k,d,v in tr.notes)
        if src!=Counter(row[:4]for row in parts[j]):raise ValueError(f'卷帘核对失败 · {tr.name}')
    fl.BOOK.mkdir(exist_ok=True,parents=True)
    book=fl.BOOK/(digest+'.nacre')
    if not book.exists():save_atomic(book,project)
    native=folder/('Nacre_Live.flp' if live else 'Nacre_MIDI.flp');native.write_bytes(raw)
    with zipfile.ZipFile(native.with_suffix('.zip'),'w',compression=zipfile.ZIP_DEFLATED,compresslevel=3)as z:
        z.writestr(native.name,raw);z.writestr('Nacre.source.nacre',meta)
        for f in files:z.write(f,f.name)
    return dict(file=native.name,channels=len(channels),notes=sum(len(t.notes)for t in project.tracks),
        patterns=len(sections),controller_patterns=1,audio_clips=0,ppq=pp,guide_samples=len(files),
        warnings=alerts,receipt=digest,block_bars=unit,live_instances=len(slots))

def is_edit(meta):
    return bool(re.search(r'Nacre/2 [0-9a-f]{64}',meta.get(195,'')))

def binding(source,channels):
    """Recover identities even when a channel was renamed or reordered.
    Do not assign a new automation or audio clip the identity of an instrument."""
    if not source:return {}
    byname=defaultdict(list)
    for t in source.tracks:byname[t.name].append(t)
    out={};taken=set()
    def pair(j,t):
        if t.id not in taken and j not in out:
            taken.add(t.id);out[j]=t
    for j,ch in channels.items():
        if ch['kind'] in (4,5):continue
        m=re.search(r'(?:^|[\\/])NM_[0-9a-f]{12}_(\d+)\.wav$',ch['path'],re.I)
        if m and 1<=int(m[1])<=len(source.tracks):pair(j,source.tracks[int(m[1])-1])
    for j,ch in channels.items():
        if ch['kind'] not in (4,5) and len(byname[ch['name']])==1:pair(j,byname[ch['name']][0])
    for j,ch in channels.items():
        if ch['kind'] not in (4,5) and j<len(source.tracks):pair(j,source.tracks[j])
    return out


def moved_notes(origin,tr,ppq):
    """Conservatively match a dragged note. Never attach a curve to an
    arbitrary voice of a chord. Only infer a move if both ends are unique."""
    original=origin.notes
    def rows(notes):
        return [(round(t*ppq),k,max(1,round((t+d)*ppq)-round(t*ppq)),v)for t,k,d,v in notes]
    before=rows(original);after=rows(tr.notes)
    if before==after:return {i:i for i in range(len(before))}
    left=set(range(len(before)));right=set(range(len(after)));links={}
    def pair(key,near=False):
        x=defaultdict(list);y=defaultdict(list)
        for i in left:x[key(before[i])].append(i)
        for j in right:y[key(after[j])].append(j)
        for k in x.keys()&y.keys():
            if len(x[k])!=1 or len(y[k])!=1:continue
            i=x[k][0];j=y[k][0]
            if near and abs(before[i][0]-after[j][0])>4*ppq:continue
            links[i]=j;left.remove(i);right.remove(j)
    pair(lambda r:r)
    pair(lambda r:r[:2])
    pair(lambda r:r[0])
    pair(lambda r:r[1:],True)
    pair(lambda r:r[1:3],True)
    pair(lambda r:r[2:],True)
    if len(left)==len(right)==1:
        i,j=next(iter(left)),next(iter(right))
        a,k,d,_=before[i];b,n,e,_=after[j]
        # One isolated gesture may have all four properties changed.
        # Limit inference to a near move in the same register.
        if (abs(a-b)<=ppq and k==n) or (abs(a-b)<=ppq/4 and abs(k-n)<=12 and .5<=d/e<=2):
            links[i]=j
    return links

def follow_edits(origin,tr,ppq,offsets,warnings):
    """Reanchor per-note performance metadata. Fine pitch belongs to the
    FL note itself; the source curve is a separate musical gesture."""
    if origin.notes==tr.notes and not offsets:return
    pairs=moved_notes(origin,tr,ppq)
    lookup={origin.notes[i][:2]:tr.notes[j][:2] for i,j in pairs.items()}
    curves=[];used=set();lost=0;moved=0
    for t,k,vec in origin.pitchBends:
        match=lookup.get((t,k))
        if match is None:lost+=1;continue
        if match in used:continue
        used.add(match)
        if match!=(t,k):moved+=1
        amount=offsets.get(match,0)
        curves.append((*match,[(a,fl.clamp(v+amount,-400,400))for a,v in vec] if amount else vec))
    for key,amount in offsets.items():
        if key not in used:curves.append((*key,[(0.,amount),(1.,amount)]))
    tr.pitchBends=sorted(curves)
    tr.roundRobinTakes=[(*lookup[(a,k)],v)for a,k,v in origin.roundRobinTakes if (a,k)in lookup and lookup[a,k][1]==k]
    if lost:warnings.append(f'{tr.name} 有 {lost} 条弯音随音符删除或因对应不明确而解除')
    if moved:warnings.append(f'{tr.name} 有 {moved} 条弯音跟随音符移动，FL 内的通道弯音仍以事件轨为准')
    if origin.variationOffsets and pairs:
        # Only emit changes in sample index, and preserve the original
        # integer for unchanged neighbouring bows when notes are inserted.
        import bisect
        keys,values=zip(*origin.variationOffsets)
        last=0;table=[]
        for i,j in sorted(pairs.items(),key=lambda x:x[1]):
            t=origin.notes[i][0];r=bisect.bisect_right(keys,t)
            z=i-j+(values[r-1] if r else 0)
            if z!=last:table.append((tr.notes[j][0],z));last=z
        if len(table)<=1024 and all(abs(x)<=48000 for a,x in table):tr.variationOffsets=table

def save_binding(p,raw,channel_ids):
    digest=fl.ident(raw)
    target=fl.BOOK/'originals'/(digest+'.flp')
    target.parent.mkdir(exist_ok=True,parents=True)
    if not target.exists():
        try:
            with target.open('xb')as h:h.write(raw)
        except FileExistsError:pass
    save_atomic(target.with_suffix('.links.json'),dict(ids=channel_ids,source=digest))
    p.flSource=digest

def index_for(file,project):
    import json
    side=file.with_suffix('.links.json')
    if not side.exists():return {}
    q=json.loads(side.read_bytes())
    if q.get('source')!=project.flSource:raise ValueError('FL 轨道对应表与源文件不符')
    return q['ids']


def sync_bends(project,link,meta,names,arrs,controllers,patterns,ppq):
    """Only edit a conductor we can prove we generated. Keep the user's
    custom FL wheels, tempo events, project comments and plugin state."""
    if not link or not is_edit(meta) or ppq!=PPQ:return None
    lanes=[pid for pid,name in names.items() if name==LANE]
    if len(lanes)!=1:return None
    lane=lanes[0]
    clips=[v for seq in arrs.values()for v in seq if v[2]-v[1]==lane]
    if len(clips)!=1 or clips[0][0]!=0 or clips[0][7]&0x1000 or 0<clips[0][9]<8192*ppq:return None
    original=fl.receipt(meta,None)
    if original is None:return None
    current={t.id:t for t in project.tracks}
    if set(current)!=set(t.id for t in original.tracks):return None
    saved=original.model_copy(deep=True)
    orig_clock=original.clock();new_clock=saved.clock()
    bound=fl.tick(original.end)
    if clips[0][3]!=bound:return None
    pitch=defaultdict(list)
    for pos,num,val in controllers.get(lane,()):
        if num&65535==4:pitch[num>>16].append((pos,val))
    tweaked={j for pid,rows in controllers.items()if pid!=lane for _,code,_ in rows if (code&65535)==4 for j in [code>>16]}
    fine={row[2] for rows in patterns.values() for row in rows if row[6]!=120}
    replacements={}
    for ref,t in zip(original.tracks,saved.tracks):
        j=link.get(ref.id)
        if j is None or j in tweaked or j in fine:continue
        new=current[ref.id]
        if not (ref.pitchBends or new.pitchBends):continue
        def events(tr,clock):
            return sorted((u,v)for (u,code),v in fl.controls(tr,j,clock,0,bound).items()if code==fl.ctrl(j,4))
        old=events(ref,orig_clock)
        if sorted(pitch[j])!=old:continue
        # If the host did not move annotations along with their note,
        # recover unambiguous moves from the original Nacre gesture.
        fresh=new.model_copy(deep=True)
        note_ids={n[:2]for n in new.notes}
        if any((u,k)not in note_ids for u,k,c in new.pitchBends):
            follow_edits(ref,fresh,ppq,{},[])
        newpoints=events(fresh,new_clock)
        if old==newpoints:continue
        t.notes=fresh.notes;t.pitchBends=fresh.pitchBends
        t.roundRobinTakes=fresh.roundRobinTakes;t.variationOffsets=fresh.variationOffsets
        replacements[fl.ctrl(j,4)]=newpoints
    if not replacements:return None
    output=[v for v in controllers[lane]if v[1]not in replacements]
    for k,points in replacements.items():output.extend((pos,k,value)for pos,value in points)
    # Keep the Nacre hash in sync for a subsequent linked return.
    data=saved.model_dump_json().encode('utf8')
    key=fl.ident(data);book=fl.BOOK/(key+'.nacre')
    if not book.exists():save_atomic(book,saved)
    text=re.sub(r'Nacre/2 [0-9a-f]{64}','Nacre/2 '+key,meta[195],count=1)
    return lane,b''.join(fl.EVENT.pack(*v) for v in sorted(output)),fl.enc(text)

