import {useState} from 'react'
const LBL={algorithm_vulnerability:'How breakable the lock is',data_lifetime:'How long the data must stay secret',migration_time:'Time needed to migrate',data_sensitivity:'How important the data is',quantum_arrival_time:'Years until quantum computers (more years = safer)'}
export default function Explain({rep,lang,id}){
  const [sent,setSent]=useState('')
  if(!rep||!rep.weights) return null
  const w=Object.entries(rep.weights).sort((a,b)=>Math.abs(b[1])-Math.abs(a[1]))
  const fb=async ok=>{await fetch('/api/feedback',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({asset_id:id,lang,helpful:ok,note:''})});setSent('Thank you, feedback saved.')}
  const print=()=>{const h=rep.markdown.split('\n').map(l=>l.startsWith('## ')?`<h2>${l.slice(3)}</h2>`:l.trim()?`<p>${l.replace(/\*\*(.+?)\*\*/g,'<b>$1</b>')}</p>`:'').join('')
    const t=lang==='or'?'POSTERA ମାଇଗ୍ରେସନ୍ ଯୋଜନା':'POSTERA Migration Plan'
    const x=window.open('','_blank');x.document.write(`<html><head><title>${t}</title><style>body{font-family:'Nirmala UI','Noto Sans Oriya',sans-serif;padding:32px;max-width:720px;margin:auto}h1{color:#19283A}</style></head><body><h1>${t}</h1>${h}<p style="color:#666;font-size:12px">${new Date().toLocaleString()}</p></body></html>`);x.document.close();x.focus();setTimeout(()=>x.print(),400)}
  return <div className="mt-3 space-y-3">
    <div><h3 className="font-semibold">Why this score (SHAP-style explanation)</h3>
      <p className="text-xs">Biggest driver: {LBL[w[0][0]]}. Rose bars raise the risk, teal bars lower it.</p>
      {w.map(([k,v])=><div key={k} className="flex items-center gap-2 text-xs my-1"><span className="w-64">{LBL[k]}</span>
        <div className="h-2 rounded" style={{width:Math.abs(v)*200+'px',background:v<0?'#5C8A66':'#8E1F3A'}}/><span>{Math.round(Math.abs(v)*100)}%</span></div>)}</div>
    <div><h3 className="font-semibold">Quality check</h3>
      <p className={rep.quality.passed?'ok-text':'critical-alert'}>{rep.quality.passed?'✔ Passed: every fact in this report matches the scan data':'✖ Needs improvement'}</p>
      {rep.quality.checks.filter(c=>!c[1]).map((c,i)=><p key={i} className="critical-alert text-xs">Failed: {c[0]}</p>)}</div>
    <div className="flex flex-wrap gap-2 items-center"><button className="primary-button px-3 py-1 rounded" onClick={print}>Save plan as PDF ({lang==='or'?'ଓଡ଼ିଆ':'English'})</button>
      <button className="secondary-button px-3 py-1 rounded" onClick={()=>fb(true)}>Helpful</button><button className="field px-3 py-1 rounded" onClick={()=>fb(false)}>Needs improvement</button><span className="text-xs">{sent}</span></div></div>}
