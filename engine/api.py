"""Loopback-only app server. No account, external service or network request at runtime."""
from . import ROOT,PROJECTS,MEDIA,CACHE,LIB,EXPORTS,VERSION,RATE
import hashlib,io,json,math,os,re,threading,time,shutil,traceback,subprocess,sys
from pathlib import Path
from time import monotonic
from functools import lru_cache
from concurrent.futures import ThreadPoolExecutor
from typing import Literal
import fastapi
from fastapi import FastAPI,Response,Request,HTTPException,UploadFile,Query
from fastapi.responses import FileResponse,JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.gzip import GZipMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware
from pydantic import Field,ValidationError
import soundfile as sf
import soxr
import numpy as np
from .project import Data,Project,Track,save_project,save_atomic,uid,slug,Tempo,FAMILIES
from .bank import bank,lookup
from . import plugins,worker
from .arrange import arrange,Idea,STYLES
from .voices import recorded,voice,synth,wav_bytes,media_path,audition_vst,index
from .render import bounce,play_notes,process_track,scratch,write_wave
from .midi import export_midi,import_midi
from .rnn import weights,MODEL

app=FastAPI(title='Nacre',version=VERSION,docs_url=None,redoc_url=None,openapi_url=None,max_body_size=2048*1024**2)
app.add_middleware(GZipMiddleware,minimum_size=1500,compresslevel=2)
app.add_middleware(TrustedHostMiddleware,allowed_hosts=['127.0.0.1','localhost','testserver'])
POOL=ThreadPoolExecutor(max_workers=1,thread_name_prefix='Bounce')
jobs={}
job_lock=threading.RLock()
freeze_lock=threading.RLock()
print_dir=CACHE/'previews'
print_dir.mkdir(exist_ok=True)
last_beat=monotonic()
DEMO='潮汐邮局'
CONCERT='潮汐邮局 · 音乐会版'
FACTORY=(CONCERT,'花与剑的轮舞 · r22',DEMO)
SAVES=CACHE/'autosave'
SAVES.mkdir(exist_ok=True)
@app.middleware('http')
async def local_only(request:Request,call_next):
    global last_beat
    origin=request.headers.get('origin')
    if origin and origin!=str(request.base_url).rstrip('/') and origin!='http://testserver':
        return JSONResponse({'detail':'仅供本地工作站使用'},status_code=403)
    if request.headers.get('sec-fetch-site')=='cross-site':return Response(status_code=403)
    last_beat=monotonic()
    resp=await call_next(request)
    resp.headers['X-Content-Type-Options']='nosniff'
    resp.headers['Cross-Origin-Resource-Policy']='same-origin'
    resp.headers['Content-Security-Policy']="default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; media-src 'self' blob:; img-src 'self' data: blob:; object-src 'none'; frame-ancestors 'none'; base-uri 'self'"
    return resp

@app.exception_handler(ValueError)
@app.exception_handler(KeyError)
@app.exception_handler(ImportError)
@app.exception_handler(RuntimeError)
@app.exception_handler(FileNotFoundError)
async def handle(request,exc):
    return JSONResponse({'detail':str(exc)[:480]},status_code=422)

@app.exception_handler(fastapi.exceptions.RequestValidationError)
async def bad_req(request,exc):
    items=exc.errors()[:3]
    return JSONResponse({'detail':' / '.join('.'.join(str(x) for x in e['loc'])+' '+e['msg'] for e in items)},status_code=422)

@app.get('/api/ping')
def ping():return dict(app='Nacre',version=VERSION,root=str(ROOT))

def projects():
    return [dict(name=f.stem,mtime=f.stat().st_mtime,size=f.stat().st_size) for f in sorted(PROJECTS.glob('*.nacre'),key=lambda f:f.stat().st_mtime,reverse=True)]

