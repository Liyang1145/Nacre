"""Run integration probes against a disposable server and project collection."""
from contextlib import contextmanager
from pathlib import Path
import threading,time,socket
from tempfile import TemporaryDirectory
from engine import CACHE,PROJECTS,EXPORTS
from engine import api,project,voices
import uvicorn,shutil

@contextmanager
def server():
    with TemporaryDirectory(dir=CACHE,prefix='session-') as t:
        tmp=Path(t)
        for k in ['projects','exports','media','saves','preview']:(tmp/k).mkdir()
        for name in api.FACTORY:
            p=PROJECTS/(name+'.nacre')
            if p.is_file():shutil.copyfile(p,tmp/'projects'/p.name)
        saved=(api.PROJECTS,api.EXPORTS,api.SAVES,api.MEDIA,api.print_dir)
        api.PROJECTS=project.PROJECTS=tmp/'projects'
        api.EXPORTS=tmp/'exports'
        api.SAVES=tmp/'saves'
        api.MEDIA=voices.MEDIA=tmp/'media'
        api.print_dir=tmp/'preview'
        s=socket.socket()
        s.bind(('127.0.0.1',0))
        runner=uvicorn.Server(uvicorn.Config(api.app,log_level='warning',access_log=False))
        thr=threading.Thread(target=runner.run,kwargs={'sockets':[s]},daemon=True)
        try:
            thr.start()
            for i in range(120):
                if runner.started:break
                time.sleep(.05)
            yield 'http://127.0.0.1:'+str(s.getsockname()[1])+'/',tmp
        finally:
            runner.should_exit=True
            thr.join(15)
            for i in range(900):
                if not any(j['status']=='active' for j in list(api.jobs.values())):break
                time.sleep(.1)
            api.PROJECTS,api.EXPORTS,api.SAVES,api.MEDIA,api.print_dir=saved
            project.PROJECTS=api.PROJECTS;voices.MEDIA=api.MEDIA
if __name__=='__main__':
    from .playback import run
    with server() as (url,_tmp):run(url)

