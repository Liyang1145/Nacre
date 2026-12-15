"""Check the installed col legno mapping and MIDI round trip."""
import hashlib,json
import numpy as np
import pytest
from engine import LIB,RATE
from engine.bank import lookup
from engine.project import Project,Track
from engine.midi import export_midi,import_midi
from engine.voices import voice,synth
COL=LIB/'sso-col-legno'
pytestmark=pytest.mark.skipif(not (COL/'mapping.json').is_file(),reason='Optional SSO library absent')

def test_selected_samples_and_repeat():
    mp=json.loads((COL/'mapping.json').read_bytes())
    patch=lookup('sso-violin-legno')
    assert len(mp['regions'])==len(patch.regions)==12
    for zone in mp['regions']:
        assert hashlib.sha256((COL/zone['filename']).read_bytes()).hexdigest()==zone['sha256']
    for pitch in range(55,67):
        r=patch.choose(pitch,52)
        assert r.lo<=pitch<=r.hi and abs(pitch-r.root)<=1
    assert patch.choose(61,50,0).file != patch.choose(61,50,1).file

def test_legno_performance_roundtrip():
    tr=Track(name='弓杆击弦',instrument='sso-violin-legno',family='弦乐',performance='cantabile',
             notes=[(j/4,p,.14,58)for j,p in enumerate((56,57,61,61,64,64))])
    score=Project(bars=3,bpm=91.5,meter='4/4',tracks=[tr])
    rebuild=import_midi(export_midi(score))
    assert rebuild.tracks[0].instrument==tr.instrument
    assert [n[1]for n in rebuild.tracks[0].notes]==[n[1]for n in tr.notes]
    for j,n in enumerate(tr.notes):
        spec=voice(tr,n,j,score.clock())
        y=synth(spec)
        assert len(y)>int(.065*RATE) and np.isfinite(y).all() and np.max(np.abs(y))<1
        assert not spec['loop'] and not spec['joined']
        f=np.abs(np.fft.rfft(y.mean(1),RATE));hz=440*2**((n[1]-69)/12)
        cents=np.arange(-150,151,2)
        weights=np.interp(hz*2**(cents[:,None]/1200)*np.arange(1,6),np.arange(len(f)),f)@np.arange(1,6)**-.52
        assert abs(cents[weights.argmax()])<27
