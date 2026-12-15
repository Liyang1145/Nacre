"""Score, MIDI, MusicRNN, sample and signal tests. All file writes use test dirs."""
from engine import ROOT,LIB,PROJECTS,EXPORTS,RATE
from engine.bank import bank,midi,lookup
from engine.music import chord,scale,progress,nearest
from engine.project import *
from engine.rnn import MusicRNN,pitch_chord,Decoder,events,weights
from engine.arrange import Idea,arrange
from engine.midi import export_midi,import_midi
from engine.voices import voice,synth,recorded,clear_audio
from engine.render import bounce,stats,loudness,db
from engine import plugins
from engine.api import FACTORY
from pathlib import Path
import pytest,json,math
from pydantic import ValidationError
import numpy as np
import soundfile as sf

def piece(bars=4):
    return Project(title='月光·校验',bars=bars,bpm=110,key='D minor',meter='3/4',
        marks=[(0,'序曲'),(6,'间奏')],tempo=[(4.5,120),(9,95)],
        chords=['Dm','Gm','A7','Dm'],tracks=[Track(id='a',name='双簧管',family='木管',instrument='OboeSusVib',
        notes=[(0,62,.95,76),(1,65,.74,75),(1.78,69,1.1,72),(3,67,2.88,75),(6,64,.96,68),(7,61,.8,66),(8,57,.83,61),(9,62,2.65,82)])])

def test_manifest_and_bank():
    audit=json.loads((ROOT/'docs/audit.json').read_bytes())
    assert not audit['problems']
    for k in ('iowa','vsco','colors','vpo','accordion'):
        assert not audit[k]['errors'] and not audit[k].get('mismatches')
    assert len(bank())>=207
    assert sum(q['audio'] for q in audit.values() if isinstance(q,dict) and 'audio'in q)>=6848
    assert lookup('accordion').info['samples']==17
    assert lookup('steinway').choose(60,45).root==60
    assert lookup('concert-harp').choose(69,70).root==69
    assert lookup('ViolinEnsPizz').choose(69,76,0).file!=lookup('ViolinEnsPizz').choose(69,76,1).file
    assert lookup('ViolinEnsSusVib').choose(69,46).file!=lookup('ViolinEnsSusVib').choose(69,95).file

def test_all_playable_patches():
    clock=Tempo(110,[])
    for k,patch in bank().items():
        tr=Track(instrument=k,name='probe',family=patch.family)
        p=(patch.info['lo']+patch.info['hi'])//2
        spec=voice(tr,(0,p,1.5,84),1,clock)
        y=synth(spec)
        assert len(y)>1200 and np.isfinite(y).all() and abs(y).max()>1e-5,k
        assert abs(y[0]).max()<.001,k
    clear_audio()

def test_timing():
    q=piece();clock=q.clock()
    for beat in np.linspace(0,380,100):assert clock.beat(clock.seconds(beat))==pytest.approx(beat)
    assert clock.seconds(6)==pytest.approx(60*4.5/110+60*1.5/120)
    assert beats('6/8')==3 and beats('7/8')==3.5 and beats('12/8')==6
    assert q.end==12
    p=Project.model_validate_json(q.model_dump_json())
    assert p==q

@pytest.mark.parametrize('data',[{'bpm':0},{'bars':513},{'meter':'1/99'},{'version':2},{'bpm':float('nan')}])
def test_reject_invalid(data):
    with pytest.raises(ValidationError):Project(**data)

def test_guards():
    with pytest.raises(ValidationError):Track(name='X',instrument='p',notes=[(0,61,-1,88)])
    with pytest.raises(ValidationError):Track(name='Y',instrument='p',auto={'gain':[(0,440)]})
    x=piece().tracks[0]
    with pytest.raises(ValidationError):Project(tracks=[x,x])
    assert '..' not in slug('../../foo')[:2] and '/' not in slug('../../foo')
    assert slug('CON')!='CON'
    y=x.model_copy(deep=True);y.id='second';y.solo=True
    p=Project(tracks=[x,y])
    assert p.audible()==[y]
    y.mute=True
    assert p.audible()==[]

def test_harmony():
    assert midi('C4')==60 and midi('Bb3')==58 and midi('F#4')==66
    assert chord('D♭maj7/F').bass==5
    assert chord('Em7b5').tones==(4,7,10,2)
    assert chord('A7/C#').tones==(9,1,4,7)
    assert scale('D minor')[0]==(2,4,5,7,9,10,0)
    with pytest.raises(ValueError):chord('Z17')
    for k in ('Db major','F# minor','Bb minor','C major','A minor'):
        for c in progress(k,16):assert chord(c).tones

def test_reference_inference():
    model=MusicRNN()
    y=[model.step(a,b) for a,b in zip([23,0,1,18,28],['Dm','Dm','A7','Bbmaj7','Dm'])]
    ref=json.loads((ROOT/'tests/tfjs-reference.json').read_bytes())
    assert np.max(abs(np.asarray(y)-ref))<.00001
    assert pitch_chord('N.C.').sum()==1
    assert pitch_chord('Dm').sum()==5
    assert events([(0,60,1,84)],6)==[14,0,0,0,1,0]
    assert sum(v.size for v in weights().values())==1400358

