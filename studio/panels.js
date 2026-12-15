import {$,$$,api,esc,icon,btn,glyph,opts,opt,toast,status,error,modal,close,below,clamp,num,round,fmtDb,fmtPan,percent,pitch,cnkey,pad,ranges,paintRange,wire} from './ui.js'
import {S,Keys,Meters,tracks,current,makeTrack,bar,total,choose,dirty,snapshot,commit,locked,setPrimary,setRange,emit,audible,header,normalize,setBank} from './state.js'
import {seek,play,stop,mixNow,audition,restart,updateRoom} from './audio.js'
import {toggleTrack,trackMenus} from './playlist.js'
const panel=$('#panel')
const titles={piece:'整曲生成',append:'续写',rewrite:'改写',counter:'对旋律',arrange:'配器',harmony:'配和弦'}
let filter='全部',source='全部',query='',favs=new Set(JSON.parse(localStorage.getItem('nacre.favs')||'[]'))
let modifying=false
const db=(n)=>Number(n).toFixed(2)
const hz=n=>n>=1000?round(n/1000,1)+' kHz':Math.round(n)+' Hz'
const sec=n=>round(n,2)+' s'
const controls={
 gain:['音量',-60,12,.1,fmtDb,0],pan:['声像',-1,1,.01,fmtPan,0],send:['混响发送',0,1,.01,percent,.3],delay:['附点延迟',0,1,.01,percent,0],
 low:['低频',-18,18,.1,fmtDb,0],mid:['中频',-18,18,.1,fmtDb,0],high:['高频',-18,18,.1,fmtDb,0],cutoff:['低通',250,20000,50,hz,20000],
 comp:['压缩',0,1,.01,percent,0],temperature:['创意度',.1,1.65,.01,db,.92],density:['织体密度',.05,1,.01,percent,.55],human:['人性化',0,1,.01,percent,.55],
 decay:['混响时长',.2,8,.01,sec,2.65],pre:['预延迟',0,180,1,n=>n+' ms',27],reverb:['混响返回',0,1,.01,percent,.66],
 target:['目标响度',-26,-10,.1,n=>Number(n).toFixed(1)+' LUFS',-16],offset:['起始偏移',0,1800,.01,sec,0]}
