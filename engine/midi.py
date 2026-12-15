"""SMF type 1 interchange. Retains performance timing, controller curves and conductor track."""
from io import BytesIO
import math, re, mido, json
from .project import Project,Track,FAMILIES,beats
from .bank import bank
PPQ=960
def tick(b):return max(0,round(b*PPQ))

def append_sorted(track,events,final):
    t0=0
    for t,order,msg in sorted(events,key=lambda e:(e[0],e[1])):
        msg.time=max(0,t-t0)
        track.append(msg)
        t0=t
    track.append(mido.MetaMessage('end_of_track',time=max(0,final-t0)))

DRUMS={'bassdrum':36,'snare':38,'snare-roll':38,'snare-off':40,'cymbal':49,'suspended':57,'cym-roll':51,'cym-rise':51,
       'cym-rise4':51,'triangle':81,'block':76,'sleigh':83,'tamb':54,'tamb-shake':54,'fingers':55,'gong':52,
       'ly-kick':36,'ly-snare':38,'ly-rim':37,'ly-hat':42,'ly-oh':46,'ly-shaker':70,'ly-tom':47,'ly-gong':52}
def export_midi(score):
    mid=mido.MidiFile(type=1,ticks_per_beat=PPQ,charset='utf-8')
    conductor=mido.MidiTrack()
    mid.tracks.append(conductor)
    a,b=map(int,score.meter.split('/'))
    events=[
        (0,0,mido.MetaMessage('track_name',name=score.title)),
        (0,1,mido.MetaMessage('time_signature',numerator=a,denominator=b,clocks_per_click=36 if b==8 and a%3==0 else 24))]
    try:
        key=score.key.replace(' major','').replace(' minor','m').replace('小调','m').replace('大调','')
        events.append((0,2,mido.MetaMessage('key_signature',key=key)))
    except (ValueError,KeyError):pass
    events.extend((tick(t),3,mido.MetaMessage('set_tempo',tempo=mido.bpm2tempo(bpm))) for t,bpm in [(0,score.bpm),*score.tempo])
    events.extend((tick(t),4,mido.MetaMessage('marker',text=s)) for t,s in score.marks)
    events.extend((tick(i*score.bar),5,mido.MetaMessage('text',text='Chord '+s)) for i,s in enumerate(score.chords))
    append_sorted(conductor,events,tick(score.end))
    i=0
    for tr in score.tracks:
        if tr.instrument.startswith('audio:'):continue
        patch=bank().get(tr.instrument)
        mt=mido.MidiTrack()
        mid.tracks.append(mt)
        kick=tr.instrument in DRUMS or tr.instrument in ('GM-StylePerc','vcsl-frame','vcsl-darbuka')
        ch=9 if kick else (i%15)+(i%15>=9)
        port=(len(mid.tracks)-2) if kick else i//15
        if not kick:i+=1
        e=[(0,0,mido.MetaMessage('track_name',name=tr.name)),(0,1,mido.MetaMessage('instrument_name',name='Nacre '+tr.instrument)),
           (0,2,mido.MetaMessage('midi_port',port=port))]
        if tr.performance!='standard':e.append((0,3,mido.MetaMessage('text',text='Nacre performance '+tr.performance)))
        if not kick:e.append((0,3,mido.Message('program_change',channel=ch,program=patch.gm if patch else 88)))
        for k,no,fn in [('gain',7,lambda a:127*10**(a/40)),('pan',10,lambda a:64+63*a),('send',91,lambda a:127*a)]:
            for t,v in tr.auto.get(k) or [(0,getattr(tr,k))]:
                e.append((tick(t),4,mido.Message('control_change',control=no,value=max(0,min(127,round(fn(v)))),channel=ch)))
        for down,up in tr.pedal:
            e.append((tick(down),4,mido.Message('control_change',channel=ch,control=64,value=110)))
            e.append((tick(up),4,mido.Message('control_change',channel=ch,control=64,value=0)))
        if tr.pitchBends and not kick:
            # Four-semitone wheel range (RPN 0) on monophonic solo lines.
            for code,val in [(101,0),(100,0),(6,4),(38,0),(101,127),(100,127)]:
                e.append((0,3,mido.Message('control_change',channel=ch,control=code,value=val)))
            spans={(tick(t),p):d for t,p,d,v in tr.notes}
            clock=score.clock()
            for t,p,pts in tr.pitchBends:
                dur=spans.get((tick(t),p))
                if dur is None:continue
                a=clock.seconds(t);delta=clock.seconds(t+dur)-a
                e.append((tick(t),3,mido.MetaMessage('text',text='Nacre bend '+str(p)+' '+json.dumps(pts,separators=(',',':')))))
                for (u,c),(v,z) in zip(pts,pts[1:]):
                    n=max(1,min(1000,math.ceil((v-u)*delta/.008)))
                    for j in range(n+1):
                        b=clock.beat(a+delta*(u+(v-u)*j/n))
                        pos=max(-8192,min(8191,round((c+(z-c)*j/n)*8192/400)))
                        e.append((min(tick(t+dur)-1,tick(b)),4,mido.Message('pitchwheel',channel=ch,pitch=pos)))
                e.append((tick(t+dur),3,mido.Message('pitchwheel',channel=ch,pitch=0)))
        for t,p,d,v in tr.notes:
            p=DRUMS.get(tr.instrument,p)
            e.append((tick(t),6,mido.Message('note_on',channel=ch,note=p,velocity=v)))
            e.append((max(tick(t)+1,tick(t+d)),5,mido.Message('note_off',channel=ch,note=p,velocity=0)))
        append_sorted(mt,e,tick(score.end))
    f=BytesIO();mid.save(file=f)
    return f.getvalue()

