"""Offline release checks. Run python -m tools.audit_public from the checkout."""
import hashlib
import json
import re
import zipfile
from collections import Counter
from pathlib import Path
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree

from engine import ROOT, fl_bridge
from engine.flp_binary import decode
from live.bank import read_slots


def require(ok, message):
    if not ok:
        raise ValueError(message)


def measure(raw):
    ppq, version, meta, channels, patterns, cc, _, arr, _ = fl_bridge.extract(raw)
    parts, audio, _, _ = fl_bridge.arranged(ppq, meta, channels, patterns, cc, arr, [])
    notes = sum(map(len, patterns.values()))
    plugins = sum(c['kind'] == 2 for c in channels.values())
    wav = sum(c['path'].lower().endswith('.wav') for c in channels.values())
    return dict(tracks=len(channels), notes=notes, active_notes=sum(map(len, parts.values())),
                patterns=len(patterns), WAV=wav,
                Live=sum(bool(c.get('live_slot')) for c in channels.values()), ppq=ppq,
                controllers=sum(map(len, cc.values())), plugins=plugins,
                audio_channels=sum(c['kind'] == 4 for c in channels.values()),
                audio_clips=len(audio), version=version), channels


def digest(file):
    with file.open('rb') as fp:
        return hashlib.file_digest(fp, 'sha256').hexdigest()


def archives():
    rows = read_slots()
    out = []
    for path in sorted((ROOT / 'examples').rglob('*.zip')):
        with zipfile.ZipFile(path) as z:
            require(z.testzip() is None, path)
            names = z.namelist()
            require(len(names) == len(set(names)), path)
            if path.parent.name == 'Score':
                stem = path.parent.parent.name
                expected = [path.parent / f'{stem}_{suffix}' for suffix in (
                    'Performance_Score.pdf', 'Performance_Score.mscz',
                    'Performance_Score.musicxml', 'Rehearsal_Guide.pdf')]
                hashes = Counter(hashlib.sha256(z.read(n)).hexdigest() for n in names)
                require(hashes == Counter(map(digest, expected)), path)
                continue
            flps = [n for n in names if n.lower().endswith('.flp')]
            require(len(flps) == 1, path)
            raw = z.read(flps[0])
            stats, ch = measure(raw)
            require(stats.pop('active_notes') == stats['notes'], path)
            waves = {n for n in names if n.lower().endswith('.wav')}
            require({c['path'] for c in ch.values() if c['path']} == waves, path)
            require(stats['tracks'] == stats['Live'] + stats['WAV'] and
                    stats['Live'] == stats['plugins'] and len(waves) == stats['WAV']
                    and not stats['audio_clips'] and not stats['audio_channels'], path)
            if path.name.startswith('Nacre_'):
                require(set(names) == waves | {path.stem+'.flp', 'Nacre.source.nacre'}, path)
                source = json.loads(z.read('Nacre.source.nacre'))
                require(len(source['tracks']) == len(ch), path)
                for i, c in ch.items():
                    slot = c.get('live_slot')
                    if slot:
                        require(rows[slot-1]['patch'] == source['tracks'][i]['instrument'], (path, i))
                    else:
                        require(c['kind'] == 0 and c['path'] in waves, (path, i))
                if path.parent.name == 'v2':
                    require(not waves and not any(k == 196 for k, _ in decode(raw)[2]), path)
                elif path.stem == 'Nacre_MIDI':
                    require(not stats['Live'], path)
            out.append(dict(**stats, sha256=digest(path), path=path.relative_to(ROOT).as_posix()))
    return out


def scores():
    result = {}
    for folder in sorted((ROOT / 'examples').glob('*/Score')):
        metrics = {}
        for path in sorted(folder.glob('*.musicxml')):
            parts = ElementTree.parse(path).findall('part')
            counts = {len(p.findall('measure')) for p in parts}
            require(len(counts) == 1, path)
            numbers = dict(parts=len(parts), staves=sum(int(p.findtext('measure/attributes/staves', 1))
                                                       for p in parts), measures=counts.pop())
            require(not metrics or metrics == numbers, path)
            metrics = numbers
        # These exports use standalone page dictionaries (no compressed object streams).
        pages = {p.stem.split('_', 1)[1]: len(re.findall(rb'/Type\s*/Page\b', p.read_bytes()))
                 for p in folder.glob('*.pdf')}
        require(len(pages) == 3 and all(pages.values()), folder)
        result[folder.parent.name] = dict(**metrics, pages=pages)
    return result


RAW = 'https://raw.githubusercontent.com/Liyang1145/Nacre/main/'