@pytest.mark.parametrize('mode',['piece','counter','arrange','rewrite','harmony','append'])
def test_arrange(mode):
    p=piece();before=p.model_dump_json()
    req=Idea(project=p,action=mode,bars=2,target='a',seed=872,style='valse',start=1)
    out=arrange(req)
    assert p.model_dump_json()==before
    assert out.history[-1]['steps']>0 and out.history[-1]['action']==mode
    for tr in out.tracks:
        assert all(0<=t and 0<=pitch<=127 and d>0 and v>0 for t,pitch,d,v in tr.notes)
        assert tr.instrument in bank()
    if mode=='rewrite':
        for n in p.tracks[0].notes:
            if n[0]<3 or n[0]>=9:assert n in out.tracks[0].notes
    elif mode=='harmony':assert out.tracks==p.tracks
    elif mode=='append':assert out.bars==p.bars+2
    else:assert len(out.tracks)>1

def test_prompt_variation():
    opts=Idea(project=piece(),prompt='手风琴，F大调，120 BPM，圆舞曲',action='piece',bars=8,seed=3422)
    a=arrange(opts);b=arrange(opts)
    assert a.tracks[0].notes==b.tracks[0].notes
    assert (a.key,a.bpm,a.meter,a.tracks[0].instrument)==('F major',120,'3/4','accordion')
    assert a.tracks[0].notes!=arrange(opts.model_copy(update={'seed':3423})).tracks[0].notes
    with pytest.raises(ValueError):arrange(opts.model_copy(update={'chords':'Dm not-a-chord'}))

def test_guard_locked():
    p=piece();p.tracks[0].locked=True
    with pytest.raises(ValueError):arrange(Idea(project=p,action='rewrite',target='a'))

def test_midi_roundtrip():
    q=piece()
    q.tracks[0].auto={'pan':[(0,-.85),(5,.42)],'send':[(0,.38),(10,.45)]}
    r=import_midi(export_midi(q))
    assert r.chords==q.chords and q.key==r.key and q.meter==r.meter and q.marks==r.marks
    assert r.bars==q.bars and np.allclose(r.tempo,q.tempo,atol=.001)
    assert r.tracks[0].name==q.tracks[0].name and r.tracks[0].instrument=='OboeSusVib'
    assert np.allclose(r.tracks[0].notes,q.tracks[0].notes,atol=.0011)
    assert np.allclose(r.tracks[0].auto['pan'],q.tracks[0].auto['pan'],atol=.016)

def test_factory_recall():
    for name in FACTORY:
        score=Project.model_validate_json((PROJECTS/(name+'.nacre')).read_bytes())
        assert len(score.tracks)>=30 and score.marks and score.tempo
        for tr in score.tracks:
            info=lookup(tr.instrument).info
            assert all(info['lo']<=n[1]<=info['hi'] for n in tr.notes),tr.name
        r=import_midi(export_midi(score))
        assert sum(len(t.notes) for t in score.tracks)==sum(len(t.notes) for t in r.tracks)
        assert len(score.tempo)==len(r.tempo)

def test_plugins():
    d=plugins.probe('Dexed')
    v=plugins.probe('ArSonVerb')
    assert d['kind']=='instrument' and v['kind']=='effect' and d['parameters']>=180
    assert d['peak']>.005 and v['after150ms']>1e-5

def test_full_mixer(tmp_path):
    q=piece()
    q.tracks[0].auto={'gain':[(0,-10),(8,-1)],'cutoff':[(0,9000),(8,15000)]}
    q.tracks[0].comp=.4;q.tracks[0].high=-2;q.tracks[0].delay=.08
    q.tracks[0].inserts=[Insert(name='ArSonVerb',controls={'mix':.09})]
    q.tracks.append(Track(instrument='vst:Dexed',family='合成',name='FM',notes=[(0,50,1,80),(3,55,1,70),(6,45,1,82),(9,50,2,78)]))
    out=tmp_path/'mix'
    report=bounce(q,out,True)
    assert len(list((out/'Stems').glob('*.wav')))==3
    f=sf.info(out/(q.title+'.wav'))
    assert f.channels==2 and f.samplerate==RATE and f.subtype=='PCM_24'
    assert (out/(q.title+'.mid')).exists() and (out/(q.title+'.mp3')).stat().st_size>40000
    assert -21<report['master']['lufs']<-10 and report['master']['truePeak']<-1

def test_bounce_rejects_empty(tmp_path):
    with pytest.raises(ValueError):bounce(Project(),tmp_path/'empty')
    assert not (tmp_path/'empty').exists()

def test_cancel_is_atomic(tmp_path):
    def cancel(p,msg):
        if p>.12:raise InterruptedError('cancel')
    with pytest.raises(InterruptedError):bounce(piece(),tmp_path/'abort',progress=cancel)
    assert not (tmp_path/'abort').exists()

