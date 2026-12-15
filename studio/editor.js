import {$,$$,esc,icon,glyph,pad,clamp,sized,xy,box,drag,toast,menu,below,round,paintRange,status,api,btn,opts,opt,fmtDb,fmtPan,percent,pitch,ranges} from './ui.js'
import {S,bar,total,tracks,current,choose,locked,header,dirty,commit,normalize,on,emit,snapshot,setRange,audible,seconds,beatAt,snap} from './state.js'
import {seek,mixNow,audition,keyDown,keyUp} from './audio.js'
import {toggleTrack} from './playlist.js'
const ed=$('#editor'),tools=$('#dtools'),sel=$('#curr')
let scroll,cv,pick=null,held=[],vel=82,lastDur=.5,autoKey='gain',stepBar=0,focusStep=false
const KEY=55,RULER=21
const velocityHeight=()=>cv.clientHeight<155?0:clamp(Math.floor(cv.clientHeight*.205),38,72)
const grid=()=>cv.clientHeight-velocityHeight()
const xBeat=b=>KEY+b*S.rpx-scroll.scrollLeft
const yKey=k=>RULER+(127-k)*S.keyH-scroll.scrollTop
const getBeat=(x)=>clamp((scroll.scrollLeft+x-KEY)/S.rpx,0,total())
const getPitch=(y)=>clamp(127-Math.floor((scroll.scrollTop+y-RULER)/S.keyH),0,127)
const keys='C D EF G A B'
const mono='11px "Cascadia Mono", Consolas,monospace'
const snaps={'0':'自由','1':'1/4','0.5':'1/8','0.3333333333':'1/8 T','0.25':'1/16','0.125':'1/32'}
const hd='style="display:flex;gap:5px;align-items:center"'
const dbRange={gain:[-60,12,-4,'音量',fmtDb],pan:[-1,1,0,'声像',fmtPan],send:[0,1,.3,'混响发送',percent],cutoff:[250,20000,20000,'低通',n=>Math.round(n)+' Hz']}
function stepTool(){
 return '<label class="snap">'+icon('magnet',14)+'<select id="snap" title="网格吸附">'+opts(snaps,S.snap)+'</select></label>'
}
export function selectDock(id=S.dock){
 S.dock=id;S.showDock=true;$('#surface').classList.remove('minimized')
 $$('#d-tabs button').forEach(el=>el.classList.toggle('on',el.dataset.dock===id))
 $('#hideDock').innerHTML=icon('down')
 editor(true,true)
}
function targetNotes(){
 const t=current()
 return S.selection.size?Array.from(S.selection):t?.notes?.filter(n=>n[0]>=S.range[0]-.13&&n[0]<S.range[1]-.13)||[]
}
export function edit(op,n=0){
 const t=current()
 if(!t||S.preview)return
 let notes=targetNotes()
 if(op==='all'){S.clip=null;S.selection=new Set(t.notes);drawRoll();return}
 if(op==='copy'||op==='cut'){
  if(!notes.length)return
  const start=Math.min(...notes.map(m=>m[0]));S.clipboard=notes.map(([a,p,d,v])=>[a-start,p,d,v])
  toast('已复制 '+notes.length+' 个音符')
  if(op==='copy')return
 }
 if(locked(t)||op==='paste'&&!S.clipboard?.length)return
 if(op==='delete'&&!S.selection.size&&!S.clip)return
 if(!notes.length&&op!=='paste')return
 snapshot()
 if(op==='cut'||op==='delete'){
  const set=new Set(notes);t.notes=t.notes.filter(x=>!set.has(x));S.selection.clear();S.clip=null
 }else if(op==='paste'||op==='duplicate'){
  const start=op==='paste'?snap(S.beat):n||Math.max(.25,Math.ceil((Math.max(...notes.map(x=>x[0]+x[2]))-Math.min(...notes.map(x=>x[0])))*4)/4)
  const copies=(op==='paste'?S.clipboard:notes).map(([a,p,d,v])=>[round(a+start),p,d,v])
  t.notes.push(...copies);S.selection=new Set(copies);S.clip=null
 }else if(op==='human'){
  for(const a of notes){a[0]+=Math.random()*.05-.025;a[3]+=Math.random()*14-7}
 }else if(op==='transpose'){for(const a of notes)a[1]+=n}
 else if(op==='velocity'){for(const a of notes)a[3]+=n}
 else if(op==='quantize'){for(const a of notes){a[0]=snap(a[0],S.snap||.25);a[2]=Math.max(S.snap||.25,snap(a[2],S.snap||.25))}}
 else if(op==='legato'){
  notes.sort((a,b)=>a[0]-b[0])
  notes.forEach((m,j)=>{const next=notes.slice(j+1).find(x=>x[0]>m[0]+.024);if(next)m[2]=next[0]-m[0]})
 }else if(op==='reverse'){const a=Math.min(...notes.map(x=>x[0])),b=Math.max(...notes.map(x=>x[0]+x[2]));for(const x of notes)x[0]=b-(x[0]-a)-x[2]}
 commit(t)
}
on('duplicate',n=>edit('duplicate',n))
on('held',a=>{held=a;drawRoll()})
function noteMenu(){
 return [['量化至网格',()=>edit('quantize'),'Q'],['微调时值与力度',()=>edit('human'),'Alt+H'],['连奏',()=>edit('legato')],['逆行',()=>edit('reverse')],
  '-',...[[1,'升半音'],[-1,'降半音'],[12,'升八度'],[-12,'降八度']].map(([a,b])=>[b,()=>edit('transpose',a)]),
  '-', ['复制',()=>edit('copy'),'Ctrl+C'],['粘贴至播放头',()=>edit('paste'),'Ctrl+V'],['向后复制',()=>edit('duplicate'),'Ctrl+D'],
  ['删除所选',()=>edit('delete'),'Del']]
}
function drawGrid(c,w,h,startX=KEY){
 const unit=S.rpx,beat=bar()
 const a=Math.max(0,Math.floor(scroll.scrollLeft/(unit*beat))),z=Math.ceil((scroll.scrollLeft+w)/(unit*beat))
 c.font=mono;c.textBaseline='middle'
 const gap=S.snap||.25
 for(let j=a;j<=z;j++){
  const x=Math.round(xBeat(j*beat))
  c.fillStyle='#414750';c.fillRect(x,0,1,h)
  if(unit>11||j%4===0){c.fillStyle='#b2bcc8';c.fillText(j+1,x+6,11)}
  if(unit*beat>58&&S.p.chords[j]){c.fillStyle='#797f90';c.fillText(S.p.chords[j],x+28,11)}
  for(let q=1;q<beat;q++){
   const x1=Math.round(xBeat(j*beat+q))
   c.fillStyle='#343a42';c.fillRect(x1,RULER,1,h-RULER)
   if(unit>45){c.fillStyle='#5a636f';c.fillRect(x1,16,1,5)}
  }
  if(unit*gap>5)for(let q=gap;q<beat-.00001;q+=gap){
   if(Math.abs(q-Math.round(q))>.0001){c.fillStyle='#272c34';c.fillRect(Math.round(xBeat(j*beat+q)),RULER,1,h-RULER)}
  }
 }
}
function drawRoll(){
 if(!cv||!cv.isConnected||S.dock!=='roll'||!S.showDock||!current())return
 const [c,w,h]=sized(cv),kh=S.keyH,u=grid(),tr=current()
 c.fillStyle='#171b21';c.fillRect(0,0,w,h)
 c.fillStyle='#11151a';c.fillRect(0,0,w,RULER)
 const a=getPitch(u),b=getPitch(RULER)
 c.save();c.beginPath();c.rect(0,RULER,w,Math.max(0,u-RULER));c.clip()
 for(let p=a;p<=b;p++){
  const y=yKey(p)
  c.fillStyle=held.includes(p)?tr.color+'28':p%12===0?'#222932':keys[p%12]===' '?'#14181e':'#1a1f26'
  c.fillRect(0,y,w,kh-1)
 }
 c.restore()
 if(velocityHeight()){
  c.fillStyle='#13171c';c.fillRect(0,u,w,h-u);c.fillStyle='#394049';c.fillRect(0,u,w,1)
 }
 drawGrid(c,w,h)
 c.save();c.beginPath();c.rect(KEY,RULER,w-KEY,u-RULER);c.clip()
 const first=getBeat(KEY)-.25,last=getBeat(w)+.25
 if(S.ghost){
  for(const tt of tracks()){
   if(tt===tr||!audible(tt)||tt.family==='音频')continue
   c.fillStyle='#96a3b11a'
   for(const [t,p,d] of tt.notes)if(t+d>first&&t<last&&p>=a&&p<=b)c.fillRect(xBeat(t),yKey(p)+2,Math.max(2,d*S.rpx-2),kh-3)
  }
 }
 for(const note of tr.notes){
  const [t,p,d,v]=note
  if(t+d<first||t>last||p<a||p>b)continue
  const x=xBeat(t),y=yKey(p),ww=Math.max(2.5,d*S.rpx-1.4),selected=S.selection.has(note)
  c.globalAlpha=selected?1:.58+v/309
  box(c,x,y+1,ww,kh-2,2,selected?'#f8e7bc':tr.color)
  c.globalAlpha=1
  if(ww>34&&kh>=12){c.fillStyle='#151a20';c.font='10px "Segoe UI"';c.fillText(pitch(p),x+4,y+kh*.54)}
  if(ww>15){c.fillStyle='#191e2538';c.fillRect(x+ww-3,y+3,1,kh-6)}
 }
 if(pick){
  const [x,y,xx,yy]=pick
  c.fillStyle='#80e5cc22';c.strokeStyle='#90dcc7';c.fillRect(x,y,xx-x,yy-y);c.strokeRect(x,y,xx-x,yy-y)
 }
 c.restore()
 if(velocityHeight()){
  for(const n of tr.notes){
   if(n[0]<first||n[0]>last)continue
   const x=xBeat(n[0]),y=h-3-(h-u-9)*n[3]/127
   c.fillStyle=(S.selection.has(n)?'#ffdfa4':tr.color)+'b0';c.fillRect(x-1,y,2,h-y)
   c.beginPath();c.arc(x,y,2.7,0,Math.PI*2);c.fill()
  }
 }
 c.fillStyle='#1c2129';c.fillRect(0,0,KEY,h)
 c.save();c.beginPath();c.rect(0,RULER,KEY,u-RULER);c.clip()
 for(let p=a;p<=b;p++){
  const y=yKey(p),black=keys[p%12]===' '
  c.fillStyle=held.includes(p)?tr.color:black?'#a6aeb7':'#c0c6cf'
  c.fillRect(0,y,KEY-1,kh-(black?0:1))
  if(black){c.fillStyle=held.includes(p)?tr.color:'#222831';c.fillRect(0,y,KEY*.65,kh-1)}
  if(!black&&p%12===0){c.fillStyle='#202731';c.font='bold 10px Segoe UI';c.fillText(pitch(p),KEY-22,y+kh/2)}
 }
 c.restore()
 c.fillStyle='#9fa9b6';c.font='10px "Microsoft YaHei UI"';c.fillText('音高',15,11)
 if(velocityHeight())c.fillText('力度',15,u+14)
 editorCursor()
}
function rollPosition(e){
 const [x,y]=xy(e,cv)
 return {x,y,t:getBeat(x),p:getPitch(y),v:Math.round(clamp((cv.clientHeight-3-y)*127/(velocityHeight()-9),1,127))}
}
function hitNote(t,p) {return current().notes.findLast(n=>n[1]===p&&t>=n[0]-.012&&t<=n[0]+Math.max(n[2],4/S.rpx))}
function velocity(e){
 const pt=rollPosition(e)
 const closest=current().notes.filter(n=>Math.abs(n[0]-pt.t)<8/S.rpx)
 const set=closest.some(n=>S.selection.has(n))&&S.selection.size>1?[...S.selection]:closest
 for(const a of set)a[3]=pt.v
 vel=pt.v;drawRoll();status('力度 '+vel)
}
function down(e){
 if(e.button!==0)return
 const {x,y,t,p,v}=rollPosition(e),tr=current()
 if(y<RULER){if(x>=KEY)seek(snap(t));return}
 if(x<KEY&&y<grid()){
  keyDown(p);drag(e,()=>{},()=>keyUp(p));return
 }
 if(locked(tr)||S.preview)return
 if(y>=grid()){snapshot();velocity(e);drag(e,velocity,()=>commit(tr));return}
 const found=hitNote(t,p)
 S.clip=null
 if(S.editTool==='rubber'){
  snapshot();const erase=ev=>{const {t,p}=rollPosition(ev),n=hitNote(t,p);if(n){tr.notes.splice(tr.notes.indexOf(n),1);S.selection.delete(n);drawRoll()}}
  erase(e);drag(e,erase,()=>commit(tr));return
 }
 if(!found&&(S.editTool==='pick'||e.shiftKey||e.ctrlKey)){
  const initial=e.shiftKey?[...S.selection]:[];S.selection=new Set(initial)
  drag(e,ev=>{
   const q=rollPosition(ev);pick=[x,y,q.x,q.y]
   S.selection=new Set([...initial,...tr.notes.filter(n=>n[0]+n[2]>=Math.min(t,q.t)&&n[0]<=Math.max(t,q.t)&&n[1]>=Math.min(p,q.p)&&n[1]<=Math.max(p,q.p))])
   drawRoll()
  },()=>{pick=null;drawRoll();status('已选 '+S.selection.size+' 个音符')})
  drawRoll();return
 }
 let active=found,changed=false
 if(!active){
  snapshot();active=[snap(t),p,lastDur,vel];tr.notes.push(active);changed=true
  S.selection=new Set([active])
 }else{
  if(e.shiftKey||e.ctrlKey){
   if(S.selection.has(active))S.selection.delete(active);else S.selection.add(active)
   drawRoll();return
  }
  if(!S.selection.has(active))S.selection=new Set([active])
  lastDur=active[2];vel=active[3]
 }
 const initial=Array.from(S.selection,n=>[n,[...n]])
 const resize=!found||Math.abs(xBeat(active[0]+active[2])-x)<7
 if(!S.playing)audition(tr.instrument,p,vel,tr.controls,'',.36)
 drawRoll()
 drag(e,ev=>{
  if(Math.abs(ev.clientX-e.clientX)<3&&Math.abs(ev.clientY-e.clientY)<3)return
  if(!changed){snapshot();changed=true}
  const q=rollPosition(ev),snapSize=ev.altKey?.002:S.snap||.001,dt=Math.round((q.t-t)/snapSize)*snapSize
  for(const [n,o] of initial){
   if(resize)n[2]=round(clamp(found?o[2]+dt:snap(q.t,snapSize)-o[0],Math.max(.03,snapSize),2048))
   else{n[0]=round(Math.max(0,o[0]+dt));n[1]=clamp(o[1]+q.p-p,0,127)}
  }
  status(pitch(active[1])+' · '+round(active[2],3)+' 拍 · 力度 '+active[3]);drawRoll()
 },()=>{if(changed){lastDur=active[2];commit(tr)}else drawRoll()})
}
function setupRoll(){
 cv.onpointerdown=down
 cv.oncontextmenu=e=>{
  e.preventDefault();const {t,p}=rollPosition(e),n=hitNote(t,p)
  if(n&&!S.selection.has(n))S.selection=new Set([n])
  drawRoll();menu(e.clientX,e.clientY,noteMenu())
 }
 cv.onpointermove=e=>{
  if(e.buttons)return
  const {x,y,t,p}=rollPosition(e),n=hitNote(t,p)
  cv.style.cursor=y<RULER?'pointer':y>=grid()?'ns-resize':x<KEY?'pointer':n?Math.abs(xBeat(n[0]+n[2])-x)<7?'ew-resize':'move':'crosshair'
 }
}
export function editorCursor(){
 const cur=$('#ecursor')
 if(!cur||!scroll)return
 const x=xBeat(S.beat)
 if(S.playing&&S.follow&&(x<KEY||x>scroll.clientWidth))scroll.scrollLeft=Math.max(0,S.beat*S.rpx-scroll.clientWidth*.12)
 cur.hidden=x<KEY||x>scroll.clientWidth;cur.style.transform='translateX('+x+'px)'
}
export function centerRoll(a,b,fit=false){
 if(!scroll?.isConnected||!current())return
 const tr=current(),barSize=bar()
 const first=tr.notes[0]?.[0]||0
 if(a==null)a=Math.floor((S.beat>.01?S.beat:first+.12)/barSize)*barSize
 if(fit&&b>a)S.rpx=clamp((scroll.clientWidth-KEY-10)/(b-a),6,330)
 sizeEditor()
 scroll.scrollLeft=Math.max(0,S.rpx*a-4)
 const notes=tr.notes.filter(n=>n[0]>=a-.15&&n[0]<=a+Math.min(12,(b||Infinity)-a))
 const pitches=(notes.length?notes:tr.notes).map(n=>n[1]).sort((x,y)=>x-y)
 const p=pitches[Math.floor(pitches.length/2)]||65
 scroll.scrollTop=S.dock==='auto'?0:Math.max(0,(127-p)*S.keyH-(grid()-RULER-S.keyH)*.5)
 if(S.dock==='auto')drawAuto();else drawRoll()
}
export function sizeEditor(){
 if(!scroll?.isConnected)return
 const world=$('#eworld')
 world.style.width=Math.max(scroll.clientWidth,total()*S.rpx+KEY+60)+'px'
 world.style.height=S.dock==='auto'?scroll.clientHeight+'px':128*S.keyH+RULER+velocityHeight()+'px'
 cv.style.width=scroll.clientWidth+'px';cv.style.height=scroll.clientHeight+'px'
 if(S.dock==='auto')drawAuto();else drawRoll()
}
function autoY(v,h){
 const [lo,hi]=dbRange[autoKey]
 return h-12-clamp((v-lo)/(hi-lo),0,1)*(h-46)
}
function drawAuto(){
 if(!cv?.isConnected||S.dock!=='auto'||!current())return
 const [c,w,h]=sized(cv),tr=current(),[lo,hi,def,name,fmt]=dbRange[autoKey]
 const points=tr.auto[autoKey]||[]
 c.fillStyle='#161a20';c.fillRect(0,0,w,h)
 drawGrid(c,w,h)
 c.save();c.beginPath();c.rect(KEY,RULER,w,h);c.clip()
 c.beginPath()
 const y=autoY(points[0]?.[1]??tr[autoKey],h)
 c.moveTo(0,y)
 for(const [t,v] of points)c.lineTo(xBeat(t),autoY(v,h))
 c.lineTo(Math.max(w,xBeat(points.at(-1)?.[0]||0)),autoY(points.at(-1)?.[1]??tr[autoKey],h))
 c.lineWidth=1.7;c.strokeStyle=tr.color;c.stroke()
 c.lineTo(w,h);c.lineTo(0,h);c.closePath();c.fillStyle=tr.color+'14';c.fill()
 for(const [t,v] of points){
  const x=xBeat(t),cy=autoY(v,h)
  c.fillStyle=tr.color;c.beginPath();c.arc(x,cy,4,0,Math.PI*2);c.fill()
  c.font=mono;c.fillText(fmt(v),x+6,cy-8)
 }
 c.restore();c.fillStyle='#1b2128';c.fillRect(0,0,KEY,h);c.fillStyle='#abb4bd';c.font='10px "Segoe UI"'
 c.fillText(name,7,12);for(let n=0;n<=4;n++){const v=lo+(hi-lo)*n/4;c.fillText(fmt(v),4,autoY(v,h))}
 editorCursor()
}
function setupAuto(){
 const tr=current()
 function hit(e){
  const [x,y]=xy(e,cv),[lo,hi]=dbRange[autoKey]
  return {x,y,b:snap(getBeat(x)),v:round(clamp(lo+(cv.clientHeight-y-12)/(cv.clientHeight-46)*(hi-lo),lo,hi),3),
   row:(tr.auto[autoKey]||[]).find(([a,v])=>Math.hypot(xBeat(a)-x,autoY(v,cv.clientHeight)-y)<10)}
 }
 cv.onpointerdown=e=>{
  const h=hit(e)
  if(e.button!==0||locked(tr)||S.preview)return
  if(h.y<RULER){seek(h.b);return}
  snapshot()
  let points=tr.auto[autoKey]??=[]
  const p=h.row||[h.b,h.v]
  if(!h.row)points.push(p)
  drawAuto()
  drag(e,ev=>{const q=hit(ev);p[0]=q.b;p[1]=q.v;points.sort((a,b)=>a[0]-b[0]);drawAuto()},()=>{
   tr.auto[autoKey]=Array.from(new Map(points).entries()).sort((a,b)=>a[0]-b[0]);commit(tr);mixNow()
  })
 }
 cv.oncontextmenu=e=>{e.preventDefault();const h=hit(e);if(h.row&&!locked(tr)){snapshot();tr.auto[autoKey].splice(tr.auto[autoKey].indexOf(h.row),1);commit(tr);mixNow()}}
}


