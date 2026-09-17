import React, { useEffect, useState } from 'react'
import { api, bandColor, fmt } from '../api.js'
import { useLang } from '../i18n.jsx'
import { STATES } from '../states.js'
import Icon from './Icons.jsx'

function Chip({ s }) {
  const st = (s?.status || '').toLowerCase()
  const cls = st.startsWith('sent') || st.startsWith('posted') || st === 'listed' ? 'ok' : st.startsWith('simulated') ? 'sim' : st.startsWith('failed') ? 'bad' : 'off'
  return <span className={'stchip ' + cls}>{s?.status}{s?.count ? ` · ${fmt(s.count)}` : ''}</span>
}

export default function DispatchView({ user, onOpenSite }) {
  const { t, lang } = useLang()
  const [tab, setTab] = useState('log')
  const [log, setLog] = useState(null)
  const [dir, setDir] = useState(null)
  const [adv, setAdv] = useState(null)
  const [f, setF] = useState({ state: user?.state || '', district: user?.district || '', org: '', role: '', name: '', phone: '', email: '', telegram: '', kind: 'control_room', notes: '' })
  const [err, setErr] = useState('')

  const load = () => {
    api.dispatchLog().then(setLog).catch(() => {})
    api.contacts().then(setDir).catch(() => {})
    api.publicAdvisories().then(setAdv).catch(() => {})
  }
  useEffect(() => { load() }, [])

  async function addContact(e) {
    e.preventDefault(); setErr('')
    if (!f.state || !(f.org || f.role)) { setErr(t('dv_need')); return }
    try { await api.contactAdd(f); setF({ ...f, org: '', role: '', name: '', phone: '', email: '', telegram: '', notes: '' }); load() } catch (ex) { setErr(ex.message) }
  }
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value })
  const act = async (fn) => {
    setErr('')
    try { await fn(); load() } catch (ex) { setErr(ex.message) }
  }

  return (
    <main style={{ maxWidth: 1200 }}>
      <div className="nat-head">
        <div><h3>{t('dv_h')}</h3><p className="muted">{t('dv_p')}</p></div>
        <div className="nat-status">
          <div className="segs">
            {[['log', 'dv_tab_log'], ['contacts', 'dv_tab_contacts'], ['advisories', 'dv_tab_adv']].map(([k, l]) => (
              <button key={k} className={tab === k ? 'on' : ''} onClick={() => setTab(k)}>{t(l)}</button>
            ))}
          </div>
        </div>
      </div>

      {log && (
        <div className="chstat">
          {Object.entries(log.channels).map(([k, v]) => (
            <span key={k} className={'stchip ' + (v.startsWith('real') ? 'ok' : v.startsWith('sim') ? 'sim' : 'off')} title={v}>{t('dp_' + (k === 'cellbroadcast' ? 'cb' : k))}: {v.split(' (')[0]}</span>
          ))}
        </div>
      )}

      {tab === 'log' && (
        <section className="panel">
          <div className="panel-h"><h4><Icon name="send" size={15} /> {t('dv_log_h')}</h4><span className="muted">{log ? t('dv_log_n', log.dispatches.length) : ''}</span></div>
          {log && log.dispatches.length === 0 && <p className="muted pad">{t('dv_log_none')}</p>}
          {log && log.dispatches.map(d => (
            <div key={d.id} className="dlog" style={{ '--c': bandColor(d.band) }}>
              <div className="dlog-h">
                <span className="pill" style={{ '--c': bandColor(d.band) }}>{d.band}</span>
                <b>{d.name}</b><span className="muted">{d.district}, {d.state} · {d.hazard} · {d.audience}</span>
                {d.auto ? <span className="sim">{t('auto_tag')}</span> : null}
                <span className="muted ac-time">{(d.created_at || '').replace('T', ' ').replace('+00:00', ' UTC')} · {d.sent_by}</span>
              </div>
              <div className="dlog-ch">
                {Object.entries(d.channels || {}).filter(([k]) => k !== 'directory').map(([k, v]) => (
                  <span key={k}><em>{t('dp_' + (k === 'cellbroadcast' ? 'cb' : k))}</em><Chip s={v} /></span>
                ))}
              </div>
              <p className="dlog-msg">{d.message}</p>
              <div className="alertbar" style={{ marginTop: 6 }}>
                {onOpenSite && d.site_id && d.site_id !== 'adhoc' && <button onClick={() => onOpenSite(d.site_id)}>{t('al_open')}</button>}
              </div>
            </div>
          ))}
        </section>
      )}

      {tab === 'contacts' && dir && (
        <div className="ov-grid">
          <section className="panel">
            <div className="panel-h"><h4><Icon name="user" size={15} /> {t('dv_add_h')}</h4></div>
            <form className="cform" onSubmit={addContact}>
              <div className="frow">
                <div><label>{t('su_state')}</label>
                  <select value={f.state} onChange={set('state')}><option value="">—</option>{STATES.map(s => <option key={s}>{s}</option>)}</select></div>
                <div><label>{t('district')}</label><input value={f.district} onChange={set('district')} placeholder={t('dv_district_ph')} /></div>
              </div>
              <div className="frow">
                <div><label>{t('dv_org')}</label><input value={f.org} onChange={set('org')} placeholder={t('dv_org_ph')} /></div>
                <div><label>{t('dv_kind')}</label>
                  <select value={f.kind} onChange={set('kind')}>{dir.kinds.map(k => <option key={k} value={k}>{t('kind_' + k)}</option>)}</select></div>
              </div>
              <div className="frow">
                <div><label>{t('dv_role')}</label><input value={f.role} onChange={set('role')} placeholder={t('dv_role_ph')} /></div>
                <div><label>{t('su_name')}</label><input value={f.name} onChange={set('name')} /></div>
              </div>
              <div className="frow">
                <div><label>{t('su_phone')}</label><input value={f.phone} onChange={set('phone')} placeholder="+91 …" /></div>
                <div><label>{t('email')}</label><input value={f.email} onChange={set('email')} type="email" /></div>
              </div>
              <div className="frow">
                <div><label>{t('tg_chat')}</label><input value={f.telegram} onChange={set('telegram')} placeholder={t('dv_tg_ph')} /></div>
                <div><label>{t('dv_notes')}</label><input value={f.notes} onChange={set('notes')} /></div>
              </div>
              {err && <p className="ferr">{err}</p>}
              <button className="btn-primary sm" type="submit" style={{ marginTop: 12 }}>{t('dv_add')}</button>
              <p className="disclaimer">{t('dv_add_note')}</p>
            </form>
          </section>

          <section className="panel">
            <div className="panel-h"><h4><Icon name="shield" size={15} /> {t('dv_dir_h')}</h4><span className="muted">{dir.contacts.length}</span></div>
            {dir.contacts.length === 0 && <p className="muted pad">{t('dv_dir_none')}</p>}
            {dir.contacts.map(c => (
              <div key={c.id} className="crow">
                <div><b>{c.org || c.role}</b><span className="muted">{[c.role !== c.org ? c.role : '', c.name, c.district, c.state].filter(Boolean).join(' · ')}</span>
                  <span className="muted">{[c.phone, c.email, c.telegram ? 'tg:' + c.telegram : ''].filter(Boolean).join(' · ')}</span></div>
                <span className="srcbadge">{t('kind_' + c.kind)}</span>
                <button className="iconbtn sm" title={t('dv_remove')} onClick={() => act(() => api.contactDelete(c.id))}><Icon name="x" size={13} /></button>
              </div>
            ))}
            <div className="panel-h" style={{ borderTop: '1px solid var(--line)' }}><h4><Icon name="globe" size={15} /> {t('dv_seed_h')}</h4></div>
            <ul className="srclist">
              {dir.national.map(n => <li key={n.org}><Icon name="check" size={13} /> <b>{n.phone}</b>&nbsp;{n.org} · {n.role}</li>)}
            </ul>
            <div className="pad muted" style={{ paddingTop: 0 }}>
              <b>NDRF:</b> {dir.ndrf.map(b => `${b.bn} (${b.states.join(', ')})`).join(' · ')}
            </div>
          </section>
        </div>
      )}

      {tab === 'advisories' && (
        <section className="panel">
          <div className="panel-h"><h4><Icon name="alert" size={15} /> {t('dv_adv_h')}</h4>
            <a className="lnk" href="/advisories" target="_blank" rel="noreferrer">{t('dv_adv_public')} <Icon name="external" size={12} /></a></div>
          {err && <p className="ferr" style={{ margin: '0 14px 12px' }}>{err}</p>}
          {adv && adv.advisories.length === 0 && <p className="muted pad">{t('dv_adv_none')}</p>}
          {adv && adv.advisories.map(a => (
            <div key={a.id} className="dlog" style={{ '--c': bandColor(a.band) }}>
              <div className="dlog-h">
                <span className="pill" style={{ '--c': bandColor(a.band) }}>{a.band}</span>
                <b>{a['headline_' + lang] || a.headline_en}</b>
                <span className="muted ac-time">{t('dv_until')} {(a.expires_at || '').replace('T', ' ').slice(0, 16)} UTC · {a.issued_by}</span>
              </div>
              <ul className="advsteps">{(a['steps_' + lang] || a.steps_en).map((s, i) => <li key={i}>{s}</li>)}</ul>
              <div className="alertbar" style={{ marginTop: 6 }}>
                <button onClick={() => act(() => api.advisoryWithdraw(a.id))}>{t('dv_withdraw')}</button>
              </div>
            </div>
          ))}
        </section>
      )}
    </main>
  )
}
