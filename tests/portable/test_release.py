"""End-to-end checks for a new source checkout without optional sample libraries."""
import hashlib, json, zipfile, io
from collections import Counter
from pathlib import Path
import mido
import pytest
import soundfile as sf
from engine import ROOT, api, fl_bridge, fl_edit, project
from engine.midi import export_midi
from tools import audit_public

cases = json.loads((ROOT / 'examples' / 'archives.json').read_bytes())


def test_public_tables_and_links():
    rows = audit_public.archives()
    assert [row for row in rows if Path(row['path']).name.startswith('Nacre_')] == cases
    assert not audit_public.markdown()['errors']
    assert len(audit_public.check_tables(rows, audit_public.scores())) == 8


def test_hope_lead_includes_backing():
    def notes(name):
        midi = mido.MidiFile(ROOT / f'examples/HopeFeathers/HopeFeathers_{name}.mid', charset='utf8')
        assert midi.ticks_per_beat == 960
        result = {}
        for track in midi.tracks[1:]:
            tick = 0
            assert track.name not in result
            events = result[track.name] = []
            for msg in track:
                tick += msg.time
                if msg.type == 'note_on' and msg.velocity:
                    events.append((tick, msg.note, msg.velocity))
        return result

    lead = notes('Lead')
    assert len(lead.pop('flute')) == len(lead.pop('solo')) == 368
    assert len(lead) == 32 and sum(map(len, lead.values())) == 8551
    assert lead == notes('Backing')


def test_first_launch():
    cfg = api.start()
    assert cfg['projects'] and cfg['bank']
    for file in (ROOT/'projects').glob('*.nacre'):
        score = project.Project.model_validate_json(file.read_bytes())
        api.check_project(score)
        midi = mido.MidiFile(file=io.BytesIO(export_midi(score)))
        count = sum(1 for t in midi.tracks for m in t if m.type=='note_on' and m.velocity>0)
        assert count == sum(len(t.notes) for t in score.tracks)
    sample = api.demo(api.Audition(instrument='recital-flute', pitch=72))
    wav,rate = sf.read(io.BytesIO(sample.body))
    assert rate > 0 and abs(wav).max() > 0.0001

@pytest.mark.parametrize('case', cases, ids=[c['path'] for c in cases])
def test_editable_bundle(case, tmp_path, monkeypatch):
    file = ROOT / case['path']
    assert hashlib.sha256(file.read_bytes()).hexdigest() == case['sha256']
    monkeypatch.setattr(fl_bridge, 'BOOK', tmp_path/'receipts')
    monkeypatch.setattr(fl_edit, 'save_binding', lambda *a, **kw: None)
    with zipfile.ZipFile(file) as z:
        assert not z.testzip()
        assert len([f for f in z.namelist() if f.endswith('.wav')]) == case['WAV']
        assert len([f for f in z.namelist() if f.endswith('.flp')]) == 1
        src = project.Project.model_validate_json(z.read('Nacre.source.nacre'))
    with file.open('rb') as fp:
        restored, info = fl_bridge.import_project(fp, file.name)
    assert info['editable'] and info['restored']
    assert info['notes'] == case['notes']
    assert len(restored.tracks) == len(src.tracks) == case['tracks']
    for a,b in zip(src.tracks, restored.tracks):
        assert a.id == b.id and Counter(a.notes)==Counter(b.notes)