def export_list():
    result=[]
    reports=list(EXPORTS.glob('*/mix.json'))
    reports.extend(f for f in EXPORTS.glob('*/*/mix.json') if not f.parent.parent.name.startswith('.'))
    for report in sorted(reports,key=lambda f:f.stat().st_mtime,reverse=True):
        path=report.parent
        try:
            if path.name.startswith('.') or not path.resolve().is_relative_to(EXPORTS.resolve()):continue
            info=json.loads(report.read_bytes())
            files=[f.name for f in path.iterdir() if f.is_file()]
            for mode in ('Live','MIDI','Notes','Stems'):
                filename='Nacre_'+mode+'.zip'
                if filename not in files and (path/'FL Studio'/mode/filename).is_file():files.append(filename)
            files.sort(key=lambda s:(Path(s).stem!=slug(info['title']),s))
            result.append(dict(name=path.relative_to(EXPORTS).as_posix(),title=info['title'],seconds=info['seconds'],master=info['master'],
              files=files,stems=(path/'Stems').is_dir()))
        except (KeyError,OSError,ValueError):continue
    return result

@lru_cache(1)
def plugins_list():
    # Only load the two factory modules automatically. Additional VST3s are
    # registered after an explicit scan, in isolated subprocesses.
    f=CACHE/'vst-index.json'
    data=json.loads(f.read_bytes()) if f.exists() else {}
    available=plugins.locations()
    data={k:v for k,v in data.items() if k in available}
    for name in ['Dexed','ArSonVerb']:
        if name in available:data[name]=dict(name=name,instrument=name=='Dexed')
    return list(data.values())

def check_project(p,editing=False):
    for t in p.tracks:
        k=t.instrument
        if k.startswith('audio:'):media_path(k[6:])
        elif k.startswith('vst:'):
            if not editing and not any(q['name']==k[4:] and q['instrument'] for q in plugins_list()):raise ValueError('缺少乐器 '+k)
        else:lookup(k)
    return p

def model_name():
    try:weights()
    except (OSError,ValueError,KeyError,AssertionError,TypeError):return None
    return MODEL

@app.get('/api/start')
def start():
    audit=ROOT/'docs/audit.json'
    data=json.loads(audit.read_bytes()) if audit.is_file() else {}
    n=sum(info.get('audio',0) for info in data.values() if isinstance(info,dict))
    n+=len({r.file for k,p in bank().items() if not p.preview and (k=='holm-c5' or k.startswith('recital-')) for r in p.regions})
    items=projects()
    default=next((name for name in FACTORY if any(q['name']==name for q in items)),items[0]['name'] if items else None)
    index()
    if all(p.preview for p in bank().values()):n=0
    return dict(version=VERSION,bank=[b.info for b in bank().values()],families=FAMILIES,plugins=plugins_list(),
        samples=n,projects=items,default=default,exports=export_list(),model=model_name(),styles={k:v[0] for k,v in STYLES.items()},
        recovery=(SAVES/'last.nacre').exists(),pluginPath=str(plugins.PLUGINS))

@app.get('/api/projects')
def list_projects():
    from .fl_live import available
    return dict(projects=projects(),exports=export_list(),live=available())

@app.get('/api/project')
def load(name:str='',recovery:bool=False):
    f=SAVES/'last.nacre' if recovery else PROJECTS/(slug(name)+'.nacre')
    if not f.is_file():raise HTTPException(404,'工程不存在')
    return check_project(Project.model_validate_json(f.read_bytes()),editing=True)

save_lock=threading.Lock()
@app.post('/api/save')
def save(p:Project,copy:bool=False,autosave:bool=False):
    with save_lock:
        if autosave:
            save_atomic(SAVES/'last.nacre',p)
            return dict(saved=True)
        name=slug(p.title)
        path=PROJECTS/(name+'.nacre')
        if copy or path.is_file() and name in FACTORY:
            i=2
            while (PROJECTS/(name[:72]+f' {i}.nacre')).exists():i+=1
            name=name[:72]+f' {i}'
            p.title=name
        elif path.is_file():
            prev=SAVES/(name+'.previous.nacre')
            shutil.copyfile(path,prev)
        f=save_project(p,name)
        return dict(name=f.stem,projects=projects())

