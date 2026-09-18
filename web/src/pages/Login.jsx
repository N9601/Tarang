import React, { useState } from 'react'
import { useNavigate, Link } from 'react-router-dom'
import { useAuth } from '../auth.jsx'
import Logo from '../components/Logo.jsx'
import GovStrip from '../components/GovStrip.jsx'
import { useLang } from '../i18n.jsx'

// Demo credentials, created on first use so evaluators can enter in one click.
const DEMO = { name: 'Duty Officer', email: 'demo@tarang.local', password: 'tarang-demo-2026',
  role: 'District Disaster Management Officer', organisation: 'DDMA Rudraprayag (demo)',
  state: 'Uttarakhand', district: 'Rudraprayag' }

export default function Login() {
  const { login, signup } = useAuth()
  const { t } = useLang()
  const nav = useNavigate()
  const [email, setEmail] = useState('')
  const [pw, setPw] = useState('')
  const [err, setErr] = useState('')
  const [busy, setBusy] = useState(false)

  async function submit(e) {
    e.preventDefault()
    setErr(''); setBusy(true)
    try { await login(email, pw); nav('/app') } catch (ex) { setErr(ex.message) }
    setBusy(false)
  }

  async function demo() {
    setErr(''); setBusy(true)
    try {
      try { await login(DEMO.email, DEMO.password) } catch { await signup(DEMO) }
      nav('/app')
    } catch (ex) { setErr(ex.message) }
    setBusy(false)
  }

  return (
    <>
    <GovStrip />
    <div className="auth">
      <div className="auth-left">
        <div className="brand"><Logo size={34} /><span className="bl"><i>तरंग</i> TARANG</span></div>
        <h2>{t('ll_h1a')}<br />{t('ll_h1b')}</h2>
        <p>{t('ll_p')}</p>
        <ul className="auth-points">
          <li>{t('ll_pt1')}</li>
          <li>{t('ll_pt2')}</li>
          <li>{t('ll_pt3')}</li>
        </ul>
        <div className="auth-badge">{t('ll_badge')}</div>
      </div>

      <div className="auth-right">
        <form className="auth-card" onSubmit={submit}>
          <h3>{t('login_h')}</h3>
          <p className="muted">{t('login_sub')}</p>

          <label htmlFor="login-email">{t('email')}</label>
          <input id="login-email" type="email" autoComplete="email" value={email} placeholder="name@sdma.gov.in" required
            onChange={e => setEmail(e.target.value)} />

          <label htmlFor="login-pw">{t('password')}</label>
          <input id="login-pw" type="password" autoComplete="current-password" value={pw} placeholder="••••••••" required
            onChange={e => setPw(e.target.value)} />

          {err && <p className="ferr">{err}</p>}
          <button className="btn-primary full" type="submit" disabled={busy}>{t('sign_in_btn')}</button>
          <button className="btn-ghost full" type="button" onClick={demo} disabled={busy}>
            {t('demo_btn')}
          </button>

          <p className="muted" style={{ marginTop: 14 }}>{t('ll_new')} <Link to="/signup">{t('ll_create')}</Link></p>
          <p className="disclaimer">{t('ll_disc')}</p>
        </form>
        <Link className="back" to="/">{t('back')}</Link>
      </div>
    </div>
    </>
  )
}