function slider(o,k){
 const [label,min,max,step,fmt]=controls[k]
 return '<label class="control" data-ctrl="'+k+'"><span>'+label+'</span><input type="range" min="'+min+'" max="'+max+'" step="'+step+'" value="'+o[k]+'"><output>'+fmt(o[k])+'</output></label>'
}
function slide(root,o,ai=false){
 for(const line of $$('.control',root)){
  const inp=$('input',line),label=$('output',line),k=line.dataset.ctrl,desc=controls[k]
  inp.onpointerdown=()=>{if(!ai)snapshot()}
  inp.oninput=()=>{
   o[k]=+inp.value;label.textContent=desc[4](o[k])
   if(!ai){mixNow();if(o.auto?.[k]?.length)status('此参数由自动化曲线控制')}
  }
  inp.onchange=()=>{
   if(ai)return
   dirty()
   if(['decay','pre'].includes(k))updateRoom().catch(error)
   if(k==='offset')restart()
   emit('inspectorDone')
  }
  line.ondblclick=()=>{if(!ai)snapshot();inp.value=desc[5];inp.oninput();inp.onchange();paintRange(inp)}
 }
 ranges(root)
}
function leadOptions(){
 return Object.values(S.bank).filter(p=>p.library!=='VST3'&&p.family!=='打击'&&p.style!=='fx')
 .map(p=>opt(p.id,p.name+' · '+p.library,S.ai.lead)).join('')
}
function ribbon(){
 let paths=''
 for(let j=0;j<12;j++){
  let l=''
  for(let x=0;x<=120;x+=2){
   const y=17+Math.sin(x*.078+j*.18)*Math.sin(x*.027)*(9+j*.48)+Math.cos(x*.04)*2
   l+=(x?' L':'M')+x+' '+y.toFixed(2)
  }
  paths+='<path d="'+l+'" stroke="currentColor" stroke-width=".62" opacity="'+(.33+j*.046)+'" fill="none"/>'
 }
 return '<svg viewBox="0 0 120 36" width="110" height="34">'+paths+'</svg>'
}
function aiPanel(){
 if(!S.info.model){
  panel.innerHTML='<section class="pad"><h4>MusicRNN 未安装或不完整</h4><p>可从音色库添加乐器，在钢琴卷帘中编辑音符并导出。</p></section>'
  return
 }
 const v=S.ai,tr=current(),whole=v.action==='piece',append=v.action==='append'
 if(S.preview){
  const h=S.preview.newP.history.at(-1)
  panel.innerHTML='<section class="pad"><div class="ribbon"><div><b>方案试听</b><small>MusicRNN</small></div>'+ribbon()+'</div><h4>'+titles[h.action]+'  ·  第 '+h.range.join(' – ')+' 小节</h4><p>'+esc(h.prompt)+'</p><div class="legend">'+h.changes.map(s=>'<span>'+esc(s)+'</span>').join('')+'</div><p>'+h.steps+' 步推理  ·  种子 '+h.seed+'</p><div class="split">'+btn('before','A  原工程')+btn('after','B  新方案')+'</div>'+btn('abPlay',icon('play')+'从选区试听','','class="full"')+'<p>采用后仍可用 Ctrl+Z 撤销。放弃会恢复生成前的工程。</p><div class="split">'+btn('reject','放弃')+btn('accept',icon('check')+'采用方案','','class="primary"')+'</div></section>'
  wire(panel,{'#before':()=>swap(false),'#after':()=>swap(true),'#accept':()=>finishPreview(true),'#reject':()=>finishPreview(false),'#abPlay':()=>{stop();seek(S.range[0],true);play()}})
  $('#before').classList.toggle('on',!S.preview.after);$('#after').classList.toggle('on',S.preview.after)
  return
 }
 const text=whole?'从空白生成多声部工程':append?'在工程结尾追加新乐段':v.action==='counter'?'为选区添加一条旋律线':v.action==='harmony'?'从选中旋律推断和弦':v.action==='arrange'?'保留选中旋律，写入伴奏声部':'替换选中轨道的指定小节'
 panel.innerHTML='<div class="scrollpad aiBody">'+
  '<div class="ribbon"><div><b>创作助手</b><small><i class="led"></i> MusicRNN · 本地</small></div>'+ribbon()+'</div>'+
  '<div class="segments">'+Object.entries(titles).map(([k,n])=>'<button data-action="'+k+'" class="'+(k===v.action?'on':'')+'">'+n+'</button>').join('')+'</div>'+
  '<div class="brief"><span>'+esc(text)+'</span></div>'+
  '<h4>创作意图</h4><textarea id="prompt" rows="3" maxlength="800" placeholder="尝试写下风格、乐器、调性或速度">'+esc(v.prompt)+'</textarea>'+
  '<div class="formline"><label>风格<select id="aiStyle">'+opts(S.info.styles,v.style)+'</select></label></div>'+
  (whole?'<div class="split"><label>调性<select id="newKey">'+opts(Keys,S.p.key)+'</select></label><label>拍号<select id="newMeter">'+opts(Meters,S.p.meter)+'</select></label></div>':
  '<label class="field">目标轨道<select id="aiTarget">'+tracks().map(t=>opt(t.id,t.name,S.selected)).join('')+'</select></label>')+
  (['piece','append','counter'].includes(v.action)?'<label class="field">主奏音色<select id="aiLead"><option value="auto">根据描述与风格</option>'+leadOptions()+'</select></label>':'')+
  '<div class="split"><label>起始小节<input id="aiStart" min="1" max="'+S.p.bars+'" type="number" value="'+(whole?1:append?S.p.bars+1:v.start+1)+'" '+(whole||append?'disabled':'')+'></label>'+
  '<label>小节数<input id="aiBars" type="number" min="1" max="64" value="'+v.bars+'"></label></div>'+
  (v.action!=='harmony'?'<label class="field">和弦进行<input id="aiChords" value="'+esc(v.chords)+'" placeholder="沿用工程或填 Dm Gm A7 Dm"></label>':'')+
  '<div class="line"></div>'+['temperature','density','human'].map(k=>slider(v,k)).join('')+
  '<div class="seed"><label>种子</label><input id="seed" type="number" min="0" max="2147483647" value="'+v.seed+'">'+btn('random',icon('dice'),'随机种子')+'</div>'+
  (['counter','rewrite'].includes(v.action)?'<label class="check"><input type="checkbox" id="rhythm" '+(v.rhythm?'checked':'')+'>保留原旋律节奏</label>':'')+
  (v.action==='arrange'?'<label class="check"><input type="checkbox" id="guide" '+(v.guide?'checked':'')+'>依据旋律重新配和弦</label>':'')+
  '</div><div class="panelEnd">'+btn('generate',icon('spark',18)+'生成试听方案','Ctrl+Enter','class="primary full"')+btn('history','生成记录 · '+S.p.history.length,'','class="full plain hist"')+'</div>'
 for(const b of $$('[data-action]',panel))b.onclick=()=>{v.action=b.dataset.action;aiPanel()}
 for(const [s,k] of Object.entries({aiStyle:'style',aiLead:'lead',aiChords:'chords',prompt:'prompt',seed:'seed',rhythm:'rhythm',guide:'guide'})){
  const input=$('#'+s)
  if(input)input.oninput=()=>v[k]=input.type==='checkbox'?input.checked:input.type==='number'?Math.floor(num(input.value,0,2147483647)):input.value
 }
 if($('#aiTarget'))$('#aiTarget').onchange=e=>choose(tracks().find(t=>t.id===e.target.value))
 $('#aiStart').onchange=$('#aiBars').onchange=()=>{
  v.bars=Math.round(num($('#aiBars').value,1,64,8))
  $('#aiBars').value=v.bars
  if(whole||append)return
  v.start=Math.round(num($('#aiStart').value,1,S.p.bars,1))-1
  const keep=v.bars
  setRange(v.start*bar(),Math.min(total(),(v.start+v.bars)*bar()))
  v.bars=keep;$('#aiBars').value=keep;emit('range')
 }
 slide(panel,v,true)
 $('#random').onclick=()=>$('#seed').value=v.seed=Math.floor(Math.random()*999999)
 $('#generate').onclick=generate
 $('#history').onclick=()=>modal('AI 生成记录',S.p.history.toReversed().map(h=>'<article><strong>'+esc(titles[h.action]||h.action)+' · '+esc(h.range?.join('–'))+' 小节</strong><p>'+esc(h.prompt)+'</p><small>'+esc(h.model)+' · '+esc(h.steps)+' 步 · 种子 '+esc(h.seed)+'</small></article>').join('')||'<p>本工程尚无生成记录。</p>')
}
export async function generate(){
 if(!S.info.model)return toast('本地 MusicRNN 未安装或不完整')
 if(modifying||S.preview)return
 modifying=true;stop()
 const btn=$('#generate');if(btn){btn.textContent='本地推理中…';btn.disabled=true}
 const a=S.ai
 const p=structuredClone(S.p)
 if(a.action==='piece'){p.key=$('#newKey')?.value||p.key;p.meter=$('#newMeter')?.value||p.meter}
 try{
  const version=S.version
  const fresh=await api('arrange',{project:p,...a,target:S.selected})
  if(S.version!==version)return toast('工程刚刚发生变化，请重新生成')
  S.preview={old:S.p,newP:fresh,selected:S.selected,range:[...S.range],dirty:S.dirty,beat:S.beat,loop:S.loop,after:true}
  swap(true)
  toast('B 方案已生成 · 可以试听并与原工程切换')
 }catch(e){error(e)}
 finally{modifying=false;if(btn){btn.textContent='生成试听方案';btn.disabled=false}}
}
function swap(after){
 const v=S.preview
 if(!v)return
 const playing=S.playing;stop()
 S.p=after?v.newP:v.old;v.after=after;S.plan=null
 const h=v.newP.history.at(-1)
 setPrimary(after?(h.tracks[0]||v.selected):v.selected)
 if(after)setRange((h.range[0]-1)*bar(),h.range[1]*bar());else setRange(...v.range)
 S.beat=S.range[0];S.loop=false;S.fit=true
 showSide('ai');emit('reset')
 if(playing)play()
}
export function finishPreview(accept){
 const v=S.preview
 if(!v)return
 stop();S.preview=null;S.p=v.old;setPrimary(v.selected);setRange(...v.range)
 S.loop=v.loop;S.beat=v.beat
 if(accept){
  snapshot();S.p=v.newP
  const h=S.p.history.at(-1)
  setPrimary(h.tracks[0]||v.selected);setRange((h.range[0]-1)*bar(),h.range[1]*bar());S.beat=S.range[0];dirty()
 }else S.dirty=v.dirty
 S.plan=null;emit('reset');toast(accept?'已采用 AI 方案':'已还原工程')
}
export function addInstrument(k,replace=false){
 if(!k||S.preview)return
 if(replace&&(!current()||locked()))return
 snapshot()
 let t
 if(replace){
  t=current();const info=S.bank[k]
  if(t.name===S.bank[t.instrument]?.name)t.name=info.name
  Object.assign(t,{family:info.family,instrument:k,color:info.color,controls:{},offset:0,reverse:false})
 }else{
  t=makeTrack(k);tracks().push(t);setPrimary(t.id)
 }
 commit(t,true);toast((replace?'已替换为 ':'已添加 ')+t.name)
 if(!replace)$('#ascroll').scrollTop=$('#ascroll').scrollHeight
}
function bankPanel(){
 const groups=['全部','收藏',...Object.keys(S.info.families).filter(x=>x!=='音频')]
 panel.innerHTML='<div class="pad compact"><div class="search">'+icon('search')+'<input id="query" placeholder="乐器、奏法或名称" value="'+esc(query)+'"></div><div class="tags">'+groups.map(f=>'<button data-family="'+f+'" class="'+(filter===f?'on':'')+'">'+f+'</button>').join('')+'</div><select id="lib">'+opt('全部','全部音源库',source)+[...new Set(Object.values(S.bank).map(i=>i.library))].map(k=>opt(k,k,source)).join('')+'</select></div><div id="sounds"></div><div class="panelEnd"><div class="split">'+btn('scan',icon('refresh',14)+'扫描 VST3')+btn('pluginDir',icon('folder')+'插件目录')+'</div></div>'
 $('#query').oninput=e=>{query=e.target.value;renderSounds()}
 $('#lib').onchange=e=>{source=e.target.value;renderSounds()}
 $$('[data-family]').forEach(b=>b.onclick=()=>{filter=b.dataset.family;bankPanel()})
 $('#pluginDir').onclick=()=>api('folder?kind=plugins',{})
 $('#scan').onclick=async()=>{
  $('#scan').textContent='扫描中…'
  const r=await api('scan',{});S.info.plugins=r.plugins;setBank();bankPanel();toast('找到 '+r.plugins.length+' 个模块'+(r.failed.length?' · 加载失败 '+r.failed.join('、'):''))
 }
 renderSounds()
}
function renderSounds(){
 const items=Object.values(S.bank).filter(p=>(filter==='全部'||filter==='收藏'&&favs.has(p.id)||p.family===filter)&&(source==='全部'||p.library===source)&&[p.name,p.id,p.library,p.family,p.style].join(' ').toLowerCase().includes(query.toLowerCase().trim()))
 const el=$('#sounds')
 el.innerHTML='<div class="subtle">'+items.length+' 个音色 · 点击试听</div>'+items.map(p=>'<div class="sound" style="--c:'+p.color+'" data-inst="'+esc(p.id)+'"><button class="demo" title="试听 '+esc(p.name)+'">'+icon(glyph(p.family),17)+'<span>'+esc(p.name)+'<small>'+esc(p.library)+' · '+pitch(p.lo)+' – '+pitch(p.hi)+'</small></span></button><button class="fav '+(favs.has(p.id)?'lit':'')+'" title="收藏">'+icon('star',14)+'</button><button class="replace" title="替换当前轨道音色">'+icon('refresh',14)+'</button><button class="addOne" title="添加到新轨道">'+icon('plus')+'</button></div>').join('')
 el.onclick=e=>{
  const row=e.target.closest('[data-inst]')
  if(!row)return
  const k=row.dataset.inst,p=S.bank[k]
  if(e.target.closest('.fav')){
   if(favs.has(k))favs.delete(k);else favs.add(k)
   localStorage.setItem('nacre.favs',JSON.stringify([...favs]));renderSounds()
  }else if(e.target.closest('.addOne'))addInstrument(k)
  else if(e.target.closest('.replace'))addInstrument(k,true)
  else{
   const n=p.hi-p.lo>70?60:Math.round((p.hi+p.lo)/2)
   audition(k,n,88,{},'',1.26);status(p.name+' · '+p.library+' · '+pitch(n))
   $$('.sound.preview').forEach(n=>n.classList.remove('preview'));row.classList.add('preview')
  }
 }
}



