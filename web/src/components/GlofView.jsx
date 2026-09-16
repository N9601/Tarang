import React, { useState } from 'react'
import { bandColor, api } from '../api.js'
import { useLang } from '../i18n.jsx'

export default function GlofView({ settlements }) {
  const { t } = useLang()
  const [source, setSource] = useState('Kedarnath')
  const [busy, setBusy] = useState(false)
  const [d, setD] = useState(null)
  const [err, setErr] = useState('')

  async function run() {
    setBusy(true); setErr('')
    try { setD(await api.glof({ source })) } catch (e) { setErr(e.message) }
    setBusy(false)
  }

  return (
    <main style={{ maxWidth: 980 }}>
      <div className="explain">
        <h3>{t('glof_h')}</h3>
        <p>{t('gl_p1')}</p>
        <p>{t('gl_p2')}</p>
        <p>{t('gl_p3')}</p>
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

      {err && <div className="banner RED" style={{ marginTop: 14 }}><span>{err}</span></div>}
      {d && (
        <>
          <p className="muted" style={{ marginBottom: 6 }}>{t('gl_note')}</p>
          <table className="grid">
            <thead><tr><th>{t('th_set')}</th><th>{t('th_alert')}</th><th>{t('th_peak')}</th>
              <th>{t('th_dist')}</th><th>{t('th_lead')}</th></tr></thead>
            <tbody>
              {d.settlements.map(w => (
                <tr key={w.settlement} className={w.distance_km == null ? 'hi' : ''}>
                  <td>{w.settlement}{w.distance_km == null ? t('src_tag') : ''}</td>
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