def markdown():
    """Resolve inline Markdown links, repository raw URLs and GitHub heading slugs."""
    files = sorted(p for p in ROOT.rglob('*.md')
                   if p.relative_to(ROOT).parts[0] not in {'.venv', '.git', '_work', 'library', '.pytest_cache'})
    contents = {p: re.sub(r'^\x60{3}.*?^\x60{3}', '', p.read_text(encoding='utf8'), flags=re.M | re.S)
                for p in files}
    anchors = {}
    for path, body in contents.items():
        titles = re.findall(r'^#{1,6} +(.+)$', body, re.M)
        anchors[path] = {re.sub(r'[^\w -]', '', t.lower()).replace(' ', '-') for t in titles}
    counts = Counter()
    errors = []
    for path, body in contents.items():
        for link in re.findall(r'\[[^\]\n]*\]\(([^)\n]+)\)', body):
            base = path.parent
            if link.startswith(RAW):
                base = ROOT
                link = link[len(RAW):]
                counts['raw'] += 1
            parsed = urlsplit(link)
            if parsed.scheme or parsed.netloc:
                counts['external'] += 1
                continue
            target = (base / unquote(parsed.path)).resolve() if parsed.path else path
            counts['local'] += 1
            if not target.is_relative_to(ROOT) or not target.exists():
                errors.append((path.relative_to(ROOT).as_posix(), link))
                continue
            # Catch Windows-only matches that GitHub would treat as different files.
            node = ROOT
            for name in target.relative_to(ROOT).parts:
                if name not in {f.name for f in node.iterdir()}:
                    errors.append((path.relative_to(ROOT).as_posix(), link))
                    break
                node /= name
            if parsed.fragment:
                counts['anchors'] += 1
                if target.is_dir():
                    target /= 'README.md'
                if unquote(parsed.fragment) not in anchors.get(target, set()):
                    errors.append((path.relative_to(ROOT).as_posix(), link))
    return dict(files=len(files), **counts, errors=errors)


def check_tables(measured, score_data):
    """Cross-check each download row, including old mixed editions."""
    home = (ROOT / 'README.md').read_text(encoding='utf8')
    live = (ROOT / 'live/README.md').read_text(encoding='utf8')
    index = {r['path']: r for r in measured}
    checked = []
    for file in sorted((ROOT / 'examples').glob('*/README.md')):
        song = file.parent.name
        local = file.read_text(encoding='utf8')
        prefix = f'examples/{song}/FL-Studio/'
        guide = index[prefix+'Nacre_MIDI.zip']
        full = index[prefix+'v2/Nacre_Live.zip']
        old = index.get(prefix+'Nacre_Live.zip')
        n, notes = guide['tracks'], f"{guide['notes']:,}"
        name = re.search(rf'\[([^\]]+)\]\(examples/{song}/\)', home)[1]
        for entry in (full, old):
            if entry:
                for key in ('tracks', 'notes', 'patterns', 'controllers', 'ppq'):
                    require(guide[key] == entry[key], (song, key))
        require(f'/{song}/FL-Studio/v2/Nacre_Live.zip) | {n} | {notes} |' in home, song)
        require(f'{n} 个音符通道，{notes} 个音符' in local, song)
        require(f'{n} 个 Nacre Live 插件通道、0 个 WAV 通道' in local, song)
        require(f'0 个插件通道、{n} 个单音占位 WAV' in local, song)
        mixed = '未发布'
        if old:
            count, waves = old['Live'], old['WAV']
            mixed = f'{count} + {waves}'
            require(f'/{song}/FL-Studio/Nacre_Live.zip) | {count} | {waves} |' in home, song)
            require(f'{count} 个插件通道、{waves} 个单音占位 WAV 通道' in local, song)
        require(f'| {name} | {n} | {notes} | {mixed} |' in live, song)
        if song in score_data:
            info = score_data[song]
            parts, pages = info['parts'], info['pages']
            require(f"{parts} 个声部、{info['staves']} 行初始谱表、{info['measures']} 小节" in local, song)
            for kind in ('Full_Score', 'Performance_Score'):
                require(f"[{pages[kind]} 页](Score/{song}_{kind}.pdf)" in local, song)
            require(f"| {parts} | {pages['Performance_Score']} | [演奏版](examples/{song}/" in home, song)
        if prefix+'Pluck.zip' in index:
            item = index[prefix+'Pluck.zip']
            require(f"{item['tracks']} 个 Sampler 通道、{item['notes']} 个音符、{item['Live']} 个 Live 插件" in local, song)
        checked.append(song)
    return checked


def main():
    measured = archives()
    manifest = json.loads((ROOT / 'examples/archives.json').read_bytes())
    require(manifest == [r for r in measured if Path(r['path']).name.startswith('Nacre_')],
            'examples/archives.json is stale')
    links = markdown()
    score_data = scores()
    tables = check_tables(measured, score_data)
    print(json.dumps(dict(flp=measured, scores=score_data, markdown=links, tables=tables),
                     ensure_ascii=False, indent=2))
    require(not links['errors'], 'Broken documentation links')


if __name__ == '__main__':
    main()
