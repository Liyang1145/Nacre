"""Piano Roll round trips. All app and FL files used here are temporary."""
import io,zipfile
import httpx,pytest
from engine import fl_bridge as fl
from engine.fl_edit import plan,write_editable,LANE
from engine.flp_binary import decode,serialize,NOTE,LE,find_template
from engine.project import Project,Track
from tools.qa_serve import server

def example():
    return Project(title='MIDI 互通测试',meter='4/4',bars=8,bpm=110,tempo=[(12,95.5)],marks=[(0,'起'),(16,'转')],
        tracks=[Track(id='lead',name='长笛',instrument='FluteSusNV',family='木管',
            notes=[(.25,69,.75,84),(3.75,71,1.25,64),(5.25,72,.5,76),(8,67,2,87),(15.875,69,1.75,80),(18,75,2,82)],
            auto={'gain':[(0,-12),(8,-5),(13,-7)]},pitchBends=[(.25,69,[(0,0),(.5,120),(1,0)])]),
            Track(id='other',name='大提琴',instrument='CelloEnsSusVib',notes=[(5,51,3,76),(16,50,1.25,81)])])

@pytest.fixture(autouse=True)
def receipts(tmp_path,monkeypatch):
    monkeypatch.setattr(fl,'BOOK',tmp_path/'links')
    try:find_template()
    except ValueError:pytest.skip('local factory template unavailable')

def test_native_notes(tmp_path):
    p=example();r=write_editable(p,tmp_path,1)
    raw=(tmp_path/r['file']).read_bytes()
    pp,_,meta,chs,pat,ct,names,arr,_=fl.extract(raw)
    assert pp==960 and r['audio_clips']==0 and len(pat)>len(chs)
    assert all(x[2]>x[1]for x in arr[0]) and len(arr[0])==len(pat)+1
    assert len(ct)==1 and names[next(iter(ct))]==LANE
    assert sum(len(events)for events in pat.values())==8
    assert len({v[2]for v in arr[0]})==len(arr[0])
    base,detail=fl.load_project(raw,'test')
    assert detail['editable'] and base.flSource and base.model_copy(update={'flSource':''})==p
    assert fl.save_to_original(base)==raw
    assert fl.import_project(io.BytesIO((tmp_path/'Nacre_MIDI.zip').read_bytes()),'test.zip')[0]==base
    assert all(n[3]>0 for seq in pat.values()for n in seq)
    # Change the real FLP payload directly. All snapshot notes stay untouched.
    ticks,channels,items=decode(raw)
    for i,(k,v) in enumerate(items):
        if k==224:
            rows=list(NOTE.iter_unpack(v))
            n=list(rows[0]);n[0]+=96;n[3]-=60;n[4]+=3;n[11]=110
            items[i]=(k,NOTE.pack(*n)+v[24:]);break
    new=serialize(channels,ticks,items)
    q,status=fl.load_project(new,'FL changes')
    assert q.tracks[1]==p.tracks[1] and q.tempo==p.tempo and q.marks==p.marks
    assert q.tracks[0].notes[0]==(.35,72,.6875,110)
    assert q.tracks[0].pitchBends[0][:2]==(.35,72)
    assert q.tracks[0].auto==p.tracks[0].auto
    t=q.tracks[0]
    t.notes[1]=(3.75,70,1.25,76)
    t.notes.append((2.5,65,.25,95))
    t.notes.remove((8.,67,2.,87))
    t.notes.sort()
    returned=fl.save_to_original(q)
    back,b=fl.load_project(returned,'return')
    assert back.tracks==q.tracks and back.tempo==q.tempo
    _,_,_,_,_,controller,_,_,_=fl.extract(returned)
    assert min(t for data in controller.values()for t,k,v in data if k==4)==336
    assert fl.save_to_original(back)==returned
    assert (tmp_path/r['file']).read_bytes()==raw
    assert [(k,v)for k,v in decode(returned)[2] if k not in (195,223,224)]==[(k,v)for k,v in items if k not in (195,223,224)]

def test_removed_and_added_bend(tmp_path):
    p=example();write_editable(p,tmp_path,1)
    raw=(tmp_path/'Nacre_MIDI.flp').read_bytes()
    q,_=fl.load_project(raw,'a')
    t=q.tracks[0];t.notes.pop(0);t.pitchBends=[]
    r=fl.save_to_original(q);n,_=fl.load_project(r,'b')
    assert n.tracks[0].pitchBends==[]
    assert n.tracks[0].notes==q.tracks[0].notes
    n.tracks[0].notes.append((26,64,2,75))
    with pytest.raises(ValueError):fl.save_to_original(n)

def test_portable_and_no_snapshot(tmp_path,monkeypatch):
    p=example();write_editable(p,tmp_path,2)
    monkeypatch.setattr(fl,'BOOK',tmp_path/'second')
    r,m=fl.import_project(io.BytesIO((tmp_path/'Nacre_MIDI.zip').read_bytes()),'copy.zip')
    assert m['editable'] and r.tracks==p.tracks
    monkeypatch.setattr(fl,'BOOK',tmp_path/'third')
    q,n=fl.load_project((tmp_path/'Nacre_MIDI.flp').read_bytes(),'external')
    assert not n['restored']
    assert [x.notes for x in q.tracks]==[x.notes for x in p.tracks]
    assert q.tempo==p.tempo

def test_cuts_and_maximum():
    p=example();p.tracks[0].notes=[(t*.25,71,.25,78)for t in range(16*512)]
    p.bars=512
    p.tracks=[p.tracks[0].model_copy(update={'id':'ch'+str(i)})for i in range(4)]
    slices,unit,_,_=plan(p,1)
    assert len(slices)<999 and unit>=4
    assert sum(len(n)for a,j,b,n in slices)==16*512*4
    with pytest.raises(ValueError):plan(p,-1)

def test_interactive_endpoints():
    with server()as(url,_),httpx.Client(base_url=url+'api/',timeout=80,trust_env=False)as client:
        res=client.post('fl-studio?editable=true&bars=1',json=example().model_dump(mode='json'))
        data=res.raise_for_status().content
        with zipfile.ZipFile(io.BytesIO(data))as z:
            assert 'Nacre_MIDI.flp'in z.namelist()
        res=client.post('import',files={'file':('test.zip',data)}).raise_for_status().json()
        assert res['flstudio']['editable'] and res['project']['flSource']
        res['project']['tracks'][1]['notes'][0]=[5.25,52,2.5,92]
        out=client.post('fl-original',json=res['project']).raise_for_status().content
        rd=client.post('import',files={'file':('back.flp',out)}).raise_for_status().json()
        assert rd['project']['tracks'][1]['notes'][0]==[5.25,52,2.5,92]
        assert rd['project']['tracks'][0]==res['project']['tracks'][0]

