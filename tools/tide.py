"""La Poste des marées. A concert waltz in D, original score for Nacre.
Run from the workstation directory with python -m tools.tide.
"""
from engine.project import Project,Track,Master,save_project,save_atomic
from engine.music import chord,nearest,octave
from engine.bank import lookup
from engine.rnn import Decoder,MODEL
from engine.render import bounce
from engine import ROOT,EXPORTS,CACHE
from pathlib import Path
import math,random,sys,json

# Each cell is one measure of 3/4. Durations are in quarter notes.
A=[
 [(74,1),(76,.5),(77,.5),(81,1)],
 [(84,.5),(81,1.25),(79,.25),(77,.5),(76,.5)],
 [(74,1.5),(77,.5),(81,.75),(77,.25)],
 [(76,1.25),(73,.25),(74,.5),(76,.5),(69,.5)],
 [(70,.75),(74,.25),(77,.5),(79,1),(77,.5)],
 [(81,.5),(77,1.5),(76,.5),(74,.5)],
 [(79,1),(77,.5),(76,.5),(74,.5),(70,.5)],
 [(73,1.75),(0,.25),(69,.5),(73,.5)],
 [(74,1),(76,.5),(77,.5),(81,.75),(82,.25)],
 [(84,1.25),(82,.25),(81,1),(77,.5)],
 [(86,1),(84,.5),(82,.5),(81,.5),(77,.5)],
 [(79,1.5),(77,.5),(74,.5),(70,.5)],
 [(76,.5),(79,.5),(82,1.5),(84,.5)],
 [(81,1),(84,.75),(81,.25),(79,.5),(76,.5)],
 [(77,.5),(79,.5),(82,.75),(79,.25),(76,.5),(74,.5)],
 [(77,2.5),(0,.5)]]
B=[
 [(0,.5),(69,.25),(72,.25),(75,.5),(74,.5),(72,.5),(66,.5)],
 [(67,.5),(70,.5),(74,1),(0,.5),(79,.5)],
 [(76,.5),(79,.25),(81,.25),(82,.5),(79,.5),(76,.5),(74,.5)],
 [(72,1.4),(0,.6),(69,.5),(72,.5)],
 [(74,.5),(77,.5),(81,.5),(77,.25),(74,.25),(70,.5),(69,.5)],
 [(67,.5),(70,.5),(74,.75),(76,.25),(77,.5),(79,.5)],
 [(82,.5),(81,1),(76,.5),(73,.5),(69,.5)],
 [(74,1.5),(0,.5),(69,.5),(73,.5)]]
C=[
 [(78,1),(81,.5),(83,.5),(86,1)],
 [(85,1.5),(81,.5),(76,.5),(78,.5)],
 [(83,1.5),(81,.5),(78,.5),(74,.5)],
 [(73,.5),(76,.5),(81,1.5),(78,.5)],
 [(79,.75),(78,.25),(76,.5),(74,.5),(71,1)],
 [(69,.5),(74,.5),(78,1.0),(81,.75),(83,.25)],
 [(83,1),(81,.5),(79,.5),(78,.5),(76,.5)],
 [(73,1.25),(74,.25),(76,.5),(81,1)]]
OUT=[
 [(86,2),(81,.5),(78,.5)],
 [(76,.5),(79,.5),(83,.5),(81,.5),(79,.5),(76,.5)],
 [(74,1.5),(73,.5),(69,1)],
 [(74,2.8),(0,.2)]]
CHANGES=('Dm9 Bbmaj7 Gm9 A7 '
    'Dm9 Dm7/C Bbmaj7 A7/C# Gm9 Dm/F Em7b5 A7 '
    'Dm F7/C Bbmaj7 Gm7 C9 Fmaj7/A C9 Fmaj9 '
    'D7b9 Gm7 C9 Fmaj7 Bbmaj7 Em7b5 A7b9 Dm '
    'Dm9 Dm7/C Bbmaj7 A7/C# Gm9 Dm/F Em7b5 A7 '
    'Dadd9 A/C# Bm7 F#m7 Gmaj7 D/F# Em9 A7 '
    'Dmaj9 Em7/A A7 D6add9').split()
