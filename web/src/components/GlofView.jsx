import React, { useState } from 'react'
import { bandColor, api } from '../api.js'
import { useLang } from '../i18n.jsx'

export default function GlofView({ settlements }) {
  const { t } = useLang()
  const [source, setSource] = useState('Kedarnath')
  const [busy, setBusy] = useState(false)
  const [d, setD] = useState(null)

  async function run() {
    setBusy(true)
    setD(await api.glof({ source }))
    setBusy(false)
  }

  return (
    <main style={{ maxWidth: 980 }}>
      <div className="explain">
        <h3>{t('glof_h')}</h3>
        <p>The 2013 Kedarnath town was destroyed not by rain but by the Chorabari
          moraine dam bursting at 06:45 on 17 June — a glacial-lake-outburst flood.
          No rain, so a rainfall model reports GREEN everywhere.</p>
        <p>The August 2026 Trishuli (Nepal) disaster was the same: a glacier collapse,
          700+ dead, an early-warning system tuned only for monsoon floods that never
          fired.</p>
        <p>Tarang injects the burst as a source term and routes it downstream. The
          lesson both disasters teach: the source gets almost no warning, but every
          town downstream gets time — time that went unused because nothing watched
          the source.</p>
        <label style={{ display: 'inline-block', marginRight: 10 }}>{t('burst_src')}</label>
        <select value={source} onChange={e => setSource(e.target.value)}
          style={{ width: 'auto', display: 'inline-block' }}>
          {settlements.map(s => <option key={s.name} value={s.name}>{s.name}</option>)}
        </select>
        <button className="btn ghost" style={{ width: 'auto', marginLeft: 10 }}
          onClick={run} disabled={busy}>
          {busy ? t('running') : t('run_glof')}
        </button>
      </div>

      {d && (
        <>
          <p className="muted" style={{ marginBottom: 6 }}>
            A rainfall model reports nothing here — there is no rain. The source term
            catches it:
          </p>
          <table className="grid">
            <thead><tr><th>Settlement</th><th>Alert</th><th>Peak m³/s</th>
              <th>Distance km</th><th>Lead min</th></tr></thead>
            <tbody>
              {d.settlements.map(w => (
                <tr key={w.settlement} className={w.distance_km == null ? 'hi' : ''}>
                  <td>{w.settlement}{w.distance_km == null ? ' (source)' : ''}</td>
                  <td><span className="pill" style={{ '--c': bandColor(w.alert) }}>{w.alert}</span></td>
                  <td>{w.peak_discharge_m3s}</td>
                  <td>{w.distance_km == null ? '—' : w.distance_km}</td>
                  <td>{w.lead_time_min}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </>
      )}
    </main>
  )
}
