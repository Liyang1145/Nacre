"""Each desktop instance owns a loopback server. Let active bounces finish on close."""
from . import ROOT,CACHE
import os,sys,threading,socket,time,logging
import uvicorn,psutil
from . import api

def main(pid):
    log=(CACHE/'desktop.log').open('a',encoding='utf8',buffering=1)
    sys.stdout=sys.stderr=log
    launch=CACHE/f'ready-{pid}.txt'
    parent=psutil.Process(pid)
    s=socket.socket(socket.AF_INET,socket.SOCK_STREAM)
    try:s.bind(('127.0.0.1',17842))
    except OSError:s.bind(('127.0.0.1',0))
    s.set_inheritable(False)
    server=uvicorn.Server(uvicorn.Config(api.app,log_level='warning',access_log=False,log_config=None))
    def watch():
        while not server.started and parent.is_running():time.sleep(.05)
        launch.write_text('http://127.0.0.1:'+str(s.getsockname()[1])+'/',encoding='utf8')
        while parent.is_running() or any(j['status']=='active' for j in list(api.jobs.values())):time.sleep(.55)
        server.should_exit=True
    threading.Thread(target=watch,daemon=True).start()
    try:server.run(sockets=[s])
    finally:launch.unlink(missing_ok=True)
if __name__=='__main__':main(int(sys.argv[1]))

