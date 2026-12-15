"""Editable local arranging. The neural model supplies note probabilities;
voice leading, harmony search and orchestral writing are explicit musical rules."""
from typing import Literal
from pydantic import Field
from .project import Project,Track,Data,beats,uid
from .bank import lookup,bank
from .music import NAMES,scale,progress,chord,nearest,octave
from .rnn import Decoder,MusicRNN,MODEL,events
from scipy.special import log_softmax
import json,math,re,random,hashlib
import numpy as np

class Idea(Data):
    project:Project
    action:Literal['piece','append','rewrite','counter','arrange','harmony']='piece'
    prompt:str=Field(default='',max_length=800)
    style:Literal['valse','tide','concert','nocturne','clockwork']='valse'
    bars:int=Field(default=8,ge=1,le=64)
    start:int=Field(default=0,ge=0,le=511)
    target:str=''
    chords:str=Field(default='',max_length=2048)
    seed:int=Field(default=1134,ge=0,le=2147483647)
    temperature:float=Field(default=.92,ge=.1,le=1.65)
    density:float=Field(default=.55,ge=.05,le=1)
    human:float=Field(default=.55,ge=0,le=1)
    rhythm:bool=False
    guide:bool=True
    lead:str='auto'

STYLES={'valse':('水畔圆舞曲','OboeSusVib','FluteExpVib'),
        'tide':('潮汐与远帆','FluteExpVib','mis-altoflute-vib'),
        'concert':('庆典序曲','vpo-1st-violin-SEC-sustain','FHornSus'),
        'nocturne':('夜色小品','steinway','ClarinetSus'),
        'clockwork':('发条剧院','ClarinetStac','celesta')}
INST=[('手风琴|accordion','accordion'),('双簧|oboe','OboeSusVib'),('单簧|黑管|clarinet','ClarinetSus'),('英国管|english horn','vpo-english-horn-SOLO-sustain'),
      ('长笛|flute','FluteExpVib'),('短笛','PiccoloSus'),('大提琴|cello','mis-Cello-arco'),('小提琴|violin','SViolinVib'),
      ('圆号|horn','FHornSus'),('小号|trumpet','TrumpetSus'),('竖琴|harp','concert-harp'),('钢片琴|celesta','celesta'),
      ('羽管键琴|harpsichord','clavecin'),('钢琴|piano','steinway'),('玻璃','glass'),('巴松','BassoonSus')]

def direction(options,score):
    s=options.prompt
    style=options.style
    for rx,k in [('夜曲|夜晚|安静|nocturne','nocturne'),('盛大|凯旋|恢弘|史诗|heroic','concert'),('海洋|水下|潮汐|波浪|深海','tide'),('机械|发条|俏皮|clockwork','clockwork'),('圆舞|华尔兹|法式|waltz|枫丹','valse')]:
        if re.search(rx,s,re.I):style=k
    lead=options.lead
    if lead=='auto':
        lead=next((k for rx,k in INST if re.search(rx,s,re.I)),STYLES[style][1])
    if lead not in bank():raise ValueError('请为 AI 选择有效的采样乐器')
    density=options.density
    if re.search('稀疏|简约|留白|空灵|极简|sparse',s,re.I):density=min(density,.27)
    if re.search('密集|热闹|华丽|繁复|快速|密度高',s):density=max(density,.8)
    if options.action=='piece':
        if m:=re.search(r'([A-Ga-g][#b♭♯]?)\s*(小调|大调|major|minor)',s,re.I):
            score.key=m[1][0].upper()+m[1][1:]+(' minor' if m[2].lower() in ('小调','minor') else ' major')
        if m:=re.search(r'(?:(\d{2,3})\s*(?:bpm|拍每分)|(?:速度|bpm)\s*(\d{2,3}))',s,re.I):
            score.bpm=max(30,min(300,int(m[1] or m[2])))
        if m:=re.search(r'\b(2/4|3/4|4/4|5/4|6/8|7/8|9/8|12/8)',s):score.meter=m[1]
        elif re.search(r'圆舞|华尔兹|waltz',s,re.I):score.meter='3/4'
    return style,lead,density

def slice_notes(tr,start,length):
    if not tr:return []
    return [(t-start,p,min(d,length-(t-start)),v) for t,p,d,v in tr.notes if start<=t<start+length]

def top_line(notes):
    by={}
    for t,p,d,v in notes:
        step=round(t*4)/4
        if step not in by or by[step][1]<p:by[step]=(step,p,d,v)
    return [by[t] for t in sorted(by)]

