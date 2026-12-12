import React, { useEffect, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { LineChart, Line, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer, ReferenceLine } from 'recharts'
import './style.css'

const fmt = t => new Date(t).toLocaleString('en-GB',{day:'2-digit',month:'short',hour:'2-digit',minute:'2-digit',timeZone:'UTC'}) + ' UTC'
const gw = v => v == null ? '—' : (v/1000).toFixed(2) + ' GW'

function App(){
  const [meta,setMeta]=useState(null), [series,setSeries]=useState(null), [acc,setAcc]=useState(null)
  const [decision,setDecision]=useState('2026-01-15T12:00'), [horizon,setHorizon]=useState(48)
  useEffect(()=>{ fetch('/api/meta').then(r=>r.json()).then(setMeta)
                 fetch('/api/accuracy').then(r=>r.json()).then(setAcc) },[])
  useEffect(()=>{ fetch(`/api/series?decision_time=${decision}:00Z&horizon_hours=${horizon}`)
                    .then(r=>r.json()).then(setSeries) },[decision,horizon])
  const points = (series?.points||[]).map(p=>({...p,label:fmt(p.time),
    actual_gw:p.actual_mw==null?null:p.actual_mw/1000, forecast_gw:p.forecast_mw==null?null:p.forecast_mw/1000}))
  return <main>
    <header><h1>🌬️ Wind Forecast Accuracy Portal</h1>
      <p>UK national wind generation — what the forecast said when you had to buy, vs what actually blew. January 2026.</p>
      {meta && <p className="src">Source: {meta.source} · {meta.actual_rows} actuals · {meta.forecast_rows} forecast points · cached for offline use</p>}
    </header>

    <section className="controls card">
      <label>Purchase decision time (UTC)
        <input type="datetime-local" value={decision} min="2026-01-01T00:00" max="2026-01-31T23:00"
               onChange={e=>setDecision(e.target.value)}/></label>
      <label>Forecast horizon
        <select value={horizon} onChange={e=>setHorizon(+e.target.value)}>
          {[24,48,72,96].map(h=><option key={h} value={h}>{h} hours</option>)}</select></label>
      {series && <p>Latest forecast available at that moment was published <b>{fmt(series.forecast_published)}</b> — this is the vintage a buyer would actually have seen.</p>}
    </section>

    <section className="card"><h2>Forecast vs actual</h2>
      <ResponsiveContainer width="100%" height={360}><LineChart data={points}>
        <CartesianGrid strokeDasharray="3 3"/><XAxis dataKey="label" minTickGap={60} tick={{fontSize:11}}/>
        <YAxis unit=" GW" domain={['auto','auto']}/><Tooltip formatter={v=>[v?.toFixed(2)+' GW']}/><Legend/>
        <Line type="monotone" dataKey="actual_gw" name="Actual (FUELHH)" stroke="#0b7285" strokeWidth={2.5} dot={false}/>
        <Line type="monotone" dataKey="forecast_gw" name="Forecast (WINDFOR)" stroke="#e8590c" strokeWidth={2.5} strokeDasharray="6 3" dot={false}/>
      </LineChart></ResponsiveContainer></section>

    {acc && <><section className="cards">
      {[['Mean actual wind',gw(acc.mean_actual_mw)],['MAE',gw(acc.overall.mae_mw)],['RMSE',gw(acc.overall.rmse_mw)],
        ['Bias (forecast − actual)',gw(acc.overall.bias_mw)],['P90 absolute error',gw(acc.overall.p90_abs_mw)],
        ['Forecast points scored',acc.overall.n.toLocaleString()]].map(([k,v])=>
        <div className="card stat" key={k}><span>{k}</span><b>{v}</b></div>)}
    </section>
    <p className="note">{acc.interpretation}</p>

    <section className="grid">
      <div className="card"><h2>Error grows with lead time</h2>
        <ResponsiveContainer width="100%" height={300}><BarChart data={acc.by_lead_time}>
          <CartesianGrid strokeDasharray="3 3"/><XAxis dataKey="bucket"/><YAxis unit=" MW"/><Tooltip/><Legend/>
          <Bar dataKey="mae_mw" name="MAE (MW)" fill="#1971c2"/><Bar dataKey="rmse_mw" name="RMSE (MW)" fill="#e8590c"/>
          <Bar dataKey="bias_mw" name="Bias (MW)" fill="#2b8a3e"/></BarChart></ResponsiveContainer></div>
      <div className="card"><h2>Error distribution (GW)</h2>
        <ResponsiveContainer width="100%" height={300}><BarChart data={acc.error_distribution}>
          <CartesianGrid strokeDasharray="3 3"/><XAxis dataKey="error_gw"/><YAxis/><Tooltip/>
          <ReferenceLine x={0} stroke="#c92a2a"/><Bar dataKey="count" name="Forecasts" fill="#7048e8"/>
        </BarChart></ResponsiveContainer></div>
    </section></>}

    <section className="card"><h2>Decision table (selected vintage)</h2>
      <div className="scroll"><table><thead><tr><th>Target time</th><th>Forecast</th><th>Actual</th><th>Error</th></tr></thead>
      <tbody>{points.filter(p=>p.forecast_mw!=null).slice(0,48).map(p=><tr key={p.time}>
        <td>{p.label}</td><td>{gw(p.forecast_mw)}</td><td>{gw(p.actual_mw)}</td>
        <td className={p.error_mw>0?'over':'under'}>{p.error_mw==null?'—':(p.error_mw>0?'+':'')+gw(p.error_mw)}</td></tr>)}</tbody></table></div>
      <p className="note">Positive error = forecast over-predicted wind → a buyer relying on it would under-procure and face imbalance exposure.</p>
    </section>
    <footer>Built for the Gridbricks / REint full-stack hiring challenge · React + FastAPI · AI assistance disclosed in README</footer>
  </main>
}
createRoot(document.getElementById('root')).render(<App/>)
