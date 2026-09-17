import React, { useEffect, useMemo, useState } from 'react'
import { api, bandColor, fmt } from '../api.js'
import { useLang } from '../i18n.jsx'
import Icon from './Icons.jsx'
import { TYPE_COLOR } from './IndiaMap.jsx'

const RANK = { GREEN: 0, YELLOW: 1, ORANGE: 2, RED: 3 }

function Kpi({ icon, label, value, tone, sub }) {
  return (
    <div className={'kpi ' + (tone || '')}>
      <div className="kpi-i"><Icon name={icon} size={18} /></div>
      <div className="kpi-b"><b>{value}</b><span>{label}</span>{sub && <small>{sub}</small>}</div>
    </div>
  )
}

export default function OverviewView({ user, feed, go, onOpenSite }) {
  const { t } = useLang()
  const [snap, setSnap] = useState(null)
  const [rec, setRec] = useState(null)

  useEffect(() => {
    const load = () => {
      api.national().then(setSnap).catch(() => {})
      api.records().then(setRec).catch(() => {})
    }
    load(); const i = setInterval(load, 60000); return () => clearInterval(i)
  }, [])

  const top = useMemo(() => snap ? snap.sites.filter(s => RANK[s.band] >= 1).slice(0, 6) : [], [snap])
  const byState = useMemo(() => {
    if (!snap) return []
    const m = {}
    for (const s of snap.sites) {
      const e = m[s.state] || (m[s.state] = { state: s.state, n: 0, worst: 'GREEN', score: 0, bands: { RED: 0, ORANGE: 0, YELLOW: 0, GREEN: 0 } })
      e.n++; e.bands[s.band]++; e.score = Math.max(e.score, s.score)
      if (RANK[s.band] > RANK[e.worst]) e.worst = s.band
    }
    return Object.values(m).sort((a, b) => RANK[b.worst] - RANK[a.worst] || b.score - a.score).slice(0, 10)
  }, [snap])
  const mine = user?.state && snap ? snap.sites.filter(s => s.state === user.state) : []
  const mineWorst = mine.reduce((w, s) => RANK[s.band] > RANK[w] ? s.band : w, 'GREEN')

  return (
    <main style={{ maxWidth: 1400 }}>
      <div className="ov-hello">
        <div>
          <h3>{t('ov_hello', (user?.name || '').split(' ')[0])}</h3>
          <p className="muted">{t('ov_sub')}</p>
        </div>
        {snap && <span className={'srcchip ' + (snap.status === 'live' ? 'live' : 'cached')}><i />{snap.status === 'live' ? t('nat_live') : t('nat_cached')} · {(snap.updated || '').replace('T', ' ').slice(0, 16)} UTC</span>}
      </div>

      <div className="kpis">
        <Kpi icon="alert" tone="red" label={t('nat_red')} value={snap ? snap.summary.red : '—'} />
        <Kpi icon="alert" tone="orange" label={t('nat_orange')} value={snap ? snap.summary.orange : '—'} />
        <Kpi icon="user" label={t('nat_pop_risk')} value={snap ? fmt(snap.summary.people_at_risk) : '—'} />
        <Kpi icon="bell" tone={feed.unread ? 'red' : ''} label={t('ov_unacked')} value={feed.unread} sub={t('ov_total_alerts', feed.alerts.length)} />
        <Kpi icon="history" label={t('ov_records')} value={rec ? rec.count : '—'} sub={rec ? t('ov_rec_deaths', fmt(rec.deaths)) : ''} />
        <Kpi icon="shield" tone={mineWorst === 'GREEN' ? 'green' : mineWorst.toLowerCase()} label={t('ov_cov', user?.state || '—')} value={mine.length ? mineWorst : (user?.state ? 'GREEN' : '—')} sub={mine.length ? t('ov_my_sites', mine.length) : t('ov_cov_set')} />
      </div>

      <div className="ov-grid">
        <section className="panel">
          <div className="panel-h"><h4><Icon name="map" size={15} /> {t('ov_top')}</h4><button className="lnk" onClick={() => go('national')}>{t('ov_open')} <Icon name="chevron" size={12} /></button></div>
          {top.length === 0 && <p className="muted pad">{t('ov_calm')}</p>}
          {top.map(s => (
            <div key={s.id} className="nrow" style={{ '--c': bandColor(s.band) }} onClick={() => onOpenSite(s.id)}>
              <span className="pill" style={{ '--c': bandColor(s.band) }}>{s.band}</span>
              <div className="nr-main"><b>{s.name}</b><span className="muted">{s.district}, {s.state} · {(s.hazards || []).join(' + ')}</span></div>
              <div className="nr-nums"><span>{s.worst_24h} mm</span><span className={s.time_to_act_h === 0 ? 'urgent' : ''}>{s.time_to_act_h === 0 ? t('nat_now') : (s.time_to_act_h == null ? '—' : t('nat_hours', s.time_to_act_h))}</span></div>
            </div>
          ))}
        </section>

        <section className="panel">
          <div className="panel-h"><h4><Icon name="layers" size={15} /> {t('ov_states')}</h4></div>
          {byState.map(e => (
            <div key={e.state} className="strow">
              <span className="st-name">{e.state}</span>
              <span className="st-bar">
                {['RED', 'ORANGE', 'YELLOW', 'GREEN'].map(b => e.bands[b] > 0 && (
                  <i key={b} style={{ width: (100 * e.bands[b] / e.n) + '%', background: bandColor(b) }} title={`${b}: ${e.bands[b]}`} />
                ))}
              </span>
              <span className="st-n muted">{e.n}</span>
            </div>
          ))}
        </section>

        <section className="panel">
          <div className="panel-h"><h4><Icon name="bell" size={15} /> {t('ov_recent_alerts')}</h4><button className="lnk" onClick={() => go('alerts')}>{t('ov_open')} <Icon name="chevron" size={12} /></button></div>
          {feed.alerts.length === 0 && <p className="muted pad">{t('al_none')}</p>}
          {feed.alerts.slice(0, 5).map(a => (
            <div key={a.id} className={'nrow' + (a.ack ? ' dim' : '')} style={{ '--c': bandColor(a.band) }} onClick={() => onOpenSite(a.site_id)}>
              <span className="pill" style={{ '--c': bandColor(a.band) }}>{a.band}</span>
              <div className="nr-main"><b>{a.name}</b><span className="muted">{a.hazard} · {(a.created_at || '').replace('T', ' ').slice(0, 16)} UTC{a.drill ? ' · ' + t('drill_tag') : ''}</span></div>
              <div className="nr-nums"><span>{a.ack ? <Icon name="check" size={13} /> : ''}</span></div>
            </div>
          ))}
        </section>

        <section className="panel">
          <div className="panel-h"><h4><Icon name="history" size={15} /> {t('ov_recent_records')}</h4><button className="lnk" onClick={() => go('records')}>{t('ov_open')} <Icon name="chevron" size={12} /></button></div>
          {rec && rec.events.slice(0, 6).map(e => (
            <div key={e.id} className="nrow" onClick={() => go('records')}>
              <span className="tdot" style={{ background: TYPE_COLOR[e.type] }} />
              <div className="nr-main"><b>{e.title}</b><span className="muted">{e.date} · {e.state}{e.deaths ? ' · ' + t('n_dead', fmt(e.deaths)) : ''}</span></div>
              <div className="nr-nums"><span className="srcbadge">{e.source}</span></div>
            </div>
          ))}
        </section>
      </div>

      {snap && (
        <section className="panel" style={{ marginTop: 12 }}>
          <div className="panel-h"><h4><Icon name="database" size={15} /> {t('ov_data')}</h4></div>
          <ul className="srclist">
            {snap.sources.map(s => <li key={s}><Icon name="check" size={13} /> {s}</li>)}
            <li><Icon name="clock" size={13} /> {t('ov_refresh_note')}</li>
          </ul>
        </section>
      )}
    </main>
  )
}
