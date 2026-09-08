import React, { useEffect, useRef, useState } from 'react'
import { api, bandColor, fmt } from '../api.js'
import ValleyMap from './ValleyMap.jsx'
import { useLang } from '../i18n.jsx'

function Spark({ data, color = '#4a90d9' }) {
  if (!data || data.length < 2) return <svg width="90" height="22" />
  const max = Math.max(...data, 1), n = data.length
  const pts = data.map((v, i) =>
    `${(i / (n - 1)) * 88 + 1},${20 - (v / max) * 18}`).join(' ')
  return (
    <svg width="90" height="22" className="spark">
      <polyline points={pts} fill="none" stroke={color} strokeWidth="1.6" />
    </svg>
  )
}

const clock = (m) => {
  const h = Math.floor(m / 60), mm = m % 60
  return `T+${String(h).padStart(2, '0')}:${String(mm).padStart(2, '0')}`
}

export default function LiveView({ domain, settlements }) {
  const { t } = useLang()
  const [st, setSt] = useState(null)
  const [busy, setBusy] = useState(false)
  const [sel, setSel] = useState(null)
  const timer = useRef(null)

  useEffect(() => {
    const poll = async () => { try { setSt(await api.live()) } catch {} }
    poll()
    timer.current = setInterval(poll, 1000)
    return () => clearInterval(timer.current)
  }, [])

  async function ctrl(path) {
    setBusy(true)
    try { await fetch('/api/sim/' + path, { method: 'POST' }) } catch {}
    setBusy(false)
  }

  const warnings = st && st.warnings.length
    ? Object.fromEntries(st.warnings.map(w => [w.settlement, w])) : null
  const worst = st ? st.worst : 'GREEN'
  const rain = (st && st.stations || []).filter(s => s.type === 'rain')
  const stage = (st && st.stations || []).filter(s => s.type === 'stage')

  return (
    <main>
      <div className="explain" style={{ marginBottom: 16 }}>
        <h3>{t('live_h')}</h3>
        <p>A separate field-station application streams sensor readings (rain gauges,
          river-stage and soil-moisture probes) as a storm unfolds. Tarang ingests
          each batch, re-runs the model, and escalates alerts automatically. Start
          the built-in simulation, or run <code>python3 sim/field_sim.py</code> in
          another terminal to stream from the standalone app.</p>
        <div className="live-ctrl">
          <button className="btn-primary sm" disabled={busy} onClick={() => ctrl('start')}>{t('start_sim')}</button>
          <button className="btn-ghost sm" disabled={busy} onClick={() => ctrl('stop')}>{t('pause')}</button>
          <button className="btn-ghost sm" disabled={busy} onClick={() => ctrl('reset')}>{t('reset')}</button>
          {st && <span className="live-clock">
            <span className={'dot ' + (st.running ? 'on' : '')} /> {clock(st.clock_min)} ·
            rain accumulated {st.accum_mm} mm · soil {Math.round(st.soil_moisture * 100)}%
          </span>}
        </div>
      </div>

      <div className={'banner ' + worst}>
        <span>{worst === 'GREEN'
          ? (st && st.running ? 'Monitoring — no significant flooding yet.' : 'Idle. Start the simulation to stream live telemetry.')
          : `${worst} — live alert active across the valley.`}</span>
        <span className="muted">{st && st.alerts.length ? `${st.alerts.length} alerts issued` : ''}</span>
      </div>

      <div className="live-grid">
        <ValleyMap domain={domain} settlements={settlements}
          warnings={warnings} selected={sel} onSelect={setSel} />

        <div className="alertlog">
          <div className="section-h" style={{ margin: '0 0 8px' }}>{t('alert_timeline')}</div>
          {(!st || !st.alerts.length) && <p className="muted">{t('no_alerts')}</p>}
          {st && st.alerts.map((a, i) => (
            <div key={i} className="alertrow" style={{ '--c': bandColor(a.band) }}>
              <span className="at">{clock(a.clock_min)}</span>
              <span className="ab" style={{ background: bandColor(a.band) }}>{a.band}</span>
              <span className="atext">{a.text}</span>
            </div>
          ))}
        </div>
      </div>

      <div className="section-h">{t('rain_gauges')}</div>
      <div className="stations">
        {rain.map(s => (
          <div key={s.id} className="stn">
            <div className="stn-h"><b>{s.name}</b><span>{s.id}</span></div>
            <div className="stn-v">{s.value}<small> mm/hr</small></div>
            <Spark data={s.history} />
          </div>
        ))}
      </div>

      {stage.length > 0 && <>
        <div className="section-h">{t('stage_sensors')}</div>
        <div className="stations">
          {stage.map(s => (
            <div key={s.id} className="stn">
              <div className="stn-h"><b>{s.name}</b><span>{s.id}</span></div>
              <div className="stn-v">{s.value}<small> m</small></div>
              <Spark data={s.history} color="#30a46c" />
            </div>
          ))}
        </div>
      </>}
    </main>
  )
}
