"""Concert cut of La Poste des marées. Preserve the first listen and all its media."""
from .tide import write
from engine import CACHE,EXPORTS,PROJECTS
from engine.project import Track,Project,save_atomic
from engine.bank import lookup
from engine.rnn import Decoder,MODEL
from engine.music import chord,nearest
from engine.render import bounce
from engine.arrange import voicelead
from pathlib import Path
import sys,random,math
MIDDLE='Gm9 Dm9/F Ebmaj7 A7b9 Dm9 G7/B Gm7/Bb A7 Dm7 Fmaj7/C Gm9 C9 Fmaj7/A Bbmaj7 Em7b5 A7b9'.split()
# The first subject is inverted at the beginning of the slow episode.
CELLO=[
 [(0,.34),(62,.66),(65,.5),(69,1.25),(67,.25)],
 [(65,1.75),(64,.25),(62,.5),(57,.5)],
 [(58,.75),(60,.25),(62,.5),(67,.95),(65,.55)],
 [(64,1.5),(61,.8),(57,.38),(0,.32)],
 [(53,1),(57,.5),(62,1),(64,.5)],
 [(65,1.45),(62,.55),(59,.5),(55,.5)],
 [(58,.85),(57,.15),(55,.75),(53,.25),(50,1)],
 [(52,.75),(49,.25),(45,1.38),(0,.62)]]
REED=[
 [(69,.75),(72,.25),(74,.5),(77,.97),(76,.53)],
 [(72,1.5),(69,.5),(67,.5),(65,.5)],
 [(70,1.25),(69,.25),(67,.5),(65,.5),(62,.5)],
 [(64,.5),(67,.5),(70,.5),(74,.98),(72,.52)],
 [(69,.75),(72,.25),(77,1),(76,.5),(72,.5)],
 [(74,1.5),(72,.5),(70,.5),(69,.5)],
 [(67,.5),(70,.5),(74,.5),(76,.5),(70,.5),(67,.5)],
 [(64,1.34),(61,.41),(0,1.25)]]
EXTRA={
 'reed':('霍纳手风琴 · 街灯','accordion',-3,-.105,.31,-1,-1.9),
 'eng':('英国管 · 夜航','vpo-english-horn-SOLO-sustain',-6,.14,.43,0,-1),
 'cho':('远处女声','vpo-choir-FEMALE-sustain',-14,-.1,.61,-2,-1.5),
 'trem':('第一小提琴 · 震音','ViolinEnsTrem',-11,-.3,.49,-1,-1.65),
 'bow':('弓奏颤音琴','vibes-bow',-11,.45,.68,-1,-1),
 'dr':('小军鼓 · 滚奏','snare-roll',-14,.27,.46,-1,-1)}
