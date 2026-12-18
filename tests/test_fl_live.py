"""Nacre Live checks use a temporary receipt folder and our local bank."""
from pathlib import Path
import io
import numpy as np
import pytest
import httpx
from engine import fl_live as live,fl_bridge as fl
from engine.fl_edit import write_editable
from engine.flp_binary import decode,serialize,LE
from engine.project import Project,Track
from tools.qa_serve import server

@pytest.fixture(autouse=True)
def isolated(tmp_path,monkeypatch):
    if not live.available():pytest.skip('local VST3 bank is not installed')
    monkeypatch.setattr(fl,'BOOK',tmp_path/'book')

def mini():
    return Project(title='Nacre Live 测试',bars=4,bpm=86,meter='4/4',tempo=[(8,103)],
        tracks=[Track(id='su-sitar',name='西塔尔琴',instrument='raikar-meend',notes=[(1,69,.5,87),(3,71,.45,99)],
                      pitchBends=[(1,69,[(0,0),(.5,180),(1,0)])]),
                Track(id='su-vn',name='第一提琴',instrument='ViolinEnsSusVib',notes=[(0,63,1,89),(9,71,.6,78)])])

def test_state_parsing():
    for n in range(1,len(live.catalog())+1):
        data=live.wrap(live.patch(n))
        assert live.read_slot(data)==n
        assert live.read_slot(live.change_slot(data,34))==34
        assert live.read_slot(data.replace(live.CID.bytes_le,bytes(16)))==0
        assert live.read_slot(data[:-1])==0
    assert live.read_slot(live.wrap())==0
    assert live.read_slot(bytes(110))==0
    assert live.read_slot(live.wrap(live.patch(23)).replace(b'NCL1',b'xxxx'))==0

def test_connected_changes(tmp_path):
    p=mini()
    rep=write_editable(p,tmp_path,live=True)
    assert rep['live_instances']==2 and rep['guide_samples']==0
    raw=(tmp_path/'Nacre_Live.flp').read_bytes()
    pp,n,events=decode(raw)
    q,status=fl.load_project(raw,'native')
    assert q.tracks==p.tracks and status['live_instances']==2
    assert fl.save_to_original(q)==raw
    # The plugin can change while the project receipt stays untouched.
    i=next(i for i,(k,v)in enumerate(events)if k==213)
    events[i]=(213,live.change_slot(events[i][1],57))
    edit=serialize(n,pp,events)
    changed,detail=fl.load_project(edit,'edit')
    assert changed.tracks[0].instrument=='fcerim-saz'
    assert changed.tracks[0].notes==p.tracks[0].notes
    assert changed.tracks[1]==p.tracks[1]
    assert fl.save_to_original(changed)==edit
    changed.tracks[0].instrument='raikar-meend'
    changed.tracks[1].notes[1]=(9.125,72,.5,88)
    out=fl.save_to_original(changed)
    info=fl.extract(out)
    assert [ch['live_slot']for ch in info[3].values()]==[20,23]
    r,metadata=fl.load_project(out,'back')
    assert r.tracks==changed.tracks and metadata['live_instances']==2
    assert [(k,v)for k,v in decode(out)[2]if k not in (213,224)]==[(k,v)for k,v in events if k not in (213,224)]
    changed.tracks[0].instrument='ocean'
    with pytest.raises(ValueError):fl.save_to_original(changed)

def test_mixed_project(tmp_path):
    p=mini();p.tracks[1].instrument='ocean'
    rep=write_editable(p,tmp_path,live=True)
    assert rep['live_instances']==1 and rep['guide_samples']==1 and rep['warnings']
    q,info=fl.import_project(io.BytesIO((tmp_path/'Nacre_Live.zip').read_bytes()),'portable.zip')
    assert q.tracks==p.tracks and info['live_instances']==1

def test_live_endpoint():
    with server()as(url,_),httpx.Client(base_url=url+'api/',timeout=65,trust_env=False)as client:
        assert 'raikar-meend' in client.get('projects').raise_for_status().json()['live']
        r=client.post('fl-studio?live=true&bars=4',json=mini().model_dump(mode='json')).raise_for_status()
        data=client.post('import',files={'file':('Nacre_Live.zip',r.content)}).raise_for_status().json()
        assert data['flstudio']['live_instances']==2
        data['project']['tracks'][0]['instrument']='recital-flute'
        raw=client.post('fl-original',json=data['project']).raise_for_status().content
        assert fl.extract(raw)[3][0]['live_slot']==4
        assert fl.load_project(raw,'return')[0].tracks[0].instrument=='recital-flute'

def test_vst3_instrument():
    import pedalboard as pb
    v=pb.load_plugin(str(live.BINARY))
    assert v.is_instrument
    steps=len(live.catalog())-1
    v.parameters['part'].raw_value=3/steps
    initial=v.raw_state
    v.parameters['part'].raw_value=19/steps;assert str(v.part).startswith('20 ')
    v.raw_state=initial;assert str(v.part).startswith('04 ')
    def play(events,seconds=1.9,fs=48000):
        x=v(events,duration=seconds,sample_rate=fs,num_channels=2,buffer_size=256,reset=True)
        assert np.isfinite(x).all() and np.max(abs(x))<1
        return x
    pair=[([144,69,96],.055),([128,69,0],.415)]
    y=play(pair);s=play([([176,64,127],.01),*pair,([176,64,0],1.37)])
    assert not np.any(y[:,:2500]) and np.max(abs(y))>.01 and np.max(abs(y[:,39000:]))<1e-6
    assert np.max(abs(s[:,40000:60000]))>.01 and np.max(abs(s[:,-3000:]))<1e-6
    long=play([([144,69,100],.01),([128,69,0],4.92)],5.5,44100)
    assert np.max(abs(long[:,190000:200000]))>.01
    for rate in (44100,48000,96000):
        x=play([([144,69,93],.01),([144,72,85],.18),([128,69,0],.44),([128,72,0],.71)],1.4,rate)
        assert np.max(abs(x[:,:rate]))>.01 and not np.any(x[:,-2400:])
    for row in live.catalog():
        if row['patch'] not in {'holm-c5','steinway','steinway-dry'}:continue
        v.parameters['part'].raw_value=(row['slot']-1)/steps
        short=play(pair)
        held=play([([176,64,127],.01),*pair,([176,64,0],1.37)])
        assert np.max(abs(short[:,39000:]))<1e-6
        assert np.max(abs(held[:,40000:60000]))>.0001

