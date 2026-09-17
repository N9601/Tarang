import React, { useState } from 'react'
import { bandColor, fmt } from '../api.js'
import { useLang } from '../i18n.jsx'

export default function AlertsView({ feed, user, onOpenSite }) {
  const { t } = useLang()
  const [mine, setMine] = useState(false)
  const [showAck, setShowAck] = useState(true)
  const rows = feed.alerts.filter(a =>
    (!mine || (user?.state && a.state === user.state)) && (showAck || !a.ack))

  return (
    <main style={{ maxWidth: 1080 }}>
      <div className="explain" style={{ marginBottom: 14 }}>
        <h3>{t('al_h')}</h3>
        <p>{t('al_p')}</p>
        <div className="live-ctrl">
          <label className="chk"><input type="checkbox" checked={mine} onChange={e => setMine(e.target.checked)} />
            {t('al_mine', user?.state || '')}</label>
          <label className="chk"><input type="checkbox" checked={showAck} onChange={e => setShowAck(e.target.checked)} />
            {t('al_show_ack')}</label>
          <button className="btn-ghost sm" onClick={feed.refresh}>{t('refresh')}</button>
          <span className="muted">{t('al_count', rows.length, feed.unread)}</span>
        </div>
      </div>

      {feed.notes && feed.notes.length > 0 && (
        <section className="panel">
          <div className="panel-h"><h4>{t('nt_h')}</h4><span className="muted">{t('nt_n', feed.notes.filter(n => !n.is_read).length)}</span></div>
          {feed.notes.slice(0, 20).map(n => (
            <div key={n.id} className={'nrow' + (n.is_read ? ' dim' : '')} style={{ '--c': bandColor(n.band || 'RED') }}>
              <span className="pill" style={{ '--c': bandColor(n.band || 'RED') }}>{n.band || 'INFO'}</span>
              <div className="nr-main"><b>{n.title}</b><span className="muted">{n.text}</span></div>
              <div className="nr-nums">
                <span className="muted">{(n.created_at || '').replace('T', ' ').slice(0, 16)}</span>
                {!n.is_read && <button className="lnk" onClick={() => feed.readNote(n.id)}>{t('nt_read')}</button>}
              </div>
            </div>
          ))}
        </section>
      )}
      {rows.length === 0 && <p className="muted">{t('al_none')}</p>}
      {rows.map(a => (
        <div key={a.id} className={'alertcard' + (a.ack ? ' acked' : '')} style={{ '--c': bandColor(a.band) }}>
          <div className="ac-h">
            <span className="pill" style={{ '--c': bandColor(a.band) }}>{a.band}</span>
            <b>{a.name}</b>
            <span className="muted">{a.district}, {a.state} · {a.hazard}</span>
            {a.drill ? <span className="sim">{t('drill_tag')}</span> : null}
            <span className="muted ac-time">{(a.created_at || '').replace('T', ' ').replace('+00:00', ' UTC')}</span>
          </div>
          <p className="ac-text">{a.text}</p>
          <div className="ac-meta">
            <span>{t('nat_tta')}: <b>{a.time_to_act_h === 0 ? t('nat_now') : (a.time_to_act_h == null ? '—' : t('nat_hours', a.time_to_act_h))}</b></span>
            <span>{t('nat_pop')}: <b>{fmt(a.pop || 0)}</b></span>
            <span>{t('nat_score')}: <b>{a.score}</b></span>
            <span className="ac-actions">
              <button className="btn-ghost sm" onClick={() => onOpenSite && onOpenSite(a.site_id)}>{t('al_open')}</button>
              {!a.ack
                ? <button className="btn-primary sm" onClick={() => feed.ack(a.id)}>{t('al_ack')}</button>
                : <span className="muted">{t('al_acked', a.ack_by || '')}</span>}
            </span>
          </div>
        </div>
      ))}
    </main>
  )
}
