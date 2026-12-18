"""Explicitly opt-in multisampled Chinese strings and winds. No effect on legacy IDs."""
from pathlib import Path
from . import LIB
from .bank import Patch, Region, sfz
import json,math
from functools import lru_cache

T=LIB/'liyue-takes'
class Acoustic(Patch):
    def __init__(self,tag,label,family,source,style,gm,pairs):
        super().__init__(tag,label,family,source,style,gm,[p[0]for p in pairs])
        self.table={k:[(r,d) for r,d in pairs if abs(r.root-k)==min(abs(s.root-k)for s,_ in pairs)]
                    for k in range(21,110)}
    def pick(self,p,v,seq,dur):
        group=self.table[max(21,min(109,p))]
        def score(item):
            r,d=item
            n=d.get('sourceDuration',d['frames']/d['rate'])/2**((p-r.root)/12)
            native=d['frames']/d['rate']/2**((p-r.root)/12)
            amount=0. if self.id=='ly2-harmonic' else 1.
            freq=440*2**((r.root-69)/12)
            # Prefer the same register and related spectral envelopes across a phrase.
            target=math.log2({'ly2-pipa':3.7,'ly2-zheng':1.65,'ly2-dizi':1.28}.get(self.id,1))+(.005 if self.id=='ly2-dizi' else .008)*(v-78)
            q=math.log2(max(1,d.get('centroid',freq))/freq)
            color=abs(q-target)
            need=dur+(.16 if self.id=='ly2-dizi' else .07)
            return (max(0.,need-native)*1.83+max(0.,min(1.2,need)-n)*.82+
              amount*(color*.34+abs(r.tune)*.0023+max(0.,.97-d.get('clarity',1.))*.66+.32*d.get('dev',0.)))
        ranks=sorted(((score(a),i,a[0])for i,a in enumerate(group)))
        tolerance=.18 if self.id=='ly2-dizi'else .27
        near=[x[2]for x in ranks if x[0]<ranks[0][0]+tolerance]
        return near[seq%min(4,len(near))]
    def choose(self,p,v,seq=0):
        return self.pick(p,v,seq,.30)

def instruments():
    origin=T/'origin.json'
    manifest=json.loads(origin.read_bytes())['patches'] if origin.is_file() else {}
    for name,src,title,style,gm in [
        ('pipa','pipa','琵琶 · 弹挑与推弦','pluck',105),
        ('zheng','guzheng','古筝 · 分弦采样','pluck',107),
        ('dizi','dizi','竹笛 · 分音与气口','sustain',77),
        ('harmonic','violin','独奏小提琴 · 高位与泛音','sustain',40)]:
        pairs=[]
        for j,d in enumerate(manifest.get(src, [])):
            f=T/d['file'];k=d['key']
            if not f.exists():continue
            pairs.append((Region(f,k,k,k,tune=d['cents'],rotate=j),d))
        if name=='dizi' and pairs:
            # Outside the natural compass of these flute recordings use actual piccolo
            # notes, named transparently in the score. Do not speed up a G6 into a D7.
            file=LIB/'vpo/Virtual-Playing-Orchestra3/Woodwinds/piccolo-SOLO-sustain.sfz'
            if file.exists():
                for r in sfz(file,apply_transpose=True):
                    if r.root in (96,99,102):
                        pairs.append((r,dict(frames=4*44100,rate=44100,centroid=3600)))
        if pairs:
            source='Iowa · 实音及偶次分音' if name=='harmonic' else 'FolkMusic · CC BY 4.0'
            acoustic=Acoustic('ly2-'+name,title,'木管' if name=='dizi' else '弦乐',source,style,gm,pairs)
            # Append only explicitly requested takes. Legacy choices and numbers stay fixed.
            if (T/'extensions.json').exists():
                for d in sorted(json.loads((T/'extensions.json').read_bytes()),key=lambda q:q['file']):
                    if d['kind']!=src:continue
                    f=T/d['file'];k=d['key']
                    if f.exists():acoustic.regions.append(Region(f,k,k,k,tune=d['cents']))
            if name=='dizi':
                original=LIB/'liyue/dizi'
                if (original/'origin.json').exists():
                    for d in json.loads((original/'origin.json').read_bytes())['samples']:
                        if d['midi']==91:
                            f=original/Path(d['url']).name
                            if f.exists():acoustic.regions.append(Region(f,91,91,91,tune=-11.))
            yield acoustic
    for name,short,label in [('timpani-hit','hit','定音鼓 · 低音击奏'),('timpani-roll','roll','定音鼓 · 低音滚奏')]:
        f=LIB/('vpo/Virtual-Playing-Orchestra3/Percussion/'+name+'.sfz')
        if f.exists():
            regions=list(sfz(f,apply_transpose=True))
            if regions:yield Patch('ly2-timp-'+short,label,'打击','VPO','hit' if short=='hit'else'sustain',47,regions)


    # Draw on actual upper-range takes instead of stretching the last low section note.
    from .bank import mapped
    from dataclasses import replace
    prior={p.id:p for p in mapped()}
    for key,lo,hi,limit,label,kind in (
      ('ly2-violin','ViolinEnsSusVib','vpo-1st-violin-SEC-sustain',86,'第一小提琴 · 分音区','sustain'),
      ('ly2-violin-short','ViolinEnsSpic','vpo-1st-violin-SEC-staccato-sfz',84,'小提琴 · 分弓与短弓','short')):
        if lo not in prior or hi not in prior:continue
        group=[replace(r,hi=min(limit,r.hi)) for r in prior[lo].regions if r.lo<=limit]
        group+=[replace(r,lo=max(limit+1,r.lo))for r in prior[hi].regions if r.hi>limit]
        yield Patch(key,label,'弦乐','VSCO / VPO',kind,48,group)

    if 'celesta' in prior:
        fine=[replace(r,lo=r.root,hi=r.root,v0=1,v1=127)for r in prior['celesta'].regions if 'soft' in r.file.name]
        if fine:yield Patch('ly2-celesta','钢片琴 · 软槌','键盘','VPO','bell',8,fine)
    if 'vpo-1st-violin-SEC-sustain' in prior:
        from .recitals import patches
        solo=next((p for p in patches() if p.id=='recital-violin'),None)
        if solo:
            section=prior['vpo-1st-violin-SEC-sustain']
            owned=list(section.regions)
            # Use only as pinned options, never transpose one C# to both sides of a trill.
            alt=[r for r in solo.regions if r.root in (84,86)]
            class Desk(Patch):
                def choose(self,p,v,seq=0):return section.choose(p,v,seq)
            yield Desk('ly3-upper','第一小提琴 · 分奏与颤指','弦乐','VPO / Iowa','sustain',48,owned+alt)
