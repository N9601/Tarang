import React, { useEffect, useMemo, useState } from 'react'
import { api, fmt } from '../api.js'
import { useLang } from '../i18n.jsx'
import IndiaMap, { TYPE_COLOR } from './IndiaMap.jsx'
import Icon from './Icons.jsx'

export default function RecordsView({ onOpenSite }) {
  const { t } = useLang()
  const [d, setD] = useState(null)
  const [err, setErr] = useState('')
  const [type, setType] = useState('')
  const [year, setYear] = useState('')
  const [state, setState] = useState('')
  const [src, setSrc] = useState('')
  const [sel, setSel] = useState(null)
  const [busy, setBusy] = useState(false)

  const load = () => api.records().then(x => { setD(x); setErr('') }).catch(e => setErr(e.message))
  useEffect(() => { load() }, [])

  const rows = useMemo(() => !d ? [] : d.events.filter(e =>
    (!type || e.type === type) && (!year || e.date.startsWith(year)) &&
    (!state || e.state === state) && (!src || e.source === src)), [d, type, year, state, src])

  const states = useMemo(() => d ? Object.keys(d.by_state) : [], [d])
  const years = useMemo(() => d ? Object.keys(d.by_year).sort().reverse() : [], [d])
  const deaths = rows.reduce((a, e) => a + (e.deaths || 0), 0)
  const maxYear = d ? Math.max(1, ...Object.values(d.by_year)) : 1

  async function refresh() {
    setBusy(true); try { await api.recordsRefresh(); await load() } catch {} ; setBusy(false)
  }

  return (
    <main style={{ maxWidth: 1400 }}>
      <div className="nat-head">
        <div>
          <h3>{t('rc_h', d ? d.years : 5)}</h3>
          <p className="muted">{t('rc_p')}</p>
        </div>
        <div className="nat-status">
          {d && <span className={'srcchip ' + (d.status.startsWith('live') ? 'live' : 'cached')}>
            <i />{d.status.startsWith('live') ? t('nat_live') : t('nat_cached')}
            {d.updated ? ' · ' + d.updated.replace('T', ' ').slice(0, 16) + ' UTC' : ''}</span>}
          <button className="btn-ghost sm" onClick={refresh} disabled={busy}><Icon name="refresh" size={14} /> {busy ? t('running') : t('rc_refresh')}</button>
        </div>
      </div>
      {err && <div className="banner RED"><span>{err}</span></div>}

      {d && (
        <div className="summary">
          <div className="stat-sm"><b>{rows.length}</b><span>{t('rc_events')}</span></div>
          <div className="stat-sm"><b style={{ color: 'var(--red)' }}>{fmt(deaths)}</b><span>{t('rc_deaths')}</span></div>
          <div className="stat-sm"><b>{Object.keys(d.by_state).length}</b><span>{t('rc_states')}</span></div>
          <div className="stat-sm"><b>{d.by_type.landslide || 0} / {(d.by_type.flood || 0) + (d.by_type.flash_flood || 0)}</b><span>{t('rc_ls_fl')}</span></div>
        </div>
      )}

      {d && (
        <div className="yearbars">
          {Object.entries(d.by_year).map(([y, n]) => (
            <button key={y} className={'ybar' + (year === y ? ' on' : '')} onClick={() => setYear(year === y ? '' : y)}>
              <i style={{ height: Math.max(4, 54 * n / maxYear) }} /><b>{n}</b><span>{y}</span>
            </button>
          ))}
        </div>
      )}

      <div className="nat-ctrl">
        <select value={type} onChange={e => setType(e.target.value)}>
          <option value="">{t('rc_all_types')}</option>
          {d && Object.entries(d.type_labels).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
        </select>
        <select value={state} onChange={e => setState(e.target.value)}>
          <option value="">{t('nat_all_states')}</option>
          {states.map(s => <option key={s} value={s}>{s}</option>)}
        </select>
        <select value={year} onChange={e => setYear(e.target.value)}>
          <option value="">{t('rc_all_years')}</option>
          {years.map(y => <option key={y} value={y}>{y}</option>)}
        </select>
        <select value={src} onChange={e => setSrc(e.target.value)}>
          <option value="">{t('rc_all_src')}</option>
          <option value="GDACS">GDACS</option>
          <option value="NASA EONET">NASA EONET</option>
          <option value="curated">{t('rc_curated')}</option>
        </select>
        {(type || state || year || src) && <button className="lchip" onClick={() => { setType(''); setState(''); setYear(''); setSrc('') }}>{t('rc_clear')}</button>}
      </div>

      <div className="nat-grid">
        <IndiaMap records={rows} adhoc={sel ? { ...sel, name: sel.title, band: sel.deaths > 50 ? 'RED' : (sel.deaths > 0 ? 'ORANGE' : 'YELLOW') } : null}
          onSelectRecord={setSel} height={520} />
        <div className="nat-list" style={{ maxHeight: 520 }}>
          <div className="section-h" style={{ margin: '0 0 6px' }}>{t('rc_list', rows.length)}</div>
          {rows.map(e => (
            <div key={e.id} className={'nrow' + (sel && sel.id === e.id ? ' sel' : '')} onClick={() => setSel(e)}>
              <span className="tdot" style={{ background: TYPE_COLOR[e.type] }} />
              <div className="nr-main">
                <b>{e.title}</b>
                <span className="muted">{e.date} · {[e.district, e.state].filter(Boolean).join(', ')} · {d.type_labels[e.type] || e.type}</span>
              </div>
              <div className="nr-nums">
                {e.deaths != null && <span className={e.deaths >= 20 ? 'urgent' : ''}>{e.deaths ? t('n_dead', fmt(e.deaths)) : '—'}</span>}
                <span className="srcbadge">{e.source}</span>
              </div>
            </div>
          ))}
          {d && rows.length === 0 && <p className="muted">{t('rc_none')}</p>}
        </div>
      </div>

      {sel && (
        <div className="sitecard" style={{ '--c': TYPE_COLOR[sel.type] || '#555' }}>
          <div className="sc-head">
            <span className="pill big" style={{ '--c': TYPE_COLOR[sel.type] }}>{(d.type_labels[sel.type] || sel.type).toUpperCase()}</span>
            <div>
              <h3>{sel.title}</h3>
              <span className="muted">{sel.date}{sel.end && sel.end !== sel.date ? ' → ' + sel.end : ''} · {[sel.district, sel.state].filter(Boolean).join(', ')} · {sel.lat}, {sel.lon}</span>
            </div>
            <div className="sc-tta"><span>{t('rc_deaths')}</span><b className={sel.deaths >= 20 ? 'urgent' : ''}>{sel.deaths == null ? '—' : fmt(sel.deaths)}</b></div>
          </div>
          {sel.note && <p className="sc-notes">{sel.note}</p>}
          <div className="alertbar">
            <span className="srcbadge">{sel.source}{sel.severity ? ' · ' + sel.severity : ''}</span>
            {sel.url && <a className="btn-ghost sm" href={sel.url} target="_blank" rel="noreferrer"><Icon name="external" size={13} /> {t('rc_source_link')}</a>}
            {onOpenSite && <button onClick={() => onOpenSite(sel)}>{t('rc_watch_here')}</button>}
          </div>
        </div>
      )}

      {d && <p className="muted" style={{ marginTop: 14 }}>{t('nat_sources')}: {d.sources.join(' · ')}</p>}
    </main>
  )
}
