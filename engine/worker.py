"""Keep all interactive JUCE processing on a stable process main thread.

Pedalboard may need to recreate a plug-in when the sample rate or state
changes. Calling that code on arbitrary ASGI request threads breaks Dexed.
"""
from concurrent.futures import ProcessPoolExecutor
from concurrent.futures.process import BrokenProcessPool
from threading import Lock
from pathlib import Path
import sys,os,multiprocessing
from . import RATE,CACHE

_pool=None
_lock=Lock()
def _worker():
    global _pool
    with _lock:
        if _pool is None:
            _pool=ProcessPoolExecutor(1,mp_context=multiprocessing.get_context('spawn'))
        return _pool

def execute(task,*args):
    global _pool
    pool=_worker()
    try:
        return pool.submit(task,*args).result(timeout=180)
    except BrokenProcessPool as exc:
        with _lock:
            if pool is _pool:
                _pool.shutdown(wait=False,cancel_futures=True)
                _pool=None
        raise RuntimeError('插件进程异常退出。已隔离该次处理，可移除问题插件后重试。') from exc
    except TimeoutError as exc:
        with _lock:
            if pool is _pool:
                _pool.terminate_workers() if hasattr(_pool,'terminate_workers') else _pool.shutdown(wait=False,cancel_futures=True)
                _pool=None
        raise RuntimeError('插件响应超时') from exc

def impulse(decay,pre,algorithm):
    from . import plugins
    import numpy as np
    from .voices import wav_bytes
    p=plugins.hall(decay,pre,algorithm)
    x=np.zeros((2,int(RATE*min(9,decay*1.52+.48))),dtype='f');x[:,0]=1
    return wav_bytes(p(x,RATE).T,subtype='FLOAT')

def freeze_to(p,out,media):
    from . import voices
    from .render import scratch,play_notes,process_track,write_wave
    voices.MEDIA=media
    sec=p.clock().seconds(p.end)+max(3.5,p.master.decay*1.55+1.1)
    with scratch(out.with_suffix('.pcm'),round(sec*RATE)) as x:
        play_notes(p.tracks[0],p.clock(),x)
        process_track(p.tracks[0],p.clock(),x,p.bpm,inserts_only=True)
        f=out.with_suffix('.tmp')
        write_wave(f,x,'FLOAT')
        f.replace(out)

def render_to(project,dst,stems,mp3,progress_file,cancel_file,media,flstudio=False):
    from .render import bounce
    from .project import save_atomic
    from . import voices
    voices.MEDIA=media
    def progress(pct,text):
        if cancel_file.exists():raise InterruptedError('已取消导出')
        try:save_atomic(progress_file,dict(progress=round(pct,4),message=text))
        except PermissionError:pass
    if not flstudio:return bounce(project,dst,stems,mp3,progress)['master']
    from .fl_bridge import write_score,write_layers
    from .fl_edit import write_editable
    from .flp_binary import find_template
    from tempfile import TemporaryDirectory
    find_template()
    # Keep a cancellable export together on the destination volume.
    with TemporaryDirectory(prefix='.exchange-',dir=dst.parent)as tmp:
        folder=Path(tmp)/'print'
        info=bounce(project,folder,True if stems else 'flac',mp3,lambda k,m:progress(k*.68,m))
        progress(.69,'写入 FL Studio 钢琴卷帘和速度事件')
        note=write_score(project,folder/'FL Studio'/'Notes')
        progress(.695,'写入 FL Studio 可编辑分段和独立控制轨')
        midi=write_editable(project,folder/'FL Studio'/'MIDI')
        lay=write_layers(project,folder,folder/'FL Studio'/'Stems',lambda k,m:progress(.70+.29*k,m))
        for name in ('MIDI','Notes','Stems'):
            (folder/'FL Studio'/name/('Nacre_'+name+'.zip')).replace(folder/('Nacre_'+name+'.zip'))
        if not stems:
            # Move the temporary printed inputs back to the private staging
            # directory. Only the requested FL projects are published.
            (folder/'Stems').replace(Path(tmp)/'intermediate')
        info['flstudio']={'notes':note,'midi':midi,'layers':lay}
        save_atomic(folder/'mix.json',info)
        progress(.999,'校验并保存 FL Studio 工程')
        if dst.exists():raise FileExistsError(str(dst))
        folder.replace(dst)
        return info['master']

