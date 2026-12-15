"""Exercise both native directions without opening a desktop window."""
import io,struct,zipfile,time
import httpx,pytest,numpy as np,soundfile as sf
from engine import fl_bridge as fl
from engine.flp_binary import NOTE,decode,serialize,find_template,build,make_clip,pack_note,enc
from engine.project import Project,Track
from tools.qa_serve import server

def fixture():
    return Project(title='测试回转',meter='4/4',bars=3,bpm=120,tempo=[(4,96)],marks=[(0,'前'),(4,'后')],
        tracks=[Track(name='木管',instrument='FluteSusNV',family='木管',gain=-9,pan=.3,
                 notes=[(.125,69,.75,84),(2.25,68,1.5,73)],pitchBends=[(.125,69,[(0,0),(.25,121),(1,0)])],
                 auto={'gain':[(0,-12),(1.5,-6),(4,-7.5)]}),
                Track(name='低弦',instrument='CelloEnsSusVib',notes=[(4.5,50,1.25,82),(9,52,.25,92)])])

@pytest.fixture(autouse=True)
def setup(tmp_path,monkeypatch):
    monkeypatch.setattr(fl,'BOOK',tmp_path/'book')
    try:find_template()
    except ValueError:pytest.skip('FL Studio factory template not installed')

def test_native_archive_roundtrip(tmp_path):
    p=fixture();folder=tmp_path/'score'
    fl.write_score(p,folder)
    raw=(folder/'Nacre_Notes.flp').read_bytes()
    assert fl.load_project(raw,'new')[0]==p
    with (folder/'Nacre_Notes.zip').open('rb')as inp:
        assert fl.import_project(inp,'z.zip')[0]==p
    pp,nch,ev=decode(raw)
    assert raw==serialize(nch,pp,ev)
    assert sum(e==224 for e,v in ev)==2
    # Simulate FL editing the actual note bytes independently of the receipt.
    index=next(i for i,(k,v) in enumerate(ev) if k==224)
    buf=bytearray(ev[index][1]);struct.pack_into('<H',buf,12,73);buf[21]=88
    ev[index]=(224,bytes(buf))
    changed=fl.load_project(serialize(nch,pp,ev),'changed')[0]
    assert changed.tracks[0].notes[0]==(.125,73,.75,88)
    assert changed.tracks[0].pitchBends==[]
    assert changed.tracks[1].notes==p.tracks[1].notes
    assert changed.tracks[0].auto==p.tracks[0].auto

def external(repeated=False):
    channel=dict(name='Piano',color='#649776',root=60)
    pat=dict(**channel,notes=pack_note(480,0,960,64,89))
    clips=[make_clip(960,1,3840,0)]
    if repeated:clips.append(make_clip(4800,1,3840,0))
    return build('external',100,'4/4',[channel],[pat],clips)

def test_external_preserve():
    raw=external()
    p,r=fl.load_project(raw,'test')
    assert not r['restored'] and p.tracks[0].notes==[(1.5,64,1,89)]
    assert fl.save_to_original(p)==raw
    p.tracks[0].notes[0]=(1.5,66,1,89)
    changed=fl.save_to_original(p)
    assert sum(a!=b for a,b in zip(raw,changed))==1
    assert fl.load_project(changed,'test')[0].tracks[0].notes[0][1]==66
    p.tracks[0].notes.append((3.,71,.5,105))
    assert len(fl.load_project(fl.save_to_original(p),'test')[0].tracks[0].notes)==2

def test_repetition_and_crop():
    p,_=fl.load_project(external(True),'test')
    assert p.tracks[0].notes[1][0]==5.5
    p.tracks[0].notes[0]=(1.5,60,1,89)
    with pytest.raises(ValueError):fl.save_to_original(p)
    p.tracks[0].notes[1]=(5.5,60,1,89)
    assert fl.load_project(fl.save_to_original(p),'test')[0].tracks[0].notes==p.tracks[0].notes
    ch=dict(name='Strings',color='#40859f')
    pat=dict(**ch,notes=pack_note(480,0,960,64,89))
    raw=build('crop',95,'4/4',[ch],[pat],[make_clip(5760,1,240,0,offset=960)])
    assert fl.load_project(raw,'crop')[0].tracks[0].notes==[(6.,64,.25,89)]

def test_errors():
    for data in [b'bad',external()[:-4],b'FLhd'+b'x'*64]:
        with pytest.raises(ValueError):decode(data)
    with pytest.raises(ValueError):fl.import_project(io.BytesIO(b'notzip'),'q.zip')
    q=fixture()
    with pytest.raises(ValueError):fl.save_to_original(q)

def test_exchange_endpoints():
    with server()as(url,tmp),httpx.Client(base_url=url+'api/',timeout=70,trust_env=False)as cli:
        p=fixture().model_dump(mode='json')
        z=cli.post('fl-studio',json=p).raise_for_status().content
        r=cli.post('import',files={'file':('test.zip',z)}).raise_for_status().json()
        assert r['project']==p
        src=external()
        r=cli.post('import',files={'file':('demo.flp',src)}).raise_for_status().json()
        assert cli.post('fl-original',json=r['project']).raise_for_status().content==src
        r=cli.post('render',json={'project':p,'stems':False,'mp3':False,'flstudio':True}).raise_for_status().json()
        for _ in range(240):
            time.sleep(.2)
            status=cli.get('job/'+r['id']).raise_for_status().json()
            if status['status']!='active':break
        assert status['status']=='done',status
        folder=tmp/'exports'/status['name']
        assert (folder/'FL Studio/Notes/Nacre_Notes.flp').is_file()
        assert (folder/'FL Studio/Stems/Nacre_Stems.flp').is_file()
        assert not (folder/'Stems').exists()
        z=(folder/'Nacre_Stems.zip').read_bytes()
        waves=cli.post('import',files={'file':('stems.zip',z)}).raise_for_status().json()['project']
        assert len(waves['tracks'])==3 and all(t['family']=='音频' for t in waves['tracks'])

