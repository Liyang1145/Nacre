"""Offline interchange tests. No application, vendor template or plug-in required."""
from types import SimpleNamespace
import io
import zipfile

import pytest

from engine import fl_bridge as fl, fl_edit, flp_binary as binary, midi
from engine.project import Project, Track


@pytest.fixture
def offline(tmp_path, monkeypatch):
    for key in ('NACRE_FL_TEMPLATE', 'NACRE_FL_HOME', 'ProgramW6432', 'ProgramFiles', 'ProgramFiles(x86)'):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setattr(fl, 'BOOK', tmp_path / 'receipts')
    patch = SimpleNamespace(style='short', gm=0, family='键盘', name='Piano')
    monkeypatch.setattr(fl, 'bank', lambda: {'steinway': patch})
    monkeypatch.setattr(midi, 'bank', fl.bank)
    monkeypatch.setattr(fl_edit, 'lookup', lambda key: patch)
    monkeypatch.setattr(fl, 'lookup', fl_edit.lookup)
    monkeypatch.setattr(fl, 'representative', lambda *args, **kwargs: None)
    return Project(title='Offline', meter='4/4', bpm=120, bars=2, tracks=[
        Track(name='Piano', instrument='steinway', family='键盘', notes=[(.5, 64, 1, 80)])])


def synthetic_events():
    # Minimal artificial records for the Python codec only.
    return [(199, b'20.0\0'), (17, 4), (18, 4), (156, 120000), (194, b''), (195, b''),
            (64, 0), (21, 0), (203, b''), (128, 0), (219, bytes(8)), (143, 0),
            (99, 0), (233, b'')]


def test_no_template(offline, tmp_path):
    assert midi.import_midi(midi.export_midi(offline)).tracks[0].notes == offline.tracks[0].notes
    for writer in (fl.write_score, fl_edit.write_editable):
        with pytest.raises(ValueError, match='NACRE_FL_TEMPLATE'):
            writer(offline, tmp_path / 'out')
    assert not (tmp_path / 'out').exists()


def test_precedence_and_invalid_template(offline, tmp_path, monkeypatch):
    root = tmp_path / 'Image-Line' / 'FL Studio 20'
    path = root / 'Data/System/Empty.flp'
    path.parent.mkdir(parents=True)
    path.write_bytes(binary.serialize(1, 96, synthetic_events()))
    monkeypatch.setenv('ProgramFiles', str(tmp_path))
    assert binary.find_template() == path
    monkeypatch.setenv('NACRE_FL_HOME', str(root))
    monkeypatch.delenv('ProgramFiles')
    assert binary.find_template() == path
    bad = tmp_path / 'bad.flp'
    monkeypatch.setenv('NACRE_FL_TEMPLATE', str(bad))
    with pytest.raises(ValueError, match='NACRE_FL_TEMPLATE'):
        binary.find_template()
    for events in (synthetic_events()[:-2], synthetic_events() + [(224, bytes(24))]):
        bad.write_bytes(binary.serialize(1, 96, events))
        with pytest.raises(ValueError):
            fl.write_score(offline, tmp_path / 'out')
    assert not (tmp_path / 'out').exists()


def test_portable_zip_and_original(offline, tmp_path, monkeypatch):
    path = tmp_path / '空白.flp'
    path.write_bytes(binary.serialize(1, 96, synthetic_events()))
    fl.write_score(offline, tmp_path, template=str(path))
    monkeypatch.setenv('NACRE_FL_TEMPLATE', str(path))
    fl_edit.write_editable(offline, tmp_path)
    path.unlink()
    monkeypatch.delenv('NACRE_FL_TEMPLATE')
    monkeypatch.setattr(fl, 'BOOK', tmp_path / 'fresh')
    for name in ('Nacre_Notes', 'Nacre_MIDI'):
        data = (tmp_path / (name + '.zip')).read_bytes()
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            assert set(archive.namelist()) == {name + '.flp', 'Nacre.source.nacre'}
        score, report = fl.import_project(io.BytesIO(data), 'portable.zip')
        assert report['restored'] and score.tracks == offline.tracks
    assert report['editable']
    score.tracks[0].notes[0] = (.5, 67, 1, 80)
    raw = fl.save_to_original(score)
    result, _ = fl.import_project(io.BytesIO(raw), 'return.flp')
    assert result.tracks[0].notes == score.tracks[0].notes
