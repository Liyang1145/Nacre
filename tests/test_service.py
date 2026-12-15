"""Exercise the app's real loopback endpoints in disposable save and export directories."""
from engine.project import Project,Track,Insert
from engine import RATE
from engine.api import FACTORY
from engine.voices import wav_bytes
from tools.qa_serve import server
from pathlib import Path
import httpx,pytest,io,time,json
import soundfile as sf
import numpy as np

@pytest.fixture(scope='module')
def session():
    with server() as (url,tmp),httpx.Client(base_url=url+'api/',timeout=50,trust_env=False) as c:
        yield c,tmp

def demo():
    return Project(title='临时验证',bars=2,tracks=[Track(name='主题',instrument='FluteExpVib',family='木管',
        notes=[(0,67,.3,78),(.5,72,.5,81),(1,76,1,72),(3,69,2,68)])]).model_dump(mode='json')

def test_start(session):
    c,root=session
    data=c.get('start').raise_for_status().json()
    assert len(data['bank'])>=207 and data['samples']>=6848
    assert data['default']==FACTORY[0]
    assert c.get('ping').json()['app']=='Nacre'
    assert c.post('save',json=demo(),headers={'Origin':'https://example.org'}).status_code==403
    assert c.get('file',params=dict(folder='..',file='Nacre.exe')).status_code==404

def test_non_destructive_save(session):
    c,root=session
    q=demo();q['title']=FACTORY[0]
    name=FACTORY[0]+'.nacre'
    source=(root/'projects'/name).read_bytes()
    r=c.post('save',json=q).raise_for_status().json()
    assert r['name']!=FACTORY[0] and (root/'projects'/name).read_bytes()==source
    assert c.post('save?autosave=true',json=q).raise_for_status().json()['saved']
    assert c.get('project?recovery=true').raise_for_status().json()==q
    assert c.post('save',json={'bars':-1}).status_code==422

def test_plan(session):
    c,_=session
    q=demo()
    opts=c.post('plan',json=q).raise_for_status().json()
    events=opts['tracks'][q['tracks'][0]['id']]
    assert len(events)==4 and events[0]['start']==0
    x,s=sf.read(io.BytesIO(c.get('sample/'+events[0]['k']).raise_for_status().content))
    assert s==32000 and abs(x).max()>.001
    assert c.get('sample/unknown').status_code==404
    q['tracks'][0]['instrument']='missing'
    assert c.post('plan',json=q).status_code==422

def test_audio(session):
    c,root=session
    g=(np.sin(np.arange(22050)*440*2*np.pi/22050)*.35).astype('f')
    data=wav_bytes(g,22050)
    r=c.post('import',files={'file':('Test.wav',data)}).raise_for_status().json()
    assert r['seconds']==pytest.approx(1,abs=.001)
    key=r['instrument'].split(':')[1]
    y,s=sf.read(io.BytesIO(c.get('media/'+key).raise_for_status().content))
    assert s==RATE and y.shape==(48000,2)
    assert len(c.get('wave/'+key).json())>=200
    assert c.post('import',files={'file':('Test.wav',data)}).json()['instrument']==r['instrument']
    assert c.post('import',files={'file':('Invalid.mid',b'bad')}).status_code==422

def test_live_plugins(session):
    c,_=session
    room=c.get('room').raise_for_status().content
    assert np.max(abs(sf.read(io.BytesIO(room))[0]))>1e-4
    d=c.get('plugin?name=Dexed').raise_for_status().json()
    assert d['instrument'] and len(d['parameters'])==184
    for cutoff in [.82,.22]:
        q=demo();q['tracks'][0].update(instrument='vst:Dexed',controls={'cutoff':cutoff},
             inserts=[dict(name='ArSonVerb',controls={'mix':.18})])
        data=c.post('freeze',json=q).raise_for_status().content
        arr=sf.read(io.BytesIO(data))[0]
        assert abs(arr).max()>1e-4
        if cutoff==.82:first=arr
        else:assert np.max(abs(first-arr))>.0001

def test_ai_and_midi(session):
    c,_=session
    q=demo();q=c.post('arrange',json=dict(project=q,action='piece',bars=4,prompt='水城手风琴，C小调，3/4')).raise_for_status().json()
    assert q['history'][-1]['steps']>10 and q['key']=='C minor'
    data=c.post('midi',json=q).raise_for_status().content
    assert data[:4]==b'MThd'
    p=c.post('import',files={'file':('曲.mid',data)}).raise_for_status().json()['project']
    assert len(p['tracks'])==len(q['tracks'])
    assert c.post('arrange',json={'project':q,'action':'piece','chords':'X3'}).status_code==422

def wait_result(c,j):
    deadline=time.monotonic()+60
    while time.monotonic()<deadline:
        r=c.get('job/'+j).raise_for_status().json()
        if r['status']!='active':return r
        time.sleep(.18)
    pytest.fail('render timeout')

def test_background_render(session):
    c,root=session
    q=demo()
    q['tracks'][0]['instrument']='vst:Dexed'
    req=dict(project=q,mp3=True,stems=True)
    j=c.post('render',json=req).raise_for_status().json()['id']
    assert c.post('render',json=req).status_code==409
    r=wait_result(c,j)
    assert r['status']=='done',r
    assert (root/'exports'/r['name']/'Stems'/'00 ArSonVerb.wav').is_file()
    assert r['master']['truePeak']<-1.0
    audio=c.get('file',params=dict(folder=r['name'],file='临时验证.wav')).raise_for_status().content
    assert abs(sf.read(io.BytesIO(audio))[0]).max()>.01

def test_cancel_render(session):
    c,root=session
    q=demo();q['bars']=120;q['title']='停止验证'
    q['tracks'][0]['notes']=[[i*.33,61+(i%12),.3,86] for i in range(980)]
    j=c.post('render',json={'project':q}).raise_for_status().json()['id']
    c.post('cancel/'+j).raise_for_status()
    result=wait_result(c,j)
    assert result['status']=='cancelled',result
    assert not list((root/'exports').glob('停止验证*'))

