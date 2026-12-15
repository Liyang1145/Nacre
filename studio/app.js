import {$,$$,api,icon,esc,opts,cnkey,pad,pitch,clamp,round,drag,btn,toast,error,status,menu,below,modal,close,download,wire,setupIcons,paintRange,isTyping,fmtTime} from './ui.js'
import {S,Keys,Meters,on,emit,snapshot,dirty,current,choose,tracks,header,bar,total,seconds,beatAt,setPrimary,setRange,history,makeTrack,install,empty,commit,setBank,normalize} from './state.js'
import {stop,play,seek,mixNow,restart,meters,record,midi,mic,keyDown,keyUp,releaseKeys,updateRoom,warmRoom} from './audio.js'
import {playlist,drawPlaylist,headsUI,cursor,tool,trackMenus} from './playlist.js'
import {selectDock,editor,editorCursor,sizeEditor,edit,centerRoll,toggleDock,refreshMixer} from './editor.js'
import {generate,side,showSide,collapse,addInstrument,masterDialog,finishPreview} from './panels.js'
setupIcons()
const appTitle='Nacre'
let ready=false,pending=0,jobId='',clipboardId='',sessionKeys=new Map()
function reset(){
 S.selection.clear();S.clip=null;S.plan=null
 if(!tracks().some(t=>t.id===S.selected))setPrimary(tracks()[0]?.id||'')
 if(!tracks().length&&!S.preview)S.ai.action='piece'
 $('#work').classList.toggle('testing',!!S.preview)
 $('#ascroll').scrollTop=0
 setRange(...S.range)
 header();side();playlist();editor(true,true);mixNow()
 updateRoom().catch(error)
 const missing=tracks().find(t=>t.instrument.startsWith('vst:')&&!S.bank[t.instrument])
 if(missing)toast('缺少 '+missing.instrument+'，可编辑音符，播放前请替换音色')
 status((tracks().some(t=>S.bank[t.instrument]?.preview)?'合成预览 · ':'')+S.p.title+' · '+S.p.bars+' 小节  /  '+tracks().reduce((n,t)=>n+t.notes.length,0).toLocaleString()+' 个音符  /  '+fmtTime(seconds(total())).slice(0,5))
}
function resize(){
 if(!S.p||pending)return
 pending=requestAnimationFrame(()=>{pending=0;playlist(false);sizeEditor()})
}
function changed({tr,reset:reflow}){
 if(reflow){reset();restart();return}
 header();playlist();editor(false);side();restart()
}
function chose(recenter){
 headsUI();drawPlaylist()
 if(S.dock==='mixer')refreshMixer()
 else editor(recenter,true)
 $('#curr').value=S.selected
 if(S.side==='inspector')side()
 if($('#aiTarget'))$('#aiTarget').value=S.selected
}
function undo(back){
 if(S.preview)return
 stop()
 if(history(back)){reset();toast(back?'已撤销':'已重做')}
}
function ask(title,txt,ok,fn){
 modal(title,'<p>'+esc(txt)+'</p><div class="actions">'+btn('no','取消')+btn('yes',ok,'','class="primary"')+'</div>')
 $('#no').onclick=close;$('#yes').onclick=()=>{close();fn()}
}
function inputBox(title,prompt,value,fn){
 modal(title,'<form id="editName"><label class="field">'+esc(prompt)+'<input type="text" required maxlength="88" id="newTitle" value="'+esc(value)+'"></label><div class="actions"><button type="submit" class="primary">确定</button></div></form>')
 $('#newTitle').select()
 $('#editName').onsubmit=e=>{e.preventDefault();const v=$('#newTitle').value.trim();if(v){close();fn(v)}}
}
function rename(tr){
 inputBox('重命名轨道','名称',tr.name,v=>{snapshot();tr.name=v;commit(tr)})
}
async function save(copy=false){
 if(S.preview)return toast('请先采用或放弃 AI 方案')
 const v=S.version
 const r=await api('save?copy='+copy,S.p)
 S.info.projects=r.projects
 if(S.version===v){S.dirty=false;S.p.title=r.name}
 header();toast('已保存到 projects · '+r.name+'.nacre')
}
function newProject(){
 modal('新建工程','<label class="field">名称<input id="pname" maxlength="78" value="未命名乐章"></label>'+
  '<div class="split"><label>调性<select id="pkey">'+opts(Keys,'D minor')+'</select></label><label>拍号<select id="psig">'+opts(Meters,'3/4')+'</select></label></div>'+
  '<div class="split"><label>速度<input id="pbpm" type="number" value="108" min="30" max="300"></label><label>小节数<input id="pbars" type="number" min="1" max="512" value="16"></label></div>'+
  '<label class="field">起始配置<select id="template"><option value="quartet">室内乐 · 钢琴、长笛与弦乐</option><option value="single">单轨钢琴</option><option value="blank">纯空白</option></select></label>'+
  '<div class="actions">'+btn('create','创建工程','','class="primary"')+'</div>')
 $('#create').onclick=()=>{
  const p=empty($('#pname').value.trim()||'未命名乐章')
  Object.assign(p,{key:$('#pkey').value,meter:$('#psig').value,bpm:clamp(+$('#pbpm').value||108,30,300),bars:clamp(Math.round(+$('#pbars').value||16),1,512)})
  const list={blank:[],single:['steinway'],quartet:['steinway','FluteExpVib','ViolinEnsSusVib','CelloEnsSusVib']}[$('#template').value]
  p.tracks=list.map(k=>makeTrack(k))
  close();replaceProject(p,false)
 }
}
function replaceProject(p,saved=true){
 stop();snapshot();install(p,false);S.dirty=!saved
 S.ai.action=p.tracks.some(t=>t.notes.length)?'rewrite':'piece';S.ai.chords='';S.ai.rhythm=false
 S.side=S.info.model?'ai':'bank';S.loop=false;S.fit=true
 reset()
}
async function projects(){
 const r=await api('projects')
 S.info.projects=r.projects;S.info.exports=r.exports
 modal('打开工程','<div class="projectlist">'+r.projects.map((p,i)=>'<button data-file="'+i+'">'+icon('note')+'<span>'+esc(p.name)+'</span><small>'+new Date(p.mtime*1000).toLocaleString('zh-CN')+'</small></button>').join('')+
 '</div><div class="actions">'+btn('recovery','恢复自动备份')+btn('browseLocal',icon('folder')+'从文件打开','','class="primary"')+'</div>')
 const open=async(q)=>{const p=await api('project?'+q);close();replaceProject(p,!q.includes('recovery'))}
 $$('[data-file]').forEach(b=>b.onclick=()=>open('name='+encodeURIComponent(r.projects[b.dataset.file].name)))
 $('#recovery').onclick=()=>open('recovery=true')
 $('#browseLocal').onclick=()=>{close();$('#file').click()}
}
function files(){
 below($('#files'),[
  ['新建工程',newProject,'','plus'],['打开工程',projects,'Ctrl+O','folder'],
  ['导入 FLP / ZIP / MIDI / 音频',()=>$('#file').click(),'Ctrl+I','audio'],
  '-', ['保存工程',()=>save(),'Ctrl+S','save'],
  ['另存为',()=>inputBox('另存为','工程名称',S.p.title+' 副本',async v=>{snapshot();S.p.title=v;dirty();await save(S.info.projects.some(p=>p.name===v))}),'','copy'],
  ['工程设置',()=>chords(),'','settings'],['重命名工程',()=>inputBox('工程名称','新名称',S.p.title,v=>{snapshot();S.p.title=v;dirty()})],
  '-', ['导出与历史',exportsDialog,'Ctrl+E','export'],['打开工程目录',()=>api('folder?kind=projects',{}),'','folder'],['使用帮助',help,'?','help']])
}
async function importFile({file,pos}){
 if(!file||S.preview)return
 const d=new FormData();d.append('file',file)
 status('读取 '+file.name+'…')
 const r=await api('import',d)
 if(r.kind==='audio'){
  snapshot()
  const t=makeTrack(r.instrument,r.name);t.gain=0;t.send=0
  const b=pos??S.beat
  t.notes=[[b,60,beatAt(seconds(b)+r.seconds)-b,100]]
  tracks().push(t);setPrimary(t.id);commit(t,true)
  $('#ascroll').scrollTop=$('#ascroll').scrollHeight;showSide('inspector')
  return
 }
 if(r.flstudio){
  const f=r.flstudio
  const info='<p>'+esc(r.project.title)+' · FL '+esc(f.version)+'</p><p>'+r.project.tracks.length+' 轨 · '+f.notes+' 个事件 · '+f.patterns+' 个 Pattern · '+f.ppq+' PPQ</p>'
  const notice=(f.live_instances?'<p>Nacre Live · 已读回 '+f.live_instances+' 个插件的音色选择。</p>':'')+(f.editable?'<p>已关联原 FL 编排。编辑后按 Ctrl+E 可写回 FLP 副本。</p>':'')+f.warnings.map(s=>'<p>'+esc(s)+'</p>').join('')+(f.restored?'<p>已核对 FL 当前音符，并恢复匹配的 Nacre 音色及演奏参数。</p>':'')
  modal('导入 FL Studio 工程',info+notice+'<div class="actions">'+btn('cancelFL','取消')+btn('openFL','作为新工程','','class="primary"')+'</div>')
  $('#cancelFL').onclick=close
  $('#openFL').onclick=()=>{
   const used=new Set(S.info.projects.map(x=>x.name))
   used.add(S.p.title)
   if(used.has(r.project.title)){
    const base=r.project.title.slice(0,59)+' · FL 修订'
    let name=base,i=2
    while(used.has(name))name=base+' '+i++
    r.project.title=name
   }
   close();replaceProject(r.project,false)
  }
  return
 }
 if(!tracks().length||file.name.endsWith('.nacre'))return replaceProject(r.project,false)
 modal('导入乐谱','<p>'+esc(r.project.title)+' · '+r.project.tracks.length+' 轨 · '+r.project.bars+' 小节</p><div class="actions">'+btn('loadAsNew','作为新工程')+btn('loadHere','追加到播放头','','class="primary"')+'</div>')
 $('#loadAsNew').onclick=()=>{close();replaceProject(r.project,false)}
 $('#loadHere').onclick=()=>{
  if(tracks().length+r.project.tracks.length>96)return toast('已达 96 轨上限')
  close();snapshot()
  for(const t of r.project.tracks){
   const nt={...t,id:makeTrack(t.instrument).id}
   for(const n of nt.notes)n[0]+=S.beat
   nt.cuts=nt.cuts.map(x=>x+S.beat)
   for(const lane of Object.values(nt.auto))for(const n of lane)n[0]+=S.beat
   normalize(nt);tracks().push(nt)
  }
  commit(null,true)
 }
}
function chords(at=null){
 const p=S.p
 const points=arr=>arr.map(([b,v])=>round(1+b/bar(),4)+' '+v).join('\n')
 const lines=[];for(let i=0;i<p.chords.length;i+=8)lines.push(p.chords.slice(i,i+8).map(x=>x||'_').join('  '))
 modal('乐谱与速度图','<div class="split four"><label>调性<select id="tKey">'+opts(Keys,p.key)+'</select></label>'+
 '<label>拍号<select id="tSig">'+opts(Meters,p.meter)+'</select></label><label>初始 BPM<input id="tBpm" type="number" value="'+p.bpm+'" min="30" max="300"></label>'+
 '<label>小节数<input id="tBars" type="number" value="'+p.bars+'" min="1" max="512"></label></div>'+
 '<label class="field">和弦 · 每小节一个，空格分隔，_ 留空<textarea id="chords" rows="5" placeholder="Dm  Gm  A7  Dm">'+esc(lines.join('\n'))+'</textarea></label>'+
 '<div class="split"><label>段落 · 小节号和名称<textarea id="marks" rows="7" placeholder="1 引子&#10;9 展开">'+esc(points(p.marks))+'</textarea></label>'+
 '<label>变速 · 小节号和 BPM<textarea rows="7" id="tempos" placeholder="5 100&#10;8.5 96">'+esc(points(p.tempo))+'</textarea></label></div>'+
 '<p>速度图可用小数小节。调性和和弦会引导后续生成，已有音符保持原音高和拍点。</p>'+
 '<div class="actions">'+btn('adjust','应用设置','','class="primary"')+'</div>',true)
 if(at!=null){
  const a=Array.from($('#chords').value.matchAll(/\S+/g))[at]
  if(a){$('#chords').focus();$('#chords').setSelectionRange(a.index,a.index+a[0].length)}
 }
 $('#adjust').onclick=()=>{
  const [n,d]=$('#tSig').value.split('/').map(Number),size=n*4/d
  const bars=clamp(Math.round(+$('#tBars').value),1,512)
  function parse(id,tempo=false){
   const out=[]
   for(const line of $(id).value.split('\n').filter(v=>v.trim())){
    const m=line.trim().match(/^([\d.]+)\s+(.+)$/)
    if(!m||!Number.isFinite(+m[1])||+m[1]<1||tempo&&!(+m[2]>=30&&+m[2]<=300))throw new Error('请检查这一行 '+line)
    const a=round((+m[1]-1)*size,3)
    if(a<bars*size)out.push([a,tempo?+m[2]:m[2].trim().slice(0,96)])
   }
   return [...new Map(out)].sort((a,b)=>a[0]-b[0])
  }
  let marks,tempo
  try{marks=parse('#marks');tempo=parse('#tempos',true)}catch(e){alert(e.message);return}
  const max=tracks().reduce((n,t)=>Math.max(n,...t.notes.map(x=>x[0]+x[2])),0)
  if(bars*size+.001<max)return alert('现有音符超出新长度，至少需要 '+Math.ceil(max/size)+' 小节。')
  snapshot();Object.assign(p,{key:$('#tKey').value,meter:$('#tSig').value,bpm:clamp(+$('#tBpm').value,30,300),bars,marks,tempo:tempo.filter(x=>x[0]>0),
    chords:$('#chords').value.trim().split(/[\s|,，]+/).slice(0,bars).map(q=>q==='_'?'':q.slice(0,24))})
  setRange(0,Math.min(total(),8*bar()));S.fit=true;close();commit(null,true)
 }
}
function chooseRange(){
 modal('小节选区','<div class="split"><label>起始<input type="number" id="rangeA" min="1" value="'+(Math.floor(S.range[0]/bar())+1)+'"></label>'+
 '<label>结束（含）<input type="number" id="rangeB" value="'+Math.ceil(S.range[1]/bar())+'"></label></div>'+
 '<div class="actions">'+btn('allTime','全曲')+btn('applyRange','应用','','class="primary"')+'</div>')
 function range(a,b){close();setRange(a,b);drawPlaylist();centerRoll(a,b,true);seek(a,true)}
 $('#allTime').onclick=()=>range(0,total())
 $('#applyRange').onclick=()=>{
  const a=clamp((Math.floor(+$('#rangeA').value)-1)*bar(),0,total()-bar())
  range(a,clamp(Math.floor(+$('#rangeB').value)*bar(),a+bar(),total()))
 }
}
function exportCard(d){
 return '<article><strong>'+esc(d.title||d.name)+'</strong><small> '+round(d.master.lufs,1)+' LUFS · '+round(d.master.truePeak,1)+' dBTP</small><div class="row">'+
  ['mp3','wav','flac','mid','nacre'].map(k=>{
   const f=d.files.find(f=>f.endsWith('.'+k))
   return f?'<a download href="/api/file?folder='+encodeURIComponent(d.name)+'&amp;file='+encodeURIComponent(f)+'">'+k.toUpperCase()+'</a>':''
  }).join('')+d.files.filter(f=>['Nacre_Live.zip','Nacre_MIDI.zip','Nacre_Notes.zip','Nacre_Stems.zip'].includes(f)).map(f=>'<a download href="/api/file?folder='+encodeURIComponent(d.name)+'&amp;file='+encodeURIComponent(f)+'">'+(f.includes('Live')?'FL · Nacre Live':f.includes('MIDI')?'FL 钢琴卷帘':f.includes('Notes')?'FL 整轨谱':'FL 音频')+'</a>').join('')+btn('',icon('folder'),'打开所在目录','data-folder="'+esc(d.name)+'"')+'</div></article>'
}
async function exportsDialog(){
 const r=await api('projects')
 const liveCount=tracks().filter(t=>r.live?.includes(t.instrument)).length
 const m=modal('导出与缩混','<h3>'+esc(S.p.title)+'</h3><p>'+ (tracks().some(t=>S.bank[t.instrument]?.preview)?'当前工程含合成预览音色。':'')+'48 kHz / 24 bit WAV、MIDI、工程副本和测量报告会写入独立目录。</p>'+
  '<label class="check"><input type="checkbox" id="mp3" checked>同时生成 320 kbps MP3</label><label class="check"><input type="checkbox" id="stems">导出 32 位浮点分轨和独立混响返回</label>'+
  '<label class="check"><input type="checkbox" id="flstudio">渲染时附带 FL 分段乐谱、整轨谱和音频分轨</label>'+
  '<h4>FL Studio · 钢琴卷帘</h4><small>每段独立可改音高、力度、位置和长度。控制事件单列。内置采样供试听，可在 FL 内替换。改好后用 Ctrl+I 导回 FLP 或 ZIP。</small>'+
  '<div class="actions"><label>每段 <select id="flBars">'+[1,2,4,8,16,32].map(n=>'<option'+(n===4?' selected':'')+'>'+n+'</option>').join('')+'</select> 小节</label>'+btn('editFL','导出 FL 可编辑工程 ZIP','','class="primary"')+'</div>'+
  (liveCount?'<h4>Nacre Live · 实时乐器</h4><small>可直接加载 '+liveCount+' / '+tracks().length+' 个声部。'+(liveCount<tracks().length?'其余保留卷帘与简化预听。':'')+'在 FL 内改音即可试听。项目使用这台电脑的本地插件及音色库。</small><div class="actions">'+btn('liveFL','导出 FL 实时乐器工程 ZIP','','class="primary"')+'</div>':'')+
  (S.p.flSource?'<p>保留原 FLP 的插件、路由与编排，更新可定位的音符及已关联的 Nacre Live 音色。引用外部采样的副本请放在原采样旁。</p><div class="actions">'+btn('flReturn','写回 FLP 副本')+'</div>':'')+
  '<div class="actions">'+btn('onlyFL','FL 整轨谱 ZIP')+btn('onlyMidi','仅下载 MIDI')+btn('render',icon('export')+'开始导出','','class="primary"')+'</div>'+
  '<div id="job"></div><h4>已有导出</h4><div class="exports">'+r.exports.slice(0,15).map(exportCard).join('')+'</div>',true)
 for(const b of $$('[data-folder]',m))b.onclick=()=>api('folder?folder='+encodeURIComponent(b.dataset.folder),{})
 $('#onlyMidi').onclick=async()=>download(URL.createObjectURL(await api('midi',S.p,'blob')),S.p.title+'.mid')
 if($('#flReturn'))$('#flReturn').onclick=async()=>{
  const b=$('#flReturn');b.disabled=true
  try{const blob=await api('fl-original',S.p,'blob');download(URL.createObjectURL(blob),S.p.title+' - Nacre 修订.flp')}
  catch(e){error(e)}finally{b.disabled=false}
 }
 if($('#liveFL'))$('#liveFL').onclick=async()=>{
  const b=$('#liveFL');b.disabled=true
  try{
   status('正在连接 Nacre Live 乐器…')
   const file=await api('fl-studio?live=true&bars='+$('#flBars').value,S.p,'blob')
   download(URL.createObjectURL(file),S.p.title+' - FL Live.zip')
   status('已打包 '+liveCount+' 个 Nacre Live 声部')
  }catch(e){error(e)}finally{b.disabled=false}
 }
 $('#editFL').onclick=async()=>{
  const b=$('#editFL');b.disabled=true
  try{
   status('正在核对 FL 钢琴卷帘和播放列表…')
   const blob=await api('fl-studio?editable=true&bars='+$('#flBars').value,S.p,'blob')
   download(URL.createObjectURL(blob),S.p.title+' - FL MIDI.zip');status('可编辑 FL 工程已打包')
  }catch(e){error(e)}finally{b.disabled=false}
 }
 $('#onlyFL').onclick=async()=>{
  const b=$('#onlyFL');b.disabled=true
  try{status('正在打包 FL Studio 乐谱…');const blob=await api('fl-studio',S.p,'blob')
   download(URL.createObjectURL(blob),S.p.title+' - FL Studio.zip');status('FL 乐谱已打包')}
  catch(e){error(e)}finally{b.disabled=false}
 }
 $('#render').disabled=!!jobId
 $('#render').onclick=async()=>{
  if(jobId)return
  $('#render').disabled=true
  const state=await api('render',{project:S.p,mp3:$('#mp3').checked,stems:$('#stems').checked,flstudio:$('#flstudio').checked})
  jobId=state.id;window.chrome?.webview?.postMessage('busy1');followJob()
 }
 if(jobId)drawJob({message:'导出进行中',progress:0})
}
function drawJob(j){
 if(!$('#job')||!$('#modal').open)return
 $('#job').innerHTML='<progress value="'+j.progress+'" max="1"></progress><div class="row">'+esc(j.message)+'<span class="spacer"></span>'+btn('cancel','取消')+'</div>'
 $('#cancel').onclick=()=>api('cancel/'+jobId,{})
}
async function followJob(){
 const j=await api('job/'+jobId)
 status(Math.round(j.progress*100)+'% · '+j.message)
 if(j.status==='active'){drawJob(j);setTimeout(followJob,470);return}
 jobId='';window.chrome?.webview?.postMessage('busy0')
 const done=j.status==='done'
 if($('#job')&&$('#modal').open)await exportsDialog()
 toast(done?'导出完成 · '+round(j.master.lufs,1)+' LUFS':j.message,!done)
 if(!done&&$('#job'))$('#job').textContent=j.message
}


