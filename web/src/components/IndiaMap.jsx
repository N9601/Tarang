import React, { useEffect } from 'react'
import { MapContainer, TileLayer, CircleMarker, Tooltip, useMap } from 'react-leaflet'
import 'leaflet/dist/leaflet.css'
import { bandColor } from '../api.js'

const RANK = { GREEN: 0, YELLOW: 1, ORANGE: 2, RED: 3 }

function FlyTo({ target }) {
  const map = useMap()
  useEffect(() => {
    if (target) map.flyTo([target.lat, target.lon], Math.max(map.getZoom(), 8), { duration: 0.8 })
  }, [target && target.lat, target && target.lon])
  useEffect(() => { setTimeout(() => map.invalidateSize(), 80) }, [])
  return null
}

// India-wide situation map: every monitored site as a band-coloured marker,
// recent earthquakes as hollow rings, and the ad-hoc lookup as a square.
export default function IndiaMap({ sites, quakes, selected, adhoc, onSelect }) {
  const sorted = [...sites].sort((a, b) => RANK[a.band] - RANK[b.band])   // severe drawn last (on top)
  const sel = sites.find(s => s.id === selected) || adhoc
  return (
    <div className="mapwrap-lf">
      <MapContainer center={[22.8, 80.5]} zoom={5} minZoom={4} maxZoom={12} scrollWheelZoom={true} className="lfmap tall">
        <TileLayer url="/tiles/topo/{z}/{x}/{y}" attribution="Map © OpenTopoMap (CC-BY-SA)" maxZoom={12} />
        <FlyTo target={sel} />
        {(quakes || []).map((q, i) => (
          <CircleMarker key={'q' + i} center={[q.lat, q.lon]} radius={6 + q.mag}
            pathOptions={{ color: '#7a3e9d', weight: 2, fillOpacity: 0.08 }}>
            <Tooltip direction="top"><b>M{q.mag}</b> {q.place}</Tooltip>
          </CircleMarker>
        ))}
        {sorted.map(s => {
          const r = RANK[s.band]
          const isSel = selected === s.id
          return (
            <CircleMarker key={s.id} center={[s.lat, s.lon]}
              radius={isSel ? 11 : (r >= 2 ? 9 : (r === 1 ? 7 : 5))}
              pathOptions={{ color: isSel ? '#14417d' : '#0007', weight: isSel ? 3 : 1,
                fillColor: bandColor(s.band), fillOpacity: r >= 1 ? 0.95 : 0.7 }}
              eventHandlers={{ click: () => onSelect && onSelect(s.id) }}>
              <Tooltip direction="top" offset={[0, -6]}>
                <b>{s.name}</b> · {s.band}{s.hazards && s.hazards.length ? ' · ' + s.hazards.join('+') : ''}
                {s.time_to_act_h != null ? ` · ${s.time_to_act_h === 0 ? 'now' : s.time_to_act_h + ' h'}` : ''}
              </Tooltip>
            </CircleMarker>
          )
        })}
        {adhoc && (
          <CircleMarker center={[adhoc.lat, adhoc.lon]} radius={10}
            pathOptions={{ color: '#14417d', weight: 3, fillColor: bandColor(adhoc.band), fillOpacity: 0.9, dashArray: '3 2' }}>
            <Tooltip direction="top" permanent><b>{adhoc.name}</b> · {adhoc.band}</Tooltip>
          </CircleMarker>
        )}
      </MapContainer>
      <div className="legend">
        {['RED', 'ORANGE', 'YELLOW', 'GREEN'].map(b => (
          <span key={b}><i style={{ background: bandColor(b) }} />{b.toLowerCase()}</span>
        ))}
        <span><i style={{ background: 'transparent', border: '2px solid #7a3e9d' }} />quake 72 h</span>
      </div>
    </div>
  )
}
