import {useState} from 'react'
const c={HIGH:'critical-alert',MEDIUM:'highlight',LOW:'muted-text',OK:'ok-text'}
export default function Scan({onDone}){
  const [url,setUrl]=useState(''),[sens,setSens]=useState('high'),[yrs,setYrs]=useState(10),[mig,setMig]=useState(''),[res,setRes]=useState(null),[err,setErr]=useState(''),[busy,setBusy]=useState(false)
  const go=async()=>{setBusy(true);setErr('');setRes(null)
    const r=await fetch('/api/scan',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({url,sensitivity:sens,confidentiality_years:+yrs,migration_years:mig?+mig:null})})
    const d=await r.json(); r.ok?(setRes(d),onDone()):setErr(d.detail||'Scan failed'); setBusy(false)}
  return <section className="panel p-4 rounded-lg space-y-2">
    <h2 className="font-semibold">Scan a website</h2>
    <div className="flex flex-wrap gap-2">
      <input className="field px-2 py-1 rounded flex-1 min-w-[200px]" placeholder="example.edu.in" value={url} onChange={e=>setUrl(e.target.value)}/>
      <select className="field px-2 rounded" value={sens} onChange={e=>setSens(e.target.value)}>{['low','medium','high','critical'].map(x=><option key={x}>{x}</option>)}</select>
      <input type="number" className="field px-2 rounded w-20" value={yrs} onChange={e=>setYrs(e.target.value)} title="years data must stay secret"/>
      <input type="number" className="field px-2 rounded w-28" placeholder="Migration yrs" value={mig} onChange={e=>setMig(e.target.value)} title="optional: years your team needs to migrate"/>
      <button disabled={busy||!url} className="primary-button px-3 py-1 rounded" onClick={go}>{busy?'Scanning...':'Scan'}</button></div>
    <p className="text-xs muted-text">Sensitivity = how important the data is. First number = years it must stay secret. Second (optional) = years your team needs to migrate. Scan only sites you own or have permission to test.</p>
    {err&&<p className="critical-alert text-sm">{err}</p>}
    {res&&<div className="text-sm space-y-2"><p className="font-bold highlight">{res.verdict}</p>
      <p className="muted-text">{res.scan.host}: {res.scan.tls_version}, {res.scan.cert_algorithm}-{res.scan.key_size}, {res.scan.cipher}, key exchange {res.scan.key_exchange.group||'unverified'}, expires in {res.scan.days_to_expiry} days. Score {res.assessment.risk_score}/100.</p>
      <p className="font-semibold">Problems today</p>{res.now.length?res.now.map((f,i)=><p key={i} className={c[f[0]]}>• [{f[0]}] {f[1]}</p>):<p>None found.</p>}
      <p className="font-semibold">Future (quantum) risk</p>{res.future.map((f,i)=><p key={i} className={c[f[0]]}>• [{f[0]}] {f[1]}</p>)}</div>}
  </section>}
