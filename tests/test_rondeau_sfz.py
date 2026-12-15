"""Exercise SFZ group pitch and the real round robin in Nacre's sampler."""
from engine.bank import lookup
from engine.project import Track, Tempo
from engine.voices import voice,synth
import math
import numpy as np

LEGACY='vpo-1st-violin-SEC-staccato'
FIXED=LEGACY+'-sfz'

def test_each_region_keeps_keyboard_zone_and_recorded_take():
    old=lookup(LEGACY)
    new=lookup(FIXED)
    assert len(old.regions)==len(new.regions)==28
    for a,b in zip(old.regions,new.regions):
        assert (a.file,a.lo,a.hi,a.root,a.rotate)==(b.file,b.lo,b.hi,b.root,b.rotate)
        assert b.tune==a.tune-(100 if b.rotate==2 else 0)

def test_written_pitch_on_repeated_strings():
    clock=Tempo(91.5,[])
    for pitch in [61,64,66,68,70,73,76,78]:
        notes=[(4+j*.5,pitch,.25,72) for j in range(4)]
        def play(key):
            t=Track(name='rr',instrument=key,notes=notes,family='弦乐',performance='cantabile')
            return [voice(t,n,i,clock) for i,n in enumerate(t.notes)]
        orig=play(LEGACY);live=play(FIXED)
        assert len(set(x['k'] for x in live))==2
        for i,(a,b) in enumerate(zip(orig,live)):
            assert a['k']==b['k']
            assert abs(1200*math.log2(b['rate']/a['rate'])+(100 if i%2 else 0))<.005
            samples=synth(b)
            mag=np.abs(np.fft.rfft(samples.mean(1),48000))
            f0=440*2**((pitch-69)/12)
            delta=np.arange(-170,171,2)
            harmonics=f0*2.**(delta[:,None]/1200)*np.arange(1,7)[None,:]
            score=mag[np.rint(harmonics).astype(int)]@np.array([1,.9,.7,.5,.4,.3])
            assert abs(delta[score.argmax()])<29,(pitch,i)
