"""Pick timing and sample provenance for the G-Town mandolin."""
import hashlib
import json
from pathlib import Path
import numpy as np
import pytest
from engine import LIB, RATE
from engine.bank import lookup
from engine.project import Track, Tempo
from engine.voices import voice, synth

FOLDER = LIB/'gtown-mandolin'
pytestmark = pytest.mark.skipif(not (FOLDER/'Mandolin.sfz').exists(), reason='Optional G-Town library absent')


def test_gtown_regions():
    patch = lookup('gtown-mandolin')
    assert patch.style=='pluck' and patch.family=='弦乐'
    assert len(patch.regions)==28
    assert len({r.file for r in patch.regions})==14
    files=json.loads((FOLDER/'sources.json').read_bytes())['files']
    for item in files:
        assert hashlib.sha256((FOLDER/item['file']).read_bytes()).hexdigest()==item['sha256']
    for n in range(55,94):
        for v in (1,60,109,110,127):
            r=patch.choose(n,v)
            assert r.v0<=v<=r.v1 and r.lo<=n<=r.hi and abs(n-r.root)<=1


def test_gtown_course_release_and_pitch():
    clock=Tempo(91.5,[])
    for n in (61,64,66,68,69,70,72,74,75,78,80,81,84,85):
        tr=Track(name='mando',family='弦乐',instrument='gtown-mandolin',performance='cantabile',
                 notes=[(0,n,.14,58),(.25,n,.14,64)])
        a=voice(tr,tr.notes[0],0,clock)
        assert not a['loop'] and a['start']+a['duration']<=clock.seconds(.25)+.018
        y=synth(a)
        assert len(y)>RATE*.12 and np.isfinite(y).all()
        assert abs(y[:960]).max()>.005 and abs(y[-4:]).max()<.003
        mag=np.sqrt((np.abs(np.fft.rfft(y*np.hanning(len(y))[:,None],RATE,axis=0))**2).mean(1))
        delta=np.arange(-140,141,2)
        hz=440*2**((n-69)/12+delta[:,None]/1200)*np.arange(1,6)
        values=mag[np.rint(hz).astype(int)]@np.arange(1,6,dtype=float)**-.65
        assert abs(delta[values.argmax()])<=33,(n,delta[values.argmax()])
