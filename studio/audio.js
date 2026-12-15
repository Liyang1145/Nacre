import {$,$$,api,toast,status,icon,error,clamp,fmtTime,round,paintRange,sized} from './ui.js'
import {S,bar,total,tracks,current,seconds,beatAt,audible,header,clockUI,emit,on,dirty,commit,snapshot,normalize,locked} from './state.js'
let ctx,mix,master,room,limiter,analyser,split,meterL,meterR,anchor=0,token=0,timer=null,roomToken=0
let scheduled=[],channels=new Map(),loaded=new Map(),active=new Set(),notesOn=new Map()
let position=0,clickAt=0,planLen=0,generating=false,recordingMic=null,lastRoom=''
let warmKey='',warmData=null
function roomKey(){
 const {decay,pre,hall}=S.p.master
 return 'room?decay='+decay+'&pre='+pre+'&hall='+hall
}
export function warmRoom(){
 const k=roomKey()
 if(ctx||warmKey===k)return
 warmKey=k
 warmData=api(k,undefined,'arrayBuffer').catch(()=>null)
}
const bytes=buf=>buf.length*buf.numberOfChannels*4
const db=v=>10**(v/20)
const closeNodes=nodes=>{for(const n of nodes)try{n.disconnect()}catch{}}
const param=(a,v)=>{a.setTargetAtTime(v,ctx.currentTime,.016)}
export function wake(){
 if(!ctx){
  ctx=new AudioContext({sampleRate:48000,latencyHint:'interactive'})
  mix=ctx.createGain()
  master=ctx.createGain()
  limiter=ctx.createDynamicsCompressor()
  Object.assign(limiter.threshold,{value:-3})
  limiter.knee.value=3;limiter.ratio.value=18;limiter.attack.value=.0024;limiter.release.value=.19
  room=ctx.createGain()
  mix.connect(master).connect(limiter).connect(ctx.destination)
  split=ctx.createChannelSplitter(2);limiter.connect(split)
  meterL=ctx.createAnalyser();meterR=ctx.createAnalyser();meterL.fftSize=meterR.fftSize=2048
  split.connect(meterL,0);split.connect(meterR,1)
  $('#rate').textContent=ctx.sampleRate/1000+' kHz'
  master.gain.value=db(S.p.master.gain-2)
 }
 if(ctx.state!=='running')ctx.resume().catch(error)
 return ctx
}
export async function updateRoom(){
 if(!ctx)return
 const k=roomKey()
 if(lastRoom===k)return
 const j=++roomToken
 const b=await loadBuffer(k,async()=>{
  const bytes=warmKey===k&&warmData?await warmData:null
  warmKey='';warmData=null
  return bytes||api(k,undefined,'arrayBuffer')
 })
 if(j!==roomToken)return
 const conv=ctx.createConvolver();conv.normalize=false;conv.buffer=b
 room.disconnect()
 room.connect(conv).connect(mix)
 lastRoom=k
}
let allocated=0
async function loadBuffer(key,fetcher){
 if(loaded.has(key)){
  const x=loaded.get(key);loaded.delete(key);loaded.set(key,x);return x.promise
 }
 const entry={size:0}
 entry.promise=(async()=>{
  const buf=await ctx.decodeAudioData(await fetcher())
  if(loaded.get(key)===entry){
   entry.size=bytes(buf);allocated+=entry.size
   for(const [k,o] of loaded){
    if(allocated<136*1024*1024)break
    if(o.size&&k!==key){loaded.delete(k);allocated-=o.size}
   }
  }
  return buf
 })().catch(e=>{loaded.delete(key);throw e})
 loaded.set(key,entry)
 return entry.promise
}
const get=k=>loadBuffer(k,()=>api(k,undefined,'arrayBuffer'))
const sound=v=>v.buf||get(v.k.startsWith('audio:')?'media/'+v.k.slice(6):'sample/'+v.k)
function channel(t){
 const input=ctx.createGain()
 const peakQ=(type,freq,q=.707)=>{
  const b=ctx.createBiquadFilter();b.type=type;b.frequency.value=freq;b.Q.value=q;return b
 }
 const low=peakQ('lowshelf',180),mid=peakQ('peaking',1150,.85),high=peakQ('highshelf',6300),cutoff=peakQ('lowpass',20000)
 const comp=ctx.createDynamicsCompressor();comp.threshold.value=-20;comp.knee.value=0;comp.attack.value=.024;comp.release.value=.158
 const dry=ctx.createGain(),delay=ctx.createDelay(2),feedback=ctx.createGain(),echo=ctx.createGain()
 delay.delayTime.value=45/S.p.bpm;feedback.gain.value=.29
 const pan=ctx.createStereoPanner(),gain=ctx.createGain(),send=ctx.createGain(),an=ctx.createAnalyser()
 an.fftSize=1024
 input.connect(low).connect(mid).connect(high).connect(cutoff).connect(comp).connect(dry).connect(pan)
 comp.connect(delay).connect(echo).connect(pan)
 delay.connect(feedback).connect(delay)
 pan.connect(gain).connect(mix)
 gain.connect(send).connect(room)
 gain.connect(an)
 const nodes=[input,low,mid,high,cutoff,comp,dry,delay,feedback,echo,pan,gain,send,an]
 const ch={input,low,mid,high,cutoff,comp,dry,delay,feedback,echo,pan,gain,send,an,nodes}
 channels.set(t.id,ch);return ch
}
const lane=(tr,key,b)=>{
 const a=tr.auto[key]
 if(!a?.length)return tr[key]
 if(b<=a[0][0])return a[0][1]
 for(let i=1;i<a.length;i++){
  const [end,v]=a[i]
  if(b<=end){const [start,w]=a[i-1];return w+(v-w)*(b-start)/(end-start)}
 }
 return a.at(-1)[1]
}
export function mixNow(onlyAuto=false){
 if(!ctx)return
 const b=S.beat
 if(!onlyAuto) param(master.gain,db(S.p.master.gain-2))
 for(const t of tracks()){
  const ch=channels.get(t.id)
  if(!ch||onlyAuto&&!Object.values(t.auto).some(a=>a?.length))continue
  for(const k of ['gain','pan','send','cutoff']){
   const v=lane(t,k,b)
   if(k==='gain')param(ch.gain.gain,audible(t)?db(v):0)
   else if(k==='pan')param(ch.pan.pan,v)
   else if(k==='send')param(ch.send.gain,v*S.p.master.reverb*2.45)
   else param(ch.cutoff.frequency,v)
  }
  if(onlyAuto)continue
  for(const k of ['low','mid','high'])param(ch[k].gain,t[k])
  param(ch.comp.ratio,1+4*t.comp)
  param(ch.echo.gain,t.delay*.54);param(ch.dry.gain,1-t.delay*.54)
 }
}
function silence(){
 if(!ctx)return
 const t=ctx.currentTime
 for(const node of active){try{node.stop(t+.022)}catch{}}
 active.clear()
 const old=[...channels.values()]
 channels.clear()
 for(const ch of old){ch.gain.gain.cancelScheduledValues(t);ch.gain.gain.setTargetAtTime(0,t,.005)}
 setTimeout(()=>old.forEach(ch=>closeNodes(ch.nodes)),80)
}
function route(buf,start,offset,duration,rate,volume,points,node,loop=false,skip=0,bend=null){
 const src=ctx.createBufferSource();src.buffer=buf;src.playbackRate.value=rate
 const env=ctx.createGain()
 const time=Math.max(ctx.currentTime,start)
 const late=(time-start)+offset
 if(bend&&bend.length){
  let value=0
  for(const [u,cents] of bend){
   if(u<=late){value=cents;continue}
   if(value!==null){src.detune.setValueAtTime(value,time);value=null}
   src.detune.linearRampToValueAtTime(cents,time+u-late)
  }
 }
 if(late>=duration)return
 if(loop&&buf.duration>.34&&duration*rate>buf.duration){
  src.loop=true;src.loopStart=buf.duration*.28;src.loopEnd=buf.duration*.73
 }else if(late*rate>=buf.duration)return
 let value=0,at=0,first=true
 for(const [u,v] of points){
  if(u>late){
   if(first){
    const from=value+(v-value)*(late-at)/(u-at||1)
    env.gain.setValueAtTime(late>.015?0:from*volume,time)
    if(late>.015)env.gain.linearRampToValueAtTime(from*volume,time+Math.min(.014,u-late))
    first=false
   }
   env.gain.linearRampToValueAtTime(v*volume,time+u-late)
  }
  value=v;at=u
 }
 src.connect(env).connect(node);active.add(src)
 src.onended=()=>{active.delete(src);src.disconnect();env.disconnect()}
 src.start(time,late*rate+skip);src.stop(time+duration-late+.005)
 return src
}
async function trigger(v,gen){
 const ch=channels.get(v.id)
 if(!ch)return
 const buf=await sound(v)
 if(gen!==token||!S.playing)return
 const start=anchor+v.start
 if(v.reverse){
  const rev=ctx.createBuffer(buf.numberOfChannels,buf.length,buf.sampleRate)
  for(let i=0;i<buf.numberOfChannels;i++)rev.getChannelData(i).set(buf.getChannelData(i).slice().reverse())
  route(rev,start,0,v.duration,v.rate,v.amp,v.env,ch.input,false,v.offset)
 }else if(v.offset>0)route(buf,start,0,v.duration,v.rate,v.amp,v.env,ch.input,!!v.loop,v.offset,v.bend)
 else route(buf,start,0,v.duration,v.rate,v.amp,v.env,ch.input,v.loop,0,v.bend)
}
function metro(t,strong){
 const osc=ctx.createOscillator(),e=ctx.createGain()
 osc.frequency.value=strong?1590:1070
 e.gain.setValueAtTime(.12,t);e.gain.exponentialRampToValueAtTime(.00001,t+.045)
 osc.connect(e).connect(mix);osc.start(t);osc.stop(t+.05)
}
let preloadIndex=0
function tick(){
 if(!S.playing||!ctx)return
 const at=ctx.currentTime-anchor
 S.beat=Math.max(0,beatAt(at))
 if(S.loop&&at>=seconds(S.range[1])){
  const lag=at-seconds(S.range[1])
  silence()
  for(const t of tracks())channel(t)
  seekInternal(S.range[0],Math.min(lag,.04));mixNow()
  return
 }
 if(at>=planLen&&!S.record){stop(true);return}
 while(position<scheduled.length&&scheduled[position].start<at+.27){
  const v=scheduled[position++]
  if(v.start+v.duration>at&&(!S.loop||v.start<seconds(S.range[1])))trigger(v,token).catch(error)
 }
 while(preloadIndex<scheduled.length&&scheduled[preloadIndex].start<at+3.3){
  const v=scheduled[preloadIndex++]
  if(v.start+v.duration>at)sound(v).catch(error)
 }
 const inc=S.p.meter.endsWith('/8')?.5:1
 while(seconds(clickAt)<at+.12){
  if(S.metro&&seconds(clickAt)>at-.025)metro(Math.max(ctx.currentTime,anchor+seconds(clickAt)),clickAt%bar()===0)
  clickAt+=inc
 }
 mixNow(true)
}
function seekInternal(beat,lag=0){
 S.beat=beat;anchor=ctx.currentTime-seconds(beat)+.044-lag
 position=0
 const at=seconds(beat)
 while(position<scheduled.length&&scheduled[position].start+scheduled[position].duration<=at)position++
 preloadIndex=position
 clickAt=Math.ceil((beat-.0001)*(S.p.meter.endsWith('/8')?2:1))/(S.p.meter.endsWith('/8')?2:1)
}
export function seek(beat,focus=false){
 S.beat=clamp(beat,0,total())
 if(S.playing){silence();for(const tr of tracks())channel(tr);seekInternal(S.beat);mixNow();tick()}
 clockUI();emit('cursor',focus)
}
export function stop(reset=false,keepRecord=false){
 token++;generating=false;clearInterval(timer)
 if(S.record&&!keepRecord)finishRecord()
 silence();S.playing=false
 if(reset)S.beat=S.loop?S.range[0]:0
 $('#play').classList.remove('waiting');header();emit('cursor',false)
}
async function prepare(t,p,plan){
 if(!t.instrument.startsWith('vst:')&&!t.inserts.some(x=>!x.bypass))return plan.tracks[t.id].map(v=>({...v,id:t.id}))
 const payload={...p,tracks:[t],history:[]}
 const b=await loadBuffer(JSON.stringify(payload),()=>api('freeze',payload,'arrayBuffer'))
 return [{id:t.id,buf:b,start:0,duration:b.duration,env:[[0,1],[b.duration,1]],rate:1,amp:1}]
}
export async function play(){
 if(S.playing||generating){stop();return}
 if(!S.record&&!tracks().some(t=>t.notes.length)){toast('双击钢琴卷帘写入音符，或在左侧生成乐段');return}
 const serial=++token
 wake()
 if(S.loop&&(S.beat<S.range[0]||S.beat>=S.range[1]))S.beat=S.range[0]
 if(S.beat>=total()-.001)S.beat=0
 $('#play').classList.add('waiting');generating=true
 status('载入乐器与空间…')
 try{
  const [plan]=await Promise.all([S.plan||api('plan',S.p),updateRoom()])
  if(serial!==token)return
  S.plan=plan
  const parts=await Promise.all(tracks().map(t=>prepare(t,S.p,plan)))
  if(serial!==token)return
  scheduled=parts.flat().sort((a,b)=>a.start-b.start)
  const at=seconds(S.beat)
  const ahead=scheduled.filter(v=>v.start<at+1.3&&v.start+v.duration>at)
  await Promise.all(ahead.map(sound))
  if(serial!==token)return
  planLen=Math.max(plan.duration,scheduled.reduce((n,v)=>Math.max(n,v.start+v.duration),0))+.8
  for(const t of tracks())channel(t)
  S.playing=true;seekInternal(S.beat);mixNow()
  header();tick();timer=setInterval(tick,25)
  status(S.record?'录制中 · 按 R 结束':'播放中 · '+tracks().filter(audible).length+' 轨  /  '+S.p.bars+' 小节')
 }catch(e){if(token===serial){stop();error(e)}}
 finally{if(token===serial){generating=false;$('#play').classList.remove('waiting')}}
}
export function restart(){if(S.playing||generating){stop(false,true);play()}}
const scratchpad=new Map()
export async function audition(instrument,pitch=67,velocity=86,controls={},key='',length=2.4){
 const c=wake()
 const p={instrument,pitch,velocity,controls,length}
 const mark={};if(key)scratchpad.set(key,mark)
 const buf=await loadBuffer('a'+JSON.stringify(p),()=>api('audition',p,'arrayBuffer'))
 if(key&&scratchpad.get(key)!==mark)return
 const src=c.createBufferSource(),env=c.createGain()
 env.gain.value=.84;src.buffer=buf;src.connect(env).connect(mix);src.start()
 mark.node=src;mark.env=env
 src.onended=()=>{src.disconnect();env.disconnect();if(key&&scratchpad.get(key)===mark)scratchpad.delete(key)}
}
export function hush(key){
 const m=scratchpad.get(key);scratchpad.delete(key)
 if(m?.node){m.env.gain.setTargetAtTime(0,ctx.currentTime,.043);m.node.stop(ctx.currentTime+.25)}
}
export function keyDown(note,vel=86){
 const t=current()
 if(!t||t.family==='音频'||notesOn.has(note))return
 wake()
 notesOn.set(note,{t,at:S.playing?Math.max(0,beatAt(ctx.currentTime-anchor)):S.beat,vel,record:S.record})
 audition(t.instrument,note,vel,t.controls,'key'+note,3.6).catch(error);emit('held',Array.from(notesOn.keys()))
}
export function keyUp(note){
 const n=notesOn.get(note);notesOn.delete(note);hush('key'+note)
 if(n?.record){
  const b=Math.min(512*bar(),S.playing?beatAt(ctx.currentTime-anchor):S.beat)
  n.t.notes.push([n.at,note,Math.max(.07,b-n.at),n.vel])
  normalize(n.t);dirty();emit('recorded')
 }
 emit('held',Array.from(notesOn.keys()))
}
export function releaseKeys(){for(const key of [...notesOn.keys()])keyUp(key)}
function finishRecord(){
 releaseKeys();S.record=false;commit();toast('已结束 MIDI 录制')
}
export function record(){
 if(S.record){stop();return}
 if(locked()||current().family==='音频')return toast('请先选择可编辑的乐器轨道')
 snapshot();S.record=true;S.kbd=true;header()
 if(!S.playing)play()
 toast('MIDI 录制中 · A S D F G H J K 演奏，R 结束')
}
export async function midi(){
 if(S.midi){for(const input of S.midi.inputs.values())input.onmidimessage=null;S.midi=null;$('#midi').classList.remove('on');return}
 if(!navigator.requestMIDIAccess)return toast('当前浏览器不支持 Web MIDI')
 const access=await navigator.requestMIDIAccess()
 if(!access.inputs.size)return toast('未找到 MIDI 输入设备')
 S.midi=access
 for(const input of access.inputs.values()){
  input.onmidimessage=e=>{
   const [cmd,note,vel]=e.data
   if((cmd&240)===144&&vel)keyDown(note,vel)
   if((cmd&240)===128||((cmd&240)===144&&!vel))keyUp(note)
  }
 }
 $('#midi').classList.add('on')
 toast('已连接 '+Array.from(access.inputs.values(),d=>d.name).join('、'))
}
export async function mic(){
 if(recordingMic){recordingMic.stop();return}
 const stream=await navigator.mediaDevices.getUserMedia({audio:{echoCancellation:false,noiseSuppression:false,autoGainControl:false}})
 try{
  const c=wake(),input=c.createMediaStreamSource(stream),rec=c.createScriptProcessor(4096,1,1)
  const data=[],pos=S.beat
  input.connect(rec);rec.connect(c.destination)
  rec.onaudioprocess=e=>data.push(e.inputBuffer.getChannelData(0).slice())
  $('#mic').classList.add('on')
  status('音频录制中 · 再次点击录音即可结束')
  recordingMic={stop:()=>{
   stream.getTracks().forEach(t=>t.stop());closeNodes([input,rec]);rec.onaudioprocess=null;recordingMic=null
   $('#mic').classList.remove('on')
   if(data.length<2)return
   const length=data.reduce((n,b)=>n+b.length,0),out=new ArrayBuffer(44+length*2),view=new DataView(out)
   const str=(i,s)=>Array.from(s,(ch,j)=>view.setUint8(i+j,ch.charCodeAt(0)))
   const u32=(i,n)=>view.setUint32(i,n,true),u16=(i,n)=>view.setUint16(i,n,true)
   str(0,'RIFF');u32(4,out.byteLength-8);str(8,'WAVEfmt ');u32(16,16);u16(20,1);u16(22,1);u32(24,c.sampleRate);u32(28,c.sampleRate*2)
   u16(32,2);u16(34,16);str(36,'data');u32(40,length*2)
   let i=44;for(const block of data)for(const s of block){view.setInt16(i,Math.round(clamp(s,-1,1)*32767),true);i+=2}
   emit('file',{file:new File([out],'录音 '+new Date().toLocaleTimeString().replaceAll(':','-')+'.wav'),pos})
  }}
 }catch(e){stream.getTracks().forEach(t=>t.stop());throw e}
}
const samples=new Float32Array(2048)
function peak(an){
 if(!an)return 0
 an.getFloatTimeDomainData(samples)
 let v=0
 for(let j=0;j<an.fftSize;j+=2)v=Math.max(v,Math.abs(samples[j]))
 return clamp(1+20*Math.log10(Math.max(v,.001))/54,0,1)
}
let lastUpdate=0
export function meters(now){
 requestAnimationFrame(meters)
 if(!S.p||now-lastUpdate<40||document.hidden)return
 lastUpdate=now
 if(S.playing){S.beat=clamp(beatAt(ctx.currentTime-anchor),0,total());clockUI();emit('cursor',false)}
 const [c,w,h]=sized($('#master'))
 const peaks=[peak(meterL),peak(meterR)]
 for(let i=0;i<2;i++)for(let j=0;j<28;j++){
  c.fillStyle=j<peaks[i]*28?j>=26?'#f48b85':j>=22?'#f1c981':'#85dec9':'#353d46'
  c.fillRect(j*w/28,i*(h/2+1),Math.max(1,w/28-1.2),h/2-1.3)
 }
 if(!S.playing&&!S.meterReset)return
 S.meterReset=S.playing
 const levels=new Map()
 for(const el of $$('[data-level]')){
  const key=el.dataset.level
  if(!levels.has(key))levels.set(key,key==='master'?Math.max(...peaks):peak(channels.get(key)?.an))
  el.style.setProperty('--level',(levels.get(key)*100)+'%')
 }
}


