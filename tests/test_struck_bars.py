"""Opening repeated notes keep their pitch and separate sample attacks."""
import numpy as np
import pytest
from engine import LIB, RATE
from engine.bank import lookup
from engine.midi import export_midi, import_midi
from engine.project import Project, Track
from engine.voices import voice, synth

@pytest.mark.parametrize('family',['clear','felt'])
def test_bar_repeats(family):
    name='nacre-bar-'+family
    if not (LIB/'nacre-bar'/f'{family}-0.flac').is_file():
        pytest.skip('Optional struck bar library absent')
    patch=lookup(name)
    assert len({patch.choose(73,63,x).file for x in range(3)})==3
    t=Track(name='钢片短击',instrument=name,notes=[(x,73,.086,63)for x in (1.820,2.013,2.317,2.654,2.990,3.159,3.482)])
    p=Project(bars=3,bpm=60,meter='4/4',tracks=[t])
    t2=import_midi(export_midi(p)).tracks[0]
    assert t2.instrument==name and [n[1]for n in t2.notes]==[73]*7
    for j,n in enumerate(t.notes):
        y=synth(voice(t,n,j,p.clock()))
        assert 0 < abs(y).max() < 1 and np.isfinite(y).all()
        spec=abs(np.fft.rfft(y.mean(1),n=RATE))
        assert 540<=np.argmax(spec)<=573
