import {useEffect,useState} from 'react'
const W=900,H=540
const SC={ready:'#6FB07F',attention:'#E0556F',monitor:'#E3B04B'}
const TC={issuer:'#F1D9B0',kx:'#8FB4E0',lock:'#B9A0E0'}
const LEG=[['Website: quantum-safe key exchange',SC.ready],['Website: needs attention',SC.attention],['Website: unverified',SC.monitor],['Certificate issuer',TC.issuer],['Key exchange',TC.kx],['Certificate lock',TC.lock]]
const short=s=>s.length>24?s.slice(0,23)+'…':s
export default function Graph({g}){
  const [pos,setPos]=useState({}),[sel,setSel]=useState(null),[z,setZ]=useState(1)
  const key=g.nodes.map(n=>n.id).join('|')
  useEffect(()=>{
    const N=g.nodes.map((n,i)=>({id:n.id,x:W/2+Math.cos(i*2.4)*160+Math.random()*30,y:H/2+Math.sin(i*2.4)*160+Math.random()*30,vx:0,vy:0}))
    const ix=Object.fromEntries(N.map(n=>[n.id,n]))
    for(let it=0;it<320;it++){
      for(const a of N)for(const b of N)if(a!==b){const dx=a.x-b.x,dy=a.y-b.y,d=Math.hypot(dx,dy)||1,f=3200/(d*d);a.vx+=dx/d*f;a.vy+=dy/d*f}
      for(const l of g.links){const a=ix[l.source],b=ix[l.target];if(!a||!b)continue;const dx=b.x-a.x,dy=b.y-a.y,d=Math.hypot(dx,dy)||1,f=(d-120)*0.02;a.vx+=dx/d*f;a.vy+=dy/d*f;b.vx-=dx/d*f;b.vy-=dy/d*f}
      for(const n of N){n.vx+=(W/2-n.x)*0.004;n.vy+=(H/2-n.y)*0.004;n.x=Math.min(W-60,Math.max(60,n.x+n.vx*0.5));n.y=Math.min(H-30,Math.max(30,n.y+n.vy*0.5));n.vx*=0.85;n.vy*=0.85}
    }
    setPos(Object.fromEntries(N.map(n=>[n.id,[n.x,n.y]])));setSel(null)
  },[key])
  const deg={};g.links.forEach(l=>{deg[l.target]=(deg[l.target]||0)+1})
  const near=sel?new Set(g.links.flatMap(l=>l.source===sel?[l.target]:l.target===sel?[l.source]:[])):null
  const S=sel&&g.nodes.find(n=>n.id===sel)
  const dim=id=>sel&&id!==sel&&!near.has(id)
  const sites=S&&S.type!=='site'?g.nodes.filter(n=>near.has(n.id)):[]
  return <div>
    <div className="rounded-lg overflow-hidden" style={{background:'#3B0D18'}}>
      <div className="flex flex-wrap gap-3 p-2 text-xs" style={{color:'#F1D9B0'}}>{LEG.map(([t,c])=><span key={t} className="flex items-center gap-1"><i style={{background:c,width:10,height:10,borderRadius:10,display:'inline-block'}}/>{t}</span>)}<span className="ml-auto">click a node · wheel = zoom</span></div>
      <svg viewBox={`${W/2-W/2/z} ${H/2-H/2/z} ${W/z} ${H/z}`} className="w-full" style={{height:460}} onWheel={e=>setZ(Math.min(3,Math.max(.5,z*(e.deltaY<0?1.1:.9))))}>
        {g.links.map((l,i)=>pos[l.source]&&pos[l.target]&&<line key={i} x1={pos[l.source][0]} y1={pos[l.source][1]} x2={pos[l.target][0]} y2={pos[l.target][1]} stroke="#F1D9B0" strokeOpacity={dim(l.source)&&dim(l.target)?0.07:0.35}/>)}
        {g.nodes.map(n=>pos[n.id]&&<g key={n.id} onClick={()=>setSel(sel===n.id?null:n.id)} opacity={dim(n.id)?0.25:1} style={{cursor:'pointer'}}>
          <circle cx={pos[n.id][0]} cy={pos[n.id][1]} r={n.type==='site'?11:6+3*(deg[n.id]||1)} fill={n.type==='site'?SC[n.status]:TC[n.type]} stroke={sel===n.id?'#fff':'none'} strokeWidth="2"/>
          <text x={pos[n.id][0]+14} y={pos[n.id][1]+4} fontSize="11" fill="#F7F0E3">{short(n.label)}</text></g>)}
      </svg></div>
    {S&&<div className="panel rounded-lg p-3 mt-2 text-sm space-y-1">
      <h3 className="font-semibold">{S.label}</h3>
      {S.type==='site'?<><p>{S.tls} · certificate {S.lock} · key exchange {S.kx} · issuer {S.issuer} · expires in {S.days} days</p>
        <p className="highlight font-bold">Risk {S.risk} ({S.priority}). {S.status==='ready'?'Already has a quantum-safe key exchange.':`Enabling hybrid key exchange would change the score ${S.risk} → ${S.after}.`}</p></>
      :<><p>{sites.length} website(s) depend on this {S.type==='issuer'?'certificate issuer':S.type==='kx'?'key exchange':'certificate lock'}: {sites.map(n=>n.label).join(', ')}.</p>
        <p>If it changes or is upgraded, exactly these websites are affected, so plan them together.</p></>}</div>}
  </div>}
