import React, { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api } from '../api.js'
import { useAuth } from '../auth.jsx'
import { useLang } from '../i18n.jsx'
import Logo from '../components/Logo.jsx'
import GovStrip from '../components/GovStrip.jsx'
import ForecastView from '../components/ForecastView.jsx'
import HindcastView from '../components/HindcastView.jsx'
import GlofView from '../components/GlofView.jsx'
import LiveView from '../components/LiveView.jsx'
import HistoryView from '../components/HistoryView.jsx'

const TABS = [
  ['forecast', 'tab_forecast'],
  ['live', 'tab_live'],
  ['hindcast', 'tab_hindcast'],
  ['glof', 'tab_glof'],
  ['history', 'tab_history'],
]

export default function Dashboard() {
  const { user, logout } = useAuth()
  const { t } = useLang()
  const nav = useNavigate()
  const [tab, setTab] = useState('forecast')
  const [domain, setDomain] = useState(null)
  const [settlements, setSettlements] = useState([])
  const [err, setErr] = useState(null)

  useEffect(() => {
    api.settlements()
      .then(d => { setDomain(d.domain); setSettlements(d.settlements) })
      .catch(e => setErr(String(e)))
  }, [])

  return (
    <div>
      <GovStrip />
      <header className="top">
        <Logo size={30} />
        <h1 className="bl"><i>तरंग</i> TARANG</h1>
        <span className="sub">{t('sub_console')}</span>
        <nav className="tabs">
          {TABS.map(([k, label]) => (
            <button key={k} className={tab === k ? 'active' : ''}
              onClick={() => setTab(k)}>{t(label)}</button>
          ))}
        </nav>
        <div className="userbox">
          <div className="who">
            <b>{user?.name || 'Official'}</b>
            <span>{user?.role} · {user?.district}</span>
          </div>
          <button className="signout" onClick={() => { logout(); nav('/') }}>{t('sign_out')}</button>
        </div>
      </header>

      {err && <main><p className="muted">Backend not reachable: {err}. Start it with
        <code> python3 run.py</code>.</p></main>}
      {!err && !domain && <main><p className="muted">Loading the valley…</p></main>}

      {!err && domain && tab === 'forecast' &&
        <ForecastView domain={domain} settlements={settlements} />}
      {!err && domain && tab === 'live' &&
        <LiveView domain={domain} settlements={settlements} />}
      {!err && domain && tab === 'hindcast' && <HindcastView />}
      {!err && domain && tab === 'glof' && <GlofView settlements={settlements} />}
      {!err && domain && tab === 'history' && <HistoryView />}

      <footer className="foot">
        <span>Physical hydrology model · open data · works on ungauged valleys</span>
        <span className="muted">Data: NASA GPM IMERG · open DEM · curve numbers: {domain?.cn_source} ·
          methods: SCS-CN, Kirpich, unit hydrograph, infinite-slope · Team Prahari</span>
      </footer>
    </div>
  )
}
