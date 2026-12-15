import {$,$$,esc,icon,glyph,pad,clamp,sized,xy,box,drag,toast,menu,below,round,id,paintRange,status,api,btn} from './ui.js'
import {S,bar,total,tracks,current,choose,locked,header,dirty,commit,normalize,on,emit,snapshot,setRange,audible,seconds,beatAt,snap} from './state.js'
import {seek,mixNow} from './audio.js'
const scroll=$('#ascroll'),roll=$('#tracks'),ruler=$('#ruler canvas'),heads=$('#heads>div')
const font='12px "Microsoft YaHei UI", sans-serif'
const mono='11px "Cascadia Mono",Consolas,monospace'
const palette=['#7edaca','#95bafa','#edb780','#adaaef','#82c8d9','#e7bc78','#e4929e']
let clips=[],moving=null
const rowIn=y=>Math.floor((y+scroll.scrollTop)/S.rHeight)
const beatIn=x=>clamp((x+scroll.scrollLeft)/S.px,0,total())
const left=b=>b*S.px-scroll.scrollLeft
export function trackMenus(tr){
 const ix=tracks().indexOf(tr)
 const shift=n=>{snapshot();tracks().splice(ix,1);tracks().splice(n,0,tr);commit(tr)}
 return [
  ['通道与音色',()=>{choose(tr,false);emit('side','inspector')},'I','settings'],
  ['重命名',()=>emit('rename',tr),'F2','pen'],
  [tr.locked?'解除锁定':'锁定轨道',()=>{snapshot();tr.locked=!tr.locked;commit(tr)},'','lock'],
  ['复制轨道',()=>{snapshot();const nt=structuredClone(tr);nt.id=id();nt.name=tr.name.slice(0,88)+' 副本';nt.locked=false;tracks().splice(ix+1,0,nt);choose(nt);commit(nt)},'','copy'],
  ix>0&&['上移轨道',()=>shift(ix-1),'','up'], ix<tracks().length-1&&['下移轨道',()=>shift(ix+1),'','down'],
  '-',!tr.locked&&['删除轨道',()=>{snapshot();tracks().splice(ix,1);S.selected=tracks()[Math.min(ix,tracks().length-1)]?.id||'';S.selection.clear();S.clip=null;commit(null,true)},'','trash']]
}
export function toggleTrack(tr,k){
 snapshot();tr[k]=!tr[k];dirty();mixNow();emit('mix')
}
export function headsUI(){
 heads.innerHTML=tracks().map((t,i)=>'<div class="head '+(S.selected===t.id?'chosen ':'')+(audible(t)?'':'muted')+'" style="--c:'+t.color+';height:'+S.rHeight+'px" data-id="'+t.id+'"><em>'+pad(i+1)+'</em><i>'+icon(t.locked?'lock':glyph(t.family),17)+'</i><span title="'+esc(t.name)+'">'+esc(t.name)+'</span><button class="mute '+(t.mute?'yes':'')+'" title="静音">M</button><button class="solo '+(t.solo?'yes':'')+'" title="独奏">S</button><div class="mini" data-level="'+t.id+'"></div></div>').join('')+'<button class="newTrack">'+icon('plus')+' 添加轨道</button>'
 heads.style.transform='translateY(-'+scroll.scrollTop+'px)'
 $('#tracksCount').textContent=tracks().length
}
function getHead(e){const h=e.target.closest('[data-id]');return h&&tracks().find(t=>t.id===h.dataset.id)}
heads.onclick=e=>{
 const t=getHead(e)
 if(!t){if(e.target.closest('.newTrack'))emit('side','bank');return}
 if(e.target.closest('.mute'))return toggleTrack(t,'mute')
 if(e.target.closest('.solo'))return toggleTrack(t,'solo')
 choose(t)
}
heads.ondblclick=e=>{const t=getHead(e);if(t&&!e.target.closest('button'))emit('side','inspector')}
heads.oncontextmenu=e=>{e.preventDefault();const t=getHead(e);if(t)menu(e.clientX,e.clientY,trackMenus(t))}
$('#heads').onwheel=e=>{e.preventDefault();scroll.scrollTop+=e.deltaY}
function layoutClips(){
 const b=bar()
 clips=[]
 for(const [i,tr] of tracks().entries()){
  if(tr.family==='音频'){
   for(const n of tr.notes)clips.push({tr,i,a:n[0],b:n[0]+n[2],notes:[n]})
   const key=tr.instrument.slice(6)
   if(!S.wave[key]){S.wave[key]=[];api('wave/'+key).then(p=>{S.wave[key]=p;drawPlaylist()}).catch(()=>{})}
   continue
  }
  const cuts=[...new Set([0,...S.p.marks.map(m=>m[0]),...tr.cuts,total()])].sort((x,y)=>x-y)
  let prev=null,ci=0
  for(const n of tr.notes){
   const start=Math.max(0,n[0]),near=Math.min(total()-.001,start+.135)
   while(ci+1<cuts.length-1&&near>=cuts[ci+1])ci++
   const a=Math.max(cuts[ci],Math.floor(near/b)*b)
   const end=Math.min(cuts[ci+1],Math.max(a+.12,Math.ceil((start+n[2]-.065)/b)*b))
   if(!prev||prev.ci!==ci||a>prev.b+.05){
    prev={tr,i,a,b:end,ci,notes:[n]};clips.push(prev)
   }else{prev.b=Math.max(prev.b,end);prev.notes.push(n)}
  }
 }
}
const zone=clip=>clip&&clip.tr===current()&&S.clip?.t===clip.tr.id&&Math.abs(S.clip.a-clip.a)<.1
const clipAt=(x,y)=>clips.find(c=>c.i===rowIn(y)&&c.a<=beatIn(x)&&c.b>=beatIn(x))
export function drawRuler(){
 const [c,w,h]=sized(ruler),b=bar(),unit=S.px*b
 const start=Math.floor(scroll.scrollLeft/unit),end=Math.min(S.p.bars,Math.ceil((scroll.scrollLeft+w)/unit))
 c.fillStyle='#171c22';c.fillRect(0,0,w,h);c.fillStyle='#11151a';c.fillRect(0,h-19,w,19)
 const skip=unit>=32?1:unit>=15?2:unit>=7?4:8
 c.font=mono;c.textBaseline='middle'
 for(let j=start;j<end;j++){
  const x=Math.floor(left(j*b))+.5
  c.fillStyle=j%4===0?'#4a535e':'#333942'
  c.fillRect(x,22,1,j%skip===0?16:8);if(j%(unit>=43?1:unit>=18?2:unit>=8.5?4:8)===0)c.fillRect(x,h-18,1,17)
  if(unit>78)for(let a=1;a<b;a++){c.fillStyle='#454c55';c.fillRect(x+a*S.px,33,1,5)}
  if(j%skip===0){
   c.fillStyle=j%4===0?'#d4d9e0':'#8c97a4'
   c.fillText(j+1,x+4,30)
  }
  const val=S.p.chords[j]
  const spacing=unit>=43?1:unit>=18?2:unit>=8.5?4:8
  if(val&&j%spacing===0){
   c.save();c.beginPath();c.rect(x+1,h-18,unit*spacing-1,18);c.clip()
   c.fillStyle='#96a6b8';c.font='11px "Segoe UI",sans-serif';c.fillText(val,x+3,h-9);c.restore()
  }
 }
 const marks=S.p.marks
 for(let j=0;j<marks.length;j++){
  const x=left(marks[j][0]),u=left(marks[j+1]?.[0]??total())-x
  if(x>w||x+u<0)continue
  const color=palette[j%palette.length]
  c.fillStyle=color+'25';c.fillRect(x,0,u-1,20)
  c.fillStyle=color;c.fillRect(x,0,2,20)
  if(u>18){
   c.save();c.beginPath();c.rect(x+2,0,u-5,20);c.clip();c.font='500 11px "Microsoft YaHei UI"'
   c.fillText(marks[j][1],Math.max(x+8,6),10);c.restore()
  }
 }
 const x=left(S.range[0]),len=(S.range[1]-S.range[0])*S.px
 c.fillStyle=S.loop?'#8ce6cf28':'#d9eafa0d';c.fillRect(x,20,len,20)
 c.fillStyle=S.loop?'#8ce6cf':'#708e9e';c.fillRect(x,20,len,2);c.fillRect(x,20,2,5);c.fillRect(x+len-2,20,2,5)
}
function drawClip(c,clip,a=clip.a,b=clip.b,i=clip.i,ghost=false){
 const {tr,notes}=clip
 const y=i*S.rHeight-scroll.scrollTop+3,h=S.rHeight-6
 const x=left(a)+1,w=Math.max(2,(b-a)*S.px-2)
 const col=tr.color,selected=zone(clip)
 c.save()
 c.globalAlpha=ghost?.74:!audible(tr)?.26:moving?.clip===clip?.35:1
 c.beginPath();c.roundRect(x,y,w,h,3.5);c.clip()
 c.fillStyle='#15191f';c.fillRect(x,y,w,h)
 c.fillStyle=col+(selected?'80':tr.id===S.selected?'62':'47');c.fillRect(x,y,w,h)
 c.fillStyle=col+(selected?'ff':'dc');c.fillRect(x,y,w,2.4)
 c.fillStyle=col;c.fillRect(x,y+2,1.1,h-2)
 const label=w>96&&h>34
 if(label){
   c.fillStyle=col;c.font='10px "Microsoft YaHei UI"';c.textBaseline='middle';c.fillText(tr.name,Math.max(3,x+5),y+10)
 }
 const t=y+(label?17:6),u=Math.max(8,h-(label?20:9))
 if(tr.family==='音频'){
  const peaks=S.wave[tr.instrument.slice(6)]||[]
  c.fillStyle=col
  for(let j=0;j<Math.min(w,roll.clientWidth+3);j+=1.5){
   const xx=Math.max(0,x)+j,amp=peaks[Math.floor((xx-x)/w*peaks.length)]||.02
   c.fillRect(xx,t+u*(.5-amp*.5),1,u*amp)
  }
 }else{
  const high=Math.max(...notes.map(n=>n[1])),low=Math.min(...notes.map(n=>n[1]))
  const span=Math.max(high-low,10),mid=(high+low)*.5
  c.fillStyle=col
  for(const n of notes){
   const yy=t+u*(.5-(n[1]-mid)/span*.86)
   const nx=Math.max(x+2,x+(n[0]-clip.a)*S.px)
   const ww=Math.max(1.5,n[2]*S.px-.85)
   c.fillRect(nx,Math.round(yy)-1,ww,h>35?2.25:1.65)
  }
 }
 if(selected||ghost){c.lineWidth=2.3;c.strokeStyle=ghost?'#fff':col;c.stroke()}
 c.restore()
}
export function drawPlaylist(){
 if(!S.p)return
 const [c,w,h]=sized(roll),unit=bar()*S.px,top=scroll.scrollTop
 c.fillStyle='#12161b';c.fillRect(0,0,w,h)
 const first=Math.floor(scroll.scrollLeft/unit)
 for(let j=first;j<=first+Math.ceil(w/unit);j++){
  const x=Math.floor(left(j*bar()))
  if(Math.floor(j/4)%2===0){c.fillStyle='#171b21';c.fillRect(x,0,Math.ceil(unit),h)}
  if(unit>72)for(let q=1;q<bar();q++){c.fillStyle='#20242b';c.fillRect(Math.round(x+q*S.px),0,1,h)}
  c.fillStyle=j%4===0?'#323840':'#23292f';c.fillRect(x,0,1,h)
 }
 for(let j=Math.floor(top/S.rHeight);j<=(top+h)/S.rHeight;j++){
  const y=j*S.rHeight-top
  if(tracks()[j]?.id===S.selected){c.fillStyle=tracks()[j].color+'10';c.fillRect(0,y,w,S.rHeight)}
  c.fillStyle='#282d34';c.fillRect(0,y+S.rHeight-1,w,1)
 }
 for(const [a] of S.p.marks){c.fillStyle='#444c5866';c.fillRect(Math.round(left(a)),0,1,h)}
 if(S.loop){c.fillStyle='#83efd007';c.fillRect(left(S.range[0]),0,(S.range[1]-S.range[0])*S.px,h)}
 for(const clip of clips){
   if(clip.i*S.rHeight>top+h||(clip.i+1)*S.rHeight<top||left(clip.b)<0||left(clip.a)>w)continue
   drawClip(c,clip)
 }
 if(moving)drawClip(c,moving.clip,moving.a,moving.b,moving.i,true)
 if(!tracks().length){
  c.textAlign='center';c.fillStyle='#a6b1bf';c.font=font;c.fillText('从音色库添加乐器，拖入 MIDI 或音频，或用 AI 生成第一段音乐',w/2,h/2)
 }
 drawRuler();cursor()
}
export function cursor(focus=false){
 const el=$('#cursor')
 const x=left(S.beat)
 if((focus||S.follow&&S.playing)&&(x<0||x>scroll.clientWidth-3))scroll.scrollLeft=Math.max(0,S.beat*S.px-scroll.clientWidth*.12)
 el.hidden=x<-1||x>scroll.clientWidth
 el.style.transform='translateX('+x+'px)'
}
export function playlist(reflow=true){
 if(!S.p)return
 const fit=Math.max(.09,(scroll.clientWidth-2)/total())
 if(S.fit)S.px=fit
 else S.px=clamp(S.px,fit,Math.max(240,fit))
 $('#aworld').style.width=Math.ceil(Math.max(total()*S.px,scroll.clientWidth))+'px'
 $('#aworld').style.height=Math.max((tracks().length+1)*S.rHeight,scroll.clientHeight)+'px'
 roll.style.width=scroll.clientWidth+'px';roll.style.height=scroll.clientHeight+'px'
 if(S.fit){
  S.px=Math.max(.09,(scroll.clientWidth-2)/total())
  $('#aworld').style.width=scroll.clientWidth+'px'
 }
 $('#zoom').value=S.fit?0:100*Math.log(S.px/fit)/Math.log(Math.max(241,fit*2)/fit)
 paintRange($('#zoom'))
 if(reflow){layoutClips();headsUI()}
 drawPlaylist()
}
function zoom(factor,x=scroll.clientWidth/2){
 const at=beatIn(x),fit=(scroll.clientWidth-2)/total()
 S.px=Math.max(.09,S.px*factor);S.fit=S.px<=fit+.02
 playlist(false);scroll.scrollLeft=at*S.px-x;drawPlaylist()
}
function selectClip(clip){
 choose(clip.tr,false)
 S.clip={t:clip.tr.id,a:clip.a,b:clip.b}
 S.selection=new Set(clip.notes);setRange(clip.a,clip.b);emit('clip',clip);drawPlaylist()
}
export function removeClip(clip=clips.find(zone)){
 if(!clip||locked(clip.tr))return
 snapshot();clip.tr.notes=clip.tr.notes.filter(n=>!clip.notes.includes(n))
 S.clip=null;S.selection.clear();commit(clip.tr)
}
function splitClip(clip,b){
 if(!clip||locked(clip.tr)||b<=clip.a||b>=clip.b)return
 snapshot()
 const tr=clip.tr
 tr.cuts=[...new Set([...tr.cuts,b])].sort((x,y)=>x-y)
 const split=[]
 for(const n of tr.notes){
  if(n[0]<b-.14&&n[0]+n[2]>b+.09){
   split.push([b,n[1],round(n[0]+n[2]-b),n[3]])
   n[2]=round(b-n[0])
  }
 }
 tr.notes.push(...split)
 S.clip=null;S.selection.clear();commit(tr)
}
roll.oncontextmenu=e=>{
 e.preventDefault()
 const [x,y]=xy(e),clip=clipAt(x,y),t=tracks()[rowIn(y)]
 if(!t){emit('side','bank');return}
 if(!clip){menu(e.clientX,e.clientY,trackMenus(t));return}
 selectClip(clip)
 menu(e.clientX,e.clientY,[
  ['在钢琴卷帘编辑',()=>emit('dock','roll'),'','piano'],
  ['循环片段',()=>{S.loop=true;header();seek(clip.a);drawPlaylist()},'L','loop'],
  t.family!=='音频'&&['在此分割',()=>splitClip(clip,snap(beatIn(x),.5)),'','cut'],
  ['向后复制',()=>emit('duplicate',clip.b-clip.a),'Ctrl+D','copy'],
  ['AI 改写片段',()=>{S.ai.action='rewrite';emit('side','ai')},'','spark'],
  ['删除片段',()=>removeClip(clip),'Del','trash']])
}
roll.ondblclick=e=>{
 const [x,y]=xy(e),tr=tracks()[rowIn(y)]
 if(!tr)return
 const clip=clipAt(x,y)
 if(clip)selectClip(clip)
 else{choose(tr,false);const a=snap(Math.floor(beatIn(x)/bar())*bar(),bar());setRange(a,Math.min(total(),a+bar()*4))}
 emit('dock','roll');emit('clip',{a:S.range[0],b:S.range[1],tr})
}
roll.onpointerdown=e=>{
 if(e.button!==0)return
 const [x,y]=xy(e),clip=clipAt(x,y),tr=tracks()[rowIn(y)]
 if(!clip){
  if(tr)choose(tr,false)
  seek(snap(beatIn(x)))
  return
 }
 if(S.tool==='rubber'){removeClip(clip);return}
 if(S.tool==='cut'){
  if(tr.family==='音频')return toast('音频片段可在通道面板调整起始偏移')
  splitClip(clip,snap(beatIn(x),.5));return
 }
 selectClip(clip)
 if(tr.locked||S.preview)return
 const stretch=left(clip.b)-x<6
 drag(e,ev=>{
  const [px,py]=xy(ev,roll)
  if(Math.abs(px-x)<4&&Math.abs(py-y)<5)return
  const delta=Math.round((px-x)/S.px/(ev.altKey?.125:bar()))*(ev.altKey?.125:bar())
  const a=stretch?clip.a:clamp(clip.a+delta,0,512*bar()-(clip.b-clip.a))
  const b=stretch?clamp(clip.b+delta,a+.25,512*bar()):a+clip.b-clip.a
  moving={clip,a,b,i:stretch?clip.i:clamp(rowIn(py),0,tracks().length-1)}
  drawPlaylist()
 },ev=>{
  if(!moving)return
  const {a,b,i}=moving;moving=null
  const dst=tracks()[i]
  if(dst.locked||((tr.family==='音频'||dst.family==='音频')&&tr!==dst)){drawPlaylist();return toast('该轨道不接受此片段')}
  snapshot()
  const ratio=(b-a)/(clip.b-clip.a)
  const copies=clip.notes.map(([u,p,d,v])=>[a+(u-clip.a)*ratio,p,d*ratio,v])
  if(!ev.ctrlKey)tr.notes=tr.notes.filter(n=>!clip.notes.includes(n))
  dst.notes.push(...copies);dst.cuts.push(a,b);S.selected=dst.id;S.selection=new Set(copies);S.clip={t:dst.id,a,b}
  normalize(dst);setRange(a,b);commit(dst)
 })
}
ruler.onpointerdown=e=>{
 if(e.button!==0)return
 const [x,y]=xy(e),beat=beatIn(x)
 if(y<20){
  const mark=S.p.marks.findLast(m=>m[0]<=beat)
  if(mark){setRange(mark[0],S.p.marks.find(m=>m[0]>beat)?.[0]||total());seek(mark[0]);drawRuler();emit('range');return}
 }
 if(y>39){emit('chords',Math.floor(beat/bar()));return}
 seek(snap(beat))
 drag(e,ev=>{
  const end=beatIn(xy(ev,ruler)[0])
  if(Math.abs(ev.clientX-e.clientX)>4){
   setRange(Math.floor(Math.min(beat,end)/bar())*bar(),Math.ceil(Math.max(beat,end)/bar())*bar())
   drawPlaylist();emit('range')
  }
 })
}
scroll.onscroll=()=>{heads.style.transform='translateY(-'+scroll.scrollTop+'px)';drawPlaylist()}
scroll.addEventListener('wheel',e=>{
 if(e.ctrlKey){e.preventDefault();zoom(Math.exp(-e.deltaY*.003),xy(e,scroll)[0])}
},{passive:false})
$('#zoom').oninput=e=>{
 const fit=(scroll.clientWidth-2)/total()
 zoom(fit*(Math.max(241,fit*2)/fit)**(+e.target.value/100)/S.px)
}
$('#fit').onclick=()=>{S.fit=true;playlist(false)}
$('#plus').onclick=()=>zoom(1.3);$('#minus').onclick=()=>zoom(.76)
$('#rowview').onclick=()=>{S.rHeight=S.rHeight===45?31:S.rHeight===31?60:45;playlist()}
$('#sort').onclick=()=>below($('#sort'),[
 ['取消全部静音和独奏',()=>{snapshot();tracks().forEach(t=>{t.solo=false;t.mute=false});dirty();mixNow();emit('mix')}],
 ['按乐器组排列',()=>{snapshot();const families=Object.keys(S.info.families);tracks().sort((a,b)=>families.indexOf(a.family)-families.indexOf(b.family));commit()}],
 ['精简轨道高度',()=>{S.rHeight=31;playlist()}],['标准轨道高度',()=>{S.rHeight=45;playlist()}]])
export function tool(key){S.tool=key;$$('#arr-tools button').forEach(b=>b.classList.toggle('on',b.dataset.tool===key));roll.style.cursor=key==='pick'?'default':'crosshair'}
$$('#arr-tools button').forEach(b=>b.onclick=()=>tool(b.dataset.tool))
tool('pick')

