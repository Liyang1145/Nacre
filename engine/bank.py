"""Map playable articulations to real recordings. SFZ subset for the two installed libraries."""
import re, hashlib, os, math
from dataclasses import dataclass, field
from pathlib import Path
from functools import lru_cache
from collections import defaultdict
from . import LIB
from .project import FAMILIES

PC={'C':0,'D':2,'E':4,'F':5,'G':7,'A':9,'B':11}
def midi(name):
    s=str(name).strip()
    if s.lstrip('-').isdigit():return int(s)
    m=re.fullmatch(r'([a-gA-G])([b#]?)(-?\d+)',s)
    if not m:raise ValueError('音高无效 '+s)
    return 12*(1+int(m[3]))+PC[m[1].upper()]+{'':0,'#':1,'b':-1}[m[2]]

@dataclass(frozen=True,slots=True)
class Region:
    file:Path
    root:int
    lo:int
    hi:int
    v0:int=1
    v1:int=127
    tune:float=0.
    rotate:int=0
    fixed:bool=False

@dataclass
class Patch:
    preview = False
    id:str
    name:str
    family:str
    library:str
    style:str
    gm:int
    regions:list[Region]=field(default_factory=list)
    @property
    def info(self):
        a=min((r.lo for r in self.regions),default=21)
        b=max((r.hi for r in self.regions),default=108)
        return dict(id=self.id,name=self.name,family=self.family,library=self.library,style=self.style,
            color=FAMILIES[self.family],lo=a,hi=b,samples=len(self.regions),gm=self.gm)
    def choose(self,p,v,seq=0):
        # Respect the authored zones first, then use the closest playable root
        # for notes outside the original keyboard span.
        def quality(r):
            return (max(r.lo-p,p-r.hi,0),max(r.v0-v,v-r.v1,0),abs(r.root-p))
        best=min(map(quality,self.regions))
        options=[r for r in self.regions if quality(r)==best]
        return options[seq%len(options)]

def pathkey(path):return os.path.normpath(str(path)).casefold()
@lru_cache(1)
def audio_index():
    return {pathkey(f):f for f in LIB.rglob('*') if f.suffix.lower() in ('.wav','.aif','.aiff')}

def sfz(path, *, apply_transpose=False):
    source=path.read_text(encoding='utf-8-sig',errors='replace')
    tokens=re.split(r'<(\w+)>',re.sub(r'//[^\n]*','',source))
    control={};glob={};master={};group={}
    for h,body in zip(tokens[1::2],tokens[2::2]):
        row={k:v.strip().strip('"') for k,v in re.findall(r'(\w+)\s*=\s*(.*?)(?=\s+\w+\s*=|$)',body,re.S)}
        if h=='control':control=row
        elif h=='global':glob=row;group={};master={}
        elif h=='master':master=row;group={}
        elif h=='group':group=row
        elif h=='region':
            q=control|glob|master|group|row
            if q.get('trigger')=='release':continue
            name=q.get('sample','')
            if not name or name.lower().endswith('silence.wav'):continue
            k=pathkey(path.parent/q.get('default_path','').replace('\\','/')/name.replace('\\','/'))
            f=audio_index().get(k)
            if not f:continue
            def get(k,default):return midi(q.get(k,default))
            key=get('key',60)
            center=get('pitch_keycenter',key)
            a=get('lokey',key if 'key' in q else center)
            b=get('hikey',key if 'key' in q else center)
            low=get('lovel',get('xfin_lovel',1))
            high=get('hivel',get('xfout_hivel',127))
            if 'xfin_lovel' in q:low=max(low,round((get('xfin_lovel',0)+get('xfin_hivel',127))*.5))
            if 'xfout_hivel' in q:high=min(high,round((get('xfout_lovel',0)+get('xfout_hivel',127))*.5))
            # SFZ transpose changes the playback rate in semitones. Preserve
            # the original key range, sample lookup and round-robin order.
            cents=float(q.get('tune',0))
            if apply_transpose:cents+=100*int(q.get('transpose',0))
            yield Region(f,center,a,b,low,high,cents,get('seq_position',0))