@app.post('/api/arrange')
def generate(idea:Idea):
    if not model_name():raise ValueError('本地 MusicRNN 未安装或不完整，仍可编辑与渲染')
    return check_project(arrange(idea))

@app.post('/api/midi')
def midi_file(score:Project):
    return Response(export_midi(score),media_type='audio/midi')

@app.post('/api/fl-original')
def fl_original(score:Project):
    from .fl_bridge import save_to_original
    return Response(save_to_original(score),media_type='application/octet-stream')

@app.post('/api/fl-studio')
def fl_studio_file(score:Project,editable:bool=False,bars:int=4,live:bool=False):
    from tempfile import TemporaryDirectory
    from .fl_bridge import write_score
    from starlette.background import BackgroundTask
    check_project(score)
    tmp=TemporaryDirectory(prefix='fl-score-',dir=CACHE)
    try:
        folder=Path(tmp.name)
        if editable or live:
            from .fl_edit import write_editable
            write_editable(score,folder,bars,live=live)
        else:write_score(score,folder)
        name='Nacre_Live.zip' if live else 'Nacre_MIDI.zip' if editable else 'Nacre_Notes.zip'
        return FileResponse(folder/name,media_type='application/zip',
            filename=slug(score.title)+(' - FL Live.zip' if live else ' - FL MIDI.zip' if editable else ' - FL Studio.zip'),background=BackgroundTask(tmp.cleanup))
    except BaseException:
        tmp.cleanup();raise

@app.post('/api/import')
def decode(file:UploadFile):
    ext=Path(file.filename or '').suffix.lower()
    if ext in ('.flp','.zip'):
        from .fl_bridge import import_project
        if file.size and file.size>2*1024**3:raise ValueError('项目包超过 2 GiB')
        p,report=import_project(file.file,file.filename)
        return dict(kind='project',project=check_project(p,editing=True),flstudio=report)
    limit=12*1024*1024 if ext in ('.mid','.midi','.nacre','.json') else 256*1024*1024
    if file.size and file.size>limit:raise ValueError('文件过大')
    name=Path(file.filename or 'Import').stem[:80]
    if ext in ('.mid','.midi'):
        try:p=import_midi(file.file.read(limit),name)
        except (OSError,EOFError,IndexError):raise ValueError('无法读取 MIDI 文件')
        return dict(kind='project',project=check_project(p,editing=True))
    if ext in ('.nacre','.json'):
        return dict(kind='project',project=check_project(Project.model_validate_json(file.file.read(limit)),editing=True))
    if ext not in ('.wav','.aif','.aiff','.flac','.mp3','.ogg','.opus'):raise ValueError('支持 FLP、FL ZIP、MIDI、Nacre、WAV、FLAC、AIFF、MP3 和 OGG 文件')
    code=hashlib.file_digest(file.file,'sha256').hexdigest()[:24]
    file.file.seek(0)
    path=MEDIA/(code+'.wav')
    if not path.exists():
        temp=MEDIA/(uid()+'.wav')
        try:
            with sf.SoundFile(file.file) as src, sf.SoundFile(temp,mode='w',samplerate=RATE,channels=2,subtype='FLOAT') as dst:
                if not src.frames or src.frames/src.samplerate>1800 or src.channels>16:raise ValueError('只支持 30 分钟内的音频片段')
                stream=soxr.ResampleStream(src.samplerate,RATE,2,dtype='float32',quality='HQ')
                for data in src.blocks(blocksize=131072,dtype='float32',always_2d=True):
                    if not np.isfinite(data).all():raise ValueError('无效 PCM')
                    if src.channels==1:data=np.repeat(data,2,axis=1)
                    dst.write(stream.resample_chunk(data[:,:2].copy(),last=src.tell()==src.frames))
            temp.replace(path)
        finally:temp.unlink(missing_ok=True)
    return dict(kind='audio',name=name,instrument='audio:'+code,seconds=sf.info(path).duration)