# Gain, pan, hall send and two shelves. Per-player offsets are stable across renders.
DESKS={
'cel':('钢片琴 · 滴答','celesta',-8,.12,.42,-2,-1),
'fl':('长笛 · 流光','FluteExpVib',1,-.15,.35,-2,-1.2),
'ob':('双簧管 · 主题','OboeSusVib',-1,.04,.32,-2,-1.5),
'cl':('单簧管 · 答句','ClarinetSus',0,.21,.36,-1,0),
'hp':('音乐会竖琴','concert-harp',-7,-.38,.31,-1,1.1),
'pf':('施坦威 · 水纹','steinway',-9,.05,.25,-2,0),
'vn':('第一小提琴','ViolinEnsSusVib',1,-.36,.4,-1,-1.3),
'vn2':('第二小提琴','vpo-2nd-violin-SEC-sustain',-5,-.19,.43,-1,-1),
'va':('中提琴','ViolaEnsSusVib',-7,.13,.38,0,-1),
'vc':('大提琴','CelloEnsSusVib',-6,.3,.32,-.8,0),
'cb':('低音提琴','ContrabassSusVB',-8,.2,.24,0,-1),
'vi':('独奏小提琴','SViolinVib',-6,-.14,.41,-1,-2),
'cs':('大提琴 · 独奏','mis-Cello-arco',-5,.23,.34,-1,-1),
'pz':('小提琴 · 拨奏','ViolinEnsPizz',-8,-.34,.3,-1,.5),
'pc':('大提琴 · 拨奏','CelloEnsPizz',-5,.25,.27,0,0),
'pb':('低音提琴 · 拨奏','ContrabassPizz',-7,.2,.22,0,0),
'st':('中提琴 · 跳弓','ViolaEnsSpic',-6,.17,.31,0,0),
'cf':('单簧管 · 断奏','ClarinetStac',-3,.21,.3,0,0),
'fs':('长笛 · 断奏','FluteStac',-5,-.22,.34,-1,0),
'ce':('法式羽管键琴','clavecin',-12,.36,.34,-1,-2),
'hn':('圆号组','vpo-french-horn-SEC-sustain',-6,-.27,.43,0,-1),
'bn':('巴松管','BassoonSus',-7,.22,.36,0,0),
'tr':('小号','TrumpetSusVib',-11,.28,.45,-1,-1.8),
'ti':('定音鼓','Timpani',-6,-.12,.35,0,0),
'bd':('大鼓','bassdrum',-10,.05,.38,0,0),
'cy':('吊镲 · 渐强','cym-rise',-13,.38,.45,0,-1),
'cr':('大镲','cymbal',-14,.32,.48,0,-1),
'tg':('三角铁','triangle',-15,.35,.45,-2,-2),
'gl':('钟琴','glock',-15,.25,.43,-1,-2),
'gs':('水晶杯','glass',-10,.43,.56,0,-1),
'oc':('海浪鼓','ocean',-14,-.23,.42,0,-2)}
def write():
    r=random.Random(20817)
    desks={}
    for k,(label,inst,g,pan,send,lo,hi) in DESKS.items():
        patch=lookup(inst)
        desks[k]=Track(id='tide_'+k,name=label,instrument=inst,family=patch.family,gain=g,pan=pan,send=send,low=lo,high=hi)
    def put(k,i,b,p,d,v):
        if not p:return
        lead={'cl':-.107,'vn2':-.059,'vn':-.045,'va':-.044,'vc':-.026,'fl':-.028,'bn':-.035,'st':-.038,'cf':-.032,'fs':-.03,'cs':-.035,'hn':-.04,'tr':-.03}
        pos=max(0,3*i+b+r.uniform(-.017,.017)+lead.get(k,0))
        vel=int(min(122,max(16,v+r.uniform(-3,3))))
        desks[k].notes.append((round(pos,4),int(p),round(max(.06,min(d*(1+r.uniform(-.025,.025)),144-pos)),4),vel))
    def phrase(k,i,row,v,shift=0,gate=.97):
        t=0
        for j,(pitch,dur) in enumerate(row):
            if pitch:put(k,i,t,pitch+shift,dur*gate,v+(4 if j==0 else -3 if dur<.5 else 1 if j%2==0 else -1))
            t+=dur
    def arp(k,i,b,notes,dt,v,d=.85):
        for j,p in enumerate(notes):put(k,i,b+j*dt,p,d,v+4*math.sin(j*.93)-1.2*j)
    # A small clock starts before the city wakes.
    put('oc',0,0,60,8.1,50)
    put('gs',0,.3,81,6,51)
    arp('hp',0,0,[50,57,65,69,76,77],.25,71)
    phrase('cel',0,[(0,.5),(81,.5),(86,1.0),(88,.5),(89,.5)],73)
    phrase('cel',1,[(93,1.5),(89,.5),(86,1)],69)
    arp('hp',1,0,[46,53,62,69,70,77],.5,66)
    arp('pf',2,0,[43,50,58,65,69,74],.32,68)
    phrase('fl',2,[(0,1),(81,.75),(79,.25),(77,.5),(74,.5)],72)
    arp('hp',3,0,[45,52,61,67,70,76,79,82],.25,65)
    phrase('ob',3,[(0,1.92),(69,.54),(73,.54)],77)
    put('ti',3,2.52,45,.43,47)
    for i,n in enumerate([50,46,43,45]):
        put('vc',i,0,n,2.84,48+i*4)
        put('va',i,0,[65,62,58,61][i],2.92,45+i*4)
    # Principal theme passes from oboe to flute, then into the strings.
    for j,row in enumerate(A):
        i=4+j
        k='ob' if j<8 else 'fl'
        phrase(k,i,row,80+int(6*math.sin(j*.92)),0,.94)
        if j in (0,2,7,10,12,15):put('cel',i,0,row[0][0]+12,.91,59)
        if j>=8:phrase('vn',i,row,58,-12,.99)
    for j,row in enumerate(B):
        phrase('cf' if j<4 else 'fs',20+j,row,82,0 if j<4 else 12,.76)
        if j%2:phrase('cel',20+j,row,60,12,.87)
    for j,row in enumerate(A[:8]+C):
        i=j+28
        phrase('vn',i,row,91+int(6*math.sin(j*.87)),0,1.016)
        if j%4<2 or j>=8:phrase('vi',i,row,74,0,.97)
        if j in [2,3,6,7,9,10,14,15]:phrase('fl',i,row,73,0,.95)
        if j>=8:phrase('cs',i,row,74,-24,.99)
        if j in [0,2,4,8,10,12,14]:put('gl',i,0,row[0][0]+12,1,75)
    for j,row in enumerate(OUT):
        phrase('fl' if j<2 else 'ob',44+j,row,79-j*5)
        if j<3:phrase('vn',44+j,row,73-j*6,0,.97)


    # Two sparse neural countermelodies. Controlled onsets leave the soloist room.
    ai=Decoder(1704,.89)
    for start,k in [(4,'cl'),(12,'ob'),(28,'cl')]:
        control={int(12*j+beat*4):(guide,d,v,True) for j,beat,guide,d,v in [
            (0,1.5,64,1.4,58),(1,0,67,1.5,64),(2,1,65,1,68),(2,2,62,1.05,59),(3,0,61,1.4,67),
            (4,1,62,1.9,65),(5,0,65,1.2,62),(5,1.5,69,1.4,63),(6,0,67,2.4,67),(7,0,64,1.63,67)]}
        answer=ai.phrase(CHANGES[start:start+8],3,(2,4,5,7,9,10,0),[(0,65,1.5,68),(1.5,62,.5,64),(2,61,.9,65)],(58,71),.35,control)
        for t,p,d,v in answer:put(k,start,t,p,d,v)
    from engine.arrange import voicelead
    last=[53,60,65]
    for i,s in enumerate(CHANGES):
        c=chord(s)
        bass=nearest([c.bass],38,31,44)
        base=nearest([c.bass],47,41,54)
        a,b,h=last=voicelead(c,last)
        row=sorted(p for p in range(base,91) if p%12 in c.tones)
        if i<4:continue
        if 4<=i<28:
            # Lift off the last beat slightly. There is air between the pizzicati.
            put('pc',i,0,base,.74,78 if i<20 else 84)
            if i%2==0 or i in [11,18,23,26]:put('pb',i,0,bass,.89,72)
            if i not in (11,19,27):
                for j,t in enumerate([.976,2.015]):
                    for n in (b,h):put('pz',i,t,octave(n,55,79),.37,71-9*j)
                    put('st',i,t,a,.33,65-7*j)
            else:
                put('va',i,0,a,2.66,62)
                put('vn2',i,0,b,2.48,64)
            if i<20:
                if i<8 or i>=12:put('vc',i,0,base,2.82,53+(i-4)%4*3)
                if i>=8:put('va',i,0,a,2.84,56+(i-8)%4*3)
                if i in [6,9,10,13,14,16,17,18,19]:put('vn2',i,0,h,2.90,56)
                if i%4==0:put('tg',i,0,60,.75,68)
                if i%2==0:
                    arp('hp',i,0,[row[t] for t in (0,2,4,5,7,6)],.5,65)
                else:
                    arp('pf',i,0,[base,b,h],.034,62,1.3)
                    arp('hp',i,1.5,[row[-j] for j in (3,4,5)],.5,56)
            else:
                put('bn',i,0,base,1.15,71)
                arp('ce',i,0,[row[t] for t in (1,3,5,6,4,3)],.5,68)
                if i%2==0:arp('pf',i,1.5,[b,h,b+12],.25,66)
                if i in (21,23,25,27):arp('hp',i,2.0,[row[t] for t in (2,3,4,5)],.25,71)
                if i>=24:
                    put('vc',i,0,base,2.89,66+(i-24)*4)
                    put('vn2',i,0,h,2.9,65+(i-24)*6)
        elif i<44:
            u=i-28
            v=73+round(6*math.sin(math.pi*u/4))+int(u*.7)
            put('cb',i,0,bass,2.80,v+2)
            put('vc',i,0,base,2.86,v+4)
            put('va',i,0,a,2.96,v)
            put('vn2',i,0,h,2.98,v+3)
            put('hn',i,0,b,2.53,v-4)
            if u%4 in [0,2] or u>=10:put('hn',i,0,nearest(c.tones,50),2.40,v-10)
            if u>=8 and u not in [10,11,13]:put('tr',i,0,h,2.01,67)
            if i%2==0 or u>=12:put('ti',i,0,nearest([c.bass],43,36,53),.9,v+1)
            if u in (0,8,12):put('bd',i,0,60,.97,v+5)
            if u in (0,8):put('cr',i,0,60,1.7,79)
            for j,t in enumerate((.5,1.,1.49,2.,2.5)):
                put('st',i,t,octave((a,b,h,b,a)[j],48,72),.31,v-6 if j in (1,3) else v-18)
            for t in [1,2]:put('pc',i,t,nearest(c.tones,54),.38,v-3)
            idx=(0,2,3,5,6,7) if i%2==0 else (6,5,4,3,2,1)
            arp('hp',i,0,[row[t] for t in idx],.5,76)
            if i%2==0:arp('pf',i,0,[bass,base,b,h],.025,70,1.05)
        else:
            for k,n in [('cb',bass),('vc',base),('va',a),('vn2',b)]:
                put(k,i,0,n,2.90 if i!=47 else 2.35,70-(i-44)*7)
            if i!=47:arp('hp',i,0,[row[t] for t in (0,2,4,5,6,7)],.5,70-(i-44)*5)
    for i in [26,34,42]:
        put('cy',i,1.75,60,4.2,70 if i!=34 else 80)
        for j in range(4):put('ti',i+1,1.5+j*.375,45,.25,48+j*8)
    arp('hp',27,1.5,[45,52,57,61,64,67,69,73,76,79,81,85],.12,71,.75)
    arp('hp',35,1.5,[45,52,57,61,64,67,69,73,76,79,81,85],.12,79,.7)
    put('oc',43,1,60,11.6,52)
    put('gl',44,0,86,1.8,63)
    arp('pf',44,0,[38,45,54,61,64,69,74,78],.12,77,1.62)
    arp('cel',45,1.0,[88,83,79,76],.48,58)
    arp('hp',47,0,[38,45,50,57,62,66,69,76,81,86],.115,69,1.65)
    arp('pf',47,0,[38,50,57,66,74],.035,61,2.52)
    put('cel',47,1.47,86,1.05,56)
    put('gs',47,0,81,1.79,48)
    desks['vn'].auto={'gain':[(0,0),(36,0),(54,-2),(80,-1.2),(84,1),(93,2),(106,1),(108,2.4),(121,1),(129,2.4),(132,.5),(140,-3)]}
    tempo=[(2,97),(6,104),(10,108),(12,114),(21,117),(30,112),(34,105),(36,116),(48,117),(54,111),(57,104),
        (60,125),(66,129),(75,130),(78,126),(81,117),(82.5,107),(84,119),(90,122),(99,118),(104,111),(106,102),
        (108,116),(114,119),(120,114),(126,111),(129,105),(130,94),(131,83),(132,96),(135,91),(138,82),(140,68),(141,61)]
    p=Project(title='潮汐邮局',author='Nacre · La Poste des marées',bpm=90,meter='3/4',key='D minor',bars=48,
        tempo=tempo,chords=CHANGES,marks=[(0,'水面来信'),(12,'街角圆舞曲'),(36,'风过长廊'),(60,'发条剧场'),(84,'涨潮'),(108,'金色穹顶'),(132,'回信')],
        tracks=[t for t in desks.values() if t.notes],master=Master(hall='Hall',reverb=.69,pre=22,decay=2.57,target=-16.8),
        history=[dict(model=MODEL,action='counter',seed=1704,steps=ai.steps,temperature=.89,range=[5,36],
                      prompt='为双簧管、长笛和弦乐主题写三个八小节的木管应答段，控制节奏落点。',tracks=['tide_cl','tide_ob'])])
    return Project.model_validate(p.model_dump())

if __name__=='__main__':
    p=write()
    print(p.title,len(p.tracks),sum(len(t.notes) for t in p.tracks),p.clock().seconds(p.end),flush=True)
    if '--save' in sys.argv:save_project(p)
    if '--score' not in sys.argv:
        tag=next((a for a in sys.argv[1:] if not a.startswith('-')),'首听')
        folder=(CACHE if tag.startswith('test') else EXPORTS)/tag
        report=bounce(p,folder,'--stems' in sys.argv,True,lambda pct,msg:print(round(pct*100),msg,flush=True))
        print(report['master'],report['limitingDb'],folder)