# A selectable patch corresponds to one articulation so it can be edited,
# layered, mixed and sent independently without hidden key switches.
VSC=[
 ('ViolinEns','小提琴组','弦乐',48),('ViolaEns','中提琴组','弦乐',41),
 ('CelloEns','大提琴组','弦乐',42),('Contrabass','低音提琴','弦乐',43),('SViolin','独奏小提琴','弦乐',40),
 ('Bassoon','巴松管','木管',70),('Clarinet','单簧管','木管',71),('Flute','长笛','木管',73),('Oboe','双簧管','木管',68),('Piccolo','短笛','木管',72),
 ('FHorn','圆号','铜管',60),('Trombone','长号','铜管',57),('Trumpet','小号','铜管',56),('Tuba','大号','铜管',58),
 ('UprightPiano','立式钢琴','键盘',0),('VSUpright1','一号立式琴','键盘',0),('Organ','管风琴','键盘',19),
 ('Harp','管弦竖琴','竖琴',46),('Glockenspiel','钟琴','色彩',9),('TubularBells','管钟','色彩',14),
 ('Xylophone','木琴','打击',13),('Marimba','马林巴','打击',12),('Timpani','定音鼓','打击',47),('GM-StylePerc','乐团打击组','打击',0)]
ART={'Spic':'跳弓','Stac':'断奏','Pizz':'拨弦','Trem':'震音','SusVib':'颤音长奏','SusVB':'颤音长奏','Sus':'长奏','Vib':'颤音','ExpVib':'表情颤音',
     'SusNV':'平直长奏','Rolls':'滚奏','Mute':'弱音','HarmonMuteSus':'和音弱音器','StraightMuteSus':'直筒弱音器',
     'Loud':'全奏','LoudPedal':'全奏低音','Quiet':'柔奏','QuietPedal':'柔奏低音'}
VPO={'1st-violin':('第一小提琴',40),'2nd-violin':('第二小提琴',40),'viola':('中提琴',41),'cello':('大提琴',42),'bass':('低音提琴',43),
     'french-horn':('圆号',60),'trumpet':('小号',56),'trombone':('长号',57),'bass-trombone':('低音长号',57),'tuba':('大号',58),
     'flute':('长笛',73),'alto-flute':('中音长笛',73),'piccolo':('短笛',72),'clarinet':('单簧管',71),'bass-clarinet':('低音单簧管',71),
     'oboe':('双簧管',68),'english-horn':('英国管',69),'bassoon':('巴松管',70),'contrabassoon':('低音巴松',70),
     'choir':('合唱团',52),'harp':('竖琴',46),'celesta':('钢片琴',8)}
def mandolin_regions(file):
    # G-Town is recorded in paired courses. The small static offsets below
    # centre the first 230 ms of each sample, retaining the two strings' beating.
    centre = {55:6, 58:5, 61:18, 64:4, 67:16, 70:3, 72:-2,
              75:0, 78:-2, 81:-3, 84:-3, 87:0, 90:-4, 93:0}
    from dataclasses import replace
    for zone in sfz(file):
        yield replace(zone, tune=zone.tune + centre.get(zone.root, 0))

