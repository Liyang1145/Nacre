"""Browser fallback for Windows machines without the WebView2 desktop control."""
import threading,webbrowser,time,socket
import uvicorn
from engine.api import app
def main():
    sock=socket.socket()
    try:sock.bind(('127.0.0.1',17843))
    except OSError:sock.bind(('127.0.0.1',0))
    server=uvicorn.Server(uvicorn.Config(app,log_level='warning'))
    url='http://127.0.0.1:'+str(sock.getsockname()[1])+'/'
    def show():
        while not server.started:time.sleep(.08)
        print('Nacre  '+url+'   Ctrl+C 结束本地服务')
        webbrowser.open(url)
    threading.Thread(target=show,daemon=True).start()
    server.run(sockets=[sock])
if __name__=='__main__':main()

