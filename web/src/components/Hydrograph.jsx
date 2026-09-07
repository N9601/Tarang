import React, { useEffect, useRef } from 'react'
import { bandColor } from '../api.js'

// A discharge-over-time curve drawn on a canvas, coloured by alert band.
export default function Hydrograph({ w }) {
  const ref = useRef(null)
  useEffect(() => {
    const cv = ref.current
    if (!cv || !w || !w.hydrograph) return
    const ctx = cv.getContext('2d')
    const W = cv.width, H = cv.height, pad = 34
    ctx.clearRect(0, 0, W, H)
    const q = w.hydrograph, dt = w.dt_min || 5, n = q.length
    const qmax = Math.max(...q, 1)
    const x = i => pad + (i / (n - 1)) * (W - 2 * pad)
    const y = v => H - pad - (v / qmax) * (H - 2 * pad)
    ctx.strokeStyle = '#333a47'; ctx.lineWidth = 1; ctx.beginPath()
    ctx.moveTo(pad, H - pad); ctx.lineTo(W - pad, H - pad)
    ctx.moveTo(pad, pad); ctx.lineTo(pad, H - pad); ctx.stroke()
    ctx.fillStyle = '#8b93a3'; ctx.font = '11px system-ui'
    ctx.fillText(qmax.toFixed(0) + ' m³/s', 4, pad + 4)
    ctx.fillText('0', pad - 12, H - pad + 4)
    ctx.fillText((n * dt / 60).toFixed(0) + ' h', W - pad - 14, H - pad + 16)
    const col = bandColor(w.alert)
    ctx.beginPath(); ctx.moveTo(x(0), y(q[0]))
    for (let i = 1; i < n; i++) ctx.lineTo(x(i), y(q[i]))
    ctx.lineTo(x(n - 1), H - pad); ctx.lineTo(x(0), H - pad); ctx.closePath()
    ctx.fillStyle = col + '22'; ctx.fill()
    ctx.beginPath(); ctx.moveTo(x(0), y(q[0]))
    for (let i = 1; i < n; i++) ctx.lineTo(x(i), y(q[i]))
    ctx.strokeStyle = col; ctx.lineWidth = 2; ctx.stroke()
    const pi = q.indexOf(qmax)
    ctx.fillStyle = col; ctx.beginPath(); ctx.arc(x(pi), y(qmax), 3.5, 0, 7); ctx.fill()
  }, [w])

  if (!w) return null
  return (
    <div className="chart">
      <h3>{w.settlement} — discharge hydrograph</h3>
      <div className="cap">
        Peak <b style={{ color: 'var(--ink)' }}>{w.peak_discharge_m3s} m³/s</b> at{' '}
        {w.time_to_peak_min} min · {w.lead_time_min} min of warning · {w.message}
      </div>
      <canvas ref={ref} width={900} height={220} />
    </div>
  )
}
