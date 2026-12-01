import {useEffect,useState} from 'react'
const j=u=>fetch(u).then(r=>r.json())
const post=(u,b)=>fetch(u,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(b||{})}).then(r=>r.json())
const PC={P1:'#B87876',P2:'#C3A879',P3:'#52758B',P4:'#729D96'}
const SC={PASS:'text-[#729D96]',WARN:'highlight',FAIL:'critical-alert'}
const inr=x=>'₹'+Number(x).toLocaleString('en-IN')
export default function Twin({tq,reload}){
  const [d,setD]=useState({nodes:[],readiness:0}),[plan,setPlan]=useState(null),[h,setH]=useState({history:[],changes:[]}),[sim,setSim]=useState(null),[code,setCode]=useState(''),[msg,setMsg]=useState(''),[cap,setCap]=useState(20),[focus,setFocus]=useState('balanced')
  const load=async()=>{setD(await j(`/api/twin?t_q=${tq}`));setPlan(await j(`/api/twin/plan?t_q=${tq}&capacity=${cap}&focus=${focus}`));setH(await j('/api/twin/history'))}
  useEffect(()=>{load()},[tq,cap,focus])
  const run=async id=>{setMsg('');setCode('');setSim(await post('/api/twin/simulate',{node_id:id,t_q:tq}))}
  const apply=async()=>{const r=await post('/api/twin/apply',{node_id:sim.id,code,t_q:tq});setMsg(r.ok?'Applied and recorded in history.':r.error);if(r.ok){setSim(null);load()}}
  const pre=async()=>{await post('/api/twin/prereq',{node_id:sim.id,t_q:tq});await run(sim.id);load()}
  const lvl={},L=n=>lvl[n.id]??=(n.depends_on.length?1+Math.max(...n.depends_on.map(i=>L(d.nodes.find(x=>x.id===i)))):0)
  d.nodes.forEach(L)
  const cols={};d.nodes.forEach(n=>(cols[lvl[n.id]]??=[]).push(n))
  const pos={};Object.entries(cols).forEach(([l,a])=>a.forEach((n,i)=>pos[n.id]=[70+l*190,45+i*75]))
  return <section className="panel p-4 rounded-lg space-y-4">
    <div className="flex flex-wrap items-center justify-between gap-2">
      <h2 className="font-semibold">Digital Twin: sample institution (demo data)</h2>
      <div className="flex items-center gap-2"><span className="highlight text-xl font-bold">Readiness {d.readiness}/100</span>
        <a className="secondary-button px-3 py-1 rounded text-sm" href={`/api/twin/report?t_q=${tq}`} download>Download report</a></div></div>
    <p className="text-xs">Each line links a system to something it depends on. Left to right: foundations first (database, key vault), then the services built on them. Colour = priority (rose P1, gold P2, blue P3, teal P4 or already safe). Click Simulate to test an upgrade virtually first.</p>
    <svg viewBox="0 0 800 330" className="w-full">{d.nodes.flatMap(n=>n.depends_on.map(i=>pos[i]&&pos[n.id]&&<line key={i+n.id} x1={pos[i][0]} y1={pos[i][1]} x2={pos[n.id][0]} y2={pos[n.id][1]} stroke="#344658" strokeWidth="2"/>))}
      {d.nodes.map(n=>pos[n.id]&&<g key={n.id}><circle cx={pos[n.id][0]} cy={pos[n.id][1]} r="22" fill={n.safe?'#729D96':PC[n.priority]}/>
        <text x={pos[n.id][0]} y={pos[n.id][1]+38} textAnchor="middle" fontSize="11" fill="#E8EDF2">{n.name}</text></g>)}</svg>
    <table className="w-full text-sm"><thead className="muted-text text-left"><tr><th>System</th><th>Lock</th><th>Risk</th><th>Priority</th><th>Affects</th><th>Effort</th><th>Cost</th><th></th></tr></thead><tbody>
      {d.nodes.map(n=><tr key={n.id} className="border-t border-[#344658]"><td className="py-1">{n.name}</td><td>{n.algorithm}-{n.key_size}</td><td>{n.risk}</td>
        <td><span className="px-2 rounded text-[#101925]" style={{background:n.safe?'#729D96':PC[n.priority]}}>{n.safe?'Safe':n.priority}</span></td>
        <td className="text-xs muted-text">{n.dependents.length?n.dependents.join(', '):'-'}</td><td>{n.effort_days}d</td><td>{inr(n.cost_inr)}</td>
        <td>{!n.safe&&<button className="primary-button px-2 rounded" onClick={()=>run(n.id)}>Simulate</button>}</td></tr>)}</tbody></table>
    {sim&&<div className="border border-[#344658] rounded p-3 space-y-2 bg-[#1D2D40]">
      <p className="font-semibold">{sim.name}: {sim.from} → {sim.to} (risk {sim.before} → {sim.after})</p>
      <p className="highlight font-bold">{sim.verdict}</p>
      {sim.checks.map((c,i)=><p key={i} className={`text-sm ${SC[c[1]]}`}>[{c[1]}] {c[0]}: {c[2]}</p>)}
      <div className="flex flex-wrap gap-2 items-center">
        {sim.blocked&&sim.checks.length>0&&<button className="secondary-button px-3 py-1 rounded" onClick={pre}>Mark prerequisite done</button>}
        <a className="primary-button px-3 py-1 rounded text-sm" href={`/api/twin/evidence/${sim.id}`} download>Download test evidence</a></div>
      {sim.code&&<div className="space-y-1"><p className="text-xs">Step 2: approval. Enter the verification code <b className="highlight">{sim.code}</b> (shown here for the demo; a real deployment sends it to the administrator's phone or email).</p>
        <input className="field px-2 py-1 rounded w-32" placeholder="6-digit code" value={code} onChange={e=>setCode(e.target.value)}/> <button className="primary-button px-3 py-1 rounded" onClick={apply}>Approve and apply</button></div>}
      {msg&&<p className="highlight text-sm">{msg}</p>}</div>}
    <div className="space-y-2"><h3 className="font-semibold">Recommended upgrade order</h3>
      <div className="flex flex-wrap gap-2 items-center text-sm">Team capacity <input type="number" className="field px-2 rounded w-20" value={cap} onChange={e=>setCap(+e.target.value||1)}/> person-days/month
        <select className="field px-2 rounded" value={focus} onChange={e=>setFocus(e.target.value)}><option value="balanced">Balanced</option><option value="data_protection">Protect sensitive data first</option><option value="low_cost">Lowest cost first</option></select></div>
      {plan&&<><table className="w-full text-sm"><tbody>{plan.rows.map(r=><tr key={r.id} className="border-t border-[#344658]"><td className="py-1">{r.order}. {r.name}</td><td>Month {r.month}</td><td>{r.effort_days}d</td><td>{inr(r.cost_inr)}</td><td className="text-xs muted-text">{r.why}</td></tr>)}</tbody></table>
      <p className="text-xs">Total {plan.total_days} person-days over {plan.months} month(s), about {inr(plan.total_cost)} (assumes ₹3,000 per person-day).</p></>}</div>
    <div className="space-y-1"><h3 className="font-semibold">Posture tracking</h3>
      <div className="flex gap-2"><button className="secondary-button px-3 py-1 rounded" onClick={async()=>{await post('/api/twin/snapshot',{node_id:'',t_q:tq});load()}}>Take snapshot</button>
        <button className="field px-3 py-1 rounded" onClick={async()=>{await post('/api/twin/reset');setSim(null);load()}}>Reset demo</button></div>
      {h.changes.map((c,i)=><p key={i} className={`text-sm ${c.flag==='improved'?'text-[#729D96]':'critical-alert'}`}>• {c.name}: {c.delta>0?'+':''}{c.delta} ({c.flag})</p>)}
      {h.history.map((x,i)=><p key={i} className="text-xs">{x.time} · {x.label} · readiness {x.readiness} · T_Q {x.t_q}</p>)}</div>
  </section>}
