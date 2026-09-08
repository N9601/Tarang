import React from 'react'
import { Link } from 'react-router-dom'
import Logo from '../components/Logo.jsx'

const STATS = [
  ['~5,700', 'lives lost, Kedarnath 2013'],
  ['700+', 'lives lost, Trishuli 2026'],
  ['160 min', 'warning Tarang reconstructs for 2013'],
  ['< 1 s', 'per valley-wide forecast'],
]

const FEATURES = [
  ['Rainfall to lead time', 'Turns observed rainfall into per-settlement peak discharge and the minutes until it arrives — routed down the whole valley, not guessed village by village.'],
  ['Reproduces 2013', 'Fed the real Kedarnath rainfall, it raises a RED alert with about 2.5 hours of lead — an honest hindcast against a known disaster.'],
  ['Catches lake bursts', 'A glacial-lake-outburst trigger flags the floods rainfall models miss — the exact blind spot behind the 2026 Trishuli disaster.'],
  ['SACHET-ready alerts', 'Generates standard CAP alert messages, ready for delivery through NDMA SACHET to phones. Deployment is one integration, not a new network.'],
]

export default function Landing() {
  return (
    <div className="landing">
      <header className="lnav">
        <div className="brand"><Logo size={30} /><span>TARANG</span></div>
        <div className="lnav-r">
          <span className="tag">SIH 2026 · SIH26192 · Team Prahari</span>
          <Link className="btn-primary sm" to="/login">Official sign-in</Link>
        </div>
      </header>

      <section className="hero">
        <div className="hero-in">
          <span className="eyebrow">For State &amp; District Disaster Management Authorities</span>
          <h1>Minutes of warning,<br />before the water reaches the village.</h1>
          <p>Himalayan flash floods are a lead-time problem, not a forecasting one.
            The rain is measured; what is missing is turning it into
            <b> how much water is coming to this settlement, and in how many minutes.</b>
            Tarang is that step.</p>
          <div className="hero-cta">
            <Link className="btn-primary" to="/login">Enter the console</Link>
            <a className="btn-ghost" href="#how">How it works</a>
          </div>
        </div>
        <div className="hero-stats">
          {STATS.map(([n, l]) => (
            <div key={l} className="stat"><b>{n}</b><span>{l}</span></div>
          ))}
        </div>
      </section>

      <section className="feat" id="how">
        <h2>What it does</h2>
        <div className="feat-grid">
          {FEATURES.map(([t, d]) => (
            <div key={t} className="feat-card">
              <h3>{t}</h3><p>{d}</p>
            </div>
          ))}
        </div>
      </section>

      <section className="how">
        <h2>How it works</h2>
        <ol className="steps">
          <li><b>Read the mountain.</b> An elevation model becomes flow paths and each settlement's catchment.</li>
          <li><b>Rain to runoff.</b> SCS Curve Number, adjusted for how wet the ground already is.</li>
          <li><b>Runoff to a flood curve.</b> Time of concentration and a unit hydrograph.</li>
          <li><b>Route the valley.</b> Each upstream flood is translated downstream with travel-time delay.</li>
          <li><b>Alert.</b> A severity band, a lead time, and a CAP message ready for SACHET.</li>
        </ol>
        <p className="note">Every step is a published, citable method — no black box.
          Because the model is physical, it works on catchments with no flood record,
          which is almost all of them.</p>
      </section>

      <section className="cta-band">
        <div>
          <h2>Built for the people who issue the warning.</h2>
          <p>A control-room console for disaster officials, ready to pilot with a
            state disaster management authority.</p>
        </div>
        <Link className="btn-primary" to="/login">Official sign-in</Link>
      </section>

      <footer className="lfoot">
        <span>Tarang · Team Prahari · SIH 2026 (SIH26192)</span>
        <span className="muted">Prototype. Not an official government system.
          Production would integrate government SSO and NDMA SACHET.</span>
      </footer>
    </div>
  )
}