def concert():
    p=write()
    p.title='潮汐邮局 · 音乐会版'
    p.bars=64
    p.chords[28:28]=MIDDLE
    p.history[0]['range']=[5,52]
    def shift(t):return t+48 if t>=83.82 else t
    p.tempo=sorted([(shift(t),bpm) for t,bpm in p.tempo if t<81 or t>=84]+[
        (81,108),(82,92),(83,74),(84,82),(87,84),(93,78),(96,84),(99,87),(102,79),(104,71),
        (106,68),(107,79),(108,98),(111,101),(114,105),(117,109),(120,113),(123,117),(126,122),
        (129,115),(130,106),(131,89)])
    p.marks=sorted([(shift(t),label) for t,label in p.marks]+[(84,'水下回廊'),(108,'河岸灯火')])
    desks={t.id[5:]:t for t in p.tracks}
    for k,t in desks.items():
        ns=[]
        for a,pitch,d,v in t.notes:
            # The first upward sweep and drum fill now prepare the later tutti.
            transfer=(k=='hp' and 82.47<=a<83.82) or (k=='cy' and 79<a<81) or (k=='ti' and 82<a<83.8)
            if transfer:a+=48
            else:a=shift(a)
            if k=='hp' and 82.38<a<83.8:continue
            if k=='pc' and 131.8<a<179 and (a%3)>1.6 and a<167:continue
            if k=='cs' and a>155:d*=.91
            ns.append((a,pitch,d,v))
        t.notes=ns
        for key,points in t.auto.items():t.auto[key]=[(shift(a),v) for a,v in points]
    for k,(label,inst,g,pan,send,lo,hi) in EXTRA.items():
        desks[k]=Track(id='tide_'+k,name=label,instrument=inst,family=lookup(inst).family,gain=g,pan=pan,send=send,low=lo,high=hi)
    r=random.Random(7854)
    def put(k,t,pitch,d,v):
        if not pitch:return
        start=t+r.uniform(-.015,.016)-{'vn2':.06,'va':.042,'cs':.044,'cl':.094,'eng':.061,'fl':.032,'reed':.027,'trem':.058}.get(k,0)
        desks[k].notes.append((round(start,5),pitch,round(d*r.uniform(.98,1.009),4),int(v+r.uniform(-3,3))))
    for key,start,rows in [('cs',84,CELLO),('reed',108,REED)]:
        for i,row in enumerate(rows):
            t=start+i*3
            for j,(pitch,d) in enumerate(row):
                v=74+round(7*math.sin(i*.97)+4*math.sin(j*1.5))+(4 if j==0 else 0)-(3 if d<.5 else 0)
                put(key,t,pitch,d*.965,v);t+=d
    # Breaths before the tempo shifts. The accordion enters as a distant echo.
    for t,pitch,d,v in [(90.51,70,.51,54),(91,74,1.4,62),(92.5,72,.45,58),(93,70,.85,64),(94,69,1.41,58),
                        (100,67,1.5,65),(101.5,65,.52,58),(102,62,1.55,56),(104,58,1,54),(105,57,1.7,62),
                        (107,64,.43,63),(107.5,67,.48,67)]:
        put('reed',t,pitch,d,v)
    for t,pp,d,v in [(84,81,2.55,49),(88.5,77,1.35,51),(91,79,1.5,47),(93,76,2.33,50),(96,81,3.6,53),
                     (100,79,1.62,57),(102,77,1.88,50),(105,76,1.7,54)]:
        put('cho',t,pp,d,v)
    put('oc',81.83,60,18.15,57)
    for t,pitch,v in [(84,69,55),(90,67,51),(96,65,59),(102,62,54)]:put('bow',t,pitch,4.91,v)
    for t,n,d,v in [(86,69,1,59),(87,65,1.71,60),(88.84,64,.63,54),(89.45,62,.48,51),
                    (96.5,69,1.4,57),(98.31,65,.67,56),(99,62,2.22,55),(113,65,.97,68),(114,62,2.7,69),
                    (118,64,1.89,66),(120,65,1.4,69),(121.5,64,.53,63),(122,60,.73,66)]:
        put('eng',t,n,d,v)
    dec=Decoder(48481,.86)
    guide={12*i+b:(goal,d,vel,True) for i,b,goal,d,vel in [(0,6,69,.9,54),(1,2,72,1.2,59),(1,8,76,.8,63),
           (2,6,74,1.4,57),(3,0,70,1.41,61),(4,5,69,1.5,60),(5,2,72,.84,61),(5,6,74,1.45,62),
           (6,2,76,.92,68),(6,6,79,.54,71),(6,8,77,.5,65),(6,10,76,.46,63),(7,0,73,1.54,66)]}
    line=dec.phrase(MIDDLE[8:],3,(2,4,5,7,9,10,0),[(0,74,.98,73),(1,76,.5,74),(1.5,77,.5,75),(2,81,1,83)],(67,80),.36,guide)
    for t,n,d,v in line:put('fl',108+t,n,d,v)
    p.history.append(dict(model=MODEL,action='counter',steps=dec.steps,seed=48481,temperature=.86,range=[37,44],
        prompt='灯火渐亮，长笛在手风琴留白处作答。',tracks=['tide_fl']))
    last=[53,58,65]
    for j,symbol in enumerate(MIDDLE):
        c=chord(symbol)
        a,b,h=last=voicelead(c,last)
        t=84+3*j
        bass=nearest([c.bass],40,34,45)
        ar=[i for i in range(bass,85) if i%12 in c.tones]
        if j<8:
            put('pf',t,bass,1.87,68-j%3*4)
            for q,n in enumerate([b,h]):put('pf',t+.34+q*.036,n,1.29,55-q*3)
            if j%2==0:
                for z in range(4):put('hp',t+1.5+.36*z,ar[6+z],.81,60-2*z)
            if j in (1,2,4,5,7):
                put('cel',t+1.49,nearest(c.tones,82),1.09,57)
            if j>2:
                put('va',t,a,2.77,48+j)
                put('vn2',t,h,2.79,49+j)
            if j in (0,2,4,6):put('cb',t,bass,2.58,56)
        else:
            gain=56+(j-8)*3
            put('pc',t,nearest([c.bass],49,41,55),.72,gain+5)
            for off in [1,2]:
                for k in [b,h]:put('pz',t+off,k if k>=55 else k+12,.27,gain-3-off*2)
            for z in range(6):
                if j==15 and z>2:break
                put('hp',t+.5*z,ar[[0,2,4,6,7,5][z]],.81,gain)
            if j>=10:
                put('vc',t,nearest([c.bass],48,40,54),2.78,gain)
                put('va',t,a,2.92,gain)
                put('vn2',t,b if b>=55 else b+12,2.91,gain)
            if j>11:
                put('hn',t,a,2.50,gain-2)
                put('trem',t,nearest(c.tones,76),2.85,gain+3)
                put('cb',t,bass,2.85,gain+1)
    put('dr',129.25,60,2.43,66)
    put('dr',154.45,60,1.48,62)
    for t,n in [(130.5,69),(131,73)]:put('ob',t,n,.49,78)
    for t,n in [(152,65),(153,64),(154,61),(155,69)]:put('hn',t,n,.93,70)
    for t,n in [(156,74),(159,73),(165,69),(168,67),(171,69),(177,69)]:put('tr',t,n,1.89,62)
    # Return a little foreground space to the principal desks. Bus automation
    # also makes the central episode more intimate and the tutti less flat.
    changes={'cel':2.8,'cl':-2.8,'ob':.35,'pc':-2.6,'st':-2.1,'ti':-2,'cf':2.3,'fs':2.85,'ce':-1.8,
             'vc':.35,'cb':.4,'va':.46,'tr':1.3,'fl':.65,'vi':.67,'gl':1.2,'cr':1.7,'gs':2.4,'oc':2.0}
    for k,diff in changes.items():desks[k].gain+=diff
    desks['hp'].auto['gain']=[(0,-8.5),(10,-9),(14,-10.7),(58,-10.1),(63,-11),(79,-11),(85,-12),(105,-11),
            (120,-10.5),(130,-12.4),(132,-14.2),(151,-13.5),(156,-14.6),(174,-13.2),(180,-9.7),(189,-11),(191,-12)]
    desks['vn'].auto['gain']=[(0,0),(36,-.3),(54,-1.65),(82,-2),(130,1.6),(132,2.5),(141,3.3),(154.5,1.8),
            (156,3),(162,2.7),(170,3.5),(178,3),(180,1),(188,-3)]
    desks['cs'].auto['gain']=[(0,-6),(82,-2.6),(85,-1),(94,-1.9),(97,-.7),(103,-1.3),(107,-2.4),(150,-7.7),(156,-7.1),(180,-8)]
    desks['cs'].cutoff=8900
    desks['reed'].auto['gain']=[(84,-6.4),(100,-6),(106,-3.8),(108,-2.4),(114,-2),(121,-2.1),(127,-.35),(130,-2.2)]
    desks['hn'].auto['gain']=[(0,-7),(129,-8),(132,-6),(149,-6.8),(155.5,-5.3),(156,-5.9),(167,-6.8),(177,-5.1)]
    desks['ob'].auto['pan']=[(0,.04),(58,.07),(132,.12),(180,.04)]
    desks['dr'].auto['gain']=[(125,-20),(129,-20),(131.8,-9),(140,-14),(154,-17),(155.9,-11)]
    desks['pf'].send=.34
    desks['pf'].gain=-8.25
    desks['hp'].gain=-10.7
    desks['trem'].auto={'gain':[(119,-19),(120,-18),(126,-14),(131.8,-7)]}
    desks['va'].gain+=.65
    desks['cel'].auto={'gain':[(0,-4),(7,-4),(15,-6),(58,-6),(62,-6.5),(82,-7),(106,-6),(178,-6),(190,-4.4)]}
    desks['cho'].gain=-11.5
    desks['fl'].auto['gain']=[(0,1.4),(35,1.65),(42,1.45),(53,1.18),(57,1.8),(107,1.0),(130,.65),(142,1.4),(170,1.2),(179,1.3),(187,.7)]
    desks['st'].high=-.7
    p.master.decay=2.69;p.master.reverb=.71;p.master.target=-16.4
    p.tracks=list(desks.values())
    for tr in p.tracks:
        tr.notes.sort()
        tr.notes=[(a,n,round(min(d,192-a),5),v) for a,n,d,v in tr.notes if 192-a>.02]
        # True note-offs for portable MIDI. Remove duplicate unisons and
        # separate restrikes without choking the sampler's natural releases.
        cleaned=[]
        last={}
        for t,n,d,v in tr.notes:
            t=round(t,5)
            if n in last:
                pos=last[n]
                on,key,length,velocity=cleaned[pos]
                if t-on<.075:
                    cleaned[pos]=(on,n,max(d,length),max(v,velocity))
                    continue
                if on+length>=t-.014:
                    cleaned[pos]=(on,n,round(t-on-.014,5),velocity)
            last[n]=len(cleaned)
            cleaned.append((t,n,d,v))
        tr.notes=cleaned
    return Project.model_validate(p.model_dump())

if __name__=='__main__':
    score=concert()
    label=next((v for v in sys.argv[1:] if not v.startswith('-')),'音乐会版')
    print(score.title,len(score.tracks),sum(len(t.notes) for t in score.tracks),score.clock().seconds(score.end))
    path=PROJECTS/(score.title+'.nacre')
    if '--save' in sys.argv:
        if path.exists() and path.read_text(encoding='utf8')!=score.model_dump_json():
            raise FileExistsError('已有同名工程，拒绝覆盖')
        save_atomic(path,score)
    if '--score' not in sys.argv:
        dst=(CACHE if label.startswith('test') else EXPORTS)/label
        out=bounce(score,dst,True,True,lambda q,m:print(round(q*100),m,flush=True))
        print(out['master'],out['limitingDb'],dst)

