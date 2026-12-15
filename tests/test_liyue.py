"""Concert pitch, dampers, and asset isolation for the optional acoustic bank."""
import numpy as np
from engine.bank import lookup,bank
from engine.project import Tempo,Track
from engine.voices import voice,synth
from engine import LIB
import pytest
pytestmark=pytest.mark.skipif('ly-dizi' not in bank(),reason='Optional instruments not installed')
clock=Tempo(120,[])
def test_local_folk_files():
    for key in ('ly-pipa','ly-guzheng','ly-dizi','ly-gong'):
        patch=lookup(key)
        assert patch.regions and all(r.file.resolve().is_relative_to((LIB/'liyue').resolve())for r in patch.regions)
def test_bamboo_avoids_recorded_turn():
    for note in [77,79,81,83,84,86,88,91]:
        t=Track(name='probe',instrument='ly-dizi',family='木管',notes=[(0,note,1.5,90)],performance='cantabile')
        v=voice(t,t.notes[0],0,clock)
        assert v['offset']>.21
        y=synth(v).mean(1)[4800:24960]
        f=int(np.argmax(abs(np.fft.rfft(y*np.hanning(len(y)),48000))))
        semitone=69+12*np.log2(f/440)
        assert abs(semitone-note)<.34,(note,semitone)
def test_resonance_is_damped_on_the_same_string():
    def length(pitch):
        t=Track(name='probe',instrument='ly-guzheng',notes=[(0,67,.3,86),(.4,pitch,.29,83)],performance='cantabile')
        return voice(t,t.notes[0],0,clock)['duration']
    assert length(67)<.31 and length(69)>.5
def test_pipa_attack_and_tail():
    t=Track(name='probe',instrument='ly-pipa',notes=[(0,62,.5,90)],performance='cantabile')
    x=synth(voice(t,t.notes[0],0,clock))
    assert np.isfinite(x).all() and .014<abs(x).max()<1.2 and abs(x[-1]).max()<.001