@app.get('/api/media/{key}')
def get_media(key:str):
    return FileResponse(media_path(key),media_type='audio/wav',headers={'Cache-Control':'private, max-age=86400'})

@app.get('/api/wave/{key}')
def waveform(key:str):
    points=[]
    with sf.SoundFile(media_path(key)) as src:
        for block in src.blocks(blocksize=max(128,math.ceil(src.frames/2048)),dtype='float32'):
            points.append(round(float(abs(block).max()),4))
    return points

@app.post('/api/plan')
def plan(p:Project):
    clock=p.clock();check_project(p)
    return dict(duration=clock.seconds(p.end),tracks={t.id:[voice(t,n,i,clock) for i,n in enumerate(t.notes)] for t in p.tracks})

@app.get('/api/sample/{key}')
def sample(key:str):
    if key not in index():raise HTTPException(404)
    # Preview at 32 kHz. All offline bounces use the 48 kHz path.
    audio=recorded(key)
    return Response(wav_bytes(soxr.resample(audio[:RATE*10],RATE,32000,quality='LQ'),32000),media_type='audio/wav',
        headers={'Cache-Control':'private, max-age=86400'})

class Audition(Data):
    instrument:str
    pitch:int=Field(ge=0,le=127,default=67)
    velocity:int=Field(ge=1,le=127,default=89)
    controls:dict[str,float]=Field(default_factory=dict)
    length:float=Field(default=2.4,ge=.04,le=8)
@app.post('/api/audition')
def demo(a:Audition):
    key=a.instrument
    if key.startswith('vst:'):
        x=worker.execute(audition_vst,key[4:],a.pitch,a.velocity,a.controls,a.length)
    else:
        tr=Track(name='试听',instrument=key)
        x=synth(voice(tr,[0,a.pitch,a.length,a.velocity],0,Tempo(60,[])))
    return Response(wav_bytes(x),media_type='audio/wav')

@lru_cache(4)
def ir(decay,pre,hall):
    return worker.execute(worker.impulse,decay,pre,hall)

@app.get('/api/room')
def room(decay:float=Query(2.65,ge=.2,le=8),pre:float=Query(27,ge=0,le=180),hall:Literal['Hall','Chamber','Classic','Plate','Lyons','Spokane']='Hall'):
    return Response(ir(decay,pre,hall),media_type='audio/wav')

@app.get('/api/plugin')
def plugin(name:str):
    if name not in [item['name'] for item in plugins_list()]:raise ValueError('请先扫描插件')
    return worker.execute(plugins.describe,name)