function help(){
 const list=[
 ['空格 / Enter','播放或暂停 / 停止归位'],['Home / L / M','回到开头 / 循环选区 / 节拍器'],['Ctrl + O / S / E','打开 / 保存 / 导出'],['Ctrl + I / T','导入 MIDI 或音频 / 添加轨道'],['Ctrl + Z / Y','撤销 / 重做'],['Ctrl + Enter','生成 AI 试听方案'],['Ctrl + 滚轮','在鼠标处缩放时间线或卷帘'],['B / Tab / F','侧栏 / 编辑区 / 时间线适应全曲'],['1 / 2 / 3','片段选择 / 分割 / 擦除'],['Q / Alt + H','量化 / 人性化'],['Ctrl + A / C / V / D','全选音符 / 复制 / 粘贴 / 向后复制'],['↑ ↓ / Shift + ↑ ↓','移调半音 / 八度'],['R / Z / X','MIDI 录制 / 键盘降八度 / 升八度']]
 modal('Nacre · 操作指南','<p>拖动小节标尺可设选区，点击段落名可定位。双击片段打开卷帘，拖动音符右边缘调整时值，拖动下方竖线调整力度。右击片段、轨道或音符查看更多操作。</p>'+
 '<div class="keys">'+list.map(([a,b])=>'<kbd>'+a+'</kbd><span>'+b+'</span>').join('')+'</div><p>打开底栏键盘后，A W S E D F T G Y H U J K 对应 C 到高八度 C。步进格按住 Shift 点击可加重音。自动化左键加点，右键删除。</p>'+
 '<small>Nacre '+esc(S.info.version)+' · '+S.info.samples.toLocaleString()+' 份录音 · '+S.info.bank.length+' 种音色（含 '+S.info.bank.filter(b=>b.preview).length+' 种合成预览） · '+(S.info.model?'本地 MusicRNN':'未安装 MusicRNN')+'</small>',true)
}
function toggle(k){S[k]=!S[k];header();drawPlaylist()}
function keyEvent(e){
 if(!ready||$('#modal').open)return
 if(e.key==='Escape'){$('#context').hidden=true;if(S.preview)finishPreview(false);else{S.selection.clear();S.clip=null;drawPlaylist();editor()}return}
 if(isTyping(e)&&!(e.ctrlKey&&e.code==='Enter'))return
 const code=e.code,ctrl=e.ctrlKey||e.metaKey
 if(S.preview&&code!=='Space'&&code!=='Enter'&&code!=='Home')return
 const commands=ctrl?{
  KeyS:()=>save(),KeyO:projects,KeyI:()=>$('#file').click(),KeyT:()=>showSide('bank'),KeyE:exportsDialog,
  KeyZ:()=>undo(!e.shiftKey),KeyY:()=>undo(false),KeyA:()=>edit('all'),KeyC:()=>edit('copy'),KeyX:()=>edit('cut'),
  KeyV:()=>edit('paste'),KeyD:()=>edit('duplicate'),Enter:()=>{showSide('ai');generate()}
 }:{
  Space:play,Enter:()=>stop(true),Home:()=>seek(0,true),KeyB:collapse,Tab:toggleDock,KeyQ:()=>edit('quantize'),KeyL:()=>toggle('loop'),KeyM:()=>toggle('metro'),
  KeyF:()=>$('#fit').click(),KeyI:()=>showSide('inspector'),KeyR:record,Delete:()=>edit('delete'),Backspace:()=>edit('delete'),
  ArrowUp:()=>edit('transpose',e.shiftKey?12:1),ArrowDown:()=>edit('transpose',e.shiftKey?-12:-1),
  ArrowLeft:()=>seek(S.beat-(S.snap||.25),true),ArrowRight:()=>seek(S.beat+(S.snap||.25),true),
  Minus:()=>$('#minus').click(),Equal:()=>$('#plus').click(),Slash:help,
  F2:()=>current()&&rename(current()),Digit1:()=>tool('pick'),Digit2:()=>tool('cut'),Digit3:()=>tool('rubber')
 }
 if(e.altKey&&code==='KeyH'){e.preventDefault();edit('human');return}
 if(S.kbd&&!ctrl&&code.startsWith('Key')){
  const k='AWSEDFTGYHUJKOLP'.indexOf(code.slice(3))
  if(['KeyX','KeyZ'].includes(code)){S.octave=clamp(S.octave+(code==='KeyX'?1:-1),0,7);header();return}
  if(k>=0){
   e.preventDefault()
   if(!e.repeat){const n=12*(S.octave+1)+k;sessionKeys.set(code,n);keyDown(n)}
   return
  }
 }
 if(commands[code]){e.preventDefault();if(!e.repeat||code.startsWith('Arrow'))commands[code]()}
}
function setup(){
 on('changed',changed);on('choose',chose);on('reset',reset);on('resize',resize)
 on('rename',rename);on('file',importFile);on('master',masterDialog);on('chords',chords)
 on('cursor',f=>{cursor(f);editorCursor()})
 on('side',showSide);on('dock',selectDock)
 on('clip',clip=>centerRoll(clip.a,clip.b,true))
 on('range',()=>{drawPlaylist();if($('#aiStart')&&!$('#aiStart').disabled)$('#aiStart').value=S.ai.start+1})
 on('recorded',()=>{playlist();editor(false)})
 on('mix',()=>{headsUI();drawPlaylist();refreshMixer();if(S.side==='inspector')side()})
 on('mixFinished',()=>{if(S.side==='inspector')side()})
 on('inspectorDone',()=>{if(S.dock==='mixer')editor(false,true)})
 wire(document,{
  '#prev':()=>seek(0,true),'#stop':()=>stop(true),'#play':play,'#metro':()=>toggle('metro'),'#loop':()=>toggle('loop'),'#follow':()=>toggle('follow'),
  '#rec':record,'#mic':mic,'#midi':midi,'#kbd':()=>{releaseKeys();toggle('kbd')},'#help':help,
  '#undo':()=>undo(true),'#redo':()=>undo(false),'#files':files,'#save':()=>save(),'#export':exportsDialog,
  '#signature':()=>chords(),'#mark':()=>chords(),'#editChords':()=>chords(),'#selection':chooseRange,
  '#meters':masterDialog,'#dismiss':close
 })
 $('#tempomap').ondblclick=()=>chords()
 $('#bpm').onchange=e=>{snapshot();S.p.bpm=clamp(+e.target.value||108,30,300);dirty();restart()}
 $('#bpm').onkeydown=e=>{if(e.key==='Enter')e.target.blur()}
 $('#file').onchange=e=>{const file=e.target.files?.[0];e.target.value='';importFile({file})}
 document.addEventListener('pointerdown',e=>{
  if(!e.target.closest('#context'))$('#context').hidden=true
  if(S.preview&&!e.target.closest('#panel,#play,#stop,#prev,#ruler,#help,#ascroll,#modal')){
   e.stopPropagation();e.preventDefault();toast('试听中 · 请先采用或放弃方案')
  }
 },true)
 document.addEventListener('click',e=>{
  if(S.preview&&!e.target.closest('#panel,#play,#stop,#prev,#ruler,#help,#modal')){e.stopPropagation();e.preventDefault()}
 },true)
 document.addEventListener('input',e=>{if(e.target.type==='range')paintRange(e.target)})
 window.onkeydown=keyEvent
 window.onkeyup=e=>{if(sessionKeys.has(e.code)){keyUp(sessionKeys.get(e.code));sessionKeys.delete(e.code)}}
 window.onblur=()=>{sessionKeys.clear();releaseKeys()}
 window.ondragover=e=>{e.preventDefault();document.body.classList.add('drag')}
 window.ondragleave=e=>{if(!e.relatedTarget)document.body.classList.remove('drag')}
 window.ondrop=e=>{e.preventDefault();document.body.classList.remove('drag');importFile({file:e.dataTransfer.files[0]})}
 window.addEventListener('resize',resize)
 new ResizeObserver(resize).observe($('#playlist'))
 new ResizeObserver(resize).observe($('#editor'))
 window.addEventListener('beforeunload',e=>{if(jobId||S.record||S.dirty&&S.saving===0){e.preventDefault();e.returnValue=''}})
 setInterval(()=>api('ping').catch(()=>status('本地引擎已断开，请重新启动 Nacre')),20000)
}
async function boot(){
 S.info=await api('start');setBank()
 if(!S.info.model)S.side='bank'
 let p=empty()
 if(S.info.default){
  try{p=await api('project?name='+encodeURIComponent(S.info.default))}
  catch(e){toast('默认工程无法打开，可用 Ctrl+O 选择其他工程 · '+e.message)}
 }else p.tracks=[makeTrack('steinway')]
 install(p,true);setup()
 S.ai.action=p.tracks.length?'counter':'piece'
 if(p.tracks.length&&p.title.startsWith('潮汐邮局')){setPrimary(p.tracks.find(t=>t.id==='tide_ob')?.id||p.tracks[0].id);setRange(4*bar(),12*bar())}
 selectDock('roll')
 reset()
 $('#splash').remove()
 ready=true
 requestAnimationFrame(meters);resize();warmRoom()
}
window.addEventListener('error',e=>{if(S.info)error(e.error||e.message)})
window.addEventListener('unhandledrejection',e=>error(e.reason))
boot().catch(e=>{error(e);$('#splash small').textContent=e.message})

