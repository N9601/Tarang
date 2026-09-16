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

function Table({ rows, t }) {
  return (
    <table className="grid">
      <thead><tr><th>{t('th_set')}</th><th>{t('th_alert')}</th><th>{t('th_peak')}</th>
        <th>{t('th_qkm')}</th><th>{t('th_lead')}</th></tr></thead>
      <tbody>{rows.map(w => <Row key={w.settlement} w={w} />)}</tbody>
    </table>
  )
}

export default function HindcastView() {
  const { t } = useLang()
  const [busy, setBusy] = useState(false)
  const [d, setD] = useState(null)
  const [err, setErr] = useState('')

  async function run() {
    setBusy(true); setErr('')
    try { setD(await api.hindcast({ moisture: 0.8 })) } catch (e) { setErr(e.message) }
    setBusy(false)
  }

  return (
    <main style={{ maxWidth: 980 }}>
      <div className="explain">
        <h3>{t('hindcast_h')}</h3>
        <p>{t('hc_p1')}</p>
        <p><b>{t('hc_p2a')}</b>{t('hc_p2b')}</p>
        <p><b>{t('hc_p3a')}</b>{t('hc_p3b')}</p>
        <button className="btn ghost" style={{ width: 'auto' }} onClick={run} disabled={busy}>
          {busy ? t('running') : t('run_hindcast')}
        </button>
      </div>

      {err && <div className="banner RED" style={{ marginTop: 14 }}><span>{err}</span></div>}
      {d && (
        <>
          <div className="section-h">{t('caseA')}</div>
          <Table rows={d.raw_imerg} t={t} />
          <div className="section-h">{t('caseB')}</div>
          <Table rows={d.gauge_anchored} t={t} />
          <div className="verdict">
            <div><b>{t('v_at', d.verdict.site)}</b></div>
            <div style={{ marginTop: 6 }}>
              {t('v_sat')}: <span className="pill" style={{ '--c': bandColor(d.verdict.raw.alert) }}>{d.verdict.raw.alert}</span>{' '}
              ({d.verdict.raw.peak_discharge_m3s} m³/s) → <b>{t('v_under')}</b>
            </div>
            <div style={{ marginTop: 4 }}>
              {t('v_gauge')}: <span className="pill" style={{ '--c': bandColor(d.verdict.anchored.alert) }}>{d.verdict.anchored.alert}</span>{' '}
              ({d.verdict.anchored.peak_discharge_m3s} m³/s, {d.verdict.anchored.lead_time_min} min) → <b>{t('v_warn')}</b>
            </div>
            <p className="muted" style={{ marginTop: 8 }}>{d.verdict.note}</p>
          </div>
        </>
      )}
    </main>
  )
}
