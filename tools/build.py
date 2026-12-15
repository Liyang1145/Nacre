"""Build the x64 desktop entry point. The embedded workstation is local-only."""
import zipfile,hashlib,subprocess,struct,os
from engine import ROOT,CACHE
from playwright.sync_api import sync_playwright
import httpx
version='1.0.4370.26'
url=f'https://api.nuget.org/v3-flatcontainer/microsoft.web.webview2/{version}/microsoft.web.webview2.{version}.nupkg'
def build():
    os.chdir(ROOT)
    sdk=CACHE/'webview.nupkg'
    if not sdk.is_file():sdk.write_bytes(httpx.get(url,timeout=60).raise_for_status().content)
    assert hashlib.sha256(sdk.read_bytes()).hexdigest()=='1c0dacac84b70109b3fd42f90c53a0ba942abc3a87590d7a4e0ccd86e4a06cf4'
    runtime=ROOT/'runtime'
    runtime.mkdir(exist_ok=True)
    dlls=['Microsoft.Web.WebView2.Core.dll','Microsoft.Web.WebView2.WinForms.dll']
    with zipfile.ZipFile(sdk) as z:
        for f in dlls:(runtime/f).write_bytes(z.read('lib/net462/'+f))
        (runtime/'WebView2Loader.dll').write_bytes(z.read('runtimes/win-x64/native/WebView2Loader.dll'))
        (runtime/'WebView2-LICENSE.txt').write_bytes(z.read('LICENSE.txt'))
    ico=ROOT/'desktop/Nacre.ico'
    svg=(ROOT/'studio/nacre.svg').read_text()
    imgs=[]
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel='msedge',headless=True)
        page=browser.new_page()
        for n in (16,24,32,48,64,128,256):
            page.set_viewport_size(dict(width=n,height=n))
            page.set_content('<style>body{margin:0;background:transparent}svg{width:100%;height:100%;display:block;background:#131b20;border-radius:23%;padding:4%;box-sizing:border-box}</style>'+svg)
            imgs.append((n,page.screenshot(omit_background=True)))
        browser.close()
    with ico.open('wb') as f:
        f.write(struct.pack('<HHH',0,1,len(imgs)))
        offset=6+16*len(imgs)
        for n,b in imgs:
            f.write(struct.pack('<BBBBHHII',n%256,n%256,0,0,1,32,len(b),offset))
            offset+=len(b)
        for n,b in imgs:f.write(b)
    csc=os.path.join(os.environ['windir'],r'Microsoft.NET\Framework64\v4.0.30319\csc.exe')
    subprocess.run([csc,'/nologo','/codepage:65001','/target:winexe','/platform:x64','/optimize+','/out:Nacre.exe','/win32icon:desktop\\Nacre.ico',
                    '/reference:System.Windows.Forms.dll','/reference:System.Drawing.dll',*['/reference:runtime\\'+d for d in dlls],
                    r'desktop\Main.cs'],check=True)

if __name__=='__main__':build()

