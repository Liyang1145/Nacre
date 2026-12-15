"""Single score format. Times are quarter notes, even in compound meters."""
from __future__ import annotations
import bisect, math, re, json, tempfile, os, uuid
from typing import Annotated, Literal
from pathlib import Path
from pydantic import BaseModel, ConfigDict, Field, model_validator, field_validator
from . import PROJECTS

Beat=Annotated[float,Field(ge=0,le=8192)]
Pitch=Annotated[int,Field(ge=0,le=127)]
Velocity=Annotated[int,Field(ge=1,le=127)]
Duration=Annotated[float,Field(gt=0,le=8192)]
Bpm=Annotated[float,Field(ge=30,le=300)]
Note=tuple[Beat,Pitch,Duration,Velocity]
Point=tuple[Beat,float]
Unit=Annotated[float,Field(ge=0,le=1)]
Pan=Annotated[float,Field(ge=-1,le=1)]
Db=Annotated[float,Field(ge=-72,le=12)]
Eq=Annotated[float,Field(ge=-18,le=18)]
Name=Annotated[str,Field(min_length=1,max_length=96)]
Meter=Literal['2/4','3/4','4/4','5/4','6/8','7/8','9/8','12/8']
FAMILIES={'弦乐':'#ecae80','木管':'#75cfbe','铜管':'#e4bc61','竖琴':'#8dbbff','键盘':'#ac9bec',
          '色彩':'#73b8e7','打击':'#df8395','人声':'#c89be2','合成':'#a1cd81','音频':'#93bfce'}
AUTO={'gain':(-60,12),'pan':(-1,1),'send':(0,1),'cutoff':(250,20000)}
def uid(): return uuid.uuid4().hex[:12]
def beats(meter):
    a,b=meter.split('/')
    return int(a)*4/int(b)

class Data(BaseModel):
    model_config=ConfigDict(extra='forbid',allow_inf_nan=False,str_strip_whitespace=True)

class Insert(Data):
    name:Name
    bypass:bool=False
    controls:dict[str,Unit]=Field(default_factory=dict,max_length=1024)

class Track(Data):
    id:str=Field(default_factory=uid,pattern=r'^[a-zA-Z0-9_-]{1,52}$')
    name:Name
    instrument:Name
    family:Literal['弦乐','木管','铜管','竖琴','键盘','色彩','打击','人声','合成','音频']='弦乐'
    color:str=Field(default='',pattern='^(#[0-9a-fA-F]{6})?$')
    notes:list[Note]=Field(default_factory=list,max_length=48000)
    cuts:list[Beat]=Field(default_factory=list,max_length=2048)
    gain:Db=-4
    pan:Pan=0
    send:Unit=.3
    delay:Unit=0
    low:Eq=0
    mid:Eq=0
    high:Eq=0
    comp:Unit=0
    cutoff:float=Field(default=20000,ge=250,le=20000)
    mute:bool=False
    solo:bool=False
    locked:bool=False
    auto:dict[str,list[Point]]=Field(default_factory=dict)
    controls:dict[str,Unit]=Field(default_factory=dict,max_length=1024)
    inserts:list[Insert]=Field(default_factory=list,max_length=6)
    offset:Beat=0
    reverse:bool=False
    performance:Literal['standard','cantabile']=Field(default='standard',exclude_if=lambda v:v=='standard')
    # Beat and absolute adjustment to the sustained sample variation index.
    # Empty in legacy projects. No change to the music clock or MIDI events.
    variationOffsets:list[tuple[Beat,Annotated[int,Field(ge=-48000,le=48000)]]]=Field(default_factory=list,max_length=1024,exclude_if=lambda v:not v)
    # Optional round-robin index pinned to one short stroke. Other notes
    # still use the local history, including legacy project files.
    roundRobinTakes:list[tuple[Beat,Pitch,Annotated[int,Field(ge=0,le=65535)]]]=Field(default_factory=list,max_length=8192,exclude_if=lambda v:not v)
    # Named note onset, MIDI key, normalized position and cents within that note.
    pitchBends:list[tuple[Beat,Pitch,Annotated[list[tuple[Unit,Annotated[float,Field(ge=-400,le=400)]]],Field(min_length=2,max_length=256)]]]=Field(default_factory=list,max_length=4096,exclude_if=lambda v:not v)
    pedal:list[tuple[Beat,Beat]]=Field(default_factory=list,max_length=8192,exclude_if=lambda v:not v)
    @model_validator(mode='after')
    def validate_track(self):
        self.notes.sort(key=lambda n:(n[0],n[1]))
        self.pedal.sort()
        for _,_,points in self.pitchBends:
            if any(b<=a for (a,_),(b,_) in zip(points,points[1:])):
                raise ValueError('推音曲线必须按时间递增')
        last=-1
        for a,b in self.pedal:
            if b<=a or a<last:raise ValueError('延音踏板区间重叠或时长无效')
            last=b
        if not self.color:self.color=FAMILIES[self.family]
        self.cuts=sorted(set(self.cuts))
        self.variationOffsets=sorted(dict(self.variationOffsets).items())
        for k,points in self.auto.items():
            if k not in AUTO or len(points)>4096 or any(v<AUTO[k][0] or v>AUTO[k][1] for t,v in points):
                raise ValueError(f'无效自动化参数 {k}')
            self.auto[k]=sorted(dict(points).items())
        return self

