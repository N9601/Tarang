import React, { useEffect, useState } from 'react'
import { useLang } from '../i18n.jsx'
import Icon from './Icons.jsx'
import { getPrefs, setPrefs } from '../useAlerts.js'
import { api } from '../api.js'
import { STATES } from '../states.js'

export default function SettingsView({ user, onUpdate, onLogout }) {
  const { t, lang, toggle } = useLang()
  const [p, setP] = useState(getPrefs())
  const [perm, setPerm] = useState(typeof Notification !== 'undefined' ? Notification.permission : 'unsupported')
  const [pf, setPf] = useState({ state: user?.state || '', district: user?.district || '', phone: user?.phone || '', organisation: user?.organisation || '', telegram: user?.telegram || '' })
  const [saved, setSaved] = useState('')
  const setF = (k) => (e) => setPf({ ...pf, [k]: e.target.value })
  async function saveProfile(e) {
    e.preventDefault(); setSaved('')
    try { const d = await api.profile(pf); onUpdate && onUpdate(d.user); setSaved(t('st_saved')) } catch (ex) { setSaved(ex.message) }
  }
  useEffect(() => { setPrefs(p) }, [p])

  const ask = async () => {
    try { const r = await Notification.requestPermission(); setPerm(r) } catch {}
  }
  const test = () => {
    try {
      if (Notification.permission === 'granted') new Notification('Tarang test alert', { body: t('st_test_body') })
    } catch {}
  }

  return (
    <main style={{ maxWidth: 860 }}>
      <div className="nat-head"><div><h3>{t('st_h')}</h3><p className="muted">{t('st_p')}</p></div></div>

      <section className="panel">
        <div className="panel-h"><h4><Icon name="user" size={15} /> {t('st_profile')}</h4></div>
        <div className="prof">
          <div className="avatar">{(user?.name || '?').slice(0, 1).toUpperCase()}</div>
          <form className="cform" style={{ flex: 1, padding: 0 }} onSubmit={saveProfile}>
            <div className="sc-grid" style={{ margin: '0 0 8px' }}>
              <div className="kv"><span>{t('su_name')}</span><b>{user?.name}</b></div>
              <div className="kv"><span>{t('email')}</span><b>{user?.email}</b></div>
              <div className="kv"><span>{t('role')}</span><b>{user?.role}</b></div>
            </div>
            <div className="frow">
              <div><label>{t('su_state')} ({t('st_cov')})</label>
                <select value={pf.state} onChange={setF('state')}><option value="">—</option>{STATES.map(s => <option key={s}>{s}</option>)}</select></div>
              <div><label>{t('district')}</label><input value={pf.district} onChange={setF('district')} /></div>
            </div>
            <div className="frow">
              <div><label>{t('su_org')}</label><input value={pf.organisation} onChange={setF('organisation')} /></div>
              <div><label>{t('su_phone')} ({t('st_for_sms')})</label><input value={pf.phone} onChange={setF('phone')} placeholder="+91 …" /></div>
            </div>
            <label>Telegram chat id ({t('st_for_tg')})</label>
            <input value={pf.telegram} onChange={setF('telegram')} placeholder={t('dv_tg_ph')} />
            <div style={{ display: 'flex', gap: 10, alignItems: 'center', marginTop: 12 }}>
              <button className="btn-primary sm" type="submit">{t('st_save')}</button><span className="muted">{saved}</span>
            </div>
          </form>
        </div>
      </section>

      <section className="panel">
        <div className="panel-h"><h4><Icon name="bell" size={15} /> {t('st_notif')}</h4></div>
        <label className="setrow"><input type="checkbox" checked={p.sound} onChange={e => setP({ ...p, sound: e.target.checked })} />
          <span><b>{t('st_sound')}</b><small>{t('st_sound_d')}</small></span></label>
        <label className="setrow"><input type="checkbox" checked={p.onlyMine} onChange={e => setP({ ...p, onlyMine: e.target.checked })} />
          <span><b>{t('st_mine')}</b><small>{t('st_mine_d', user?.state || '—')}</small></span></label>
        <label className="setrow"><input type="checkbox" checked={p.minBand === 'RED'} onChange={e => setP({ ...p, minBand: e.target.checked ? 'RED' : 'ORANGE' })} />
          <span><b>{t('st_redonly')}</b><small>{t('st_redonly_d')}</small></span></label>
        <div className="setrow static">
          <span><b>{t('st_browser')}</b><small>{t('st_browser_d')} <code>{perm}</code></small></span>
          <span className="setacts">
            {perm === 'default' && <button className="btn-primary sm" onClick={ask}>{t('st_enable')}</button>}
            {perm === 'granted' && <button className="btn-ghost sm" onClick={test}>{t('st_test')}</button>}
          </span>
        </div>
      </section>

      <section className="panel">
        <div className="panel-h"><h4><Icon name="globe" size={15} /> {t('st_lang')}</h4></div>
        <div className="setrow static">
          <span><b>{lang === 'en' ? 'English' : 'हिंदी'}</b><small>{t('st_lang_d')}</small></span>
          <span className="setacts"><button className="btn-ghost sm" onClick={toggle}>{lang === 'en' ? 'हिंदी' : 'English'}</button></span>
        </div>
      </section>

      <section className="panel">
        <div className="panel-h"><h4><Icon name="shield" size={15} /> {t('st_about')}</h4></div>
        <p className="pad muted" style={{ margin: 0 }}>{t('st_about_p')}</p>
        <div className="pad"><button className="btn-ghost sm" onClick={onLogout}><Icon name="logout" size={13} /> {t('sign_out')}</button></div>
      </section>
    </main>
  )
}
