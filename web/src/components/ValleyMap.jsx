import React, { useEffect, useRef, useState } from 'react'
import { bandColor } from '../api.js'

const LEGEND = [
  ['RED', 'severe'], ['ORANGE', 'significant'],
  ['YELLOW', 'minor'], ['GREEN', 'none'],
]

// The valley hillshade with one marker per settlement, positioned by lat/lon.
// Labels show only for the hovered or selected marker, so the clustered upper
// valley stays legible; every marker keeps its band colour.
export default function ValleyMap({ domain, settlements, warnings, storm, selected, onSelect }) {
  const [lit, setLit] = useState({})
  const [hover, setHover] = useState(null)
  const timers = useRef([])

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

  let stormStyle = null
  if (storm && storm.lat != null) {
    const p = pct(storm.lat, storm.lon)
    const spanKm = (domain.lat_top - domain.lat_bottom) * 111
    const dPct = (storm.radius_km * 2 / spanKm) * 100
    stormStyle = { left: p.x + '%', top: p.y + '%', width: dPct + '%', paddingBottom: dPct + '%' }
  }

  return (
    <div className="mapwrap">
      <img src="/terrain.png" alt="Mandakini valley terrain" />
      {stormStyle && <div className="storm" style={stormStyle} />}
      {warnings && (
        <div className="maptools"><button onClick={play}>▶ Play wave</button></div>
      )}
      <div className="legend">
        {LEGEND.map(([b, t]) => (
          <span key={b}><i style={{ background: bandColor(b) }} />{t}</span>
        ))}
      </div>
      <div className="markers">
        {settlements.map(s => {
          const p = pct(s.lat, s.lon)
          const w = warnings && warnings[s.name]
          const band = w ? w.alert : null
          const show = hover === s.name || selected === s.name
          const cls = 'marker' + (lit[s.name] ? ' on' : '') +
            (selected === s.name ? ' sel' : '') + (show ? ' show' : '')
          return (
            <div key={s.name} className={cls}
              style={{
                left: p.x + '%', top: p.y + '%',
                '--c': band ? bandColor(band) : 'var(--dim)',
                background: lit[s.name] && band ? bandColor(band) : undefined,
                zIndex: show ? 6 : 2,
              }}
              onMouseEnter={() => setHover(s.name)}
              onMouseLeave={() => setHover(h => h === s.name ? null : h)}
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
