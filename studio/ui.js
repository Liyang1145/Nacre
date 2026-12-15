export const $=(s,el=document)=>el.querySelector(s),$$=(s,el=document)=>Array.from(el.querySelectorAll(s))
export const clamp=(v,lo,hi)=>Math.max(lo,Math.min(hi,v)), round=(n,d=4)=>Number(n.toFixed(d))
export const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))
export const id=()=>crypto.randomUUID().replaceAll('-','').slice(0,12)
export const opt=(k,name,active)=>'<option value="'+esc(k)+'" '+(String(active)===String(k)?'selected':'')+'>'+esc(name)+'</option>'
export const opts=(items,active)=>Object.entries(items).map(([k,n])=>opt(k,n,active)).join('')
export const fmtDb=n=>(n>0?'+':'')+Number(n).toFixed(1)+' dB'
export const fmtPan=n=>Math.abs(n)<.005?'C':(n<0?'L ':'R ')+Math.round(Math.abs(n*100))
export const percent=n=>Math.round(n*100)+'%'
export const pad=(n,k=2)=>String(n).padStart(k,'0')
export const fmtTime=t=>pad(Math.floor(t/60))+':'+pad(Math.floor(t)%60)+'.'+pad(Math.floor((t%1)*1000),3)
export const pitch=p=>['C','C♯','D','D♯','E','F','F♯','G','G♯','A','A♯','B'][p%12]+(Math.floor(p/12)-1)
export const cnkey=s=>s.replace(' minor',' 小调').replace(' major',' 大调')
export const num=(n,a,b,f=a)=>Number.isFinite(+n)?clamp(+n,a,b):f
export const isTyping=e=>e.target.matches('input,select,textarea,[contenteditable]')&&!e.target.matches('input[type=range]')
const icons={
 folder:'M3 7V5q0-1 1-1h5l2 3h9q1 0 1 1v10a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2ZM3 10h18',
 save:'M4 3h13l4 4v13H3V4ZM8 3v6h8V3M7 20v-7h10v7',
 undo:'M9 5 4 10l5 5M4 10h10a6 6 0 0 1 5 9',redo:'m15 5 5 5-5 5m5-5H10a6 6 0 0 0-5 9',
 prev:'M6 5v14m12-14L8 12l10 7Z',stop:'M6 6h12v12H6Z',rec:'M19 12a7 7 0 1 1-14 0 7 7 0 1 1 14 0Z',play:'M7 4.8q0-1.4 1.4-.6l11 7q1.2.8 0 1.6l-11 7q-1.4.8-1.4-.6Z',
 pause:'M6 5h4v14H6Zm8 0h4v14h-4Z',
 loop:'m15 2 4 4-4 4m4-4H7a4 4 0 0 0-4 4v2m6 10-4-4 4-4m-4 4h12a4 4 0 0 0 4-4v-2',
 metro:'M10 3h4l5 17H5ZM9 15h6m-3-1 8-9',
 export:'M12 3v12m-5-5 5 5 5-5M4 15v4q0 2 2 2h12q2 0 2-2v-4',
 spark:'M10 4c1 6 2 7 8 8-6 1-7 2-8 8-1-6-2-7-8-8 6-1 7-2 8-8Zm8-2v6m-3-3h6m-2 11v4m-2-2h4',
 bank:'M3 6v14m4-16v16m5-14v14m4-15 5 14',settings:'M3 6h4m4 0h10M3 12h10m4 0h4M3 18h3m4 0h11M7 4h4v4H7Zm6 6h4v4h-4Zm-7 6h4v4H6Z',
 side:'M3 4h18v16H3Zm6 0v16',plus:'M5 12h14M12 5v14',minus:'M5 12h14',arrow:'m5 3 15 10-7 .7L9 20Z',
 cut:'m9 8 11 11M9 16 20 5M9 6a3 3 0 1 1-6 0 3 3 0 1 1 6 0ZM9 18a3 3 0 1 1-6 0 3 3 0 1 1 6 0Z',
 eraser:'M4 12 14 2l8 8-10 10H8l-6-6Zm3-3 8 8m-3 3h10',
 flag:'M5 22V3m0 1c5-4 10 4 15 0v10c-5 4-10-4-15 0',
 range:'M5 4v16M19 4v16M5 12h14M9 9l-3 3 3 3m6-6 3 3-3 3',
 follow:'M4 12h11m-4-4 4 4-4 4m8-12v16',layers:'m3 7 9-4 9 4-9 4ZM3 12l9 4 9-4M3 17l9 4 9-4',
 fit:'M9 4H4v5m11-5h5v5M4 15v5h5m11-5v5h-5',down:'m6 9 6 6 6-6',up:'m6 15 6-6 6 6',right:'m9 6 6 6-6 6',left:'m15 6-6 6 6 6',
 list:'M4 6h16M4 12h16M4 18h16',pen:'m4 15 12-12 5 5L9 20l-6 1ZM14 5l5 5',
 piano:'M2 5h20v14H2ZM7 5v14m5-14v14m5-14v14M6 5v8h2V5m8 0v8h2V5',mix:'M5 3v9m0 5v4M3 12h4v5H3Zm9-9v3m0 5v10M10 6h4v5h-4Zm9-3v9m0 5v4m-2-9h4v5h-4Z',
 steps:'M3 5h7v6H3Zm11 0h7v6h-7ZM3 15h7v4H3Zm11 0h7v4h-7Z',
 curve:'M3 17c11 1 6-12 18-11M3 15v4m18-15v4',expand:'M4 10V4h6m10 10v6h-6m-4-10L4 4m10 10 6 6',
 keyboard:'M2 5h20v14H2Zm3 4h.2m3 0h.2m3 0h.2m3 0h.2m3 0h.2M5 12h.2m3 0h.2m3 0h.2m3 0h.2m3 0h.2M8 15h8',
 midi:'M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0ZM7 13v.5m2-5V9m3-3v.5m3 2V9m2 4v.5M10 21v-4h4v4',
 mic:'M8 6a4 4 0 0 1 8 0v5a4 4 0 0 1-8 0Zm-3 6a7 7 0 0 0 14 0m-7 7v3',
 help:'M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0ZM9.5 9a2.6 2.6 0 1 1 4 2.3c-1 .6-1.5 1-1.5 2.2M12 17v.1',
 x:'m6 6 12 12M6 18 18 6',trash:'M3 6h18m-16 0 1 15h12l1-15M9 6V3h6v3m-5 4v7m4-7v7',lock:'M5 10h14v11H5Zm3 0V7a4 4 0 0 1 8 0v3',
 more:'M5 12h.1m6.9 0h.1m6.9 0h.1',search:'M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0Zm-2 5 6 6',dice:'m2 10 8-8 12 12-8 8Zm8-3 .1.1m1.9 4.9.1.1m1.9 4.9.1.1',
 copy:'M8 8h12v13H8ZM16 8V3H3v13h5',check:'m4 13 5 5L20 6',refresh:'M5 5v6h6m-6 0a8 8 0 1 1 1 6',
 magnet:'M4 4h5v10a3 3 0 0 0 6 0V4h5v10a8 8 0 0 1-16 0ZM4 9h5m6 0h5',
 audio:'M3 10v4m4-9v14m5-16v18m4-14v10m5-7v4',star:'m12 3 2.9 6 6.6.9-4.8 4.6 1.1 6.5-5.8-3.1L6.2 21l1.1-6.5-4.8-4.6L9.1 9Z',
 note:'M9 18V6l11-3v12M9 10l11-3M9 18a3 2.5 0 1 1-6 0 3 2.5 0 1 1 6 0Zm11-3a3 2.5 0 1 1-6 0 3 2.5 0 1 1 6 0Z',
 strings:'M15 9 21 3m-4 10c2-3-2-7-5-5-2 2-1 4-5 4-6 0-5 10 2 9 5-1 2-4 5-6Zm-7-1 3 3M6 18l10-10M18 4l2 2',
 wind:'m3 19 15-16 3 3L5 21Zm4-5 3 3m0-6 3 3m0-6 3 3',
 harp:'M3 5q6 6 12-1 5-4 6 1-6 3-6 15H9L3 5ZM10 8v11m4-13v12M7 8v6',
 brass:'M3 9h9c3 0 5-3 8-5v16c-3-3-6-5-8-5H7a3 3 0 0 1 0-6m1-3v6m3-6v6M3 8v3',
 drum:'M3 9a9 3 0 1 0 18 0A9 3 0 1 0 3 9Zm0 0v8a9 3 0 0 0 18 0V9M5 12l4 6 4-6 4 6 3-6M5 2l7 6'
}
export function icon(k,size=16){
 return '<svg aria-hidden="true" width="'+size+'" height="'+size+'" viewBox="0 0 24 24" fill="'+(['stop','play','pause','rec','prev'].includes(k)?'currentColor':'none')+'" stroke="currentColor" stroke-width="'+(k==='more'?3.5:1.75)+'" stroke-linecap="round" stroke-linejoin="round"><path d="'+(icons[k]||icons.note)+'"/></svg>'
}
export function setupIcons(el=document){$$('[data-i]',el).forEach(i=>i.innerHTML=icon(i.dataset.i,i.classList.contains('tiny')?12:16))}
export const glyph=f=>({'弦乐':'strings','铜管':'brass','竖琴':'harp','木管':'wind','键盘':'piano','打击':'drum','色彩':'spark','音频':'audio','合成':'audio'}[f]||'note')
export const btn=(name,text,title='',extra='')=>'<button id="'+name+'" title="'+esc(title)+'" '+extra+'>'+text+'</button>'
export function sized(canvas){
 const r=canvas.getBoundingClientRect(),d=Math.min(devicePixelRatio||1,2),w=r.width,h=r.height
 if(canvas.width!==Math.round(w*d)||canvas.height!==Math.round(h*d)){canvas.width=Math.round(w*d);canvas.height=Math.round(h*d)}
 const c=canvas.getContext('2d')
 c.setTransform(d,0,0,d,0,0);c.clearRect(0,0,w,h)
 return [c,w,h]
}
export function box(c,x,y,w,h,r,fill){
 if(w<=0||h<=0)return
 c.fillStyle=fill;c.beginPath();c.roundRect(x,y,w,h,r);c.fill()
}
export function xy(e,el=e.currentTarget){const r=el.getBoundingClientRect();return [e.clientX-r.left,e.clientY-r.top]}
export function drag(e,move,up=()=>{}){
 if(e.button!==0)return
 const end=ev=>{window.removeEventListener('pointermove',move);window.removeEventListener('pointerup',end);window.removeEventListener('pointercancel',end);up(ev)}
 window.addEventListener('pointermove',move);window.addEventListener('pointerup',end);window.addEventListener('pointercancel',end)
}
export const status=s=>$('#status').textContent=s
let toastTime
export function toast(s,error=false){
 const el=$('#notice');el.textContent=s;el.className=error?'show error':'show';clearTimeout(toastTime)
 toastTime=setTimeout(()=>el.className='',error?6000:2700)
}
export function error(e){console.error(e);toast(e?.message||String(e),true)}
export function menu(x,y,entries){
 const el=$('#context')
 el.replaceChildren()
 for(let item of entries.filter(v=>v)){
  if(item==='-'){el.append(document.createElement('hr'));continue}
  const [label,fn,key='',ic='']=item,b=document.createElement('button')
  b.innerHTML=(ic?icon(ic):'')+'<span>'+esc(label)+'</span><kbd>'+esc(key)+'</kbd>'
  b.onclick=()=>{el.hidden=true;fn()}
  el.append(b)
 }
 el.hidden=false;el.style.left=Math.max(3,Math.min(innerWidth-el.offsetWidth-5,x))+'px';el.style.top=Math.max(3,Math.min(innerHeight-el.offsetHeight-5,y))+'px'
}
export function below(el,entries){const b=el.getBoundingClientRect();menu(b.left,b.bottom+5,entries)}
export function modal(title,html,wide=false){
 const m=$('#modal')
 $('.modalTop strong').textContent=title
 $('#modalBody').innerHTML=html
 m.classList.toggle('wide',wide)
 if(!m.open)m.showModal()
 return $('#modalBody')
}
export const close=()=>$('#modal').close()
export async function api(path,body,format='json'){
 const init=body===undefined?{}:body instanceof FormData?{method:'POST',body}:{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}
 const r=await fetch('/api/'+path,init)
 if(!r.ok){let m=await r.text();try{m=JSON.parse(m).detail}catch{}throw new Error(m?.slice(0,350)||'请求失败')}
 return r[format]()
}
export function download(url,filename){
 const a=document.createElement('a');a.href=url;a.download=filename;a.click()
 if(url.startsWith('blob:'))setTimeout(()=>URL.revokeObjectURL(url),5000)
}
export function paintRange(el){
 const pct=(+el.value-Number(el.min||0))/(Number(el.max||100)-Number(el.min||0))*100
 el.style.setProperty('--v',pct+'%')
}
export function ranges(el=document){$$('input[type=range]',el).forEach(paintRange)}
export function wire(el,actions){for(const [s,fn] of Object.entries(actions)){const v=$(s,el);if(v)v.onclick=fn}}

