import React, { useEffect } from 'react'
import { MapContainer, TileLayer, CircleMarker, Tooltip, useMap } from 'react-leaflet'
import 'leaflet/dist/leaflet.css'
import { bandColor } from '../api.js'
import { useLang } from '../i18n.jsx'

const RANK = { GREEN: 0, YELLOW: 1, ORANGE: 2, RED: 3 }
export const TYPE_COLOR = {
  flood: '#2f6fb5', flash_flood: '#0f8f8a', cloudburst: '#6b4bb8',
  landslide: '#a35a1f', glof: '#c62f34',
}

function FlyTo({ target }) {
  const map = useMap()
  useEffect(() => {
    if (target) map.flyTo([target.lat, target.lon], Math.max(map.getZoom(), 8), { duration: 0.8 })
  }, [target && target.lat, target && target.lon])
  useEffect(() => { setTimeout(() => map.invalidateSize(), 80) }, [])
  return null
}

// India-wide situation map. Layers: monitored sites (band-coloured), recent
// earthquakes (rings), disaster records of the last five years (small squares
// coloured by type), and the ad-hoc lookup (outlined marker).
export default function IndiaMap({ sites = [], quakes = [], records = null, selected, adhoc,
  onSelect, onSelectRecord, height = 560, center = [22.8, 80.5], zoom = 5 }) {
  const { t } = useLang()
  const sorted = [...sites].sort((a, b) => RANK[a.band] - RANK[b.band])
  const sel = sites.find(s => s.id === selected) || adhoc
  return (
    <div className="mapwrap-lf">
      <MapContainer center={center} zoom={zoom} minZoom={4} maxZoom={12} scrollWheelZoom={true}
        className="lfmap" style={{ height }}>
        <TileLayer url="/tiles/topo/{z}/{x}/{y}" attribution="Map © OpenTopoMap (CC-BY-SA)" maxZoom={12} />
        <FlyTo target={sel} />
        {(records || []).map(r => (
          <CircleMarker key={r.id} center={[r.lat, r.lon]} radius={r.deaths > 50 ? 6 : 4}
            pathOptions={{ color: '#fff', weight: 1, fillColor: TYPE_COLOR[r.type] || '#555', fillOpacity: 0.85 }}
            eventHandlers={{ click: () => onSelectRecord && onSelectRecord(r) }}>
            <Tooltip direction="top" offset={[0, -4]}>
              <b>{r.title}</b><br />{r.date}{r.deaths ? ' · ' + t('n_dead', r.deaths) : ''} · {r.source}
            </Tooltip>
          </CircleMarker>
        ))}
        {quakes.map((q, i) => (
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
                {s.time_to_act_h != null ? ' · ' + (s.time_to_act_h === 0 ? t('nat_now') : t('nat_hours', s.time_to_act_h)) : ''}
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
        {sites.length > 0 && ['RED', 'ORANGE', 'YELLOW', 'GREEN'].map(b => (
          <span key={b}><i style={{ background: bandColor(b) }} />{b.toLowerCase()}</span>
        ))}
        {quakes.length > 0 && <span><i style={{ background: 'transparent', border: '2px solid #7a3e9d' }} />{t('map_quake')}</span>}
        {records && Object.entries(TYPE_COLOR).map(([k, c]) => (
          <span key={k}><i style={{ background: c, borderRadius: 1 }} />{k.replace('_', ' ')}</span>
        ))}
      </div>
    </div>
  )
}
