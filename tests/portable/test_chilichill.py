"""Check both MIDI time bases and the sampler pack without installing FL Studio."""
from collections import Counter
import io
import re
from zipfile import ZipFile

import mido
import pytest
import soundfile as sf

from engine import ROOT, fl_bridge
from engine.project import Project


@pytest.mark.parametrize('song,bar', [('Carlo', 0), ('Hengshan', 4)])
@pytest.mark.parametrize('layout', ['Sync', 'Grid'])
def test_note_alignment(song, bar, layout):
    folder = ROOT / 'examples' / song
    with ZipFile(folder / 'FL-Studio' / 'Nacre_MIDI.zip') as archive:
        score = Project.model_validate_json(archive.read('Nacre.source.nacre'))
    original = ROOT / 'projects' / (score.title + '.nacre')
    assert Project.model_validate_json(original.read_bytes()) == score
    midi = mido.MidiFile(str(folder / f'{song}_{layout}.mid'), charset='utf-8')
    assert midi.type == 1 and midi.ticks_per_beat == 960
    shift = bar - score.marks[0][0] if layout == 'Grid' else 0
    for part, track in zip(score.tracks, midi.tracks[1:], strict=True):
        expected = Counter()
        for beat, key, length, velocity in part.notes:
            expected[round((beat + shift) * 960), key, velocity] += 1
            expected[round((beat + shift + length) * 960), key, 0] += 1
        actual = Counter()
        tick = 0
        for event in track:
            tick += event.time
            if event.type in ('note_on', 'note_off'):
                actual[tick, event.note, event.velocity if event.type == 'note_on' else 0] += 1
        assert actual == expected, part.name


def test_pluck_bundle():
    path = ROOT / 'examples' / 'Hengshan' / 'FL-Studio' / 'Pluck.zip'
    with ZipFile(path) as archive:
        assert archive.testzip() is None
        waves = {name for name in archive.namelist() if name.endswith('.wav')}
        assert len(waves) == 16
        sfz_waves = set()
        for patch in ('Lead', 'Chime', 'Bounce'):
            text = archive.read(patch + '.sfz').decode('utf-8-sig')
            sfz_waves.update(re.findall(r'\bsample=(\S+\.wav)', text))
        assert sfz_waves == waves
        _, _, _, channels, patterns, *_ = fl_bridge.extract(archive.read('Pluck_Sampler.flp'))
        assert {c['path'] for c in channels.values()} == waves
        assert sum(map(len, patterns.values())) == 248
        for name in waves:
            with sf.SoundFile(io.BytesIO(archive.read(name))) as clip:
                assert clip.frames and clip.samplerate == 44100 and clip.channels == 2

