import {useEffect,useState} from 'react'
import {BarChart,Bar,XAxis,YAxis,Tooltip,ResponsiveContainer,Cell} from 'recharts'
import {ShieldCheck} from 'lucide-react'
import ReactMarkdown from 'react-markdown'
import Scan from './Scan.jsx'
import Explain from './Explain.jsx'
import Graph from './Graph.jsx'
const j=(u,o)=>fetch(u,o).then(r=>r.json())
const PC={P1:'#8E1F3A',P2:'#C9962E',P3:'#B07A4B',P4:'#5C8A66'}
const Card=({t,v,c})=><div className="panel rounded-lg p-3" style={{borderTop:`3px solid ${c}`}}><p className="text-xs uppercase">{t}</p><p className="text-2xl font-bold" style={{color:c}}>{v}</p></div>
export default function App(){
  const [assets,setA]=useState([]),[g,setG]=useState({nodes:[],links:[]}),[tq,setTq]=useState(12),[sel,setSel]=useState(null),[md,setMd]=useState(''),[rep,setRep]=useState(null),[lang,setLang]=useState('en')
  const load=async()=>{setA(await j('/api/assets'));setG(await j('/api/graph'))}
  useEffect(()=>{load()},[])
  useEffect(()=>{if(sel)j(`/api/report/${sel}?lang=${lang}`).then(r=>{setMd(r.markdown);setRep(r)})},[sel,lang,assets])
  const post=async v=>{await fetch('/api/tq',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({t_q:+v})});load()}
  const clear=async()=>{if(confirm('Delete all scanned websites?')){await fetch('/api/assets',{method:'DELETE'});setSel(null);load()}}
  const n=assets.length,ready=assets.filter(a=>a.details.kx.status==='hybrid').length,avg=n?assets.reduce((s,a)=>s+a.risk_score,0)/n:0
  const issuers=g.nodes.filter(x=>x.type==='issuer').length,top=assets[0]
  return <div className="p-6 max-w-6xl mx-auto space-y-5">
    <div className="flex flex-wrap items-center justify-between gap-3"><h1 className="text-2xl font-bold flex gap-2"><ShieldCheck/>Postera: Quantum Risk Dashboard</h1>
      <div className="flex flex-wrap items-center gap-3 text-sm"><label>Quantum arrival assumption (T_Q): <b>{tq} years</b> <input type="range" min="3" max="30" value={tq} onChange={e=>setTq(+e.target.value)} onPointerUp={()=>post(tq)}/></label>
        {n>0&&<a className="primary-button px-3 py-1 rounded" href="/api/export/report.pdf" download>Download PDF report</a>}{n>0&&<button className="secondary-button px-3 py-1 rounded" onClick={clear}>Clear all scans</button>}</div></div>
    <Scan onDone={load}/>
    {n===0?<div className="panel rounded-lg p-6 text-center"><p>No websites scanned yet. Enter an address above to build your dashboard, risk chart and dependency graph.</p></div>:<>
    <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
      <Card t="Websites scanned" v={n} c="#7B1E3A"/><Card t="Quantum-safe key exchange" v={`${ready} / ${n}`} c="#4F7A5A"/><Card t="Need attention" v={n-ready} c="#A3263F"/>
      <Card t="Certificate issuers" v={issuers} c="#B07A1F"/><Card t="Readiness" v={`${Math.round(100-avg)}/100`} c="#4A0E1F"/></div>
    <section className="panel p-4 rounded-lg"><h2 className="font-semibold mb-2">Risk by website</h2>
      <div className="h-52"><ResponsiveContainer><BarChart data={assets}><XAxis dataKey="name" fontSize={10} stroke="#8A6B64"/><YAxis domain={[0,100]} stroke="#8A6B64"/><Tooltip/><Bar dataKey="risk_score">{assets.map(a=><Cell key={a.id} fill={PC[a.priority]}/>)}</Bar></BarChart></ResponsiveContainer></div></section>
    <section className="panel p-4 rounded-lg"><h2 className="font-semibold">Crypto dependency graph (Digital Twin)</h2>
      <p className="text-xs mb-2">Which websites rely on which certificate issuer, certificate lock and key exchange. Click a node to see what is affected if it changes.</p><Graph g={g}/></section>
    <section className="panel p-4 rounded-lg overflow-x-auto"><h2 className="font-semibold mb-2">Scanned websites (click a row for the plan and explanation)</h2>
      <table className="w-full text-sm"><thead className="text-left muted-text"><tr><th>Website</th><th>TLS</th><th>Certificate</th><th>Key exchange</th><th>Issuer</th><th>Expires</th><th>Risk</th><th>Priority</th></tr></thead><tbody>
      {assets.map(a=><tr key={a.id} onClick={()=>setSel(a.id)} className="cursor-pointer border-t" style={{borderColor:'#E0CFB6'}}><td className="py-1 font-medium">{a.name}</td><td>{a.details.tls}</td><td>{a.details.cert_algorithm}-{a.details.cert_bits}</td>
        <td>{a.details.kx.group||'unverified'}</td><td>{a.details.issuer}</td><td>{a.details.days}d</td><td>{a.risk_score}</td><td><span className="px-2 rounded text-white" style={{background:PC[a.priority]}}>{a.priority}</span></td></tr>)}</tbody></table></section>
    {sel&&<section className="panel p-4 rounded-lg"><div className="flex gap-2 mb-2">{['en','or'].map(l=><button key={l} onClick={()=>setLang(l)} className={`px-2 rounded ${lang===l?'primary-button':'secondary-button'}`}>{l==='en'?'English':'ଓଡ଼ିଆ'}</button>)}</div><ReactMarkdown>{md}</ReactMarkdown><Explain rep={rep} lang={lang} id={sel}/></section>}
    <section className="panel p-4 rounded-lg"><h2 className="font-semibold mb-2">Recommended upgrade order (highest risk first)</h2>
      {assets.map((a,i)=><div key={a.id} className="border-t py-2 text-sm" style={{borderColor:'#E0CFB6'}}><b>{i+1}. {a.name}</b> <span className="muted-text">risk {a.risk_score} → {a.after} after hybrid key exchange</span>
        {a.actions.slice(0,2).map((x,k)=><p key={k} className="text-xs">• {x}</p>)}</div>)}</section></>}
  </div>}
