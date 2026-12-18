"""Build v2 plugin-only editions of the checked-in piano rolls, without a DAW."""
import io
import zipfile

from engine import ROOT, fl_bridge, fl_live
from engine.flp_binary import LE, decode, serialize
from engine.project import Project
from live.bank import read_slots


def convert(raw, slots):
    """Remove the guide sampler volume gate when replacing the sampler."""
    ppq, count, events = decode(raw)
    channel = None
    volumes = {}
    for i, (kind, value) in enumerate(events):
        if kind == 64:
            channel = LE(value)
            envelope = 0
        elif kind in (65, 99, 236):
            channel = None
        elif channel is not None and kind == 218:
            if envelope == 1:
                volumes[channel] = i
            envelope += 1
    # The bundled FL20 exports share an unmodified volume envelope for short notes.
    defaults = {events[i][1] for i in volumes.values() if LE(events[i][1][4:8]) == 0}
    if len(defaults) != 1 or len(volumes) != count:
        raise ValueError('Unexpected sampler layout')
    for channel in slots:
        events[volumes[channel]] = (218, next(iter(defaults)))
    return fl_live.native(serialize(count, ppq, events), slots)


def bundle(folder, rows):
    with zipfile.ZipFile(folder / 'Nacre_MIDI.zip') as z:
        raw = z.read('Nacre_MIDI.flp')
        source = z.read('Nacre.source.nacre')
    project = Project.model_validate_json(source)
    old = folder / 'Nacre_Live.zip'
    if old.exists():
        with zipfile.ZipFile(old) as z:
            legacy = fl_live.map_slots(project, rows[:57])
            if convert(raw, legacy) != z.read('Nacre_Live.flp'):
                raise ValueError(f'Legacy conversion mismatch in {folder}')

    slots = fl_live.map_slots(project, rows)
    if len(slots) != len(project.tracks):
        raise ValueError(f'Missing Live instrument in {folder}')
    result = convert(raw, slots)
    before, after = map(fl_bridge.extract, (raw, result))
    if before[:3] != after[:3] or before[4:] != after[4:]:
        raise ValueError('Score or controller data changed')
    for i, channel in after[3].items():
        if channel.get('live_slot') != slots[i] or channel['path'] or channel['kind'] != 2:
            raise ValueError(f'Invalid Live channel {i}')
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w') as z:
        for name, data in [('Nacre_Live.flp', result), ('Nacre.source.nacre', source)]:
            z.writestr(zipfile.ZipInfo(name), data, compress_type=zipfile.ZIP_DEFLATED)
    return buf.getvalue()


def main():
    rows = read_slots()
    for file in sorted((ROOT / 'examples').glob('*/FL-Studio/Nacre_MIDI.zip')):
        dest = file.parent / 'v2' / 'Nacre_Live.zip'
        data = bundle(file.parent, rows)
        dest.parent.mkdir(exist_ok=True)
        if dest.exists():
            if dest.read_bytes() != data:
                raise FileExistsError(dest)
        else:
            with dest.open('xb') as out:
                out.write(data)
        print(dest.relative_to(ROOT), len(data))


if __name__ == '__main__':
    main()
