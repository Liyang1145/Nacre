// Keep a played gesture attached to the note being dragged. No extra keys
// are added to the project format. A simultaneous chord needs the old key.
const tracked=new WeakMap()
const signature=(beat,key)=>beat+'|'+key
export function bindGestures(tr){
 if(!tr.pitchBends?.length&&!tr.roundRobinTakes?.length){tracked.delete(tr);return}
 const byKey=new Map()
 for(const n of tr.notes){
  const k=signature(n[0],n[1])
  byKey.set(k,byKey.has(k)?null:n)
 }
 const links=new Map()
 for(const attr of ['pitchBends','roundRobinTakes']){
  for(const x of tr[attr]||[]){
   const n=byKey.get(signature(x[0],x[1]))
   if(n)links.set(x,n)
  }
 }
 tracked.set(tr,links)
}
export function updateGestures(tr){
 const links=tracked.get(tr)
 if(!links)return
 const notes=new Set(tr.notes)
 for(const attr of ['pitchBends','roundRobinTakes']){
  if(!tr[attr]?.length)continue
  tr[attr]=tr[attr].filter(x=>{
   const n=links.get(x)
   if(!n)return true
   if(!notes.has(n))return false
   if(attr==='roundRobinTakes'&&x[1]!==n[1])return false
   x[0]=n[0];x[1]=n[1]
   return true
  })
 }
}