def gm_patch(p):
    return {0:'steinway',1:'steinway-dry',6:'clavecin',8:'celesta',9:'glock',11:'vibraphone',12:'Marimba',13:'Xylophone',14:'bells',
        19:'OrganQuiet',21:'accordion',40:'SViolinVib',41:'ViolaEnsSusVib',42:'CelloEnsSusVib',43:'ContrabassSusVB',44:'ViolinEnsTrem',45:'ViolinEnsPizz',
        46:'concert-harp',47:'Timpani',48:'ViolinEnsSusVib',49:'vpo-1st-violin-SEC-sustain',52:'vpo-choir-MIXED-sustain',56:'TrumpetSus',
        57:'TromboneSus',58:'TubaSus',60:'FHornSus',68:'OboeSusVib',69:'vpo-english-horn-SOLO-sustain',70:'BassoonSus',
        71:'ClarinetSus',72:'PiccoloSus',73:'FluteSusVib',74:'sop-rec'}.get(p,'steinway')

def import_midi(data,title='MIDI'):
    try:mid=mido.MidiFile(file=BytesIO(data),charset='utf-8',clip=True)
    except UnicodeDecodeError:mid=mido.MidiFile(file=BytesIO(data),charset='latin1',clip=True)
    if mid.ticks_per_beat<=0 or mid.type==2:raise ValueError('仅支持按拍计时的 MIDI 0 / 1')
    tracks=[];meter='4/4';key='C major';tempo={0:120};marks=[];chords={};length=0;total=0
    for src in mid.tracks:
        time=0;bends=[];active={};voices={};program={};name='';origin='';cc={};pedal={};pending={};down_at={};intervals={};performance='standard'
        def finish(ch,p,start,v,t):
            voices.setdefault(ch,[]).append([start,p,max(1/PPQ,t-start),v])
        for msg in src:
            time+=msg.time;t=time/mid.ticks_per_beat
            total+=1
            if total>1000000:raise ValueError('MIDI 事件过多')
            if msg.is_meta:
                if msg.type=='track_name':name=msg.name.strip()[:96]
                if msg.type=='instrument_name' and msg.name.startswith('Nacre '):origin=msg.name[6:]
                if msg.type=='text' and msg.text=='Nacre performance cantabile':performance='cantabile'
                if msg.type=='text' and msg.text.startswith('Nacre bend ') and origin:
                    _,_,pitch,points=msg.text.split(' ',3)
                    bends.append((t,int(pitch),json.loads(points)))
                if msg.type=='time_signature' and t==0:
                    s=f'{msg.numerator}/{msg.denominator}'
                    if s in ('2/4','3/4','4/4','5/4','6/8','7/8','9/8','12/8'):meter=s
                if msg.type=='key_signature' and t==0:key=msg.key[:-1]+' minor' if msg.key.endswith('m') else msg.key+' major'
                if msg.type=='set_tempo' and msg.tempo:tempo[t]=max(30,min(300,round(mido.tempo2bpm(msg.tempo),5)))
                if msg.type=='marker' and msg.text.strip():marks.append((t,msg.text[:96]))
                if msg.type=='text' and msg.text.startswith('Chord '):chords[t]=msg.text[6:30]
                continue
            if not hasattr(msg,'channel'):continue
            ch=msg.channel
            if msg.type=='program_change':program[ch]=msg.program
            if msg.type=='control_change':
                if msg.control==64:
                    pedal[ch]=msg.value>=64
                    if pedal[ch]:down_at.setdefault(ch,t)
                    else:
                        began=down_at.pop(ch,t)
                        if began<t:intervals.setdefault(ch,[]).append((began,t))
                        for n,on,v in pending.pop(ch,[]):finish(ch,n,on,v,t)
                if msg.control in (7,10,91):
                    k,v={7:('gain',max(-60,40*math.log10(max(1,msg.value)/127))),10:('pan',max(-1,(msg.value-64)/63)),91:('send',msg.value/127)}[msg.control]
                    cc.setdefault(ch,{}).setdefault(k,[]).append((t,round(v,4)))
            if msg.type not in ('note_on','note_off'):continue
            idx=ch,msg.note
            if msg.type=='note_on' and msg.velocity:
                active.setdefault(idx,[]).append((t,msg.velocity))
            elif active.get(idx):
                on,v=active[idx].pop(0)
                if pedal.get(ch) and origin!='holm-c5':pending.setdefault(ch,[]).append((msg.note,on,v))
                else:finish(ch,msg.note,on,v,t)
        for (ch,p),lst in active.items():
            for on,v in lst:finish(ch,p,on,v,max(t,on+.25))
        for ch,lst in pending.items():
            for p,on,v in lst:finish(ch,p,on,v,t)
        for ch,began in down_at.items():
            if began<t:intervals.setdefault(ch,[]).append((began,t))
        for ch,notes in voices.items():
            length=max(length,t)
            inst=origin if origin in bank() or origin=='vst:Dexed' else ('GM-StylePerc' if ch==9 else gm_patch(program.get(ch,0)))
            patch=bank().get(inst)
            params=cc.get(ch,{})
            tracks.append(Track(name=name or (patch.name if patch else 'Dexed'),instrument=inst,notes=notes,pitchBends=bends,
                family=patch.family if patch else '合成',performance=performance,pedal=intervals.get(ch,[]) if inst=='holm-c5' else [],auto={k:v for k,v in params.items() if len(v)>1},
                **{k:v[0][1] for k,v in params.items()}))
    if not tracks:raise ValueError('MIDI 中没有音符')
    bars=max(1,math.ceil(length/beats(meter)-.000001))
    return Project(title=title[:90] or 'MIDI',tracks=tracks,key=key,meter=meter,bars=bars,bpm=tempo.pop(0),tempo=list(tempo.items()),
        marks=marks,chords=[chords.get(j*beats(meter),'') for j in range(bars)] if chords else [])

