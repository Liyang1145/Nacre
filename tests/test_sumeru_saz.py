"""Release tests for sampled B3 courses and preservation of prior short strokes."""
import numpy as np
from engine.project import Track,Project
from engine.bank import bank,lookup
from engine.voices import voice,synth

def test_legacy_omits_short_take_pins():
    t=Track(name='P',instrument='ViolaEnsSpic')
    assert 'roundRobinTakes' not in t.model_dump()

def test_pin_survives_removal():
    t=Track(name='P',instrument='ViolinEnsSpic',performance='cantabile',
            notes=[(1,67,.186,70),(3,67,.186,70)])
    c=Project().clock()
    orig=voice(t,t.notes[1],1,c)
    altered=Track(name=t.name,instrument=t.instrument,performance=t.performance,notes=t.notes[1:])
    assert voice(altered,altered.notes[0],0,c)['k']!=orig['k']
    altered.roundRobinTakes=[(3,67,1)]
    altered=Track.model_validate_json(altered.model_dump_json())
    assert voice(altered,altered.notes[0],0,c)==orig

def test_recorded_courses_pitch_and_duration():
    if 'fcerim-saz' not in bank():return
    assert len(lookup('fcerim-saz').regions)==18
    t=Track(name='B3',instrument='fcerim-saz',performance='cantabile',
            notes=[(1,59,.32,80),(1.5,59,.34,84)])
    c=Project(bpm=146).clock()
    specs=[voice(t,n,i,c)for i,n in enumerate(t.notes)]
    assert specs[0]['k']!=specs[1]['k']
    assert specs[0]['start']+specs[0]['duration']<=c.seconds(1.5)+.029
    for spec in specs:
        x=synth(spec).mean(1)
        spectrum=abs(np.fft.rfft(x*np.hanning(len(x)),48000))
        assert abs(int(spectrum.argmax())-247)<4 and np.isfinite(x).all()

