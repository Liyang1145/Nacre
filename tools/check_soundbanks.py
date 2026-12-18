"""Report local sample and VST3 markers without loading binaries or using the network."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
CATALOG = Path(__file__).with_name('soundbanks.json')
GUIDE = 'docs/Soundbanks-and-Plugins.md'


def resources():
    return json.loads(CATALOG.read_bytes())


def present(root, pattern):
    """A bundle directory named X.vst3 alone is not a playable module."""
    base = (root / ('live/bin' if pattern.startswith('live/bin/') else 'library')).resolve()
    try:
        return any('x86-win' not in path.parts and path.is_file()
                   and path.resolve().is_relative_to(base) and path.stat().st_size > 0
                   for path in root.glob(pattern))
    except OSError:
        return False


def live_problems(root):
    manifest = root / 'live/bin/bank.json'
    if not manifest.is_file():
        return []
    try:
        data = json.loads(manifest.read_bytes())
        rows = data['slots']
        if data['version'] != 1 or len(rows) != 144:
            return ['需要 v2 的 144 槽位清单']
        preview = [r['patch'] for r in rows if r['preview']]
        problems = []
        if preview:
            problems.append(f'{len(preview)} 个槽位仅合成预览，补库后重新建库 → ' + ', '.join(preview))
        bank = manifest.with_name('NacreLive.ncb')
        if bank.is_file() and bank.stat().st_size != data['bytes']:
            problems.append('NacreLive.ncb 字节数与清单不符')
        return problems
    except (ValueError, OSError, TypeError, KeyError):
        return ['无法读取 v2 bank.json，请检查或重新建库']


def check(root, include_all=False):
    for item in resources():
        if item['optional'] and not include_all and not item['files'][0].startswith('library/plugins/'):
            continue
        missing = [pattern for pattern in item['files'] if not present(root, pattern)]
        issues = live_problems(root) if item['name'] == 'Nacre Live' else []
        yield item, missing, issues


def main(argv=None, root=ROOT):
    parser = argparse.ArgumentParser(description='仅检查本地文件，不下载、不加载插件。')
    parser.add_argument('--all', action='store_true', help='包括其他本地样本、商业音效和可选模型')
    parser.add_argument('--strict', action='store_true', help='有缺失或异常时退出码为 1')
    args = parser.parse_args(argv)
    failures = 0
    total = 0
    for item, missing, issues in check(root, args.all):
        total += 1
        label = '可选 · ' if item['optional'] else ''
        status = '缺失或不完整' if missing else '需核对' if issues else '找到标志文件'
        print(f"[{status}] {label}{item['name']}")
        if missing or issues:
            failures += 1
            for problem in missing + issues:
                print('  ' + problem)
            source = item['source']
            print('  来源或构建说明 → ' + (source[3:] if source.startswith('../') else source))
    print(f'检查 {total} 项，缺失或需核对 {failures} 项。按作品选装，详见 {GUIDE}。')
    return int(args.strict and failures > 0)


if __name__ == '__main__':
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    raise SystemExit(main())
