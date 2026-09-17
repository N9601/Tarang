import React, { useEffect, useMemo, useState } from 'react'
import { api, bandColor, fmt } from '../api.js'
import { useLang } from '../i18n.jsx'
import IndiaMap, { TYPE_COLOR } from './IndiaMap.jsx'
import RainChart from './RainChart.jsx'
import Icon from './Icons.jsx'
import DispatchPanel from './DispatchPanel.jsx'

const RANK = { GREEN: 0, YELLOW: 1, ORANGE: 2, RED: 3 }

function ttaText(t, h) {
  if (h === 0) return t('nat_now')
  if (h == null) return t('nat_no_cross')
  return t('nat_hours', h)
}

export default function NationalView({ user, selected, onSelect, onOpenValley }) {
  const { t } = useLang()
  const [snap, setSnap] = useState(null)
  const [err, setErr] = useState('')
  const [state, setState] = useState('')
  const [hazard, setHazard] = useState('')
  const [q, setQ] = useState('')
  const [adhoc, setAdhoc] = useState(null)
  const [detail, setDetail] = useState(null)
  const [busy, setBusy] = useState(false)
  const [drillBusy, setDrillBusy] = useState(false)
  const [capText, setCapText] = useState('')
  const [showRec, setShowRec] = useState(false)
  const [dispatchFor, setDispatchFor] = useState(null)
  const [records, setRecords] = useState(null)

  const load = async () => {
    try { setSnap(await api.national()); setErr('') } catch (e) { setErr(e.message) }
  }
  useEffect(() => { load(); const i = setInterval(load, 60000); return () => clearInterval(i) }, [])
  useEffect(() => {
    if (showRec && !records) api.records().then(d => setRecords(d.events)).catch(() => {})
  }, [showRec])
  // "watch here" from the records page: assess that exact spot
  useEffect(() => {
    const h = async (e) => {
      const { lat, lon, name } = e.detail
      setBusy(true)
      try { const d = await api.locateAt(lat, lon); setAdhoc({ ...d, name: name || d.name }); onSelect(null) } catch (ex) { setErr(ex.message) }
      setBusy(false)
    }
    window.addEventListener('tarang:locate', h)
    return () => window.removeEventListener('tarang:locate', h)
  }, [])

  // detail for the selected site
  useEffect(() => {
    if (!selected) { setDetail(null); return }
    let alive = true
    api.nationalSite(selected).then(d => { if (alive) setDetail(d) }).catch(() => {})
    return () => { alive = false }
  }, [selected, snap && snap.updated, snap && snap.sites && snap.sites.find(s => s.id === selected)?.drill])

  const sites = snap ? snap.sites : []
  const states = useMemo(() => [...new Set(sites.map(s => s.state))].sort(), [sites])
  const rows = sites.filter(s => (!state || s.state === state) &&
    (!hazard || (s.hazards || []).includes(hazard)))
  const sel = sites.find(s => s.id === selected)
  const focus = sel || (adhoc && !selected ? adhoc : null)
  const series = sel ? detail?.series : adhoc?.series
  const history = sel ? (detail?.history || []) : (adhoc?.history || [])

  async function search(e) {
    e.preventDefault()
    // fall back to the DOM value so autofill/paste without a change event still works
    const text = (q || e.currentTarget.querySelector('input')?.value || '').trim()
    if (!text) return
    setQ(text)
    setBusy(true); setErr('')
    try { const d = await api.locate(text); setAdhoc(d); onSelect(null) } catch (ex) { setErr(ex.message) }
    setBusy(false)
  }
  async function refresh() {
    setBusy(true); try { await api.nationalRefresh(); await load() } catch {} ; setBusy(false)
  }
  async function drill(clear) {
    if (!sel) return
    setDrillBusy(true)
    try { await api.drill(clear ? { clear: true, site_id: sel.id } : { site_id: sel.id, mm_hr: 35, hours: 5 }); await load() } catch {}
    setDrillBusy(false)
  }
  function draftCap(s) {
    const now = new Date().toISOString()
    const sev = s.band === 'RED' ? 'Extreme' : (s.band === 'ORANGE' ? 'Severe' : 'Moderate')
    const urg = s.time_to_act_h === 0 ? 'Immediate' : 'Expected'
    setCapText(`<?xml version="1.0" encoding="UTF-8"?>
<alert xmlns="urn:oasis:names:tc:emergency:cap:1.2">
  <identifier>TARANG-${s.id.toUpperCase()}-${now.slice(0, 16).replace(/[-:T]/g, '')}</identifier>
  <sender>tarang.prototype@sdma</sender>
  <sent>${now}</sent>
  <status>Exercise</status><msgType>Alert</msgType><scope>Public</scope>
  <info>
    <language>en-IN</language>
    <category>Met</category><category>Geo</category>
    <event>${(s.hazards || ['flood']).join(' and ')} warning</event>
    <urgency>${urg}</urgency><severity>${sev}</severity><certainty>Likely</certainty>
    <headline>${s.band} ${(s.hazards || ['flood']).join('/')} alert for ${s.name}, ${s.district}</headline>
    <description>Worst 24 h rainfall ${s.worst_24h} mm (observed ${s.rain_24h} mm, forecast next 24 h ${s.fc_24h} mm). Time to act: ${s.time_to_act_h === 0 ? 'threshold already exceeded' : (s.time_to_act_h == null ? 'monitor' : s.time_to_act_h + ' hours')}. Population ${fmt(s.pop || 0)}.</description>
    <instruction>Move away from river banks and steep slopes. Follow district administration instructions.</instruction>
    <area><areaDesc>${s.name}, ${s.district}, ${s.state}</areaDesc><circle>${s.lat},${s.lon} 5.0</circle></area>
  </info>
</alert>`)
  }

  const statusKind = !snap ? '' : snap.status === 'live' ? 'live' : (snap.status.startsWith('cached') ? 'cached' : 'off')

  return (
    <main style={{ maxWidth: 1400 }}>
      <div className="nat-head">
        <div>
          <h3>{t('nat_h')}</h3>
          <p className="muted">{t('nat_p')}</p>
        </div>
        <div className="nat-status">
          {snap && <span className={'srcchip ' + statusKind}>
            <i />{statusKind === 'live' ? t('nat_live') : statusKind === 'cached' ? t('nat_cached') : t('nat_offline')}
            {snap.updated ? ' · ' + snap.updated.replace('T', ' ').slice(0, 16) + ' UTC' : ''}
          </span>}
          <button className="btn-ghost sm" onClick={refresh} disabled={busy}>{busy ? t('running') : t('nat_refresh')}</button>
        </div>
      </div>

      {err && <div className="banner RED"><span>{err}</span></div>}

      {snap && (
        <div className="summary">
          <div className="stat-sm"><b style={{ color: 'var(--red)' }}>{snap.summary.red}</b><span>{t('nat_red')}</span></div>
          <div className="stat-sm"><b style={{ color: 'var(--orange)' }}>{snap.summary.orange}</b><span>{t('nat_orange')}</span></div>
          <div className="stat-sm"><b>{fmt(snap.summary.people_at_risk)}</b><span>{t('nat_pop_risk')}</span></div>
          <div className="stat-sm"><b>{snap.summary.sites}</b><span>{t('nat_sites')}</span></div>
        </div>
      )}

      <div className="nat-ctrl">
        <select value={state} onChange={e => setState(e.target.value)}>
          <option value="">{t('nat_all_states')}</option>
          {states.map(s => <option key={s} value={s}>{s}</option>)}
        </select>
        <select value={hazard} onChange={e => setHazard(e.target.value)}>
          <option value="">{t('nat_all_haz')}</option>
          <option value="flood">{t('nat_flood')}</option>
          <option value="landslide">{t('nat_landslide')}</option>
        </select>
        <form className="nat-search" onSubmit={search}>
          <input value={q} onChange={e => setQ(e.target.value)} placeholder={t('nat_search_ph')} />
          <button className="btn-primary sm" type="submit" disabled={busy}>{t('nat_assess')}</button>
        </form>
        {user?.state && <button className="lchip" onClick={() => setState(state === user.state ? '' : user.state)}>
          {state === user.state ? t('nat_my_state_on', user.state) : t('nat_my_state', user.state)}</button>}
        <button className={'lchip' + (showRec ? ' on' : '')} onClick={() => setShowRec(!showRec)}>
          <Icon name="history" size={13} /> {t('nat_past')}</button>
      </div>

      <div className="nat-grid">
        <IndiaMap sites={rows} quakes={snap ? snap.quakes : []} selected={selected} adhoc={adhoc}
          records={showRec ? records : null}
          onSelect={(id) => { onSelect(id); setAdhoc(null) }} />
        <div className="nat-list">
          <div className="section-h" style={{ margin: '0 0 6px' }}>{t('nat_ranked', rows.length)}</div>
          {rows.map(s => (
            <div key={s.id} className={'nrow' + (selected === s.id ? ' sel' : '')}
              style={{ '--c': bandColor(s.band) }} onClick={() => { onSelect(s.id); setAdhoc(null) }}>
              <span className="pill" style={{ '--c': bandColor(s.band) }}>{s.band}</span>
              <div className="nr-main">
                <b>{s.name}</b>
                <span className="muted">{s.district}, {s.state}{s.hazards?.length ? ' · ' + s.hazards.join(' + ') : ''}</span>
              </div>
              <div className="nr-nums">
                <span title={t('nat_worst')}>{s.worst_24h ?? 0} mm</span>
                <span title={t('nat_tta')} className={s.time_to_act_h === 0 ? 'urgent' : ''}>{ttaText(t, s.time_to_act_h)}</span>
              </div>
            </div>
          ))}
        </div>
      </div>

      {focus && (
        <div className="sitecard" style={{ '--c': bandColor(focus.band) }}>
          <div className="sc-head">
            <span className="pill big" style={{ '--c': bandColor(focus.band) }}>{focus.band}</span>
            <div>
              <h3>{focus.name}</h3>
              <span className="muted">{[focus.district, focus.state].filter(Boolean).join(', ')} · {focus.terrain}{focus.elevation_m ? ` · ${Math.round(focus.elevation_m)} m` : ''} · {focus.lat.toFixed(3)}, {focus.lon.toFixed(3)}</span>
            </div>
            <div className="sc-tta">
              <span>{t('nat_tta')}</span>
              <b className={focus.time_to_act_h === 0 ? 'urgent' : ''}>{ttaText(t, focus.time_to_act_h)}</b>
            </div>
          </div>

          <div className="sc-grid">
            <div className="kv"><span>{t('nat_haz')}</span><b>{(focus.hazards || []).join(' + ') || t('nat_none')}</b></div>
            <div className="kv"><span>{t('nat_score')}</span><b>{focus.score} / 100</b></div>
            <div className="kv"><span>{t('nat_r24')}</span><b>{focus.rain_24h} mm</b></div>
            <div className="kv"><span>{t('nat_r72')}</span><b>{focus.rain_72h} mm</b></div>
            <div className="kv"><span>{t('nat_fc24')}</span><b>{focus.fc_24h} mm</b></div>
            <div className="kv"><span>{t('nat_peak')}</span><b>{focus.peak_mm_hr} mm/h{focus.peak_at ? ' · ' + focus.peak_at.slice(5, 16).replace('T', ' ') : ''}</b></div>
            <div className="kv"><span>{t('nat_worst')}</span><b>{focus.worst_24h} mm</b></div>
            <div className="kv"><span>{t('nat_soil')}</span><b>{focus.soil}</b></div>
            {focus.ls ? <div className="kv"><span>{t('nat_lsr')}</span><b>{focus.ls_ratio}×</b></div> : null}
            <div className="kv"><span>{t('nat_pop')}</span><b>{fmt(focus.pop || 0)}</b></div>
          </div>
          {focus.notes?.length ? <p className="sc-notes">{focus.notes.join(' · ')}</p> : null}

          {series && <RainChart series={series} />}

          <div className="hist">
            <div className="section-h" style={{ margin: '14px 0 6px' }}>
              {t('nat_hist_h', history.length)}{focus.history_factor > 1 ? ` · ${t('nat_hist_f', Math.round((focus.history_factor - 1) * 100))}` : ''}
            </div>
            {history.length === 0 && <p className="muted" style={{ margin: 0 }}>{t('nat_hist_none')}</p>}
            {history.slice(0, 6).map(e => (
              <div key={e.id} className="histrow">
                <span className="tdot" style={{ background: TYPE_COLOR[e.type] || '#555' }} />
                <span className="hdate">{e.date}</span>
                <span className="htitle"><b>{e.title}</b>{e.note ? <small> {e.note}</small> : null}</span>
                <span className="hmeta muted">{e.distance_km} km{e.deaths ? ' · ' + t('n_dead', fmt(e.deaths)) : ''} · {e.source}</span>
              </div>
            ))}
          </div>

          <div className="alertbar">
            <button className="danger" onClick={() => setDispatchFor(focus)}><Icon name="send" size={13} /> {t('nat_dispatch')}</button>
            <button onClick={() => draftCap(focus)}>{t('nat_cap')}</button>
            {sel && <button onClick={() => drill(false)} disabled={drillBusy}>{t('nat_drill')}</button>}
            {sel && sel.drill && <button onClick={() => drill(true)} disabled={drillBusy}>{t('nat_drill_clear')}</button>}
            {sel && sel.valley && <button onClick={() => onOpenValley && onOpenValley()}>{t('nat_open_valley')}</button>}
            <span className="muted">{t('nat_bar_note')}</span>
          </div>
          {capText && <pre className="cap">{capText}</pre>}
        </div>
      )}

      {snap && <p className="muted" style={{ marginTop: 14 }}>{t('nat_sources')}: {snap.sources.join(' · ')}</p>}
      {dispatchFor && <DispatchPanel target={dispatchFor} onClose={() => setDispatchFor(null)} />}
    </main>
  )
}
