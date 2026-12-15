"""Original procedural preview bank. Virtual region paths are cache keys only."""
import json
from pathlib import Path
from zlib import crc32
import numpy as np
from . import LIB, RATE
from .bank import Patch, Region

BASE = LIB / '.nacre-preview-v1'


class Preview(Patch):
    preview = True

    @property
    def info(self):
        return super().info | dict(preview=True, samples=0, lo=self.lo, hi=self.hi)


def supplement(installed):
    for row in json.loads(Path(__file__).with_suffix('.json').read_bytes()):
        key = row['id']
        if key in installed:
            continue
        patch = Preview(key, row['name'], row['family'], 'Nacre · 合成预览', row['style'], row['gm'])
        patch.lo, patch.hi = row['lo'], row['hi']
        # Six semitones between roots, with enough overlap for authored bends.
        fixed = patch.style == 'fx' or (patch.family == '打击' and patch.style == 'hit'
            and patch.gm not in (12, 13) and 'timp' not in key.lower() and key != 'GM-StylePerc')
        for root in ([60] if fixed else range(12, 127, 6)):
            patch.regions.append(Region(BASE / key / str(root), root, root, root, fixed=fixed))
        installed[key] = patch
    return installed


def waveform(patch, root):
    key, style = patch.id, patch.style
    seed = crc32(key.encode())
    rng = np.random.default_rng(seed + root)
    length = {'short': .65, 'hit': 1.5, 'piano': 3.6, 'bell': 3.2, 'fx': 4.1 if key.endswith('4') else 2.1}.get(style, 2.)
    t = np.arange(round(RATE * length)) / RATE
    hz = 440 * 2 ** ((root - 69) / 12)
    phase = (2 * np.pi * hz) * t
    if style == 'fx' or patch.regions[0].fixed or key == 'GM-StylePerc':
        noise = rng.standard_normal(len(t))
        bright = np.diff(noise, prepend=0)
        if key in ('bassdrum', 'ly-kick', 'ly-tom') or key == 'GM-StylePerc' and root <= 36:
            x = np.sin(2*np.pi*53*t - 4*np.exp(-48*t)) * np.exp(-6*t)
        elif 'snare' in key and style == 'hit':
            x = (np.sin(2*np.pi*181*t) + noise) * np.exp(-16*t)
        elif style == 'fx':
            env = t/length if 'rise' in key else np.sin(np.pi*t/length)
            x = (np.cumsum(noise) if key == 'ocean' else bright) * env
            if key == 'ocean':
                from scipy.signal import sosfilt, butter
                x = sosfilt(butter(2, 100, 'highpass', fs=RATE, output='sos'), x)
        elif key in ('gong', 'ly-gong', 'triangle', 'fingers', 'block'):
            f = 125 if 'gong' in key else 890 if key == 'block' else 2120
            x = (np.sin(2*np.pi*f*t) + .55*np.sin(2*np.pi*2.71*f*t)) * np.exp((-25 if key=='block' else -3)*t)
        else:
            x = bright * np.exp((-4 if key in ('cymbal', 'suspended', 'ly-oh') else -21)*t)
    else:
        harmonics = {'弦乐': (1,.49,.32,.2,.14,.1), '木管': (1,.17,.26,.05,.08),
                     '铜管': (1,.72,.48,.29,.17), '人声': (1,.4,.1,.15)}.get(patch.family, (1,.32,.14,.08))
        if patch.gm in (72,73,74,77):
            harmonics = (1,.12,.045)
        if style == 'bell':
            harmonics = (1,.21,.38,.1)
        decay = {'sustain':0, 'short':7, 'pluck':3.7, 'piano':1.65, 'bell':1.5, 'hit':5}[style]
        x = np.zeros_like(t)
        for i, gain in enumerate(harmonics, 1):
            ratio = (1,2,2.76,4.12)[i-1] if style == 'bell' else i
            if hz * ratio > 14500:
                break
            tone = np.sin(ratio * phase)
            if i > 1:
                tone *= .78 + (seed % 41) * .01
            x += gain * tone * np.exp(-decay*(1+.32*(i-1))*t)
    x *= np.minimum(1,t/.002) * np.minimum(1,(length-t)/.035)
    x *= min(.65/np.max(abs(x)), .115/np.sqrt(np.mean(x[:RATE//5]**2)))
    return x.astype('f')[:,None]
