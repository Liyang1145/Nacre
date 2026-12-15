import {$,$$,id,api,clamp,round,toast,status,cnkey,pad,fmtTime,icon,paintRange,esc} from './ui.js'
import {bindGestures,updateGestures} from './note-links.js'
export const S={
 info:null,p:null,selected:'',side:'ai',dock:'roll',showSide:true,showDock:true,
 beat:0,loop:false,follow:true,metro:false,record:false,playing:false,range:[0,24],
 tool:'pick',editTool:'pen',snap:.25,auto:'gain',rHeight:45,px:16,rpx:76,keyH:13,
 selection:new Set(),clip:null,clipboard:null,dirty:false,version:0,plan:null,preview:null,
 undo:[],redo:[],octave:4,kbd:false,saving:0,ghost:true,fit:true,plugins:{},wave:{},
 ai:{action:'rewrite',prompt:'水城的清晨，双簧管唱出圆舞曲，竖琴和弦乐轻柔应答。',style:'valse',seed:1704,temperature:.89,density:.57,human:.57,lead:'auto',chords:'',rhythm:false,guide:true,bars:8,start:0}
}
export const NN=['C','Db','D','Eb','E','F','F#','G','Ab','A','Bb','B']
export const Keys=Object.fromEntries(['major','minor'].flatMap(q=>NN.map(n=>[n+' '+q,cnkey(n+' '+q)])))
export const Meters=Object.fromEntries(['2/4','3/4','4/4','5/4','6/8','7/8','9/8','12/8'].map(m=>[m,m]))
export const tracks=()=>S.p.tracks, current=()=>tracks().find(t=>t.id===S.selected)||tracks()[0]
export const bar=()=>{const [a,b]=S.p.meter.split('/').map(Number);return a*4/b}
export const total=()=>S.p.bars*bar()
export function seconds(b){
 let sec=0,a=0,v=S.p.bpm
 for(const [t,n] of S.p.tempo){
  if(b<=t)break
  sec+=(t-a)*60/v;a=t;v=n
 }
 return sec+(b-a)*60/v
}
export function beatAt(s){
 let sec=0,a=0,v=S.p.bpm
 for(const [t,n] of S.p.tempo){
  const dt=(t-a)*60/v
  if(s<=sec+dt)break
  sec+=dt;a=t;v=n
 }
 return a+(s-sec)*v/60
}
export function setRange(a,b){
 S.range=[round(clamp(a,0,total()-.125)),round(clamp(b,Math.min(a,total()-.125)+.125,total()))]
 S.ai.start=Math.floor(S.range[0]/bar())
 S.ai.bars=clamp(Math.ceil(S.range[1]/bar())-S.ai.start,1,64)
 if($('#aiStart'))$('#aiStart').value=S.ai.start+1
 if($('#aiBars'))$('#aiBars').value=S.ai.bars
 $('#selection span').textContent=(S.ai.start+1)+' – '+Math.ceil(S.range[1]/bar())
}
export function setBank(){
 S.bank=Object.fromEntries(S.info.bank.map(v=>[v.id,v]))
 for(const p of S.info.plugins.filter(x=>x.instrument)){
  const k='vst:'+p.name
  S.bank[k]={id:k,name:p.name,family:'合成',library:'VST3',style:'vst',color:S.info.families['合成'],lo:21,hi:108}
 }
}
export function empty(title='未命名乐章'){
 return {version:1,title,author:'Nacre',bpm:108,tempo:[],key:'D minor',meter:'3/4',bars:16,chords:[],marks:[[0,'乐段 A']],tracks:[],master:{gain:0,reverb:.64,decay:2.6,pre:27,hall:'Hall',target:-16,inserts:[]},history:[]}
}
export function makeTrack(k,name){
 const v=S.bank[k],family=v?.family||'音频'
 return {id:id(),name:name||v?.name||'音频',instrument:k,family,color:S.info.families[family],notes:[],cuts:[],gain:-4,pan:0,send:.28,delay:0,
  low:0,mid:0,high:0,comp:0,cutoff:20000,mute:false,solo:false,locked:false,auto:{},inserts:[],controls:{},offset:0,reverse:false}
}
export function locked(t=current()){
 if(!t){toast('请先添加轨道');return true}
 if(t.locked){toast('轨道已锁定');return true}
 return false
}
export function setPrimary(k){
 S.selected=k;S.selection.clear();S.clip=null
}
export function install(p,initial=false){
 S.p=p;S.beat=0;S.preview=null;S.fit=true;S.dirty=!initial;S.plan=null;S.version++
 setPrimary(p.tracks.find(t=>t.notes.length)?.id||p.tracks[0]?.id||'')
 setRange(0,Math.min(total(),bar()*8))
 if(initial){S.undo=[];S.redo=[]}
}
export function clockUI(){
 const a=S.beat,k=bar()
 $('#time').textContent=fmtTime(seconds(a))
 $('#beat').textContent=pad(Math.floor(a/k)+1,3)+' . '+pad(Math.floor(a%k)+1)+' . '+pad(Math.floor(a%1*960),3)
 const v=S.p.tempo.findLast(x=>x[0]<=a)?.[1]||S.p.bpm
 if(document.activeElement!==$('#bpm'))$('#bpm').value=S.playing?round(v,1):S.p.bpm
}
export function header(){
 window.chrome?.webview?.postMessage('dirty'+Number(S.dirty))
 $('#title').textContent=S.p.title+(S.dirty?' •':'')
 document.title=S.p.title+'  —  Nacre'
 $('#undo').disabled=!S.undo.length
 $('#redo').disabled=!S.redo.length
 $('#meter').textContent=S.p.meter;$('#key').textContent=cnkey(S.p.key)
 $('#tracksCount').textContent=tracks().length
 for(const k of ['follow','metro','loop','rec','kbd'])$('#'+k).classList.toggle('on',!!S[k==='rec'?'record':k])
 $('#play').innerHTML=icon(S.playing?'pause':'play',19)
 $('#play').classList.toggle('live',S.playing)
 $('#kbd span').textContent='键盘 C'+S.octave
 clockUI()
}
export function snapshot(){
 if(S.preview)throw new Error('请先采用或放弃 AI 试听方案')
 for(const tr of S.p.tracks)bindGestures(tr)
 const item={p:JSON.stringify(S.p),selected:S.selected,range:[...S.range]}
 if(S.undo.at(-1)?.p!==item.p)S.undo.push(item)
 while(S.undo.length>70||S.undo.length>2&&S.undo.reduce((v,q)=>v+q.p.length,0)>24000000)S.undo.shift()
 S.redo.length=0
}
let saveTimer
export function dirty(){
 S.dirty=true;S.plan=null;S.version++
 clearTimeout(saveTimer)
 saveTimer=setTimeout(async()=>{
  if(!S.preview&&S.dirty){
   const j=++S.saving
   try{await api('save?autosave=true',S.p);if(j===S.saving)$('#save').title='已留存恢复副本  Ctrl+S 保存工程'}
   catch(e){toast('自动备份失败 · '+e.message,true)}
  }
 },1100)
 header()
}
export function history(back=true){
 const a=back?S.undo:S.redo,b=back?S.redo:S.undo
 if(!a.length)return false
 b.push({p:JSON.stringify(S.p),selected:S.selected,range:[...S.range]})
 const item=a.pop()
 S.p=JSON.parse(item.p);setPrimary(item.selected);setRange(...item.range)
 S.beat=Math.min(S.beat,total())
 dirty()
 return true
}
export function snap(n,step=S.snap){return Math.max(0,round(step>0?Math.round(n/step)*step:n))}
export function normalize(tr){
 tr.notes.sort((a,b)=>a[0]-b[0]||a[1]-b[1])
 for(const n of tr.notes){
  n[0]=clamp(n[0],0,bar()*512-.0001);n[1]=Math.round(clamp(n[1],0,127));n[2]=clamp(n[2],.0001,bar()*512-n[0]);n[3]=Math.round(clamp(n[3],1,127))
  S.p.bars=Math.max(S.p.bars,Math.ceil((n[0]+n[2])/bar()-.000001))
 }
 updateGestures(tr)
}
export const audible=t=>!t.mute&&(!tracks().some(x=>x.solo)||t.solo)
export const B=new EventTarget()
export function emit(k,detail){B.dispatchEvent(new CustomEvent(k,{detail}))}
export function on(k,handler){B.addEventListener(k,e=>handler(e.detail))}
export function commit(t=current(),reset=false){
 if(t)normalize(t)
 dirty();emit('changed',{tr:t,reset})
}
export function choose(t,recenter=true){
 if(!t)return
 setPrimary(t.id)
 emit('choose',recenter)
}