def mapped():
    col=LIB/'sso-col-legno'
    if (col/'mapping.json').is_file():
        import json
        regions=[]
        for row in json.loads((col/'mapping.json').read_bytes())['regions']:
            sample=col/Path(row['filename']).name
            if sample.is_file():
                regions.append(Region(sample,row['root'],row['lo'],row['hi'],tune=row['correction']))
        if len(regions)==12:
            yield Patch('sso-violin-legno','小提琴 · 弓杆击弦','弦乐','Sonatina Symphonic Orchestra','short',45,regions)
    mando=LIB/'gtown-mandolin'/'Mandolin.sfz'
    if mando.is_file():
        yield Patch('gtown-mandolin','曼陀林 · 拨奏','弦乐','G-Town Church Sampling Project','pluck',25,list(mandolin_regions(mando)))
    for accordion in (LIB/'accordion').glob('*.sfz'):
        yield Patch('accordion','霍纳手风琴','键盘','FreePats','sustain',21,list(sfz(accordion)))
    guitar=LIB/'SpanishClassicalGuitar-SFZ-20190618'/'SpanishClassicalGuitar-20190618.sfz'
    if guitar.is_file():
        yield Patch('spanish-classical','西班牙古典吉他','弦乐','FreePats','pluck',24,list(sfz(guitar)))
        yield Patch('nylon-stopped','古典吉他 · 减尾拨奏','弦乐','FreePats','pluck',24,list(sfz(guitar)))
    for p in sorted((LIB/'vsco').glob('*.sfz')):
        key=p.stem
        if '-KS' in key or '-Quiet' in key:continue
        for prefix,name,family,gm in VSC:
            if not key.startswith(prefix):continue
            art=key[len(prefix):]
            style=('pluck' if art=='Pizz' or key=='Harp' else 'short' if art in ('Spic','Stac') else
                   'piano' if gm==0 and family=='键盘' else 'bell' if family=='色彩' else 'hit' if family=='打击' and art!='Rolls' else 'sustain')
            if art:name+=' · '+ART.get(art,art)
            if art=='Pizz':gm=45
            if art=='Trem':gm=44
            yield Patch(key,name,family,'VSCO 2 CE',style,gm,list(sfz(p)))
            break
    for p in sorted((LIB/'vpo'/'Virtual-Playing-Orchestra3').glob('*/*.sfz')):
        key=p.stem
        m=re.fullmatch(r'(.+?)(?:-(SEC|SOLO|MALE|FEMALE|MIXED))?-(sustain|pizzicato|staccato|tremolo)',key)
        if key=='celesta':
            yield Patch('celesta','钢片琴','键盘','VPO','bell',8,list(sfz(p)))
        if not m or m[1] not in VPO:continue
        name,gm=VPO[m[1]]
        name+={'SEC':'组','SOLO':'独奏','MALE':' · 男声','FEMALE':' · 女声','MIXED':' · 混声',None:''}[m[2]]
        name+=' · '+{'sustain':'长奏','staccato':'断奏','pizzicato':'拨弦','tremolo':'震音'}[m[3]]
        family={'Strings':'弦乐','Brass':'铜管','Woodwinds':'木管','Vocals':'人声'}[p.parent.name]
        style={'staccato':'short','pizzicato':'pluck','tremolo':'sustain','sustain':'sustain'}[m[3]]
        if gm==46:style='pluck';family='竖琴'
        # Earlier saved projects used the untransposed second take. Keep that
        # ID reproducible and let new transcriptions select the authored zones.
        if key=='1st-violin-SEC-staccato':
            yield Patch('vpo-'+key+'-sfz',name+' · 原谱校音',family,'VPO',style,gm,
                        list(sfz(p,apply_transpose=True)))
        yield Patch('vpo-'+key,name,family,'VPO',style,45 if style=='pluck' and gm!=46 else gm,list(sfz(p)))


IOWA={
 'altoflute':('中音长笛',73),'BassFlute':('低音长笛',73),'Bassoon':('巴松管',70),'BbBassClarinet':('低音单簧管',71),
 'BbClarinet':('单簧管',71),'Flute':('长笛',73),'Oboe':('双簧管',68),'Horn':('圆号',60),
 'BassTrombone':('低音长号',57),'TenorTrombone':('次中音长号',57),'Tuba':('大号',58),'BbTrumpet':('小号',56),
 'Cello':('大提琴',42),'Violin':('小提琴',40),'Viola':('中提琴',41),'DoubleBass':('低音提琴',43)}
def iowa():
    groups=defaultdict(list)
    for f in sorted((LIB/'iowa').rglob('*.aif')):
        section=f.relative_to(LIB/'iowa').parts[0]
        parts=f.name.split('.')
        if section not in IOWA:continue
        m=re.search(r'\.([A-G][b#]?\d)\.stereo',f.name,re.I)
        if not m:continue
        p=midi(m[1])
        art=parts[1] if parts[1]!='ff' else 'solid'
        groups[section,art].append(Region(f,p,p,p))
    for (section,art),rs in groups.items():
        name,gm=IOWA[section]
        if gm<50:
            # Prefer the string closest to the first position. Avoid abrupt
            # timbre changes between adjacent repeated notes.
            selected={}
            for r in rs:
                string=r.file.name.split('.')[3]
                start=min(a.root for a in rs if a.file.name.split('.')[3]==string)
                rank=abs(r.root-start-4)
                if r.root not in selected or rank<selected[r.root][0]:
                    selected[r.root]=(rank,r)
            rs=[v[1] for v in selected.values()]
        name+=' · '+{'arco':'独奏运弓','pizz':'独奏拨弦','nonvib':'平直','novib':'平直','vib':'颤音','solid':'独奏 ff'}.get(art,art)
        family='弦乐' if gm<50 else '铜管' if gm<64 else '木管'
        yield Patch('mis-'+section+'-'+art,name,family,'Iowa MIS','pluck' if art=='pizz' else 'sustain',45 if art=='pizz' else gm,rs)

