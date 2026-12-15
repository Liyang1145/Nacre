"""Per-note wheel data must preserve continuity and older projects."""
import numpy as np
import io, mido
from engine.project import Track,Project
from engine.voices import voice,synth
from engine.bank import bank
from engine.midi import export_midi,import_midi
def test_no_new_data_when_not_used():
 t=Track(name='a',instrument='Harp')
 assert 'pitchBends' not in t.model_dump()
def test_meend_roundtrip():
 t=Track(name='slide',instrument='spanish-classical',performance='cantabile',notes=[(1,64,1,80),(2,65,1,74)],pitchBends=[(1,64,[(0,0),(.4,290),(1,-30)])])
 p=Project(title='test',tracks=[t],tempo=[(1.25,132)])
 d=export_midi(p)
 assert import_midi(d).tracks[0].pitchBends==t.pitchBends
 ev=[m.pitch for m in mido.MidiFile(file=io.BytesIO(d),charset='utf-8').tracks[1] if m.type=='pitchwheel']
 assert max(ev)==5939 and ev[-1]==0 and min(ev)<0
 spec=voice(t,t.notes[0],0,p.clock())
 assert spec['bend'][1][1]==290 and 'bend' not in voice(t,t.notes[1],1,p.clock())
 y=synth(spec)
 assert np.isfinite(y).all() and abs(y).max()>.001
def test_raikar_sitar_if_installed():
 if 'raikar-sitar' not in bank():return
 p=bank()['raikar-sitar']
 assert len(p.regions)==26 and p.choose(59,85).root==59 and p.gm==104

