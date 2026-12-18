"""Rebuild bundled guide WAVs from a clean checkout, preserving FLP and source bytes."""
import io
import zipfile

from engine import ROOT
from engine.bank import lookup
from engine.fl_bridge import extract, representative
from engine.project import Project


def guides(folder):
    with zipfile.ZipFile(folder / 'Nacre_MIDI.zip') as z:
        project = Project.model_validate_json(z.read('Nacre.source.nacre'))
        channels = extract(z.read('Nacre_MIDI.flp'))[3]
    result = {}
    clock = project.clock()
    for i, track in enumerate(project.tracks):
        patch = lookup(track.instrument)
        if not getattr(patch, 'preview', False):
            raise ValueError('Use a clean checkout without recorded samples')
        stream = io.BytesIO()
        stream.name = 'preview.wav'
        root = representative(track, clock, stream, held=patch.style == 'sustain')
        if root != channels[i]['root']:
            raise ValueError(f'Root mismatch: {track.name}')
        result[channels[i]['path']] = stream.getvalue()
    return result


def refresh(file, previews):
    buffer = io.BytesIO()
    changed = 0
    with zipfile.ZipFile(file) as z, zipfile.ZipFile(buffer, 'w') as out:
        for name in z.namelist():
            data = z.read(name)
            if name.endswith('.wav'):
                changed += data != previews[name]
                data = previews[name]
            out.writestr(zipfile.ZipInfo(name), data, compress_type=zipfile.ZIP_DEFLATED)
    if changed:
        buffer.seek(0)
        with zipfile.ZipFile(buffer) as z:
            if z.testzip():
                raise ValueError(file)
        tmp = file.with_suffix('.zip.tmp')
        with tmp.open('xb') as f:
            f.write(buffer.getvalue())
        tmp.replace(file)
    print(file.relative_to(ROOT), changed)


if __name__ == '__main__':
    for folder in sorted((ROOT / 'examples').glob('*/FL-Studio')):
        previews = guides(folder)
        for file in sorted(folder.glob('Nacre_*.zip')):
            refresh(file, previews)