function mixer(){
 const list=[...tracks(),{...S.p.master,id:'master',name:'总输出',color:'#89e0cc'}]
 ed.innerHTML='<div id="mixer">'+list.map((t,i)=>{
  const main=t.id==='master'
  const range=(k,min,max,step)=>'<input type="range" data-key="'+k+'" value="'+t[k]+'" min="'+min+'" max="'+max+'" step="'+step+'" title="'+(k==='pan'?fmtPan(t[k]):k==='gain'?fmtDb(t[k]):percent(t[k]))+'">'
  return '<section class="strip '+(t.id===S.selected?'chosen ':'')+(main?'mainstrip':'')+'" data-chan="'+t.id+'" style="--c:'+t.color+'">'+
   '<button class="stripname" title="'+esc(t.name)+'">'+(main?'Master':pad(i+1)+' '+esc(t.name))+'</button>'+
   (main?'<label>空间 '+range('reverb',0,1,.01)+'</label><button class="openfx">母带</button>':'<label>发送 '+range('send',0,1,.01)+'</label><label>声像 '+range('pan',-1,1,.01)+'</label>')+
   '<div class="gain"><span data-level="'+t.id+'"></span>'+range('gain',-60,12,.1)+'<small>+12<br>0<br>−12<br>−24<br>−48</small></div>'+
   '<output>'+fmtDb(t.gain)+'</output><div class="row">'+(main?'<button class="openfx">ArSonVerb</button>':'<button class="mute '+(t.mute?'yes':'')+'">M</button><button class="solo '+(t.solo?'yes':'')+'">S</button><button class="openfx">FX</button>')+'</div></section>'
 }).join('')+'</div>'
 ranges(ed)
 for(const strip of $$('.strip',ed)){
  const k=strip.dataset.chan,t=tracks().find(a=>a.id===k)||S.p.master
  $('.stripname',strip).onclick=()=>k==='master'?emit('master'):choose(t)
  $$('.openfx',strip).forEach(b=>b.onclick=()=>{if(k==='master')emit('master');else{choose(t);emit('side','inspector')}})
  for(const q of ['solo','mute'])if(t.id)$('.'+q,strip).onclick=()=>toggleTrack(t,q)
  for(const input of $$('input',strip)){
   const prop=input.dataset.key
   input.onpointerdown=()=>snapshot()
   input.oninput=()=>{
    t[prop]=+input.value
    const text=prop==='pan'?fmtPan(t[prop]):prop==='gain'?fmtDb(t[prop]):percent(t[prop])
    input.title=text;status((t.name||'总输出')+' · '+text)
    if(prop==='gain')$('output',strip).textContent=text
    mixNow()
   }
   input.onchange=()=>{dirty();emit('mixFinished')}
   input.ondblclick=()=>{input.value=prop==='gain'||prop==='pan'?0:.3;input.oninput();input.onchange();paintRange(input)}
  }
 }
}
function steps(){
 const division=4
 const n=Math.round(bar()*division),a=stepBar*bar()
 const list=tracks().filter(t=>t.family!=='音频')
 ed.innerHTML='<div id="steps" style="--steps:'+n+'"><div class="stepRow stepHead"><span>乐器 · 音高</span>'+Array.from({length:n},(_,i)=>'<em>'+(i%4===0?i/4+1:'·')+'</em>').join('')+'</div>'+
  list.map(t=>{

   const p=S.stepPitches?.[t.id]??(t.family==='打击'?60:t.notes[0]?.[1]||67)
   const head='<div class="stepRow" style="--c:'+t.color+'" data-id="'+t.id+'"><span><button class="stepName">'+esc(t.name)+'</button><input type="number" value="'+p+'" min="0" max="127" title="'+pitch(p)+'"></span>'
   return head+Array.from({length:n},(_,i)=>{
    const v=t.notes.find(n=>Math.abs(n[0]-a-i/division)<.124&&n[1]===p)
    return '<button data-x="'+i+'" class="cell '+(i%4<2?'odd ':'')+(v?'hit':'')+'" style="--alpha:'+(v?.[3]||0)/127+'" title="'+(v?'力度 '+v[3]:'添加 '+pitch(p))+'"></button>'
   }).join('')+'</div>'
  }).join('')+'</div>'
 for(const row of $$('.stepRow[data-id]')){
  const t=list.find(t=>t.id===row.dataset.id),inp=$('input',row)
  $('.stepName',row).onclick=()=>{if(!S.playing)audition(t.instrument,+inp.value);choose(t)}
  inp.onchange=()=>{(S.stepPitches??={})[t.id]=clamp(+inp.value,0,127);editor(false,true)}
  for(const el of $$('.cell',row)){
   el.onclick=e=>{
    if(locked(t))return
    const beat=a+Number(el.dataset.x)/division,p=+inp.value
    const j=t.notes.findIndex(n=>Math.abs(n[0]-beat)<.124&&n[1]===p)
    snapshot()
    if(j>=0&&!e.shiftKey)t.notes.splice(j,1)
    else{
     const v=e.shiftKey?116:88
     if(j>=0)t.notes[j][3]=v
     else t.notes.push([beat,p,.223,v])
     if(!S.playing)audition(t.instrument,p,v,t.controls,'',.24)
    }
    commit(t)
   }
  }
 }
}
export function refreshMixer(){
 for(const el of $$('.strip',ed)){
  const t=tracks().find(t=>t.id===el.dataset.chan)
  if(!t)continue
  el.classList.toggle('chosen',t.id===S.selected)
  for(const k of ['solo','mute'])$('.'+k,el).classList.toggle('yes',t[k])
 }
}
export function editor(reset=false,force=false){
 const tr=current()
 sel.innerHTML=tracks().map(t=>opt(t.id,t.name,tr?.id)).join('');sel.style.color=tr?.color||''
 if(!S.showDock)return
 if(!tr&&S.dock!=='mixer'){ed.innerHTML='<div class="empty">选择或添加一条轨道即可编辑</div>';tools.replaceChildren();return}
 if(!force&&!reset&&scroll?.isConnected&&cv?.dataset.track===tr?.id&&cv?.dataset.dock===S.dock){
  sizeEditor();return
 }
 const sc=$('#mixer')||$('#steps')
 const xx=sc?.scrollLeft||0,yy=sc?.scrollTop||0
 tools.innerHTML=''
 if(S.dock==='mixer'){
  tools.innerHTML=btn('masterSet',icon('settings')+'总输出')
  $('#masterSet').onclick=()=>emit('master')
  mixer();$('#mixer').scrollLeft=reset?Math.max(0,(tracks().indexOf(tr)-2)*100):xx;return
 }
 if(S.dock==='steps'){
  stepBar=clamp(stepBar,0,S.p.bars-1)
  tools.innerHTML=btn('stepPrev',icon('left'))+'<span>第 '+(stepBar+1)+' 小节</span>'+btn('stepNext',icon('right'))+btn('loopStep',icon('loop'),'循环当前小节')
  $('#stepPrev').onclick=()=>{stepBar--;editor(false,true)}
  $('#stepNext').onclick=()=>{stepBar++;editor(false,true)}
  $('#loopStep').onclick=()=>{setRange(stepBar*bar(),(stepBar+1)*bar());S.loop=true;seek(S.range[0]);header();emit('range')}
  steps();$('#steps').scrollLeft=xx;$('#steps').scrollTop=yy;return
 }
 if(S.dock==='roll'&&tr.family==='音频'){
  ed.innerHTML='<div class="empty">'+icon('audio',28)+'<b>'+esc(tr.name)+'</b> 拖动时间线片段可剪短或移动音频。'+btn('audioInfo','打开音频通道')+'</div>'
  $('#audioInfo').onclick=()=>emit('side','inspector');return
 }
 const auto=S.dock==='auto'
 tools.innerHTML=(auto?'<select id="lane">'+opts(Object.fromEntries(Object.entries(dbRange).map(([k,d])=>[k,d[3]])),autoKey)+'</select>'+btn('clearAuto',icon('trash'),'清空自动化'):
  '<div class="group" id="edtools">'+['pick','pen','rubber'].map((k,i)=>'<button data-edit="'+k+'" class="'+(S.editTool===k?'on':'')+'" title="'+['框选与移动','绘制音符','橡皮擦'][i]+'">'+icon(['arrow','pen','eraser'][i])+'</button>').join('')+'</div>'+
  btn('quantize','量化','量化  Q')+btn('editMenu',icon('more'),'音符工具'))+
  stepTool()+btn('rollMin',icon('minus'),'缩小')+btn('rollPlus',icon('plus'),'放大')+btn('rollFit',icon('fit'),'显示选区')
 ed.innerHTML='<div id="escroll"><div id="eworld"><canvas id="ecanvas"></canvas></div></div><div id="ecursor" class="cursor"></div>'
 scroll=$('#escroll');cv=$('#ecanvas')
 cv.dataset.track=tr.id;cv.dataset.dock=S.dock
 if(auto){
  setupAuto()
  $('#lane').onchange=e=>{autoKey=e.target.value;drawAuto()}
  $('#clearAuto').onclick=()=>{if(!locked(tr)){snapshot();tr.auto[autoKey]=[];commit();mixNow()}}
 }else{
  setupRoll()
  $$('[data-edit]').forEach(b=>b.onclick=()=>{S.editTool=b.dataset.edit;$$('[data-edit]').forEach(a=>a.classList.toggle('on',a===b))})
  $('#quantize').onclick=()=>edit('quantize')
  $('#editMenu').onclick=()=>below($('#editMenu'),[...noteMenu(),'-',[S.ghost?'关闭背景音符':'显示背景音符',()=>{S.ghost=!S.ghost;drawRoll()}]])
 }
 const draw=auto?drawAuto:drawRoll
 scroll.onscroll=draw
 function zoom(f,x=KEY){
  const at=getBeat(x)
  S.rpx=clamp(S.rpx*f,5,440);sizeEditor()
  scroll.scrollLeft=at*S.rpx-(x-KEY);draw()
 }
 scroll.addEventListener('wheel',e=>{if(e.ctrlKey){e.preventDefault();zoom(Math.exp(-e.deltaY*.003),xy(e,scroll)[0])}},{passive:false})
 $('#rollMin').onclick=()=>zoom(.76);$('#rollPlus').onclick=()=>zoom(1.32)
 $('#snap').onchange=e=>{S.snap=+e.target.value;draw()}
 $('#rollFit').onclick=()=>centerRoll(...S.range,true)
 centerRoll()
}
sel.onchange=()=>choose(tracks().find(t=>t.id===sel.value))
$$('#d-tabs button').forEach(b=>b.onclick=()=>selectDock(b.dataset.dock))
$('#expand').onclick=()=>{if(!S.showDock)selectDock();$('#surface').classList.toggle('maximized');emit('resize')}
export function toggleDock(){
 S.showDock=!S.showDock
 $('#surface').classList.remove('maximized')
 $('#surface').classList.toggle('minimized',!S.showDock)
 $('#hideDock').innerHTML=icon(S.showDock?'down':'up')
 if(S.showDock)editor(true,true)
 emit('resize')
}
$('#hideDock').onclick=toggleDock
$('#resize').onpointerdown=e=>{
 if(!S.showDock)toggleDock()
 $('#surface').classList.remove('maximized')
 const h=$('#dock').getBoundingClientRect().height
 drag(e,v=>{$('#surface').style.setProperty('--dock',clamp(h+e.clientY-v.clientY,156,$('#surface').clientHeight-198)+'px');emit('resize')})
}


