import React, { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api, bandColor } from '../api.js'
import { useAuth } from '../auth.jsx'
import { useLang } from '../i18n.jsx'
import { useAlerts, askNotificationPermission } from '../useAlerts.js'
import Logo from '../components/Logo.jsx'
import GovStrip from '../components/GovStrip.jsx'
import NationalView from '../components/NationalView.jsx'
import AlertsView from '../components/AlertsView.jsx'
import ForecastView from '../components/ForecastView.jsx'
import HindcastView from '../components/HindcastView.jsx'
import GlofView from '../components/GlofView.jsx'
import LiveView from '../components/LiveView.jsx'
import HistoryView from '../components/HistoryView.jsx'

const TOP = [
  ['national', 'tab_national'],
  ['alerts', 'tab_alerts'],
  ['valley', 'tab_valley'],
]
const VALLEY = [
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
  const [tab, setTab] = useState('national')
  const [vtab, setVtab] = useState('forecast')
  const [site, setSite] = useState(null)
  const [domain, setDomain] = useState(null)
  const [settlements, setSettlements] = useState([])
  const [err, setErr] = useState(null)
  const feed = useAlerts(!!user)

  useEffect(() => {
    askNotificationPermission()
    api.settlements()
      .then(d => { setDomain(d.domain); setSettlements(d.settlements) })
      .catch(e => setErr(String(e)))
  }, [])

  const openSite = (id) => { setSite(id); setTab('national') }

  return (
    <div>
      <GovStrip />
      <header className="top">
        <Logo size={30} />
        <h1 className="bl"><i>तरंग</i> TARANG</h1>
        <span className="sub">{t('sub_console2')}</span>
        <nav className="tabs">
          {TOP.map(([k, label]) => (
            <button key={k} className={tab === k ? 'active' : ''} onClick={() => setTab(k)}>
              {t(label)}{k === 'alerts' && feed.unread > 0 && <span className="badge">{feed.unread}</span>}
            </button>
          ))}
        </nav>
        <div className="userbox">
          <button className="bell" title={t('tab_alerts')} onClick={() => setTab('alerts')}>
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">
              <path d="M6 16V11a6 6 0 1 1 12 0v5l1.5 2h-15L6 16z" /><path d="M10 20a2 2 0 0 0 4 0" />
            </svg>
            {feed.unread > 0 && <span className="badge">{feed.unread}</span>}
          </button>
          <div className="who">
            <b>{user?.name || 'Official'}</b>
            <span>{user?.role}{user?.district ? ' · ' + user.district : ''}{user?.state ? ', ' + user.state : ''}</span>
          </div>
          <button className="signout" onClick={async () => { await logout(); nav('/') }}>{t('sign_out')}</button>
        </div>
      </header>

      {tab === 'valley' && (
        <nav className="subtabs">
          {VALLEY.map(([k, label]) => (
            <button key={k} className={vtab === k ? 'active' : ''} onClick={() => setVtab(k)}>{t(label)}</button>
          ))}
          <span className="muted">{t('valley_note')}</span>
        </nav>
      )}

      {tab === 'national' && <NationalView user={user} selected={site} onSelect={setSite}
        onOpenValley={() => { setTab('valley'); setVtab('forecast') }} />}
      {tab === 'alerts' && <AlertsView feed={feed} user={user} onOpenSite={openSite} />}

      {tab === 'valley' && err && <main><p className="muted">Backend not reachable: {err}</p></main>}
      {tab === 'valley' && !err && !domain && <main><p className="muted">Loading the valley…</p></main>}
      {tab === 'valley' && !err && domain && vtab === 'forecast' && <ForecastView domain={domain} settlements={settlements} />}
      {tab === 'valley' && !err && domain && vtab === 'live' && <LiveView domain={domain} settlements={settlements} />}
      {tab === 'valley' && !err && domain && vtab === 'hindcast' && <HindcastView />}
      {tab === 'valley' && !err && domain && vtab === 'glof' && <GlofView settlements={settlements} />}
      {tab === 'valley' && !err && domain && vtab === 'history' && <HistoryView />}

      <div className="toasts">
        {feed.toasts.map(a => (
          <div key={a.id} className="toast" style={{ '--c': bandColor(a.band) }}>
            <div className="toast-h">
              <span className="pill" style={{ '--c': bandColor(a.band) }}>{a.band}</span>
              <b>{a.name}</b>
              <button className="x" onClick={() => feed.dismiss(a.id)}>×</button>
            </div>
            <p>{a.text}</p>
            <div className="toast-a">
              <button onClick={() => { openSite(a.site_id); feed.dismiss(a.id) }}>{t('al_open')}</button>
              <button onClick={() => feed.ack(a.id)}>{t('al_ack')}</button>
            </div>
          </div>
        ))}
      </div>

      <footer className="foot">
        <span>{t('foot_l')}</span>
        <span className="muted">{t('foot_r')} · {domain?.cn_source} · Team Prahari</span>
      </footer>
    </div>
  )
}
