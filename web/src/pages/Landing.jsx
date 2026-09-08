import React from 'react'
import { Link } from 'react-router-dom'
import Logo from '../components/Logo.jsx'
import GovStrip from '../components/GovStrip.jsx'
import { useLang } from '../i18n.jsx'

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
  const { t } = useLang()
  return (
    <>
    <GovStrip />
    <div className="landing">
      <header className="lnav">
        <div className="brand"><Logo size={30} /><span className="bl"><i>तरंग</i> TARANG</span></div>
        <div className="lnav-r">
          <span className="tag">SIH 2026 · SIH26192 · Team Prahari</span>
          <Link className="btn-primary sm" to="/login">{t('sign_in')}</Link>
        </div>
      </header>

      <section className="hero">
        <div className="hero-in">
          <span className="eyebrow">{t('eyebrow')}</span>
          <h1>{t('hero_h1a')}<br />{t('hero_h1b')}</h1>
          <p>{t('hero_p')}<b>{t('hero_pb')}</b>{t('hero_pe')}</p>
          <div className="hero-cta">
            <Link className="btn-primary" to="/login">{t('enter_console')}</Link>
            <a className="btn-ghost" href="#how">{t('how_it_works')}</a>
          </div>
        </div>
      </section>

      <section className="statrow">
        {STATS.map(([n, l]) => (
          <div key={l} className="st"><b>{n}</b><span>{l}</span></div>
        ))}
      </section>

      <section className="feat" id="how">
        <h2>{t('what_it_does')}</h2>
        <div className="featlist">
          {FEATURES.map(([ft, d], i) => (
            <div key={ft} className="featrow">
              <span className="fnum">{String(i + 1).padStart(2, '0')}</span>
              <div><h3>{ft}</h3><p>{d}</p></div>
            </div>
          ))}
        </div>
      </section>

      <section className="how">
        <h2>{t('how_it_works')}</h2>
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
        <Link className="btn-primary" to="/login">{t('sign_in')}</Link>
      </section>

      <footer className="govfoot">
        <div className="gf-cols">
          <div>
            <h4>About the initiative</h4>
            <p>Tarang (तरंग, "wave") is a flash-flood and landslide early-warning
              system for Himalayan catchments, built for Smart India Hackathon 2026
              (problem statement SIH26192) by Team Prahari.</p>
          </div>
          <div>
            <h4>Data &amp; methods</h4>
            <p>NASA GPM IMERG rainfall · open elevation models · SCS Curve Number ·
              Kirpich · unit hydrograph · valley routing · infinite-slope stability.</p>
          </div>
          <div>
            <h4>Intended integrations</h4>
            <p>NDMA SACHET (CAP alert delivery) · IMD rainfall products ·
              CWC gauge network · state disaster management authorities.</p>
          </div>
        </div>
        <div className="gf-bar">
          <span>© Team Prahari, SIH 2026. Content owned by the team.</span>
          <span>Prototype for evaluation — not an official government system.</span>
        </div>
      </footer>
    </div>
    </>
  )
}
