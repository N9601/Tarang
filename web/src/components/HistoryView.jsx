import React, { useEffect, useState } from 'react'
import { bandColor, fmt } from '../api.js'
import { useLang } from '../i18n.jsx'

export default function HistoryView() {
  const { t } = useLang()
  const [data, setData] = useState(null)
  const [open, setOpen] = useState(null)
  const [detail, setDetail] = useState({})

  const load = () => fetch('/api/history').then(r => r.json()).then(setData).catch(() => {})
  useEffect(() => { load() }, [])

  async function toggle(id) {
    if (open === id) { setOpen(null); return }
    setOpen(id)
    if (!detail[id]) {
      const d = await (await fetch('/api/history/' + id)).json()
      setDetail(p => ({ ...p, [id]: d }))
    }
  }

  const clock = (m) => `T+${String(Math.floor(m / 60)).padStart(2, '0')}:${String(m % 60).padStart(2, '0')}`

  return (
    <main style={{ maxWidth: 980 }}>
      <div className="explain" style={{ marginBottom: 16 }}>
        <h3>{t('history_h')}</h3>
        <p>Every monitored event and the alerts it issued are recorded, so officials
          can review what the system warned, for whom, and when — the accountability
          a real early-warning service needs.</p>
        <div className="live-ctrl">
          <button className="btn-ghost sm" onClick={load}>{t('refresh')}</button>
          {data && <span className="muted">Storage: <b>{data.backend}</b> ·
            {' '}{data.events.length} event{data.events.length !== 1 ? 's' : ''} recorded</span>}
        </div>
      </div>

      {data && data.events.length === 0 &&
        <p className="muted">No events yet. Run a simulation on the Live Monitor tab —
          it will be recorded here when it completes.</p>}

      {data && data.events.map(ev => (
        <div key={ev.id} className="evt">
          <div className="evt-h" onClick={() => toggle(ev.id)}>
            <span className="pill" style={{ '--c': bandColor(ev.worst_band) }}>{ev.worst_band}</span>
            <b>Event #{ev.id}</b>
            <span className="muted">{ev.source} · centre {ev.centre} ·
              {' '}{fmt(ev.accum_mm)} mm · {ev.alert_count} alert{ev.alert_count !== 1 ? 's' : ''}</span>
            <span className="muted evt-time">{(ev.created_at || '').replace('T', ' ').replace('+00:00', ' UTC')}</span>
            <span className="chev">{open === ev.id ? '▾' : '▸'}</span>
          </div>
          {open === ev.id && detail[ev.id] && (
            <div className="evt-body">
              {detail[ev.id].alerts.length === 0 && <p className="muted">No alerts.</p>}
              {detail[ev.id].alerts.map((a, i) => (
                <div key={i} className="alertrow" style={{ '--c': bandColor(a.band) }}>
                  <span className="at">{clock(a.clock_min)}</span>
                  <span className="ab" style={{ background: bandColor(a.band) }}>{a.band}</span>
                  <span className="atext">{a.text}</span>
                </div>
              ))}
            </div>
          )}
        </div>
      ))}
    </main>
  )
}
