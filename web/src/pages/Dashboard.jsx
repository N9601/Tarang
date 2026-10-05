import React, { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api, bandColor } from '../api.js'
import { useAuth } from '../auth.jsx'
import { useLang } from '../i18n.jsx'
import { useAlerts, askNotificationPermission } from '../useAlerts.js'
import Logo from '../components/Logo.jsx'
import Icon from '../components/Icons.jsx'
import OverviewView from '../components/OverviewView.jsx'
import NationalView from '../components/NationalView.jsx'
import AlertsView from '../components/AlertsView.jsx'
import RecordsView from '../components/RecordsView.jsx'
import SettingsView from '../components/SettingsView.jsx'
import DispatchView from '../components/DispatchView.jsx'
import CoverageModal from '../components/CoverageModal.jsx'
import ForecastView from '../components/ForecastView.jsx'
import HindcastView from '../components/HindcastView.jsx'
import GlofView from '../components/GlofView.jsx'
import LiveView from '../components/LiveView.jsx'
import HistoryView from '../components/HistoryView.jsx'

const NAV = [
  ['overview', 'nav_overview', 'home'],
  ['national', 'nav_national', 'map'],
  ['alerts', 'nav_alerts', 'bell'],
  ['records', 'nav_records', 'history'],
  ['dispatch', 'nav_dispatch', 'send'],
  ['valley', 'nav_valley', 'wave'],
  ['settings', 'nav_settings', 'settings'],
]
const VALLEY = [
  ['forecast', 'tab_forecast'],
  ['live', 'tab_live'],
  ['hindcast', 'tab_hindcast'],
  ['glof', 'tab_glof'],
  ['history', 'tab_history'],
]

