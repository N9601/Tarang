import React, { useEffect, useRef } from 'react'
import { useLang } from '../i18n.jsx'

// Hourly rainfall around "now": observed hours to the left (grey-blue),
// forecast hours to the right (accent), soil moisture as a thin line.
export default function RainChart({ series, hoursBack = 48, hoursAhead = 48 }) {
  const { t: tr } = useLang()
  const ref = useRef(null)
  useEffect(() => {
    const c = ref.current
    if (!c || !series) return
    const dpr = window.devicePixelRatio || 1
    const W = c.clientWidth, H = 200
    c.width = W * dpr; c.height = H * dpr
    const g = c.getContext('2d'); g.scale(dpr, dpr)
    g.clearRect(0, 0, W, H)

    const idx = Math.max(0, series.times.findIndex(t => t >= series.now))
    const lo = Math.max(0, idx - hoursBack), hi = Math.min(series.times.length, idx + hoursAhead)
    const p = series.precip.slice(lo, hi), s = (series.soil || []).slice(lo, hi)
    const n = p.length; if (!n) return
    const padL = 34, padR = 10, padT = 12, padB = 26
    const w = (W - padL - padR) / n
    const maxP = Math.max(5, ...p) * 1.1

    // grid + y axis
    g.strokeStyle = '#e4e8ee'; g.fillStyle = '#6b7685'; g.font = '10px Inter, system-ui'
    for (let k = 0; k <= 4; k++) {
      const v = maxP * k / 4, y = padT + (H - padT - padB) * (1 - k / 4)
      g.beginPath(); g.moveTo(padL, y); g.lineTo(W - padR, y); g.stroke()
      g.fillText(v.toFixed(0), 4, y + 3)
    }
    // bars
    for (let i = 0; i < n; i++) {
      const h = (p[i] / maxP) * (H - padT - padB)
      g.fillStyle = (lo + i) < idx ? '#7d93b3' : '#14417d'
      g.fillRect(padL + i * w + 0.5, H - padB - h, Math.max(1, w - 1), h)
    }
    // soil line
    if (s.length === n) {
      g.strokeStyle = '#b8862b'; g.lineWidth = 1.2; g.beginPath()
      s.forEach((v, i) => {
        const y = padT + (H - padT - padB) * (1 - Math.min(1, v / 0.5))
        i ? g.lineTo(padL + i * w + w / 2, y) : g.moveTo(padL + i * w + w / 2, y)
      })
      g.stroke()
    }
    // now line
    const xn = padL + (idx - lo) * w
    g.strokeStyle = '#c62f34'; g.lineWidth = 1.5; g.setLineDash([4, 3])
    g.beginPath(); g.moveTo(xn, padT); g.lineTo(xn, H - padB); g.stroke(); g.setLineDash([])
    g.fillStyle = '#c62f34'; g.fillText('now', xn + 4, padT + 9)
    // x labels every 12 h
    g.fillStyle = '#6b7685'
    for (let i = 0; i < n; i += 12) {
      const t = series.times[lo + i]
      g.fillText(t.slice(5, 10) + ' ' + t.slice(11, 16), padL + i * w, H - 8)
    }
  }, [series, hoursBack, hoursAhead])
  return (
    <div>
      <canvas ref={ref} style={{ width: '100%', height: 200, display: 'block' }} />
      <div className="chart-key">
        <span><i style={{ background: '#7d93b3' }} /> {tr('ch_obs')}</span>
        <span><i style={{ background: '#14417d' }} /> {tr('ch_fc')}</span>
        <span><i style={{ background: '#b8862b', height: 2 }} /> {tr('ch_soil')}</span>
      </div>
    </div>
  )
}
