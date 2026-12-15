using System;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Runtime.InteropServices;
using System.Threading.Tasks;
using System.Windows.Forms;
using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.WinForms;
using System.Reflection;
[assembly: AssemblyTitle("Nacre")]
[assembly: AssemblyProduct("Nacre")]
[assembly: AssemblyDescription("Nacre · 本地管弦乐编曲工作站")]
[assembly: AssemblyVersion("0.9.0.0")]
class Studio : Form {
    readonly bool test;
    readonly string dir, tmp;
    string service;
    WebView2 surface;
    bool quit, busy, dirty;
    [DllImport("user32.dll")] static extern bool SetProcessDPIAware();
    [DllImport("dwmapi.dll")] static extern int DwmSetWindowAttribute(IntPtr handle,int attribute,ref int val,int size);
    [STAThread] static void Main(string[] args){
        SetProcessDPIAware();
        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);
        Application.Run(new Studio(Array.IndexOf(args,"--self-test")!=-1));
    }
    public Studio(bool selfTest){
        test=selfTest;
        dir=AppDomain.CurrentDomain.BaseDirectory;
        Directory.SetCurrentDirectory(dir);
        tmp=Path.Combine(dir,"_work");
        Directory.CreateDirectory(tmp);
        BackColor=Color.FromArgb(18,23,28);
        Icon=Icon.ExtractAssociatedIcon(Application.ExecutablePath);
        Text="Nacre";
        StartPosition=FormStartPosition.CenterScreen;
        Size=new Size(1440,920);
        MinimumSize=new Size(980,665);
        if(test){Opacity=0;ShowInTaskbar=false;}
        else WindowState=FormWindowState.Maximized;
        Label loading=new Label{Text="Nacre   ·   正在载入本地工作站…",TextAlign=ContentAlignment.MiddleCenter,Dock=DockStyle.Fill,Font=new Font("Microsoft YaHei UI",14),ForeColor=Color.FromArgb(151,231,207)};
        Controls.Add(loading);
        FormClosing+=(o,e)=>{
            if(quit||test||e.CloseReason!=CloseReason.UserClosing)return;
            if(busy||dirty){
                string text=busy?"导出将在后台继续。确定关闭工作站？":"当前工程尚未保存。关闭后可从自动备份恢复最近的改动。确定关闭？";
                e.Cancel=MessageBox.Show(this,text,"Nacre",MessageBoxButtons.YesNo,MessageBoxIcon.Information)!=DialogResult.Yes;
            }
        };
        Shown+=async(o,e)=>{
            try{await StartStudio();}
            catch(Exception ex){
                File.WriteAllText(Path.Combine(tmp,"desktop-error.log"),ex.ToString());
                if(!test)MessageBox.Show(this,"启动失败。可使用 Nacre.cmd 打开浏览器版。\n"+ex.Message,"Nacre");
                Environment.ExitCode=1;quit=true;Close();
            }
        };
    }
    async Task StartStudio(){
        int dark=1;
        DwmSetWindowAttribute(Handle,20,ref dark,4);
        int pid=Process.GetCurrentProcess().Id;
        string ready=Path.Combine(tmp,"ready-"+pid+".txt");
        if(File.Exists(ready))File.Delete(ready);
        string py=Path.Combine(dir,@".venv\Scripts\python.exe");
        var start=new ProcessStartInfo(py,"-X utf8 -u -m engine.desktop "+pid){
            WorkingDirectory=dir,UseShellExecute=false,CreateNoWindow=true,WindowStyle=ProcessWindowStyle.Hidden,
            RedirectStandardError=true,RedirectStandardOutput=true
        };
        var process=Process.Start(start);
        process.BeginOutputReadLine();
        process.ErrorDataReceived+=(s,e)=>{if(e.Data!=null)try{File.AppendAllText(Path.Combine(tmp,"startup.log"),e.Data+Environment.NewLine);}catch{}};
        process.BeginErrorReadLine();
        CoreWebView2Environment.SetLoaderDllFolderPath(Path.Combine(dir,"runtime"));
        var env=await CoreWebView2Environment.CreateAsync(null,Path.Combine(tmp,test?"test-window":"webview"),null);
        surface=new WebView2(){Dock=DockStyle.Fill,DefaultBackgroundColor=BackColor};
        Controls.Add(surface);surface.BringToFront();
        await surface.EnsureCoreWebView2Async(env);
        var core=surface.CoreWebView2;
        core.Settings.AreDefaultContextMenusEnabled=false;
        core.Settings.AreBrowserAcceleratorKeysEnabled=false;
        core.Settings.IsStatusBarEnabled=false;
        core.Settings.IsZoomControlEnabled=false;
        core.Settings.IsSwipeNavigationEnabled=false;
        core.DocumentTitleChanged+=(s,e)=>{Text=core.DocumentTitle;};
        core.NavigationStarting+=(s,e)=>{if(!e.Uri.StartsWith(service,StringComparison.OrdinalIgnoreCase))e.Cancel=true;};
        core.NewWindowRequested+=(s,e)=>{e.Handled=true;};
        core.WebMessageReceived+=(s,e)=>{
            string value=e.TryGetWebMessageAsString();
            if(value.StartsWith("dirty"))dirty=value=="dirty1";
            if(value.StartsWith("busy"))busy=value=="busy1";
        };
        Resize+=(s,e)=>ScaleSurface();
        ScaleSurface();
        for(int i=0;i<400;i++){
            if(process.HasExited)throw new Exception("本地引擎已退出，详见 _work/startup.log");
            if(File.Exists(ready)&&new FileInfo(ready).Length>8)break;
            await Task.Delay(75);
        }
        service=File.ReadAllText(ready).Trim();
        if(!service.StartsWith("http://127.0.0.1:"))throw new Exception("无法启动本地引擎");
        core.Navigate(service);
        if(test){
            bool checksStarted=false;
            for(int i=0;i<220;i++){
                await Task.Delay(180);
                string result=await core.ExecuteScriptAsync(@"(()=>{const n=document.querySelectorAll('.head').length;return n>0&&!document.querySelector('#splash')?{tracks:n,title:document.title,canvas:document.querySelector('#tracks').width,roll:!!document.querySelector('#ecanvas')}:null})()");
                if(result!="null"&&result.Length>20){
                    if(!checksStarted){
                        checksStarted=true;
                        await core.ExecuteScriptAsync(@"void (async()=>{ try {
                            const r=await fetch('/api/room?hall=Hall&decay=2.69&pre=22');
                            const ir=(await r.arrayBuffer()).byteLength;
                            const d=await (await fetch('/api/plugin?name=Dexed')).json();
                            const p=await fetch('/api/audition',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({instrument:'vst:Dexed',pitch:67,velocity:86,length:.5})});
                            const n=(await p.arrayBuffer()).byteLength;
                            window.smoke={irBytes:ir,vstBytes:n,dexed:Object.keys(d.parameters).length,ok:r.ok&&p.ok&&ir>300000&&n>60000};
                        }catch(e){window.smoke={error:String(e)}} })()");
                        continue;
                    }
                    string probe=await core.ExecuteScriptAsync("window.smoke||null");
                    if(probe=="null")continue;
                    if(!probe.Contains("\"ok\":true"))throw new Exception("音频测试失败 "+probe);
                    File.WriteAllText(Path.Combine(tmp,"desktop-test.json"),"{\"workspace\":"+result+",\"plugin\":"+probe+"}");
                    using(var image=File.Create(Path.Combine(tmp,"desktop-preview.png")))await core.CapturePreviewAsync(CoreWebView2CapturePreviewImageFormat.Png,image);
                    Environment.ExitCode=0;quit=true;Close();return;
                }
            }
            throw new Exception("启动自检超时");
        }
    }
    void ScaleSurface(){
        if(surface==null||surface.Width<100)return;
        using(var g=CreateGraphics()){
            double dpi=g.DpiX/96d;
            surface.ZoomFactor=Math.Min(1d,Math.Min(surface.Width/(dpi*1110),surface.Height/(dpi*678)));
        }
    }
}