@app.post('/api/scan')
def scan():
    found={};failed=[]
    for name in plugins.locations():
        try:
            result=subprocess.run([sys.executable,'-m','tools.scan_plugin',name],capture_output=True,cwd=ROOT,timeout=22,
                    creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            if result.returncode:raise ValueError('加载失败')
            found[name]=json.loads(result.stdout.split(b'NACRE_RESULT=')[-1].splitlines()[0])
        except Exception:failed.append(name)
    save_atomic(CACHE/'vst-index.json',found);plugins_list.cache_clear()
    return dict(plugins=plugins_list(),failed=failed)


@app.post('/api/freeze')
def freeze(p:Project):
    if len(p.tracks)!=1:raise ValueError('请指定一条轨道')
    check_project(p)
    tr=p.tracks[0]
    sec=p.clock().seconds(p.end)+max(3.5,p.master.decay*1.55+1.1)
    if sec>480:raise ValueError('插件预渲染单轨需要小于 8 分钟')
    code=hashlib.sha256(p.model_dump_json().encode()).hexdigest()[:24]
    out=print_dir/(code+'.wav')
    with freeze_lock:
        if not out.exists():
            paths=sorted(print_dir.glob('*.wav'),key=lambda x:x.stat().st_mtime)
            total=sum(x.stat().st_size for x in paths)
            for old in paths:
                if total<512*1024**2:break
                size=old.stat().st_size
                try:old.unlink();total-=size
                except OSError:pass
            worker.execute(worker.freeze_to,p,out,MEDIA)
    return FileResponse(out,media_type='audio/wav')

class RenderRequest(Data):
    project:Project
    stems:bool=False
    mp3:bool=True
    flstudio:bool=False

def do_render(j,opts,dst):
    progress_file=CACHE/(j+'.progress')
    cancel_file=CACHE/(j+'.cancel')
    try:
        from concurrent.futures import ProcessPoolExecutor
        import multiprocessing
        with ProcessPoolExecutor(1,mp_context=multiprocessing.get_context('spawn')) as pool:
            future=pool.submit(worker.render_to,opts.project,dst,opts.stems,opts.mp3,progress_file,cancel_file,MEDIA,opts.flstudio)
            while not future.done():
                if jobs[j].get('cancel'):cancel_file.touch(exist_ok=True)
                if progress_file.exists():
                    try:jobs[j].update(json.loads(progress_file.read_bytes()))
                    except (OSError,ValueError):pass
                try:future.result(timeout=.2)
                except TimeoutError:continue
            result=future.result()
        jobs[j].update(status='done',master=result,name=dst.name,progress=1,message='完成',files=[f.name for f in dst.iterdir() if f.is_file()])
    except Exception as e:
        if not isinstance(e,InterruptedError):traceback.print_exc()
        jobs[j].update(status='cancelled' if isinstance(e,InterruptedError) else 'failed',message=str(e)[:320])
    finally:
        progress_file.unlink(missing_ok=True);cancel_file.unlink(missing_ok=True)

@app.post('/api/render')
def render(opts:RenderRequest):
    check_project(opts.project)
    with job_lock:
        if any(item['status']=='active' for item in jobs.values()):raise HTTPException(409,'另一个工程正在导出')
        for k in list(jobs)[:-16]:jobs.pop(k)
        j=uid()
        dst=EXPORTS/(slug(opts.project.title)+' '+time.strftime('%Y%m%d-%H%M%S')+'-'+j[:4])
        jobs[j]=dict(status='active',message='准备中',progress=0,id=j)
        POOL.submit(do_render,j,opts,dst)
        return dict(id=j)

@app.get('/api/job/{j}')
def job(j:str):
    if j not in jobs:raise HTTPException(404,'导出任务不存在')
    return dict(jobs[j])

@app.post('/api/cancel/{j}')
def cancel(j:str):
    if j in jobs:jobs[j]['cancel']=True
    return {'ok':True}

def get_path(folder,name=None):
    parts=folder.split('/')
    if len(parts)>2 or any(Path(s).name!=s or s in ('','..','.') or ':' in s or chr(92) in s for s in parts):raise HTTPException(404)
    root=(EXPORTS/folder).resolve()
    if not root.is_relative_to(EXPORTS) or not (root/'mix.json').exists():raise HTTPException(404)
    if not name:return root
    if Path(name).name!=name or ':' in name:raise HTTPException(404)
    file=(root/name).resolve()
    if not file.exists() and name in ('Nacre_Live.zip','Nacre_MIDI.zip','Nacre_Notes.zip','Nacre_Stems.zip'):
        file=(root/'FL Studio'/Path(name).stem.split('_')[1]/name).resolve()
    if not file.is_file() or not file.is_relative_to(root):raise HTTPException(404)
    return file

@app.get('/api/file')
def download(folder:str,file:str):
    return FileResponse(get_path(folder,file),filename=file)

@app.post('/api/folder')
def reveal(kind:Literal['exports','plugins','projects','media']='exports',folder:str=''):
    path=get_path(folder) if folder else dict(exports=EXPORTS,plugins=plugins.PLUGINS,projects=PROJECTS,media=MEDIA)[kind]
    if sys.platform=='win32':os.startfile(str(path))
    return dict(path=str(path))

@app.get('/studio')
@app.get('/studio/')
@app.get('/')
def home():return FileResponse(ROOT/'studio/index.html',headers={'Cache-Control':'no-cache'})

app.mount('/studio',StaticFiles(directory=ROOT/'studio'),name='studio')