# Different VCSL sessions use different octave naming standards (C3 vs C4).
COLORS=[
 ('steinway','施坦威 B · 延音','键盘','piano',0,r'JHPiano_Sus_',0),
 ('steinway-dry','施坦威 B · 原音','键盘','piano',0,r'JHPiano_NoSus_',0),
 ('clavecin','法式羽管键琴','键盘','pluck',6,r'Harpsi2_',12),
 ('concert-harp','音乐会竖琴','竖琴','pluck',46,r'KSHarp_',0),
 ('folk-harp','民谣竖琴','竖琴','pluck',46,r'EWHarp_',12),
 ('alto-rec','中音竖笛','木管','sustain',74,r'AltRecorder_Sus_',12),
 ('alto-rec-v','中音竖笛 · 颤音','木管','sustain',74,r'AltRecorder_SusVib_',12),
 ('alto-rec-st','中音竖笛 · 断奏','木管','short',74,r'AltRecorder_Stac_',12),
 ('sop-rec','高音竖笛','木管','sustain',74,r'SopRecorder_Sus_',12),
 ('sop-rec-st','高音竖笛 · 断奏','木管','short',74,r'SopRecorder_Stac_',12),
 ('glass','水晶杯 · 快起','色彩','sustain',92,r'glass.*_Fast_',12),
 ('glass-slow','水晶杯 · 慢起','色彩','sustain',92,r'glass.*_Slow_',12),
 ('vibraphone','颤音琴 · 软槌','色彩','bell',11,r'Vibes_soft_',12),
 ('vibraphone-h','颤音琴 · 硬槌','色彩','bell',11,r'Vibes_hard_',12),
 ('vibes-bow','颤音琴 · 弓奏','色彩','sustain',11,r'Vibes_bowed_',12),
 ('glock','钟琴 · 柔槌','色彩','bell',9,r'glock_',12),
 ('chimes','手摇音钟','色彩','bell',14,r'sus_[A-G]',12),
 ('bells','管钟 · 槌击','色彩','bell',14,r'chimes_',12),
 ('belltree','钟树 · 单音','色彩','bell',10,r'BellTree_Hit',12),
 ('sweep','钟树 · 扫奏','色彩','fx',10,r'BellTree_Stroke',None),
 ('mark','风铃 · 上行','色彩','fx',10,r'windchimes_(?:asc|fastAsc)',None),
 ('mark-down','风铃 · 下行','色彩','fx',10,r'windchimes_(?:desc|slowDesc)',None),
 ('ocean','海浪鼓','色彩','fx',122,r'OceanDrum',None),
 ('bassdrum','大鼓','打击','hit',0,r'BDrumNew_hit',None),
 ('snare','小军鼓','打击','hit',0,r'Snare2_HitSN',None),
 ('snare-off','小军鼓 · 松弦','打击','hit',0,r'Snare2_HitNS',None),
 ('snare-roll','小军鼓 · 滚奏','打击','fx',0,r'Snare2_rollSN',None),
 ('cymbal','大镲','打击','hit',0,r'cymbal_crash',None),
 ('suspended','吊镲 · 软槌','打击','hit',0,r'susCymb[12]_hit_(?:mp|pp|f)',None),
 ('cym-roll','吊镲 · 滚奏','打击','fx',0,r'susCymb1_roll.*nloop',None),
 ('cym-rise','吊镲 · 渐强 2s','打击','fx',0,r'susCymb1_cresc_2s',None),
 ('cym-rise4','吊镲 · 渐强 4s','打击','fx',0,r'susCymb1_cresc_4s',None),
 ('tamb','铃鼓','打击','hit',0,r'Tamb1_Hit',None),
 ('tamb-shake','铃鼓 · 摇奏','打击','hit',0,r'Tamb1_Shake',None),
 ('triangle','三角铁','打击','hit',0,r'Triangle1_Hit_',None),
 ('block','木鱼','打击','hit',0,r'wood_click',None),
 ('fingers','指镲','打击','hit',0,r'Fing_Cymb',None),
 ('sleigh','雪橇铃','打击','hit',0,r'Sleighbells_Hit',None),
 ('gong','大锣','打击','hit',0,r'gong_',None)]
def layer(stem):
    if m:=re.search(r'_vl?(\d+)',stem,re.I):return int(m[1])
    m=re.search(r'_(pp|mp|mf|fff|ff|f|p|soft|medium|loud)\d*(?:_|$)',stem,re.I)
    if m:return dict(pp=1,p=2,mp=3,mf=4,f=5,ff=6,fff=7,soft=1,medium=2,loud=3)[m[1].lower()]
    return 1
