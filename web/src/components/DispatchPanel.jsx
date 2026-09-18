import React, { useEffect, useState } from 'react'
import { api, bandColor, fmt } from '../api.js'
import { useLang } from '../i18n.jsx'
import Icon from './Icons.jsx'

const RESP = [['inapp', 'dp_inapp'], ['email', 'dp_email'], ['sms', 'dp_sms'], ['telegram', 'dp_telegram']]
const PUB = [['advisory', 'dp_advisory'], ['community', 'dp_community'], ['cellbroadcast', 'dp_cb'], ['siren', 'dp_siren']]

function StatusChip({ s }) {
  const st = (s?.status || '').toLowerCase()
  const cls = st.startsWith('sent') || st.startsWith('posted') || st === 'listed' ? 'ok'
    : st.startsWith('simulated') ? 'sim' : st.startsWith('failed') ? 'bad' : 'off'
  return <span className={'stchip ' + cls}>{s?.status}{s?.count ? ` · ${fmt(s.count)}` : ''}</span>
}

// Emergency dispatch: who gets told, through which channels, with a preview
// of the exact messages, and an honest per-channel result afterwards.
export default function DispatchPanel({ target, onClose, onSent }) {
  const { t, lang } = useLang()
  const [pre, setPre] = useState(null)
  const [err, setErr] = useState('')
  const [aud, setAud] = useState({ responders: true, public: true })
  const [ch, setCh] = useState({ inapp: true, email: true, sms: true, telegram: true, advisory: true, community: true, cellbroadcast: true, siren: false })
  const [band, setBand] = useState(target.band)
  const [busy, setBusy] = useState(false)
  const [res, setRes] = useState(null)

  const body = () => (target.id && target.id !== 'adhoc')
    ? { site_id: target.id, band }
    : { site: target, band }

  useEffect(() => {
    api.dispatchPreview(body()).then(setPre).catch(e => setErr(e.message))
  }, [target.id, target.lat, band])

  async function send() {
    setBusy(true); setErr('')
    try {
      const d = await api.dispatchSend({ ...body(),
        audience: Object.keys(aud).filter(k => aud[k]),
        channels: Object.keys(ch).filter(k => ch[k]) })
      setRes(d); onSent && onSent(d)
    } catch (e) { setErr(e.message) }
    setBusy(false)
  }

  useEffect(() => {
    const onKey = (e) => { if (e.key === 'Escape') onClose() }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [onClose])

  const m = pre?.messages
  const r = pre?.responders
  return (
    <div className="modal-back" onClick={onClose}>
      <div className="modal wide" onClick={e => e.stopPropagation()} role="dialog" aria-modal="true" aria-labelledby="dp-title">
        <div className="modal-h">
          <Icon name="send" size={18} />
          <h3 id="dp-title">{t('dp_h')} · {target.name}</h3>
          <span className="pill" style={{ '--c': bandColor(band) }}>{band}</span>
          <button className="x" onClick={onClose} aria-label={t('dp_close')}>×</button>
        </div>
        <p className="muted">{t('dp_p')}</p>
        {err && <p className="ferr">{err}</p>}

        {!res && (
          <div className="dp-grid">
            <div>
              <div className="section-h">{t('dp_target')}</div>
              <div className="dp-target">
                <b>{target.name}</b> <span className="muted">{[target.district, target.state].filter(Boolean).join(', ')}</span>
                <div className="dp-band">
                  {['YELLOW', 'ORANGE', 'RED'].map(b => (
                    <button key={b} className={'lchip' + (band === b ? ' on' : '')} style={band === b ? { background: bandColor(b), borderColor: bandColor(b) } : {}} onClick={() => setBand(b)}>{b}</button>
                  ))}
                </div>
              </div>

              <div className="section-h">{t('dp_aud_resp')}</div>
              <label className="chk big"><input type="checkbox" checked={aud.responders} onChange={e => setAud({ ...aud, responders: e.target.checked })} /> {t('dp_aud_resp_d')}</label>
              <div className="dp-ch">
                {RESP.map(([k, l]) => (
                  <label key={k} className="chk"><input type="checkbox" disabled={!aud.responders} checked={ch[k]} onChange={e => setCh({ ...ch, [k]: e.target.checked })} />
                    {t(l)} <em className={'cs ' + ((pre?.channels?.[k] || '').startsWith('real') ? 'ok' : 'off')}>{(pre?.channels?.[k] || '').split(' (')[0]}</em></label>
                ))}
              </div>

              <div className="section-h">{t('dp_aud_pub')}</div>
              <label className="chk big"><input type="checkbox" checked={aud.public} onChange={e => setAud({ ...aud, public: e.target.checked })} /> {t('dp_aud_pub_d')}</label>
              <div className="dp-ch">
                {PUB.map(([k, l]) => (
                  <label key={k} className="chk"><input type="checkbox" disabled={!aud.public} checked={ch[k]} onChange={e => setCh({ ...ch, [k]: e.target.checked })} />
                    {t(l)} <em className={'cs ' + ((pre?.channels?.[k] || '').startsWith('real') ? 'ok' : (pre?.channels?.[k] || '').startsWith('sim') ? 'sim' : 'off')}>{(pre?.channels?.[k] || '').split(' (')[0]}</em></label>
                ))}
              </div>
            </div>

            <div>
              <div className="section-h">{t('dp_who')}</div>
              {r && (
                <div className="dp-who">
                  <div><b>{t('dp_ndrf')}</b><span>{r.ndrf.length ? r.ndrf.join('; ') : t('dp_ndrf_none')}</span></div>
                  <div><b>{t('dp_users', r.users.length)}</b><span>{r.users.slice(0, 5).map(u => `${u.name} (${u.role.split(' ')[0]}${u.district ? ', ' + u.district : ''})`).join(' · ') || t('dp_users_none')}</span></div>
                  <div><b>{t('dp_team', r.team.length)}</b><span>{r.team.slice(0, 5).map(c => `${c.org || c.role}${c.phone ? ' ' + c.phone : ''}`).join(' · ') || t('dp_team_none')}</span></div>
                  <div><b>{t('dp_roles')}</b><span>{r.district_roles.map(x => `${x.role} (${x.phone_hint})`).join(' · ')}</span></div>
                  <div><b>{t('dp_national')}</b><span>{r.national.map(x => `${x.org} ${x.phone}`).join(' · ')}</span></div>
                </div>
              )}
              <div className="section-h">{t('dp_preview')}</div>
              {m && (
                <div className="dp-msgs">
                  <div className="dp-msg"><small>{t('dp_brief')}</small><p>{m.brief}</p></div>
                  <div className="dp-msg"><small>{t('dp_sms_txt')}</small><p>{m.sms}</p></div>
                  <div className="dp-msg pub"><small>{t('dp_public_txt')}</small>
                    <p><b>{m['headline_' + lang] || m.headline_en}</b></p>
                    <ul>{(m['steps_' + lang] || m.steps_en).map((s, i) => <li key={i}>{s}</li>)}</ul>
                  </div>
                </div>
              )}
            </div>
          </div>
        )}

        {res && (
          <div className="dp-res">
            <div className="section-h">{t('dp_results')}</div>
            <table className="grid">
              <thead><tr><th>{t('dp_channel')}</th><th>{t('dp_status')}</th></tr></thead>
              <tbody>
                {Object.entries(res.results).map(([k, v]) => (
                  <tr key={k}><td>{t('dp_' + (k === 'cellbroadcast' ? 'cb' : k)) || k}</td><td><StatusChip s={v} />{v.ndrf ? <span className="muted"> · {v.ndrf.join('; ')}</span> : null}</td></tr>
                ))}
              </tbody>
            </table>
            <p className="muted" style={{ marginTop: 10 }}>{t('dp_logged', res.id)}</p>
          </div>
        )}

        <div className="modal-a">
          {!res && <button className="btn-primary" onClick={send} disabled={busy || !pre}><Icon name="send" size={14} /> {busy ? t('dp_sending') : t('dp_send')}</button>}
          <button className="btn-ghost" onClick={onClose}>{res ? t('dp_close') : t('dp_cancel')}</button>
        </div>
      </div>
    </div>
  )
}
