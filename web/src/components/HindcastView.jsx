import React, { useState } from 'react'
import { bandColor, api } from '../api.js'
import { useLang } from '../i18n.jsx'

function Row({ w }) {
  return (
    <tr className={w.settlement === 'Kedarnath' ? 'hi' : ''}>
      <td>{w.settlement}</td>
      <td><span className="pill" style={{ '--c': bandColor(w.alert) }}>{w.alert}</span></td>
      <td>{w.peak_discharge_m3s}</td>
      <td>{w.unit_discharge_m3s_km2}</td>
      <td>{w.lead_time_min}</td>
    </tr>
  )
}

function Table({ rows }) {
  return (
    <table className="grid">
      <thead><tr><th>Settlement</th><th>Alert</th><th>Peak m³/s</th><th>q/km²</th><th>Lead min</th></tr></thead>
      <tbody>{rows.map(w => <Row key={w.settlement} w={w} />)}</tbody>
    </table>
  )
}

export default function HindcastView() {
  const { t } = useLang()
  const [busy, setBusy] = useState(false)
  const [d, setD] = useState(null)

  async function run() {
    setBusy(true)
    setD(await api.hindcast({ moisture: 0.8 }))
    setBusy(false)
  }

  return (
    <main style={{ maxWidth: 980 }}>
      <div className="explain">
        <h3>{t('hindcast_h')}</h3>
        <p>Fed the rainfall that actually fell on 16–17 June 2013, would Tarang have
          raised the alarm? The outcome is known, so the model cannot hide.</p>
        <p><b>Case A — raw satellite (GPM IMERG):</b> the satellite smooths the
          cloudburst, so satellite-alone under-warns. Stated openly.</p>
        <p><b>Case B — gauge-anchored:</b> anchored to the recorded ~325 mm and a
          realistic cloudburst concentration, the disaster is reproduced — no
          threshold changed, only the rainfall corrected to ground truth.</p>
        <button className="btn ghost" style={{ width: 'auto' }} onClick={run} disabled={busy}>
          {busy ? t('running') : t('run_hindcast')}
        </button>
      </div>

      {d && (
        <>
          <div className="section-h">Case A — raw IMERG (satellite only)</div>
          <Table rows={d.raw_imerg} />
          <div className="section-h">Case B — gauge-anchored (the real 325 mm)</div>
          <Table rows={d.gauge_anchored} />
          <div className="verdict">
            <div><b>Verdict at {d.verdict.site}:</b></div>
            <div style={{ marginTop: 6 }}>
              satellite-only: <span className="pill" style={{ '--c': bandColor(d.verdict.raw.alert) }}>{d.verdict.raw.alert}</span>{' '}
              ({d.verdict.raw.peak_discharge_m3s} m³/s) → would <b>under-warn</b>
            </div>
            <div style={{ marginTop: 4 }}>
              gauge-anchored: <span className="pill" style={{ '--c': bandColor(d.verdict.anchored.alert) }}>{d.verdict.anchored.alert}</span>{' '}
              ({d.verdict.anchored.peak_discharge_m3s} m³/s, {d.verdict.anchored.lead_time_min} min lead) → would <b>warn</b>
            </div>
            <p className="muted" style={{ marginTop: 8 }}>{d.verdict.note}</p>
          </div>
        </>
      )}
    </main>
  )
}