def harmonize(notes,key,bar,count):
    """Score each bar from neural log likelihood then find a coherent harmonic path."""
    tones,minor=scale(key)
    menu=['m','m7b5','maj7','m7','7','maj7','7'] if minor else ['maj7','m7','m7','maj7','7','m7','m7b5']
    chords=[chord(NAMES[i]+q) for i,q in zip(tones,menu)]
    cost=np.full((count,7),-1e10)
    back=np.zeros((count,7),dtype=int)
    steps=0
    for i in range(count):
        local=[(t-i*bar,p,min(d,(i+1)*bar-t),v) for t,p,d,v in notes if i*bar<=t<(i+1)*bar]
        ev=events(local,round(bar*4))
        for k,c in enumerate(chords):
            model=MusicRNN()
            val=0;prior=0
            for j,v in enumerate(ev):
                probs=log_softmax(model.step(prior,c.name))
                prior=v
                if v>1:
                    pc=(v+46)%12
                    fit=1 if pc in c.tones[:3] else .64 if pc in c.tones else -.69
                    val+=fit*(1.8 if j==0 else .92)+.24*float(probs[v])
            steps+=model.steps
            if k==0 and i in (0,count-1):val+=2.3
            if k==4 and i==count-2:val+=1.2
            if i:
                motion=np.array([.91 if (c.root-p.root)%12==5 else -.95 if k==j else .36 if (k-j)%7 in (2,5) else 0 for j,p in enumerate(chords)])
                best=cost[i-1]+motion
                back[i,k]=int(best.argmax());val+=float(best.max())
            cost[i,k]=val
    ix=int(cost[-1].argmax())
    result=[]
    for i in range(count-1,-1,-1):
        result.append(chords[ix].name);ix=back[i,ix]
    return result[::-1],steps

def register(ident,mid=71):
    patch=lookup(ident)
    lo=max(48,min(72,patch.info['lo']))
    hi=min(83,max(lo+11,patch.info['hi']))
    center=max(lo+5,min(hi-5,mid))
    return max(lo,center-10),min(hi,center+9)

def voicelead(c,last):
    """Closest open voicing of the upper chord, with a 3rd or 7th on top."""
    options=[]
    for a in range(46,59):
        if a%12 not in c.tones:continue
        for b in range(a+3,66):
            if b%12 not in c.tones:continue
            for d in range(max(59,b+3),74):
                if d%12 not in c.tones or len({a%12,b%12,d%12})!=3:continue
                pcs={a%12,b%12,d%12,c.bass}
                quality=sum(abs(p-q) for p,q in zip((a,b,d),last))+.32*abs(d-a-13)+6*len(set(c.tones[:4])-pcs)
                if c.tones[1] not in pcs:quality+=6
                options.append((quality,[a,b,d]))
    return min(options)[1] if options else sorted(nearest(c.tones,p) for p in last)

