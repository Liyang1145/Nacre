import json
import socket
from pathlib import Path

from engine import bank, concert, fl_live
from live.bank import read_slots
from tools import check_soundbanks as checker


def put(root, name, data=b'x'):
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return path


def test_clean_clone_is_offline(tmp_path, capsys, monkeypatch):
    def offline(*args, **kwargs):
        raise AssertionError('no network allowed')

    monkeypatch.setattr(socket, 'socket', offline)
    assert checker.main([], root=tmp_path) == 0
    text = capsys.readouterr().out
    assert 'Nacre Live.vst3' in text and 'live/README.md' in text
    assert 'VSCO-2-CE' in text and 'Dexed.vst3' in text and 'ArSonVerb' in text
    assert 'KSHMR' not in text
    assert checker.main(['--all', '--strict'], root=tmp_path) == 1
    assert 'KSHMR' in capsys.readouterr().out
    assert not list(tmp_path.iterdir())


def test_partial_library_and_vst_bundle(tmp_path):
    def missing():
        return {item['name'] for item, files, _ in checker.check(tmp_path) if files}

    put(tmp_path, 'library/vsco/ViolinEnsSusVib.sfz')
    put(tmp_path, 'library/plugins/Dexed.vst3/Contents/x86-win/Dexed.vst3')
    dll = put(tmp_path, 'library/plugins/Dexed.vst3/Contents/x86_64-win/Dexed.vst3', b'')
    assert {'VSCO 2 Community Edition', 'Dexed'} <= missing()
    dll.write_bytes(b'nonempty')
    put(tmp_path, 'library/vsco/Strings/violin.wav')
    assert not {'VSCO 2 Community Edition', 'Dexed'} & missing()


def test_live_manifest_and_preview(tmp_path):
    path = put(tmp_path, 'live/bin/bank.json', b'wrong')
    assert checker.live_problems(tmp_path)
    put(tmp_path, 'live/bin/NacreLive.ncb', b'123')
    slots = [dict(row, preview=False) for row in read_slots()]
    data = dict(version=1, slots=slots, bytes=3)
    path.write_text(json.dumps(data))
    assert not checker.live_problems(tmp_path)
    slots[0]['preview'] = True
    path.write_text(json.dumps(data))
    assert slots[0]['patch'] in checker.live_problems(tmp_path)[0]
    data['slots'] = slots[:57]
    path.write_text(json.dumps(data))
    assert checker.live_problems(tmp_path)


def test_sources_in_guide():
    guide = (checker.ROOT / checker.GUIDE).read_text(encoding='utf8')
    items = checker.resources()
    assert len({item['name'] for item in items}) == len(items)
    for item in items:
        assert f"[{item['name']}]({item['source']})" in guide
        for path in item['files']:
            assert path.startswith(('library/', 'live/bin/')) and '..' not in Path(path).parts


def test_old_and_new_plugin_states():
    rows = read_slots()
    assert len(rows) == 144 and rows[56]['patch'] == 'fcerim-saz'
    for row in rows:
        i = row['slot']
        data = fl_live.wrap(fl_live.patch(i))
        assert fl_live.read_slot(data) == i
        target = 145-i
        assert fl_live.read_slot(fl_live.change_slot(data, target)) == target
        assert fl_live.read_slot(data[:-1]) == 0


def test_vpo_timpani_without_folkmusic(tmp_path, monkeypatch):
    monkeypatch.setattr(concert, 'LIB', tmp_path)
    monkeypatch.setattr(concert, 'T', tmp_path / 'liyue-takes')
    put(tmp_path, 'vpo/Virtual-Playing-Orchestra3/Percussion/timpani-hit.sfz')
    monkeypatch.setattr(concert, 'sfz', lambda *a, **kw: [bank.Region(tmp_path/'hit.wav', 48, 48, 48)])
    monkeypatch.setattr(bank, 'mapped', lambda: [])
    assert [p.id for p in concert.instruments()] == ['ly2-timp-hit']
