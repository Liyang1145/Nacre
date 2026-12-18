"""Nacre Live / FL 20. Read only our GUID and versioned state.
FL imports never execute or search for a plug-in. Parameter state stays
in Fruity Wrapper even on a machine that only runs the Nacre editor.
"""
from __future__ import annotations
from . import ROOT
from .flp_binary import LE,decode,serialize,enc
from .bank import lookup
from pathlib import Path
import struct,uuid,math,json
BASE=ROOT/'live'/'bin'
BINARY=BASE/'Nacre Live.vst3'
CID=uuid.UUID('6E414352-4C56-3031-AF91-BA4E074C23AE')
NAME='Nacre Live'
STATE=struct.Struct('<II8d')
MAGIC=0x314c434e
# Normalized Part values depend on the saved state version. Never renumber
# the legacy prefix: old projects encode slot 57 as 1.0.
SLOT_COUNTS={1:57, 2:144}

def state_part(slot):
    version=1 if slot<=SLOT_COUNTS[1] else 2
    if not 1<=slot<=SLOT_COUNTS[version]:raise ValueError('音色编号错误')
    return version,(slot-1)/(SLOT_COUNTS[version]-1)

def catalog():
    path=BASE/'bank.json'
    if not path.exists():return []
    d=json.loads(path.read_bytes())
    if d.get('version')!=1 or len(d.get('slots',[])) not in SLOT_COUNTS.values():return []
    fixed=json.loads((BASE.parent/'slots.json').read_bytes())
    if any(row.get('slot')!=i+1 or row.get('patch')!=fixed[i]['patch']
           for i,row in enumerate(d['slots'])):return []
    return d['slots']

def available():
    if not (BINARY.is_file() and (BASE/'NacreLive.ncb').is_file()):return []
    return list(dict.fromkeys(s['patch']for s in catalog()))

def slots_for(project):
    available_slots=catalog()
    if not available_slots or not available():raise ValueError('未安装 Nacre Live 音色库')
    return map_slots(project,available_slots)

def map_slots(project,available_slots):
    out={}
    for j,tr in enumerate(project.tracks):
        slots=[s for s in available_slots if s['patch']==tr.instrument]
        if slots:
            chosen=next((s for s in slots if s['id']==tr.id),slots[0])
            out[j]=chosen['slot']
    if not out:raise ValueError('工程未使用 Nacre Live 已收录的乐器。可导出 FL 可编辑工程 ZIP。')
    return out

def tag(k,value):return struct.pack('<III',k,len(value),0)+value
def patch(slot,vol=.745):
    version,x=state_part(slot)
    payload=STATE.pack(MAGIC,version,x,vol,.116,.28,1.,.5,0.,0.)
    return struct.pack('<I',1)+tag(1,struct.pack('<I60x',1))+tag(3,payload)
def wrap(state=b''):
    flags=bytes.fromhex('00ffffffffffffffff087d5000000000000000000000000000')
    return (struct.pack('<I',8)+tag(2,flags)+tag(50,struct.pack('<4I',8,0,0,0))+tag(52,CID.bytes_le)+
        tag(54,NAME.encode())+tag(56,b'Nacre')+(tag(53,state)if state else b''))
def native(raw,slots):
    pp,nch,records=decode(raw)
    out=[];ch=None
    for k,v in records:
        if k==64:ch=LE(v)
        if k in (65,99,236):ch=None
        if ch in slots:
            if k==21:v=b'\x02'
            elif k==201:v=enc('Fruity Wrapper')
            elif k==212:v=struct.pack('<13I',0,0,2,0,80,0,0,0,0,0,0,0,0)
            elif k in (196,135):continue
            elif k==128:
                out.extend([(k,v),(213,wrap(patch(slots[ch])))]);continue
        out.append((k,v))
    return serialize(nch,pp,out)

def records(data,begin,end):
    """Bounded walking of Wrapper subevents; skip unknown fields as-is."""
    i=begin
    for _ in range(512):
        if i+12>end:return
        k,n,_=struct.unpack_from('<III',data,i)
        i+=12
        if i+n>end:return
        yield k,i,i+n
        i+=n
def offsets(data):
    if len(data)<64 or len(data)>4*1024**2:return []
    info=list(records(data,4,len(data)))
    if not any(k==52 and b-a==16 and data[a:b]==CID.bytes_le for k,a,b in info):return []
    found=[]
    for k,l,h in info:
        if k!=53 or h-l<4:continue
        for code,a,b in records(data,l+4,h):
            if code not in (3,4)or b-a!=STATE.size:continue
            magic,ver,x,*_=STATE.unpack_from(data,a)
            if magic==MAGIC and ver in SLOT_COUNTS and math.isfinite(x)and 0<=x<=1:
                found.append((a+8,1+int(x*(SLOT_COUNTS[ver]-1)+.5)))
    return found
def read_slot(data):
    pos=offsets(data)
    return pos[0][1]if pos else 0

def restore(ch,t,slots):
    k=ch.get('live_slot')
    if not k or k>len(slots):return False
    patch_id=slots[k-1]['patch']
    if t.instrument!=patch_id:
        p=lookup(patch_id)
        t.instrument=patch_id;t.family=p.family
        t.variationOffsets=[];t.roundRobinTakes=[]
    return True

def changes(channels,link,project):
    if not link or not any(c.get('live_slot')for c in channels.values()):return {}
    slots=catalog()
    if not slots:return {}
    choices={}
    for tr in project.tracks:
        j=link.get(tr.id);prev=channels.get(j,{}).get('live_slot')
        if not prev or prev>len(slots) or slots[prev-1]['patch']==tr.instrument:continue
        slot=next((s for s in slots if s['patch']==tr.instrument),None)
        if not slot:raise ValueError('目标音色未收录于 Nacre Live，请用 FL 可编辑工程 ZIP 另行导出')
        choices[j]=slot['slot']
    return choices
def change_slot(data,slot):
    version,x=state_part(slot)
    result=bytearray(data)
    for pos,_ in offsets(data):struct.pack_into('<Id',result,pos-4,version,x)
    return bytes(result)

