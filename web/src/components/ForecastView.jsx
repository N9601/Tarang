import React, { useState } from 'react'
import { api, bandColor } from '../api.js'
import ValleyMap from './ValleyMap.jsx'
import Hydrograph from './Hydrograph.jsx'

export default function ForecastView({ domain, settlements }) {
  const [rain, setRain] = useState(150)
  const [dur, setDur] = useState(60)
  const [centre, setCentre] = useState('Kedarnath')
  const [soil, setSoil] = useState(70)
  const [busy, setBusy] = useState(false)
  const [status, setStatus] = useState('')
  const [res, setRes] = useState(null)
  const [sel, setSel] = useState(null)
  const [cap, setCap] = useState(null)

  const warnings = res
    ? Object.fromEntries(res.settlements.map(w => [w.settlement, w])) : null

  async function run() {
    setBusy(true); setStatus('Routing the valley…'); setCap(null)
    const t0 = performance.now()
    const r = await api.run({
      total_mm: rain, duration_min: dur, centre, soil_moisture: soil / 100,
    })
    setRes(r)
    setSel(r.settlements[0].settlement)
    setStatus(`Done in ${Math.round(performance.now() - t0)} ms · ${r.scenario.label}`)
    setBusy(false)
  }

  async function showCap() {
    if (cap) { setCap(null); return }
    const w = res.settlements.find(x => x.settlement === sel)
    const xml = await api.cap({ ...w, scenario_label: res.scenario.label })
    setCap(xml)
  }

  const selW = res && res.settlements.find(x => x.settlement === sel)
  const worst = res ? res.worst : 'GREEN'
  const nRed = res ? res.settlements.filter(s => s.alert === 'RED').length : 0

  return (
    <div className="wrap">
      <aside className="controls">
        <h2>Storm scenario</h2>
        <label>Rain at centre <span className="val">{rain} mm</span></label>
        <input type="range" min="20" max="350" step="10" value={rain}
          onChange={e => setRain(+e.target.value)} />
        <label>Over <span className="val">{dur} min</span></label>
        <input type="range" min="20" max="720" step="10" value={dur}
          onChange={e => setDur(+e.target.value)} />
        <label>Storm centred on</label>
        <select value={centre} onChange={e => setCentre(e.target.value)}>
          <option value="">valley head (default)</option>
          {settlements.map(s => <option key={s.name} value={s.name}>{s.name}</option>)}
        </select>
        <label>Soil already wet <span className="val">{soil}%</span></label>
        <input type="range" min="0" max="100" step="5" value={soil}
          onChange={e => setSoil(+e.target.value)} />
        <button className="btn" onClick={run} disabled={busy}>Run forecast</button>
        <p className="muted" style={{ marginTop: 16 }}>{status}</p>
      </aside>

      <main>
        <div className={'banner ' + worst}>
          <span>{res
            ? (worst === 'GREEN'
              ? 'No significant flooding across the valley.'
              : `${worst} alert. ${nRed} settlement${nRed !== 1 ? 's' : ''} at severe risk.`)
            : 'Set a storm and run the forecast.'}</span>
          <span className="muted">{res ? res.scenario.label : ''}</span>
        </div>

        <ValleyMap domain={domain} settlements={settlements}
          warnings={warnings} selected={sel} onSelect={setSel} />

        {res && (
          <div className="cards">
            {res.settlements.map(s => (
              <div key={s.settlement}
                className={'card ' + s.alert + (sel === s.settlement ? ' sel' : '')}
                style={{ '--c': bandColor(s.alert) }}
                onClick={() => { setSel(s.settlement); setCap(null) }}>
                <span className="band">{s.alert}</span>
                <div className="name">{s.settlement}</div>
                <div className="row"><span>Peak discharge</span><b>{s.peak_discharge_m3s} m³/s</b></div>
                <div className="row"><span>Lead time</span><b>{s.lead_time_min} min</b></div>
                <div className="row"><span>Catchment</span><b>{s.catchment_km2} km²</b></div>
                <div className="row"><span>Unstable slope</span><b>{s.landslide_unstable_slope_pct}%</b></div>
              </div>
            ))}
          </div>
        )}

        {selW && (
          <>
            <Hydrograph w={selW} />
            <div className="chart" style={{ marginTop: 14 }}>
              <div className="alertbar">
                <button onClick={showCap}>{cap ? 'Hide alert message' : 'Show alert message (CAP)'}</button>
                <span className="muted">the exact message NDMA SACHET would broadcast</span>
              </div>
              {cap && <pre className="cap">{cap}</pre>}
            </div>
          </>
        )}
      </main>
    </div>
  )
}
