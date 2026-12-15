"""Audit actual recording selection; a fast render is insufficient to verify source mapping."""
import hashlib, json
from pathlib import Path
import numpy as np, pytest
from engine import ROOT,LIB
from engine.bank import bank,lookup
from engine.project import Track,Project,Tempo
from engine.voices import voice,synth,index
folder=ROOT/'exports/Liyue/换音版'
pytestmark=pytest.mark.skipif('ly2-dizi' not in bank() or not folder.is_dir(),reason='Optional multisample pack')
def load_score(ver):
    return Project.model_validate_json(next((folder.parent/ver).glob('*.nacre')).read_bytes())
def test_score_equivalence():
    a,b=load_score('润色版'),load_score('换音版')
    assert a.tempo==b.tempo and a.meter==b.meter and a.marks==b.marks
    for t,u in zip(a.tracks,b.tracks,strict=True):
        assert t.id==u.id and [n[:3]for n in t.notes]==[n[:3]for n in u.notes]
        assert t.pitchBends==u.pitchBends
def test_file_integrity():
    base=LIB/'liyue-takes'
    src=json.loads((base/'origin.json').read_bytes())
    extras=json.loads((base/'extensions.json').read_bytes())
    for item in extras+sum(src['patches'].values(),[]):
        sound=base/item['file']
        assert sound.resolve().is_relative_to(base.resolve())
        assert hashlib.sha256(sound.read_bytes()).hexdigest()==item['sha256']
def test_actual_performance_takes():
    p=load_score('换音版')
    c=p.clock()
    chosen={};ring=[];trill={}
    for t in p.tracks:
        if t.id[3:] not in ('v1b','pp','pp2','zh','gl','dz','high'):continue
        files=set()
        for i,(at,n,d,v)in enumerate(t.notes):
            s=voice(t,t.notes[i],i,c)
            name=index()[s['k']]
            files.add(name)
            sec=c.seconds(at)
            if t.id=='ly-v1b' and 69.71<=sec<73.38:
                assert s['root']==n
                trill.setdefault(n,set()).add(name)
            if t.id in ('ly-pp','ly-pp2','ly-gl','ly-zh','ly-dz'):
                assert abs(n-s['root'])<=1
            if t.id in ('ly-pp','ly-pp2'):
                assert c.seconds(at+d) <=s['start']+s['duration']+.030
            if t.id=='ly-dz' and n==87:
                assert not s['loop']
            if t.id=='ly-high':
                assert s['root']==n
                x=synth(s)
                assert np.max(np.abs(x))>.01 and np.isfinite(x).all()
        chosen[t.id]=len(files)
    assert chosen['ly-high']==5 and chosen['ly-pp']>30 and chosen['ly-dz']>40
    assert set(trill)=={84,86} and not trill[84]&trill[86]
