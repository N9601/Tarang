import React, { useState } from 'react'
import { useNavigate, Link } from 'react-router-dom'
import { useAuth } from '../auth.jsx'
import Logo from '../components/Logo.jsx'
import GovStrip from '../components/GovStrip.jsx'
import { useLang } from '../i18n.jsx'

const ROLES = [
  'District Disaster Management Officer',
  'State EOC Operator (SDMA)',
  'Block / Aapda Mitra Coordinator',
]

export default function Login() {
  const { login } = useAuth()
  const { t } = useLang()
  const nav = useNavigate()
  const [email, setEmail] = useState('')
  const [pw, setPw] = useState('')
  const [role, setRole] = useState(ROLES[0])
  const [district, setDistrict] = useState('Rudraprayag')

  function submit(e) {
    e.preventDefault()
    const name = email
      ? email.split('@')[0].replace(/[._]/g, ' ').replace(/\b\w/g, c => c.toUpperCase())
      : 'Duty Officer'
    login({ name, role, district, email })
    nav('/app')
  }

  function demo() {
    login({ name: 'Duty Officer', role: ROLES[0], district: 'Rudraprayag',
      email: 'demo@sdma.gov' })
    nav('/app')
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

          <label>{t('email')}</label>
          <input type="email" value={email} placeholder="name@sdma.gov.in"
            onChange={e => setEmail(e.target.value)} />

          <label>{t('password')}</label>
          <input type="password" value={pw} placeholder="••••••••"
            onChange={e => setPw(e.target.value)} />

          <label>{t('role')}</label>
          <select value={role} onChange={e => setRole(e.target.value)}>
            {ROLES.map(r => <option key={r} value={r}>{r}</option>)}
          </select>

          <label>{t('district')}</label>
          <input value={district} onChange={e => setDistrict(e.target.value)} />

          <button className="btn-primary full" type="submit">{t('sign_in_btn')}</button>
          <button className="btn-ghost full" type="button" onClick={demo}>
            {t('demo_btn')}
          </button>

          <p className="disclaimer">Prototype login — no real credentials are stored
            or verified. Not an official government system.</p>
        </form>
        <Link className="back" to="/">{t('back')}</Link>
      </div>
    </div>
    </>
  )
}
