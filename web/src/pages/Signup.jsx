import React, { useEffect, useState } from 'react'
import { useNavigate, Link } from 'react-router-dom'
import { useAuth } from '../auth.jsx'
import { api } from '../api.js'
import Logo from '../components/Logo.jsx'
import GovStrip from '../components/GovStrip.jsx'
import { useLang } from '../i18n.jsx'
import { STATES } from '../states.js'

export default function Signup() {
  const { signup } = useAuth()
  const { t } = useLang()
  const nav = useNavigate()
  const [roles, setRoles] = useState([])
  const [f, setF] = useState({ name: '', email: '', password: '', role: '',
    organisation: '', state: 'Uttarakhand', district: '', phone: '' })
  const [err, setErr] = useState('')
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    api.roles().then(d => { setRoles(d.roles); setF(p => ({ ...p, role: d.roles[0] })) }).catch(() => {})
  }, [])

  const set = (k) => (e) => setF(p => ({ ...p, [k]: e.target.value }))

  async function submit(e) {
    e.preventDefault()
    setErr(''); setBusy(true)
    try { await signup(f); nav('/app') } catch (ex) { setErr(ex.message) }
    setBusy(false)
  }

  return (
    <>
    <GovStrip />
    <div className="auth">
      <div className="auth-left">
        <div className="brand"><Logo size={34} /><span className="bl"><i>तरंग</i> TARANG</span></div>
        <h2>{t('su_h1a')}<br />{t('su_h1b')}</h2>
        <p>{t('su_p')}</p>
        <ul className="auth-points">
          <li>{t('su_pt1')}</li>
          <li>{t('su_pt2')}</li>
          <li>{t('su_pt3')}</li>
        </ul>
        <div className="auth-badge">{t('ll_badge')}</div>
      </div>

      <div className="auth-right">
        <form className="auth-card wide" onSubmit={submit}>
          <h3>{t('su_title')}</h3>
          <p className="muted">{t('su_sub')}</p>

          <div className="frow">
            <div><label htmlFor="su-name">{t('su_name')}</label>
              <input id="su-name" autoComplete="name" value={f.name} onChange={set('name')} required placeholder={t('su_name')} /></div>
            <div><label htmlFor="su-phone">{t('su_phone')}</label>
              <input id="su-phone" type="tel" autoComplete="tel" value={f.phone} onChange={set('phone')} placeholder="+91" /></div>
          </div>
          <label htmlFor="su-email">{t('email')}</label>
          <input id="su-email" type="email" autoComplete="email" value={f.email} onChange={set('email')} required placeholder="name@sdma.gov.in" />
          <label htmlFor="su-pw">{t('password')}</label>
          <input id="su-pw" type="password" autoComplete="new-password" value={f.password} onChange={set('password')} required minLength={8}
            placeholder={t('su_pw_hint')} />
          <label htmlFor="su-role">{t('role')}</label>
          <select id="su-role" value={f.role} onChange={set('role')}>
            {roles.map(r => <option key={r} value={r}>{r}</option>)}
          </select>
          <label htmlFor="su-org">{t('su_org')}</label>
          <input id="su-org" autoComplete="organization" value={f.organisation} onChange={set('organisation')} placeholder={t('su_org_ph')} />
          <div className="frow">
            <div><label htmlFor="su-state">{t('su_state')}</label>
              <select id="su-state" value={f.state} onChange={set('state')}>
                {STATES.map(s => <option key={s} value={s}>{s}</option>)}
              </select></div>
            <div><label htmlFor="su-district">{t('district')}</label>
              <input id="su-district" value={f.district} onChange={set('district')} placeholder={t('district')} /></div>
          </div>

          {err && <p className="ferr">{err}</p>}
          <button className="btn-primary full" type="submit" disabled={busy}>
            {busy ? t('su_creating') : t('su_btn')}</button>
          <p className="disclaimer">{t('su_disc')}</p>
          <p className="muted" style={{ marginTop: 12 }}>{t('su_have')} <Link to="/login">{t('sign_in_btn')}</Link></p>
        </form>
        <Link className="back" to="/">{t('back')}</Link>
      </div>
    </div>
    </>
  )
}
