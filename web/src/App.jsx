import React, { useEffect, useState } from 'react'
import { api } from './api.js'
import ForecastView from './components/ForecastView.jsx'
import HindcastView from './components/HindcastView.jsx'
import GlofView from './components/GlofView.jsx'

const TABS = [
  ['forecast', 'Forecast'],
  ['hindcast', '2013 Hindcast'],
  ['glof', 'Lake Burst'],
]

export default function App() {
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
      <header className="top">
        <h1>TARANG</h1>
        <span className="sub">Flash-flood &amp; landslide early warning ·
          Mandakini valley · SIH26192</span>
        <nav className="tabs">
          {TABS.map(([k, label]) => (
            <button key={k} className={tab === k ? 'active' : ''}
              onClick={() => setTab(k)}>{label}</button>
          ))}
        </nav>
      </header>

      {err && <main><p className="muted">Backend not reachable: {err}. Start it with
        <code> python3 app/server.py</code>.</p></main>}

      {!err && !domain && <main><p className="muted">Loading the valley…</p></main>}

      {!err && domain && tab === 'forecast' &&
        <ForecastView domain={domain} settlements={settlements} />}
      {!err && domain && tab === 'hindcast' && <HindcastView />}
      {!err && domain && tab === 'glof' && <GlofView settlements={settlements} />}

      <footer className="foot">
        <span>Physical hydrology model · open data · works on ungauged valleys</span>
        <span className="muted">Data: NASA GPM IMERG · open DEM ·
          methods: SCS-CN, Kirpich, unit hydrograph, infinite-slope · Team Prahari</span>
      </footer>
    </div>
  )
}