def colors():
    files=sorted((LIB/'colors').rglob('*.wav'))
    for key,name,family,style,gm,pattern,octave in COLORS:
        rx=re.compile(pattern,re.I)
        chosen=[f for f in files if rx.match(f.stem)]
        layers=sorted({layer(f.stem) for f in chosen})
        regions=[]
        for f in chosen:
            m=re.search(r'_([A-G]#?\d)(?:_|$)',f.stem)
            fixed=octave is None
            if not fixed and not m:continue
            root=60 if fixed else midi(m[1])+octave
            level=layers.index(layer(f.stem))
            edges={1:[0,127],2:[0,82,127],3:[0,57,94,127]}.get(len(layers),[round(127*i/len(layers)) for i in range(len(layers)+1)])
            regions.append(Region(f,root,0 if fixed else root,127 if fixed else root,edges[level]+1,edges[level+1],fixed=fixed))
        yield Patch(key,name,family,'VCSL',style,gm,regions)

def edge_rec():
    folder=LIB/'edge-recorder'
    notes=(62,64,65,68,69,70,74)
    regs=[Region(folder/f'Air{n}.wav',n,n,n) for n in notes]
    if (folder/'sources.json').is_file() and all(r.file.is_file() for r in regs):
        yield Patch('edge-rec','直笛 · 气流变化','木管','VCSL • Nacre','sustain',74,regs)

def hand_drums():
    folder=LIB/'vcsl-hand-drums'
    if not (folder/'sources.json').is_file():return
    for key,name,zones in [('vcsl-darbuka','达布卡鼓',{63:'Darbuka_1_hit',60:'Darbuka_2_hit',61:'Darbuka_3_hit',62:'Darbuka_4_hit',64:'Darbuka_5_hit'}),
                           ('vcsl-frame','框鼓',{64:'HDrumL_Hit',62:'HDrumL_HitMuted',61:'HDrumS_Hit',60:'HDrumS_HitMuted'})]:
        regs=[]
        for note,pattern in zones.items():
            files=sorted(folder.glob(pattern+'_v*.wav'))
            if not files:continue
            low=min(layer(f.stem) for f in files)
            for f in files:
                soft=layer(f.stem)==low
                regs.append(Region(f,note,note,note,1 if soft else 81,80 if soft else 127,fixed=True))
        yield Patch(key,name,'打击','VCSL','hit',0,regs)

def fcerim_saz():
    """Short-neck baglama, CC0. The pairs on B and C are separate courses."""
    import json
    folder=LIB/'fcerim-saz'
    manifest=folder/'sources.json'
    if not manifest.is_file():return
    samples=json.loads(manifest.read_bytes())['samples']
    regs=[]
    for row in samples:
        k=row['root'];take=folder/Path(row['local']).name
        if not take.is_file() or take.suffix!='.flac':return
        regs.append(Region(take,k,k,k,tune=row['correction']))
    if regs:yield Patch('fcerim-saz','巴格拉马琴 · 复弦拨奏','弦乐','fcerim • Freesound','pluck',105,regs)

def raikar():
    # The natural-key CC0 takes are slightly sharp. Offsets (cents) are
    # derived from their harmonic stacks, not the loudest partial.
    folder=LIB/'raikar-sitar'
    if not (folder/'sources.json').is_file():return
    offsets=(13,19,19,19,0,9,19,12,13,16,12,19,-3,7,6,5,-4,2,11,-11,11,10,12,12,9,9)
    roots=[midi(n+str(o)) for o in range(2,6) for n in 'CDEFGAB'][:26]
    files=[folder/f'Str{i+1:02}.flac' for i in range(len(roots))]
    if not all(f.is_file() for f in files):return
    regs=[Region(f,k,k,nextkey-1,tune=-c) for f,k,nextkey,c in zip(files,roots,roots[1:]+[80],offsets)]
    yield Patch('raikar-sitar','西塔尔琴 · 拨弦','弦乐','Raikar','pluck',104,regs)
    yield Patch('raikar-meend','西塔尔琴 · 连拨推弦','弦乐','Raikar','pluck',104,regs)

def struck_bars():
    for kind,title in [('clear','钢片短击 · 清音'),('felt','钢片短击 · 软槌')]:
        files=[LIB/'nacre-bar'/f'{kind}-{j}.flac' for j in range(3)]
        if all(f.is_file()for f in files):
            yield Patch('nacre-bar-'+kind,title,'色彩','Nacre', 'bell',8,
                        [Region(f,73,61,85,rotate=j)for j,f in enumerate(files)])

@lru_cache(1)
def bank():
    from .grand import patches
    from .recitals import patches as recitals
    from .folk import patches as folk
    from .preview import supplement
    installed = {p.id:p for source in (mapped,iowa,colors,patches,recitals,raikar,hand_drums,edge_rec,fcerim_saz,struck_bars,folk) for p in source() if p.regions}
    return supplement(installed)

def lookup(key):
    p=bank().get(key)
    if not p:raise ValueError(f'未安装音色 {key}')
    return p
