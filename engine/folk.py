"""Optional acoustic patches. Each has a source manifest beside the samples."""
import json
from pathlib import Path
from . import LIB
from .bank import Patch, Region

def patches():
    root=LIB/'liyue'
    for key,label,family,source,style,gm in (
        ('dizi','曲笛 · 竹膜长音','木管','Hypnotriod · CC0','sustain',77),
        ('guzheng','古筝 · 托抹','弦乐','XSXB · CC0','pluck',107),
        ('pipa','琵琶 · 弹挑','弦乐','xserra · CC BY 4.0','pluck',105),
        ('gong','大锣 · 多力度','打击','VCSL · CC0','hit',47)):
        folder=root/key
        if not (folder/'origin.json').is_file():continue
        rows=[]
        try: manifest=json.loads((folder/'origin.json').read_bytes())
        except (OSError,ValueError):continue
        for i,q in enumerate(manifest.get('samples',[])):
            f=folder/Path(q.get('file') or q['url']).name
            if not f.is_file():continue
            k=q['midi']
            cents=q.get('cents',0)
            if key=='dizi':
                cents={77:-10,79:-4,81:-5,83:-4,84:-13,86:-5,88:-23,91:-11}[k]
            if key=='guzheng':
                # Isolate clean single plucks. Exclude bent or unstable roots.
                if i in (6,9,10,20,25,28):continue
                cents=(-7,8,-24,-8,-8,-17,-6,-7,-3,0,0,-10,-11,-6,-8,-8,-23,5,12,6,34,11,-3,-2,1,0,-2,-2,-3,-6,-8,-13,-6,-26)[i]
            lo=max(1,round(127*q.get('velocityMin',0)))
            hi=min(127,round(127*q.get('velocityMax',1)))
            rows.append(Region(f,k,k,k,lo,hi,tune=cents,rotate=q.get('roundRobin',i),fixed=key=='gong'))
        if rows:yield Patch('ly-'+key,label,family,source,style,gm,rows)
    for key,name,art,short,gm in [('rock-kick','底鼓','hit','kick',36),('rock-snare','军鼓','hit','snare',38),
                                  ('rock-snare','军鼓 · 边击','crossstick','rim',37),
                                  ('rock-hihat','踩镲 · 合','hit','hat',42),('rock-hihat','踩镲 · 开','open','oh',46),
                                  ('shaker','沙锤',None,'shaker',70),('tom','嗵鼓',None,'tom',47)]:
        folder=root/key
        if not (folder/'origin.json').is_file():continue
        rows=[]
        for q in json.loads((folder/'origin.json').read_bytes()).get('samples',[]):
            f=folder/Path(q['url']).name
            if not f.is_file() or q.get('articulation')!=art:continue
            lo=max(1,round(127*q.get('velocityMin',0)))
            hi=min(127,round(127*q.get('velocityMax',1)))
            rows.append(Region(f,gm,gm,gm,lo,hi,rotate=q.get('roundRobin',0),fixed=key!='tom'))
        if rows:yield Patch('ly-'+short,name,'打击','Virtuosity Drums' if art else 'VCSL','hit',0,rows)

    # VPO/VSCO combinations have no dependency on the FolkMusic takes.
    from .concert import instruments
    yield from instruments()