export default function Dashboard() {
  const { user, logout, updateUser } = useAuth()
  const { t, lang, toggle, nextLabel, langName } = useLang()
  const nav = useNavigate()
  const [tab, setTab] = useState(() => { try { return localStorage.getItem('tarang_tab') || 'overview' } catch { return 'overview' } })
  const [vtab, setVtab] = useState('forecast')
  const [site, setSite] = useState(null)
  const [place, setPlace] = useState(null)        // a records-page spot to assess
  const [domain, setDomain] = useState(null)
  const [settlements, setSettlements] = useState([])
  const [err, setErr] = useState(null)
  const [open, setOpen] = useState(false)
  const [status, setStatus] = useState(null)
  const feed = useAlerts(!!user, user)

  useEffect(() => {
    askNotificationPermission()
    api.settlements()
      .then(d => { setDomain(d.domain); setSettlements(d.settlements) })
      .catch(e => setErr(String(e)))
    const s = () => api.publicSummary().then(setStatus).catch(() => {})
    s(); const i = setInterval(s, 60000); return () => clearInterval(i)
  }, [])
  useEffect(() => { try { localStorage.setItem('tarang_tab', tab) } catch {} }, [tab])

  const go = (k) => { setTab(k); setOpen(false); setPlace(null); window.scrollTo(0, 0) }
  const openSite = (id) => { setSite(id); go('national') }
  // handed down as a prop: a window event fired here would arrive before the
  // national view has mounted and subscribed, and be lost
  const openRecordPlace = (rec) => { setSite(null); go('national'); setPlace({ lat: rec.lat, lon: rec.lon, name: rec.title }) }
  const title = t(NAV.find(n => n[0] === tab)?.[1] || 'nav_overview')

  return (
    <div className={'shell' + (open ? ' open' : '')}>
      <aside className="side">
        <div className="side-brand" onClick={() => go('overview')}>
          <Logo size={30} /><span className="bl"><i>तरंग</i> TARANG</span>
        </div>
        <nav className="side-nav">
          {NAV.map(([k, label, icon]) => (
            <button key={k} className={tab === k ? 'active' : ''} onClick={() => go(k)}>
              <Icon name={icon} size={17} /><span>{t(label)}</span>
              {k === 'alerts' && feed.unread > 0 && <em className="badge">{feed.unread}</em>}
            </button>
          ))}
        </nav>
        <div className="side-foot">
          <div className={'srcchip ' + (status?.status === 'live' ? 'live' : 'cached')}>
            <i />{status?.status === 'live' ? t('nat_live') : t('nat_cached')}
          </div>
          <small className="muted">{t('side_note')}</small>
        </div>
      </aside>

      <div className="main-col">
        <header className="topbar">
          <button className="iconbtn menu" onClick={() => setOpen(!open)} aria-label="menu" aria-expanded={open}><Icon name="menu" /></button>
          <h2>{title}</h2>
          {status && <span className="topstat muted">
            <b style={{ color: 'var(--red)' }}>{status.summary.red}</b> RED · <b style={{ color: 'var(--orange)' }}>{status.summary.orange}</b> ORANGE · {status.summary.sites} {t('nat_sites')}
          </span>}
          <div className="top-r">
            <button className="langbtn dark" onClick={toggle}>{nextLabel}</button>
            <button className="iconbtn" title={t('nav_alerts')} onClick={() => go('alerts')}>
              <Icon name="bell" />{feed.unread > 0 && <em className="badge">{feed.unread}</em>}
            </button>
            <div className="who" onClick={() => go('settings')}>
              <div className="avatar sm">{(user?.name || '?').slice(0, 1).toUpperCase()}</div>
              <div><b>{user?.name || 'Official'}</b><span>{user?.role}</span></div>
            </div>
            <button className="iconbtn" title={t('sign_out')} onClick={async () => { await logout(); nav('/') }}><Icon name="logout" /></button>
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

        {tab === 'overview' && <OverviewView user={user} feed={feed} go={go} onOpenSite={openSite} />}
        {tab === 'national' && <NationalView user={user} selected={site} onSelect={setSite} place={place}
          onOpenValley={() => { go('valley'); setVtab('forecast') }} />}
        {tab === 'alerts' && <AlertsView feed={feed} user={user} onOpenSite={openSite} />}
        {tab === 'records' && <RecordsView onOpenSite={openRecordPlace} />}
        {tab === 'dispatch' && <DispatchView user={user} onOpenSite={openSite} />}
        {tab === 'settings' && <SettingsView user={user} onUpdate={updateUser} onLogout={async () => { await logout(); nav('/') }} />}

        {tab === 'valley' && err && <main><p className="muted">{t('be_down')} {err}</p></main>}
        {tab === 'valley' && !err && !domain && <main><p className="muted">{t('valley_loading')}</p></main>}
        {tab === 'valley' && !err && domain && vtab === 'forecast' && <ForecastView domain={domain} settlements={settlements} />}
        {tab === 'valley' && !err && domain && vtab === 'live' && <LiveView domain={domain} settlements={settlements} />}
        {tab === 'valley' && !err && domain && vtab === 'hindcast' && <HindcastView />}
        {tab === 'valley' && !err && domain && vtab === 'glof' && <GlofView settlements={settlements} />}
        {tab === 'valley' && !err && domain && vtab === 'history' && <HistoryView />}

        <footer className="foot">
          <span>{t('foot_l')}</span>
          <span className="muted">{t('gfb2')} · Team Prahari</span>
        </footer>
      </div>

      {user && !user.coverage_set && <CoverageModal user={user} onDone={(u) => updateUser(u)} />}

      <div className="toasts" role="status" aria-live="polite">
        {feed.toasts.map(a => (
          <div key={a.id} className={'toast' + (a.note ? ' note' : '')} style={{ '--c': bandColor(a.band) }}>
            <div className="toast-h">
              <span className="pill" style={{ '--c': bandColor(a.band) }}>{a.note ? t('nt_dispatch') : a.band}</span>
              <b>{a.name}</b>
              <button className="x" onClick={() => feed.dismiss(a.id)} aria-label={t('dp_close')}>×</button>
            </div>
            <p>{a.text}</p>
            <div className="toast-a">
              {a.site_id && a.site_id !== 'adhoc' && <button onClick={() => { openSite(a.site_id); feed.dismiss(a.id) }}>{t('al_open')}</button>}
              {a.note ? <button onClick={() => feed.readNote(a.nid)}>{t('nt_read')}</button>
                      : <button onClick={() => feed.ack(a.id)}>{t('al_ack')}</button>}
            </div>
          </div>
        ))}
      </div>
      {open && <div className="scrim" onClick={() => setOpen(false)} />}
    </div>
  )
}
