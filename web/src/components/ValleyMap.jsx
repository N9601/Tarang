import React, { useEffect, useRef, useState } from 'react'
import { bandColor } from '../api.js'

// The valley hillshade with one marker per settlement, positioned by lat/lon.
// `warnings` (name -> {alert, lead_time_min}) colours them; Play animates the
// wave by lighting each at its own lead time.
export default function ValleyMap({ domain, settlements, warnings, selected, onSelect }) {
  const [lit, setLit] = useState({})
  const timers = useRef([])

  // colour immediately when a forecast arrives
  useEffect(() => {
    if (!warnings) { setLit({}); return }
    const m = {}
    for (const w of Object.values(warnings)) m[w.settlement] = true
    setLit(m)
  }, [warnings])

  const pct = (lat, lon) => ({
    x: ((lon - domain.lon_left) / (domain.lon_right - domain.lon_left)) * 100,
    y: ((domain.lat_top - lat) / (domain.lat_top - domain.lat_bottom)) * 100,
  })

  const play = () => {
    timers.current.forEach(clearTimeout); timers.current = []
    const vals = Object.values(warnings || {}).filter(w => w.peak_discharge_m3s > 0)
    if (!vals.length) return
    const maxLead = Math.max(...vals.map(w => w.lead_time_min), 1)
    setLit({})
    vals.forEach(w => {
      const t = setTimeout(() => setLit(p => ({ ...p, [w.settlement]: true })),
        (w.lead_time_min / maxLead) * 4000)
      timers.current.push(t)
    })
  }

  return (
    <div className="mapwrap">
      <img src="/terrain.png" alt="Mandakini valley terrain" />
      {warnings && (
        <div className="maptools"><button onClick={play}>▶ Play wave</button></div>
      )}
      <div className="markers">
        {settlements.map(s => {
          const p = pct(s.lat, s.lon)
          const w = warnings && warnings[s.name]
          const band = w ? w.alert : null
          const cls = 'marker' + (lit[s.name] ? ' on' : '') +
            (selected === s.name ? ' sel' : '')
          return (
            <div key={s.name} className={cls}
              style={{
                left: p.x + '%', top: p.y + '%',
                '--c': band ? bandColor(band) : 'var(--dim)',
                background: lit[s.name] && band ? bandColor(band) : undefined,
              }}
              onClick={() => onSelect && onSelect(s.name)}>
              <span className="lbl">
                {s.name}{w ? <> · <b>{w.alert}</b> · {w.lead_time_min}m</> : ''}
              </span>
            </div>
          )
        })}
      </div>
    </div>
  )
}