function inserts(target){
 return '<div class="sectionHead"><h4>VST3 插件链</h4>'+btn('addFx',icon('plus'),'添加效果器')+'</div><div id="fxlist">'+(target.inserts.map((p,i)=>'<div class="fx" data-fx="'+i+'"><button title="旁路" class="bypass '+(p.bypass?'':'lit')+'">●</button><button class="fxedit">'+esc(p.name)+'</button><button title="移除" class="fxdel">'+icon('x')+'</button></div>').join('')||'<small>暂无插入效果</small>')+'</div>'
}
function wireFx(target,reload){
 $('#addFx').onclick=()=>{
  if(target.inserts.length>=6)return toast('每条通道支持六个插槽')
  const list=S.info.plugins.filter(p=>!p.instrument)
  const append=name=>{snapshot();target.inserts.push({name,bypass:false,controls:{}});dirty();restart();reload()}
  if(!list.length)return toast('请在音色库扫描 VST3')
  if(list.length===1)append(list[0].name)
  else{
   const hadModal=$('#modal').open
   modal('选择插入效果',list.map((p,i)=>btn('fx'+i,esc(p.name),'','class="full"')).join(''))
   list.forEach((p,i)=>$('#fx'+i).onclick=()=>{if(!hadModal)close();append(p.name)})
  }
 }
 for(const line of $$('.fx')){
  const i=+line.dataset.fx,item=target.inserts[i]
  $('.bypass',line).onclick=()=>{snapshot();item.bypass=!item.bypass;dirty();restart();reload()}
  $('.fxdel',line).onclick=()=>{snapshot();target.inserts.splice(i,1);dirty();restart();reload()}
  $('.fxedit',line).onclick=()=>vstDialog(item.name,item,target===S.p.master?masterDialog:null)
 }
}
async function vstDialog(name,t,back){
 const r=await api('plugin?name='+encodeURIComponent(name))
 const draft={...t.controls}
 modal(name+'  ·  VST3','<div class="search">'+icon('search')+'<input id="fxSearch" placeholder="筛选 '+Object.keys(r.parameters).length+' 个参数"></div>'+
 '<div id="plugParams">'+Object.entries(r.parameters).map(([k,v])=>'<label class="pcontrol" data-name="'+esc(k)+'"><span title="'+esc(k)+'">'+esc(v.name||k)+'</span><input type="range" min="0" max="1" step=".001" value="'+(draft[k]??v.value)+'"><output>'+percent(draft[k]??v.value)+'</output></label>').join('')+
 '</div><small>参数使用 VST3 归一化值。双击恢复默认值。</small><div class="actions">'+
 (r.instrument?btn('testSynth',icon('play')+'试听'):'')+btn('clearFX','重置')+btn('saveFx','应用','','class="primary"')+'</div>',true)
 $('#fxSearch').oninput=e=>$$('.pcontrol').forEach(el=>el.hidden=!el.textContent.toLowerCase().includes(e.target.value.toLowerCase()))
 for(const el of $$('.pcontrol')){
  const input=$('input',el),k=el.dataset.name
  input.oninput=()=>{draft[k]=+input.value;$('output',el).textContent=percent(+input.value)}
  el.ondblclick=()=>{input.value=r.parameters[k].value;input.oninput();paintRange(input)}
 }
 if(r.instrument)$('#testSynth').onclick=()=>audition('vst:'+name,64,92,draft,'',1.6)
 $('#clearFX').onclick=()=>$$('.pcontrol').forEach(el=>el.ondblclick())
 $('#saveFx').onclick=()=>{snapshot();t.controls=draft;dirty();close();restart();if(back)back();toast('已更新 '+name)}
 ranges($('#modal'))
}
function inspector(){
 const tr=current()
 if(!tr){panel.innerHTML='<div class="pad">请先添加轨道</div>';return}
 const info=S.bank[tr.instrument]
 panel.innerHTML='<div class="scrollpad inspect" style="--c:'+tr.color+'"><div class="sectionHead"><b>'+icon(glyph(tr.family),19)+esc(tr.name)+'</b>'+btn('trMenu',icon('more'))+'</div>'+
  '<div class="insertName"><small>'+esc(info?.library||'Audio')+' · '+tr.notes.length+' 个'+(info?'音符':'片段')+'</small>'+btn('instrument',esc(info?.name||tr.name)+icon('right'),'更换音色')+'</div>'+
  (tr.instrument.startsWith('vst:')?btn('vstiSettings',icon('settings')+'乐器参数','','class="full"'):'')+
  '<div class="split">'+btn('mute','静音 M','','class="mute '+(tr.mute?'yes':'')+'"')+btn('solo','独奏 S','','class="solo '+(tr.solo?'yes':'')+'"')+'</div>'+
  (tr.family==='音频'?slider(tr,'offset')+'<label class="check"><input id="reverse" type="checkbox" '+(tr.reverse?'checked':'')+'>倒放音频</label>':'')+
  '<h4>通道</h4>'+['gain','pan','send','delay'].map(k=>slider(tr,k)).join('')+'<div class="line"></div><h4>均衡与动态</h4>'+
  ['low','mid','high','cutoff','comp'].map(k=>slider(tr,k)).join('')+'<div class="line"></div>'+inserts(tr)+
  '<p>有自动化的参数由曲线控制。插入插件后会预渲染该轨。</p></div><div class="panelEnd">'+btn('masterConfig',icon('mix')+'总输出与空间','','class="full"')+'</div>'
 wire(panel,{'#trMenu':()=>below($('#trMenu'),trackMenus(tr)),'#mute':()=>toggleTrack(tr,'mute'),'#solo':()=>toggleTrack(tr,'solo'),
 '#masterConfig':masterDialog,'#instrument':()=>tr.family==='音频'?emit('rename',tr):showSide('bank'),
 '#vstiSettings':()=>vstDialog(tr.instrument.slice(4),tr),'#reverse':()=>{snapshot();tr.reverse=!tr.reverse;commit(tr)}})
 wireFx(tr,inspector);slide(panel,tr)
}
export function masterDialog(){
 const o=S.p.master
 const m=modal('总输出与空间','<h4>缺少 ArSonVerb 或对应实测响应时使用合成预览空间</h4><label class="field">空间算法<select id="hall">'+opts({Hall:'音乐厅 · Hall',Chamber:'室内乐 · Chamber',Plate:'钢板 · Plate',Classic:'经典 · Classic',Lyons:'约克 · Jack Lyons 音乐厅',Spokane:'斯波坎 · 俱乐部大厅'},o.hall)+'</select></label>'+
  ['reverb','decay','pre'].map(k=>slider(o,k)).join('')+'<div class="line"></div><h4>母带</h4>'+['target','gain'].map(k=>slider(o,k)).join('')+
  '<p>导出时先匹配目标响度，再应用音量偏移与真峰值保护。实时监听使用空间脉冲，母带插入插件在离线导出生效。</p>'+inserts(o)+'<div class="actions">'+btn('finishMaster','完成','','class="primary"')+'</div>')
 slide(m,o)
 $('#hall').onchange=e=>{snapshot();o.hall=e.target.value;dirty();updateRoom().catch(error)}
 $('#finishMaster').onclick=close;wireFx(o,masterDialog)
}
export function side(){
 if(!S.showSide)return
 $$('#tabs button').forEach(b=>b.classList.toggle('on',b.dataset.side===S.side))
 const prev=$('.scrollpad',panel)?.scrollTop||0
 if(S.side==='ai')aiPanel()
 if(S.side==='bank')bankPanel()
 if(S.side==='inspector')inspector()
 if($('.scrollpad',panel))$('.scrollpad',panel).scrollTop=prev
}
export function showSide(k){
 if(S.preview&&k!=='ai')return toast('请先采用或放弃试听方案')
 S.side=k;S.showSide=true;$('#work').classList.remove('collapsed');side();emit('resize')
}
export function collapse(){
 S.showSide=!S.showSide;$('#work').classList.toggle('collapsed',!S.showSide)
 side();emit('resize')
}
$('#collapse').onclick=collapse
$$('#tabs button').forEach(b=>b.onclick=()=>showSide(b.dataset.side))
$('#add').onclick=()=>showSide('bank')

