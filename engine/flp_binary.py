"""Bounded FLhd/FLdt event reader and a template-based FL Studio 20 writer.

Use the user's own factory Empty.flp as a container. Plugin binaries are
never executed or deserialized on import. No templates shipped here.
"""
from __future__ import annotations
import os,struct,math
from pathlib import Path
from typing import NamedTuple

MAX_FILE=96*1024*1024
HEADER=struct.Struct('<4sIHHH4sI')
NOTE=struct.Struct('<IHHIHH8B')
CLIP=struct.Struct('<IHHIHHHHIII')
PPQ=960
U32=0xffffffff
def LE(b):return int.from_bytes(b,'little')
def enc(s):return (str(s).replace(chr(0),'')+chr(0)).encode('utf-16le')
def txt(b,unicode=True):return b.decode('utf-16le' if unicode else 'cp1252',errors='replace').split(chr(0))[0].strip()
def size(k):return 1 if k==172 else 1<<(k//64)
def num(k,n):return int(n).to_bytes(size(k),'little')
def frame(k,v):
    if isinstance(v,int):v=num(k,v)
    if k<192:
        if len(v)!=size(k):raise ValueError('FLP 固定字段长度错误')
        return bytes([k])+v
    h=bytearray([k]);n=len(v)
    while n>127:
        h.append((n&127)|128);n>>=7
    h.append(n)
    return bytes(h)+v

def decode(data):
    if len(data)<HEADER.size or len(data)>MAX_FILE:raise ValueError('FLP 文件过大或不完整')
    sig,hs,kind,nch,ppq,dt,n=HEADER.unpack_from(data)
    if (sig,hs,kind,dt)!=(b'FLhd',6,0,b'FLdt') or not 1<=ppq<=9600 or not 1<=nch<=4096:
        raise ValueError('不是支持的 FL Studio 工程')
    if n!=len(data)-HEADER.size:raise ValueError('FLP 数据块长度不符')
    i=HEADER.size;events=[]
    while i<len(data):
        k=data[i];i+=1
        if k<192:l=size(k)
        else:
            l=0
            for j in range(5):
                if i>=len(data):raise ValueError('FLP 长度标记不完整')
                x=data[i];i+=1;l|=(x&127)<<(7*j)
                if x<128:break
            else:raise ValueError('FLP 长度标记无效')
        if i+l>len(data) or len(events)>400000:raise ValueError('FLP 事件流不完整或过大')
        events.append((k,data[i:i+l]));i+=l
    return ppq,nch,events

def serialize(nch,ppq,events):
    blob=b''.join(frame(k,v)for k,v in events)
    return HEADER.pack(b'FLhd',6,0,nch,ppq,b'FLdt',len(blob))+blob

def fl_homes():
    """An explicit installation overrides auto-discovery, including on failure."""
    home=os.environ.get('NACRE_FL_HOME')
    if home:
        yield Path(home).expanduser()
        return
    seen=set()
    for p in ('ProgramW6432','ProgramFiles','ProgramFiles(x86)'):
        if not os.environ.get(p):continue
        base=Path(os.environ[p])/'Image-Line'
        if base in seen:continue
        seen.add(base)
        yield from sorted(base.glob('FL Studio 20*'),reverse=True)

def find_template():
    direct=os.environ.get('NACRE_FL_TEMPLATE')
    if direct:
        f=Path(direct).expanduser()
        if f.is_file():return f
        raise ValueError('NACRE_FL_TEMPLATE 未指向可用文件，请指定自己的 FL 20 空白 FLP，或使用标准 MIDI')
    for d in fl_homes():
        for f in (d/'Data/System/Empty.flp',d/'Data/Templates/Minimal/Empty/Empty.flp'):
            if f.is_file():return f
    raise ValueError('新建 FLP 需要自己的 FL Studio 20 单通道空白工程。请设置 NACRE_FL_TEMPLATE 指向文件，或 NACRE_FL_HOME 指向安装目录。也可使用标准 MIDI。')

class _Template(NamedTuple):
    events:list
    channel:int
    arrangement:int

def read_template(template=None):
    """Validate before rendering any guides. Keep the same snapshot for build()."""
    path=find_template() if template is None else Path(template).expanduser()
    try:
        with path.open('rb') as f:
            _,nch,q=decode(f.read(MAX_FILE+1))
    except (OSError,ValueError) as exc:
        raise ValueError('无法读取 FLP 空白工程，请检查模板文件和格式') from exc
    if not any(k==199 and v.startswith(b'20.') for k,v in q) or nch!=1 or sum(k==64 for k,v in q)!=1:
        raise ValueError('需要 FL Studio 20 单通道空白工程')
    ci=next(i for i,r in enumerate(q) if r[0]==64)
    ai=next((i for i,r in enumerate(q) if r[0]==99),-1)
    if not (0<ci<ai and sum(k==233 for k,v in q[ai:])==1):
        raise ValueError('空白工程结构不匹配')
    if any(k in (223,224,233) and v for k,v in q) or any(k==21 and LE(v)!=0 for k,v in q[ci:ai]):
        raise ValueError('需要无音符、自动化或剪辑的单采样器空白工程')
    return _Template(q,ci,ai)

def color(c):return int.from_bytes(bytes.fromhex(c.lstrip('#')),'little')
def pack_note(pos,ch,length,pitch,velocity):
    return NOTE.pack(pos,0x4000,ch,max(1,length),pitch,0,120,0,64,0,64,velocity,128,128)
def make_clip(start,idx,length,row,audio=False,offset=0,muted=False):
    return CLIP.pack(start,20480,idx if audio else 20480+idx,length,499-row,0,120,64|(0x1000 if muted else 0),0x80806440,
                     0xbf800000 if audio else offset,0xbf800000 if audio else offset+length)

def build(title,bpm,meter,channels,patterns,clips,marks=(),info='',ppq=PPQ,template=None,labels=None):
    q,ci,ai=template if isinstance(template,_Template) else read_template(template)
    labels=channels if labels is None else [dict(name=name,color=col) for row,name,col in labels]
    a,b=map(int,meter.split('/'))
    attrs={9:1,10:0,17:a,18:b,156:round(bpm*1000),194:enc(title),195:enc(info)}
    rows=[(k,attrs.get(k,v)) for k,v in q[:ci]]
    for idx,pat in enumerate(patterns,1):
        rows.append((65,idx))
        if pat.get('controllers'):rows.append((223,pat['controllers']))
        if pat.get('notes'):rows.append((224,pat['notes']))
    for j,ch in enumerate(channels):
        props={64:j,21:4 if ch.get('audio')else 0,203:enc(ch['name']),128:color(ch['color']),22:ch.get('route',j+1),0:1 if ch.get('on',True)else 0,
               143:2 if ch.get('audio') else 3}
        env_index=0
        for k,v in q[ci:ai]:
            if k==196:continue
            if k==218:
                # FL 20 stores pan, volume, mod X, mod Y and pitch, in order.
                # Gate just the volume of sustained sampler guide instruments.
                if env_index==1 and ch.get('gate') and len(v)>=36:
                    buf=bytearray(v)
                    struct.pack_into('<8i',buf,4,1,100,720,100,100,128,7400,128)
                    v=bytes(buf)
                env_index+=1
            if k==219:v=struct.pack('<II',ch.get('pan',6400),ch.get('level',10000))+v[8:]
            if k==143 and not ch.get('audio'):rows.append((135,ch.get('root',60)))
            rows.append((k,props.get(k,v)))
        if ch.get('path'):rows.append((196,enc(ch['path'])))
    for j,pat in enumerate(patterns,1):
        rows.extend([(65,j),(193,enc(pat['name'])),(150,color(pat['color'])),(157,U32),(158,U32)])
    for k,v in q[ai:]:
        if k==233:
            rows.append((233,b''.join(clips)))
            for pos,name in marks:rows.extend([(148,pos),(33,a),(34,b),(205,enc(name))])
        elif k==238 and 1<=LE(v[:4])<=len(labels):
            ch=labels[LE(v[:4])-1]
            rows.append((238,v[:4]+struct.pack('<I',color(ch['color']))+v[8:]))
            rows.append((239,enc(ch['name'])))
        elif k==241:rows.append((241,enc('Nacre')))
        else:rows.append((k,v))
    out=serialize(len(channels),ppq,rows)
    decode(out)
    return out

