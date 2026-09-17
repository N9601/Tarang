import React, { useEffect, useRef, useState } from 'react'
import { MapContainer, TileLayer, CircleMarker, Circle, Tooltip, Polyline, ImageOverlay, useMap } from 'react-leaflet'
import 'leaflet/dist/leaflet.css'
import { bandColor } from '../api.js'
import { useLang } from '../i18n.jsx'

const LEGEND = [['RED', 'lg_severe'], ['ORANGE', 'lg_significant'],
  ['YELLOW', 'lg_minor'], ['GREEN', 'nat_none']]

function Fit({ bounds }) {
  const map = useMap()
  useEffect(() => {
    const t = setTimeout(() => { map.invalidateSize(); map.fitBounds(bounds, { padding: [24, 24] }) }, 60)
    return () => clearTimeout(t)
  }, [])
  return null
}

// Interactive valley map: satellite imagery, settlements as band-coloured
// markers, the storm footprint, evacuation routes, flood-extent overlay, and
// the wave animation.
export default function ValleyMap({ domain, settlements, warnings, storm,
  routes, overlayUrl, selected, onSelect }) {
  const { t } = useLang()
  const [lit, setLit] = useState({})
  const [base, setBase] = useState('sat')
  const timers = useRef([])
  const bounds = [[domain.lat_bottom, domain.lon_left], [domain.lat_top, domain.lon_right]]

  useEffect(() => {
    if (!warnings) { setLit({}); return }
    const m = {}
    for (const w of Object.values(warnings)) m[w.settlement] = true
    setLit(m)
  }, [warnings])

  const play = () => {
    timers.current.forEach(clearTimeout); timers.current = []
    const vals = Object.values(warnings || {}).filter(w => w.peak_discharge_m3s > 0)
    if (!vals.length) return
    const maxLead = Math.max(...vals.map(w => w.lead_time_min), 1)
    setLit({})
    vals.forEach(w => timers.current.push(setTimeout(
      () => setLit(p => ({ ...p, [w.settlement]: true })),
      (w.lead_time_min / maxLead) * 4000)))
  }

  // Tiles come from the local caching proxy (/tiles/...), so after one online
  // pass (or scripts/fetch_tiles.py) the map works fully offline.
  const tiles = base === 'sat'
    ? { url: '/tiles/sat/{z}/{x}/{y}',
        attr: 'Sentinel-2 cloudless by EOX (CC-BY 4.0)', max: 14 }
    : { url: '/tiles/topo/{z}/{x}/{y}',
        attr: 'Map © OpenTopoMap (CC-BY-SA)', max: 14 }

  return (
    <div className="mapwrap-lf">
      <MapContainer bounds={bounds} scrollWheelZoom={true} className="lfmap">
        <TileLayer key={base} url={tiles.url} attribution={tiles.attr} maxZoom={tiles.max} />
        <Fit bounds={bounds} />
        {storm && storm.lat != null &&
          <Circle center={[storm.lat, storm.lon]} radius={storm.radius_km * 1000}
            pathOptions={{ color: '#7fb8ff', weight: 1, dashArray: '5',
              fillColor: '#4a90d9', fillOpacity: 0.12 }} />}
        {overlayUrl &&
          <ImageOverlay url={overlayUrl} opacity={0.85}
            bounds={[[domain.lat_bottom, domain.lon_left],
                     [domain.lat_top, domain.lon_right]]} />}
        {routes && Object.values(routes).map(rt => (
          <React.Fragment key={rt.settlement}>
            <Polyline positions={rt.route}
              pathOptions={{ color: '#0e7a3d', weight: 3.5, dashArray: '7 5',
                opacity: 0.95 }} />
            <CircleMarker center={rt.safe} radius={6}
              pathOptions={{ color: '#fff', weight: 2, fillColor: '#0e7a3d',
                fillOpacity: 1 }}>
              <Tooltip direction="top" offset={[0, -6]}>
                <b>{t('safe_zone')}</b> · {rt.settlement} · {rt.eta_min} min · +{rt.climb_m} m
              </Tooltip>
            </CircleMarker>
          </React.Fragment>
        ))}
        {settlements.map(s => {
          const w = warnings && warnings[s.name]
          const band = w ? w.alert : null
          const col = band ? bandColor(band) : '#9aa3b2'
          const on = lit[s.name]
          const isSel = selected === s.name
          return (
            <CircleMarker key={s.name} center={[s.lat, s.lon]}
              radius={isSel ? 11 : (band && band !== 'GREEN' ? 9 : 6)}
              pathOptions={{
                color: isSel ? '#fff' : '#0009', weight: isSel ? 3 : 1.5,
                fillColor: col, fillOpacity: on ? 0.95 : 0.55,
              }}
              eventHandlers={{ click: () => onSelect && onSelect(s.name) }}>
              <Tooltip direction="top" offset={[0, -6]}>
                <b>{s.name}</b>{w ? <> · {w.alert} · {w.lead_time_min} min · {w.peak_discharge_m3s} m³/s</> : ''}
              </Tooltip>
            </CircleMarker>
          )
        })}
      </MapContainer>

      <div className="maptools">
        <button className="mtbtn" onClick={() => setBase(base === 'sat' ? 'topo' : 'sat')}>
          {base === 'sat' ? t('terrain') : t('satellite')}
        </button>
        {warnings && <button className="mtbtn" onClick={play}>{t('play_wave')}</button>}
      </div>
      <div className="legend">
        {LEGEND.map(([b, k]) => (
          <span key={b}><i style={{ background: bandColor(b) }} />{t(k)}</span>
        ))}
      </div>
    </div>
  )
}
