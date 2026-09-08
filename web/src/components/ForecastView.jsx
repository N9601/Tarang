import React, { useState } from 'react'
import { api, bandColor, fmt } from '../api.js'
import ValleyMap from './ValleyMap.jsx'
import { useLang } from '../i18n.jsx'
import Hydrograph from './Hydrograph.jsx'

// One-click demo scenarios: [label, rain mm, duration min, centre, soil %].
const PRESETS = [
  ['2013-style cloudburst', 325, 360, 'Kedarnath', 80],
  ['Heavy monsoon burst', 150, 90, 'Gaurikund', 70],
  ['Localized storm, Sonprayag', 120, 60, 'Sonprayag', 50],
]

export default function ForecastView({ domain, settlements }) {
  const { t } = useLang()
  const [rain, setRain] = useState(325)
  const [dur, setDur] = useState(360)
  const [centre, setCentre] = useState('Kedarnath')
  const [soil, setSoil] = useState(80)
  const [busy, setBusy] = useState(false)
  const [status, setStatus] = useState('')
  const [res, setRes] = useState(null)
  const [sel, setSel] = useState(null)
  const [cap, setCap] = useState(null)
  const [copied, setCopied] = useState(false)
  const [dispatch, setDispatch] = useState(null)
  const [reportBusy, setReportBusy] = useState(false)
  const [evacRoutes, setEvacRoutes] = useState(null)
  const [showEvac, setShowEvac] = useState(false)
  const [showExtent, setShowExtent] = useState(false)
  const [lastBody, setLastBody] = useState(null)

  const byName = Object.fromEntries(settlements.map(s => [s.name, s]))
  const popByName = Object.fromEntries(settlements.map(s => [s.name, s.population || 0]))
  const warnings = res
    ? Object.fromEntries(res.settlements.map(w => [w.settlement, w])) : null

  const cs = centre && byName[centre]
  const storm = res
    ? {
      lat: cs ? cs.lat : domain.lat_top,
      lon: cs ? cs.lon : (domain.lon_left + domain.lon_right) / 2,
      radius_km: 10,
    } : null

  async function run(p) {
    let body
    if (p) {
      setRain(p[1]); setDur(p[2]); setCentre(p[3]); setSoil(p[4])
      body = { total_mm: p[1], duration_min: p[2], centre: p[3], soil_moisture: p[4] / 100 }
    } else {
      body = { total_mm: rain, duration_min: dur, centre, soil_moisture: soil / 100 }
    }
    setBusy(true); setStatus('Routing the valley…'); setCap(null)
    setLastBody(body)
    const t0 = performance.now()
    try {
      const r = await api.run(body)
      setRes(r)
      setSel(r.settlements[0].settlement)
      setStatus(`Done in ${Math.round(performance.now() - t0)} ms · ${r.scenario.label}`)
    } catch (e) {
      setStatus('Error: ' + e)
    }
    setBusy(false)
  }

  async function showCap() {
    if (cap) { setCap(null); return }
    const w = res.settlements.find(x => x.settlement === sel)
    setCap(await api.cap({ ...w, scenario_label: res.scenario.label }))
    setCopied(false)
  }

  async function copyCap() {
    try { await navigator.clipboard.writeText(cap); setCopied(true) } catch {}
  }

  async function downloadReport() {
    setReportBusy(true)
    try {
      const body = { total_mm: rain, duration_min: dur, centre, soil_moisture: soil / 100 }
      const r = await fetch('/api/report', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body),
      })
      const blob = await r.blob()
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url; a.download = 'tarang_sitrep.pdf'; a.click()
      URL.revokeObjectURL(url)
    } catch {}
    setReportBusy(false)
  }

  async function doDispatch() {
    const w = res.settlements.find(x => x.settlement === sel)
    setDispatch(await api.dispatch({ settlement: sel, alert: w.alert }))
  }

  async function toggleEvac() {
    if (!showEvac && !evacRoutes) {
      try {
        const d = await (await fetch('/api/evacuate')).json()
        setEvacRoutes(d.routes)
      } catch { return }
    }
    setShowEvac(!showEvac)
  }

  // evacuation verdict against the current lead time
  function verdict(name) {
    const rt = evacRoutes && evacRoutes[name]
    const w = warnings && warnings[name]
    if (!rt || !w || w.peak_discharge_m3s <= 0) return null
    const eta = rt.eta_min, lead = w.lead_time_min
    const v = eta * 1.5 <= lead ? 'feasible' : (eta <= lead ? 'tight' : 'not_feasible')
    const col = v === 'feasible' ? 'var(--green)' : (v === 'tight' ? 'var(--orange)' : 'var(--red)')
    return { eta, v, col }
  }

  // flood-extent overlay for the LAST run scenario (GET so Leaflet loads it)
  const overlayUrl = (showExtent && lastBody)
    ? '/api/inundation.png?' + new URLSearchParams({
      total_mm: lastBody.total_mm, duration_min: lastBody.duration_min,
      centre: lastBody.centre || '', soil_moisture: lastBody.soil_moisture,
    }).toString()
    : null

  // draw routes only for at-risk settlements (plus the selected one)
  const shownRoutes = (showEvac && evacRoutes && warnings)
    ? Object.fromEntries(Object.entries(evacRoutes).filter(([name]) => {
      const w = warnings[name]
      return name === sel || (w && ['RED', 'ORANGE'].includes(w.alert))
    }))
    : null

  const selW = res && res.settlements.find(x => x.settlement === sel)
  const worst = res ? res.worst : 'GREEN'
  const atRisk = res ? res.settlements.filter(s => ['RED', 'ORANGE'].includes(s.alert)) : []
  const popRisk = atRisk.reduce((a, s) => a + (popByName[s.settlement] || 0), 0)
  const maxLead = res
    ? Math.max(0, ...res.settlements.filter(s => s.peak_discharge_m3s > 0).map(s => s.lead_time_min))
    : 0

  return (
    <div className="wrap">
      <aside className="controls">
        <h2>{t('quick')}</h2>
        <div className="presets">
          {PRESETS.map(p => (
            <button key={p[0]} className="chip" disabled={busy}
              onClick={() => run(p)}>{p[0]}</button>
          ))}
        </div>

        <h2 style={{ marginTop: 22 }}>{t('custom')}</h2>
        <label>{t('rain_at')} <span className="val">{rain} mm</span></label>
        <input type="range" min="20" max="400" step="5" value={rain}
          onChange={e => setRain(+e.target.value)} />
        <label>{t('over')} <span className="val">{dur} min</span></label>
        <input type="range" min="20" max="720" step="10" value={dur}
          onChange={e => setDur(+e.target.value)} />
        <label>{t('centred')}</label>
        <select value={centre} onChange={e => setCentre(e.target.value)}>
          <option value="">{t('valley_head')}</option>
          {settlements.map(s => <option key={s.name} value={s.name}>{s.name}</option>)}
        </select>
        <label>{t('soil')} <span className="val">{soil}%</span></label>
        <input type="range" min="0" max="100" step="5" value={soil}
          onChange={e => setSoil(+e.target.value)} />
        <button className="btn" onClick={() => run(null)} disabled={busy}>
          {busy ? t('running') : t('run')}
        </button>
        <p className="muted" style={{ marginTop: 16 }}>{status}</p>
      </aside>

      <main>
        {!res && (
          <div className="explain" style={{ marginBottom: 18 }}>
            <h3>How much water is coming, where, and in how many minutes</h3>
            <p>Pick a quick scenario or set a custom storm, then run it. Tarang routes
              the rainfall down the valley and returns a per-settlement alert, peak
              discharge, and lead time — the minutes a village would have to act.</p>
          </div>
        )}

        <div className={'banner ' + worst}>
          <span>{res
            ? (worst === 'GREEN'
              ? t('no_flood')
              : t('alert_line', worst, atRisk.length))
            : t('set_storm')}</span>
          <span className="muted">{res ? res.scenario.label : ''}</span>
        </div>

        {res && (
          <div className="summary">
            <div className="stat-sm"><b>{atRisk.filter(s => s.alert === 'RED').length}</b><span>{t('s_red')}</span></div>
            <div className="stat-sm"><b>{fmt(popRisk)}</b><span>{t('s_pop')}</span></div>
            <div className="stat-sm"><b>{fmt(maxLead)} min</b><span>{t('s_lead')}</span></div>
            <div className="stat-sm"><b>{fmt(Math.max(...res.settlements.map(s => s.peak_discharge_m3s)))} m³/s</b><span>{t('s_peak')}</span></div>
          </div>
        )}

        {res && (
          <div className="layerbar">
            <button className={'lchip' + (showEvac ? ' on' : '')}
              onClick={toggleEvac}>{t('evac_btn')}</button>
            <button className={'lchip' + (showExtent ? ' on' : '')}
              onClick={() => setShowExtent(!showExtent)}>{t('extent_btn')}</button>
          </div>
        )}

        <ValleyMap domain={domain} settlements={settlements}
          warnings={warnings} storm={storm} routes={shownRoutes}
          overlayUrl={overlayUrl} selected={sel} onSelect={setSel} />

        {res && (
          <div className="cards">
            {res.settlements.map(s => (
              <div key={s.settlement}
                className={'card ' + s.alert + (sel === s.settlement ? ' sel' : '')}
                style={{ '--c': bandColor(s.alert) }}
                onClick={() => { setSel(s.settlement); setCap(null) }}>
                <span className="band">{s.alert}</span>
                <div className="name">{s.settlement}</div>
                <div className="row"><span>{t('peak')}</span><b>{fmt(s.peak_discharge_m3s)} m³/s</b></div>
                <div className="row"><span>{t('lead')}</span><b>{fmt(s.lead_time_min)} min</b></div>
                <div className="row"><span>{t('catchment')}</span><b>{s.catchment_km2} km²</b></div>
                <div className="row"><span>{t('unstable')}</span><b>{s.landslide_unstable_slope_pct}%</b></div>
                {showEvac && (() => {
                  const v = verdict(s.settlement)
                  return v ? (
                    <div className="row evrow"><span>{t('evac')} · {v.eta} min</span>
                      <b style={{ color: v.col }}>{t(v.v)}</b></div>
                  ) : null
                })()}
              </div>
            ))}
          </div>
        )}

        {selW && (
          <>
            <Hydrograph w={selW} />
            <div className="chart" style={{ marginTop: 14 }}>
              <div className="alertbar">
                <button onClick={showCap}>{cap ? t('hide_cap') : t('show_cap')}</button>
                {cap && <button onClick={copyCap}>{copied ? t('copied') : t('copy')}</button>}
                {['RED', 'ORANGE'].includes(selW.alert) &&
                  <button onClick={doDispatch}>{t('dispatch_btn')}</button>}
                <button onClick={downloadReport} disabled={reportBusy}>
                  {reportBusy ? t('preparing') : t('sitrep')}</button>
                <span className="muted">CAP for SACHET · SMS/cell-broadcast dispatch · SITREP</span>
              </div>
              {cap && <pre className="cap">{cap}</pre>}
              {dispatch && (
                <div className="dispatch">
                  <div className="dispatch-h">
                    <span className="pill" style={{ '--c': bandColor(dispatch.band) }}>{dispatch.band}</span>
                    <b>Alert dispatched — {dispatch.settlement}</b>
                    <span className="sim">SIMULATED</span>
                  </div>
                  <p><b>{fmt(dispatch.recipients)}</b> residents reached
                    (of {fmt(dispatch.population)}) via {dispatch.channels.join(', ')}.</p>
                  <p className="msg">“{dispatch.message}”</p>
                </div>
              )}
            </div>
          </>
        )}
      </main>
    </div>
  )
}