class Ensemble:
    def __init__(self,score,start,count,changes,opt,density,style):
        self.score=score;self.start=start;self.count=count;self.bar=score.bar
        self.changes=list(map(chord,changes))
        self.options=opt;self.density=density;self.style=style
        self.tracks={};self.rng=random.Random(opt.seed)
    def add(self,k,ident,gain,pan,send,t,p,d,v):
        if k not in self.tracks:
            inst=lookup(ident)
            self.tracks[k]=Track(name=k,instrument=ident,family=inst.family,gain=gain,pan=pan,send=send)
        tr=self.tracks[k]
        patch=lookup(ident)
        lo,hi=patch.info['lo'],patch.info['hi']
        if hi-lo>=11:p=octave(p,lo,hi)
        jitter=self.options.human
        human=self.rng.uniform(.001,.032)*jitter
        pos=round(self.start+t+human,5)
        vel=int(max(6,min(124,v+self.rng.uniform(-6,6)*jitter)))
        length=min(self.start+self.bar*self.count-pos,d*(1+self.rng.uniform(-.045,.024)*jitter))
        if length>.03:tr.notes.append((pos,p,round(length,5),vel))
    def melodic(self,key,ident,notes,answer=False):
        for t,p,d,v in notes:self.add(key,ident,-6 if answer else -1,.23 if answer else -.13,.34,t,p,d,v)
    def score_parts(self,guide,answer):
        bar=self.bar
        last=[52,60,67]
        density=self.density
        heroic=self.style=='concert'
        water=self.style=='tide'
        machine=self.style=='clockwork'
        night=self.style=='nocturne'
        for i,c in enumerate(self.changes):
            a=i*bar
            inner=voicelead(c,last)
            last=inner
            closing=i+1==self.count
            v=int((60+17*density+10*heroic)*(.84+.16*math.sin(math.pi*(i+1)/self.count)))
            bass=nearest([c.bass],39,32,46)
            bass2=nearest([c.bass],48,41,54)
            layer=i>=min(2,self.count//3)
            if closing or heroic or night or water:
                self.add('低弦 · 长奏','CelloEnsSusVib',-6,.27,.33,a,bass2,bar*(.94 if closing else .86),v)
            else:
                self.add('拨奏低音','CelloEnsPizz',-3,.25,.29,a,bass2,.82,v+5)
            if density>.35 and (layer or heroic or closing):
                self.add('低音提琴','ContrabassSusVB' if water or heroic else 'ContrabassPizz',-7,.31,.28,a,bass,bar*.90 if water or heroic else .66,v+3)
            if not night and density>.22 or closing:
                for n,p in enumerate(inner):
                    inst=['ViolaEnsSusVib','vpo-2nd-violin-SEC-sustain','ViolinEnsSusVib'][n]
                    if n==2 and not layer and not closing:continue
                    self.add(['中提琴','第二小提琴','第一小提琴'][n],inst,-10,[.09,-.22,-.42][n],.46,a,p,bar*(.93 if not closing else .98),v-4)
            if self.style=='valse' or machine:
                if not closing:
                    for j in range(1,math.ceil(bar)):
                        if j>=bar-.05:continue
                        for k,p in enumerate(inner[1:]):
                            self.add('节拍 · 弦乐','ViolinEnsSpic' if machine else 'ViolinEnsPizz',-7,-.31,.28,a+j,p,.37,v-3-7*(j%2==0))
                        if machine:
                            self.add('发条','block',-13,.3,.32,a+j-.5,60,.15,v-14)
            layout=sorted({p for p in range(bass2,min(bass2+34,89)) if p%12 in c.tones})
            pattern=[0,2,4,6,5,3,4,2] if i%2==0 else [0,3,5,4,6,5,3,2]
            step=.25 if (water or machine) and density>.72 and layer else .5 if density>=.32 else 1.
            if not closing:
                for j in range(math.ceil(bar/step)):
                    if j*step>=bar-.04:break
                    if j and density<.5 and self.rng.random()>.7:continue
                    index=pattern[j%8]%len(layout)
                    ident='steinway' if night else 'clavecin' if machine else 'concert-harp'
                    self.add('分解和弦',ident,-8,-.34,.33,a+j*step,layout[index],step*1.34,v-8-(j%2)*7)
            else:
                for j,p in enumerate(layout[:8]):self.add('终止琶音','concert-harp',-7,-.3,.4,a+j*.068,p,max(.32,bar-.6),v-j*2)
            if density>.51 and i%4 in (0,3):
                self.add('闪光','celesta',-11,.38,.44,a+(0 if closing else bar-.5),nearest(c.tones,84),.91,v-3)
            if heroic or density>.72 and layer:
                self.add('圆号和声','vpo-french-horn-SEC-sustain',-8,.16,.45,a,inner[1],bar*.87,v+5)
                if i%2==0 or closing:self.add('定音鼓','Timpani',-8,.24,.45,a,nearest([c.bass],43,36,53),.66,v+6)
            if heroic and (i==0 or i%8==0 or closing):
                self.add('大镲','cymbal',-11,.15,.5,a,60,1.3,v)
        if density>.48 and self.count>=4:
            self.melodic('木管应答',STYLES[self.style][2],answer,True)
        return self


def arrange(opt:Idea):
    p=opt.project.model_copy(deep=True)
    action=opt.action
    count=opt.bars
    style,lead,density=direction(opt,p)
    target=next((t for t in p.tracks if t.id==opt.target),None)
    if action in ('rewrite','harmony','arrange') and (not target or target.instrument.startswith('audio:')):
        raise ValueError('请选择一条 MIDI 轨道')
    if action=='rewrite' and target.locked:raise ValueError('目标轨道已锁定')
    if action=='piece':
        p=Project(title=STYLES[style][0]+' · '+str(opt.seed),meter=p.meter,bpm=p.bpm,key=p.key,bars=count)
        target=None
    first=p.bars if action=='append' else 0 if action=='piece' else opt.start
    if first+count>512:raise ValueError('超出 512 小节工程上限')
    bar=p.bar
    start=first*bar;length=count*bar
    guide=top_line(slice_notes(target,start,length))
    primer=top_line(slice_notes(target,max(0,start-bar*4),min(start,bar*4)))
    if not primer:
        primer=guide[:8]
        if primer:
            base=primer[0][0]
            primer=[(t-base,pitch,d,v) for t,pitch,d,v in primer if t-base<bar*4]
    sc,minor=scale(p.key)
    rnn=Decoder(opt.seed,opt.temperature)
    tokens=[a for a in re.split(r'[,\s|，、]+',opt.chords) if a]
    if action=='harmony' or action=='arrange' and opt.guide and not tokens:
        if not guide:raise ValueError('选区没有旋律，请移动选区或添加音符')
        changes,rnn.steps=harmonize(guide,p.key,bar,count)
    elif tokens:
        changes=[tokens[i%len(tokens)] for i in range(count)]
    else:
        changes=progress(p.key,count,opt.seed%2)
        if action not in ('append','piece'):
            for j in range(count):
                if first+j<len(p.chords) and p.chords[first+j]:changes[j]=p.chords[first+j]
    for s in changes:chord(s)
    p.bars=max(p.bars,first+count)
    all_chords=progress(p.key,p.bars)
    all_chords[:len(p.chords)]=p.chords
    all_chords[first:first+count]=changes
    p.chords=all_chords
    if not primer:
        c=chord(changes[0])
        primer=[(0,nearest(c.tones,65),1,72),(1,nearest(c.tones,69),.55,78),(1.5,nearest(sc,71),.5,66)]
    parts=Ensemble(p,start,count,changes,opt,density,style)
    if action=='rewrite' and target.instrument in bank():lead=target.instrument
    if action in ('piece','rewrite','append','counter'):
        is_reply=action=='counter'
        register_=register(lead,67 if is_reply else 72)
        line=[]
        for i in range(0,count,8):
            seq=changes[i:i+8]
            contour=None
            if opt.rhythm and guide:
                contour={round((t-i*bar)*4):(octave(pitch),d,v,abs(t%bar)<.1) for t,pitch,d,v in guide if i*bar<=t<(i+len(seq))*bar}
            elif i>0 and i%16==0 and action in ('piece','append'):
                contour={round(t*4):(pitch,d,v+3,t%bar==0) for t,pitch,d,v in line if t<len(seq)*bar}
            notes=rnn.phrase(seq,bar,sc,primer,register_,density,contour)
            if i+len(seq)==count and action in ('piece','append') and not opt.rhythm and count>1:
                pos=(len(seq)-1)*bar
                notes=[n for n in notes if n[0]<pos]
                root=chord(seq[-1]).root
                notes.append([pos,nearest([root],70,*register_),bar*.88,77])
            primer=notes
            line.extend([(i*bar+t,pitch,d,v) for t,pitch,d,v in notes])
        if is_reply and guide:
            for j,(t,pitch,d,v) in enumerate(line):
                if any(t>=a and t<a+dur and abs(pitch-p0)%12 in (0,1,11) for a,p0,dur,_ in guide):
                    options=[pc for pc in chord(changes[int(t/bar)]).tones if all((pc-p0)%12 not in (0,1,11) for a,p0,dur,_ in guide if a<=t<a+dur)]
                    if options:line[j]=(t,nearest(options,pitch,*register_),d,v)
        parts.melodic('对旋律' if is_reply else '主题',lead,line,is_reply)
        if action=='rewrite':
            tr=parts.tracks.pop('主题',None)
            if not tr:raise ValueError('选区未生成音符')
            target.notes=[n for n in target.notes if not start<=n[0]<start+length]+tr.notes
            if not opt.guide:target.cuts+= [start,start+length]
        else:guide=line
    if action in ('piece','append','arrange'):
        answer=[]
        if density>.48 and count>=4:
            contour={}
            for j in range(count-1):
                if j%4 not in (1,2,3):continue
                for f in ([bar*.5,bar-.5] if j%4!=3 else [0.,min(1.,bar-.5)]):
                    n=round((j*bar+f)*4)
                    contour[n]=(66+3*math.sin(j),min(.91,bar-f-.04),64,True)
            answer=rnn.phrase(changes,bar,sc,guide[:6] or primer,register(STYLES[style][2],67),density,contour)
        parts.score_parts(guide,answer)
    updates=[]
    for tr in parts.tracks.values():
        existing=next((x for x in p.tracks if tr.name==x.name and tr.instrument==x.instrument and not x.locked),None)
        if action=='append' and existing:
            existing.notes+=tr.notes;updates.append(existing.id)
        else:
            p.tracks.append(tr);updates.append(tr.id)
    if action=='piece' or action=='append':
        p.marks.extend((start+i*bar,['引子','展开','再现','尾声'][min(3,i*4//count)] if action=='piece' else '续写 '+str(i//8+1)) for i in range(0,count,8 if count>=16 else 4))
    if action=='rewrite':updates.append(target.id)
    p.history=p.history[-127:]+[dict(model=MODEL,action=action,steps=rnn.steps,seed=opt.seed,style=style,lead=lead,temperature=opt.temperature,
                 density=density,range=[first+1,first+count],tracks=updates,prompt=opt.prompt,changes=changes)]
    return Project.model_validate(p.model_dump())