class Master(Data):
    gain:Db=0
    reverb:Unit=.66
    decay:float=Field(default=2.65,ge=.2,le=8)
    pre:float=Field(default=27,ge=0,le=180)
    hall:Literal['Hall','Chamber','Plate','Classic','Lyons','Spokane']='Hall'
    target:float=Field(default=-16,ge=-26,le=-10)
    inserts:list[Insert]=Field(default_factory=list,max_length=6)

class Project(Data):
    version:Literal[1]=1
    title:Name='未命名乐章'
    author:str=Field(default='Nacre',max_length=128)
    meter:Meter='3/4'
    bpm:Bpm=108
    key:Name='D minor'
    bars:int=Field(default=16,ge=1,le=512)
    chords:list[Annotated[str,Field(max_length=24)]]=Field(default_factory=list,max_length=512)
    tempo:list[tuple[Beat,Bpm]]=Field(default_factory=list,max_length=2048)
    marks:list[tuple[Beat,Name]]=Field(default_factory=list,max_length=512)
    tracks:list[Track]=Field(default_factory=list,max_length=96)
    master:Master=Field(default_factory=Master)
    flSource:str=Field(default='',pattern=r'^(?:[a-f0-9]{64})?$',exclude_if=lambda v:not v)
    history:list[dict]=Field(default_factory=list,max_length=128)
    @model_validator(mode='after')
    def validate_score(self):
        if len(set(t.id for t in self.tracks))!=len(self.tracks):raise ValueError('轨道编号重复')
        self.tempo=sorted((t,v) for t,v in dict(self.tempo).items() if t>0)
        self.marks=sorted(dict(self.marks).items())
        if sum(len(t.notes) for t in self.tracks)>180000:raise ValueError('乐谱过长')
        return self
    @property
    def bar(self):return beats(self.meter)
    @property
    def end(self):
        return max(self.bar*self.bars,max((a+d for t in self.tracks for a,p,d,v in t.notes),default=0))
    def audible(self):
        solo=any(t.solo for t in self.tracks)
        return [t for t in self.tracks if not t.mute and (t.solo or not solo)]
    def clock(self):
        return Tempo(self.bpm,self.tempo)

class Tempo:
    def __init__(self,bpm,changes):
        self.times=[0.]
        self.beats=[0.]
        self.slopes=[60/bpm]
        for b,v in changes:
            self.times.append(self.times[-1]+(b-self.beats[-1])*self.slopes[-1])
            self.beats.append(b)
            self.slopes.append(60/v)
    def seconds(self,beat):
        i=max(0,bisect.bisect_right(self.beats,beat)-1)
        return self.times[i]+(beat-self.beats[i])*self.slopes[i]
    def beat(self,t):
        i=max(0,bisect.bisect_right(self.times,t)-1)
        return self.beats[i]+(t-self.times[i])/self.slopes[i]

def slug(value):
    q=re.sub(r'[^\w\u4e00-\u9fff .()（）\-·]', '_',value).strip(' .')[:78].rstrip(' .')
    if not q or re.fullmatch(r'(?i)(CON|PRN|AUX|NUL|COM\d|LPT\d)(\..*)?',q):q='Nacre_'+q
    return q

def save_atomic(path:Path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix('.'+uid()+'.tmp')
    try:
        with tmp.open('w',encoding='utf8') as f:
            f.write(value.model_dump_json() if isinstance(value,BaseModel) else json.dumps(value,ensure_ascii=False,indent=2))
            f.flush()
            os.fsync(f.fileno())
        tmp.replace(path)
    finally:tmp.unlink(missing_ok=True)

def save_project(score:Project,name=None):
    file=PROJECTS/(slug(name or score.title)+'.nacre')
    save_atomic(file,score)
    return file

