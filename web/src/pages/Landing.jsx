import React, { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import Logo from '../components/Logo.jsx'
import Icon from '../components/Icons.jsx'
import GovStrip from '../components/GovStrip.jsx'
import { api, fmt } from '../api.js'
import { useLang } from '../i18n.jsx'

const FEATURES = [
  ['map', 'f0t', 'f0d'],
  ['bell', 'lf_alert_t', 'lf_alert_d'],
  ['history', 'lf_rec_t', 'lf_rec_d'],
  ['wave', 'f1t', 'f1d'],
  ['mountain', 'f3t', 'f3d'],
  ['send', 'f4t', 'f4d'],
]
const STEPS = [['s1b', 's1'], ['s2b', 's2'], ['s3b', 's3'], ['s4b', 's4'], ['s5b', 's5']]
const FAQ = [['q1', 'a1'], ['q2', 'a2'], ['q3', 'a3'], ['q4', 'a4']]
const TYPE_COLOR = { flood: '#2f6fb5', flash_flood: '#0f8f8a', cloudburst: '#6b4bb8', landslide: '#a35a1f', glof: '#c62f34' }

export default function Landing() {
  const { t, lang, toggle, nextLabel, langName } = useLang()
  const [pub, setPub] = useState(null)
  const [faq, setFaq] = useState(0)
  const [adv, setAdv] = useState([])
  useEffect(() => {
    api.publicSummary().then(setPub).catch(() => {})
    api.publicAdvisories().then(d => setAdv(d.advisories || [])).catch(() => {})
  }, [])

  return (
    <>
    <GovStrip />
    <div className="site">
      <header className="lnav sticky">
        <div className="wrapx">
          <Link className="brand" to="/"><Logo size={30} /><span className="bl"><i>तरंग</i> TARANG</span></Link>
          <nav className="lmenu">
            <a href="#live">{t('ld_nav_live')}</a>
            <a href="#features">{t('ld_nav_features')}</a>
            <a href="#records">{t('ld_nav_records')}</a>
            <a href="#how">{t('how_it_works')}</a>
            <a href="#data">{t('ld_nav_data')}</a>
            <a href="#faq">{t('ld_nav_faq')}</a>
            <Link to="/advisories" className="navadv">{t('ad_nav')}</Link>
          </nav>
          <div className="lnav-r">
            <Link className="btn-ghost sm" to="/signup">{t('ll_create')}</Link>
            <Link className="btn-primary sm" to="/login">{t('sign_in')}</Link>
          </div>
        </div>
      </header>

      {adv.length > 0 && (
        <Link to="/advisories" className="advstrip">
          <span className="pill" style={{ '--c': '#c62f34' }}>{t('ad_live', adv.length)}</span>
          <span>{adv[0]['headline_' + lang] || adv[0].headline_en}</span>
          <Icon name="chevron" size={14} />
        </Link>
      )}
      <section className="hero2">
        <div className="wrapx hero-in2">
          <div>
            <span className="eyebrow">{t('eyebrow2')}</span>
            <h1>{t('hero2_h1a')}<br />{t('hero2_h1b')}</h1>
            <p>{t('hero2_p')}<b>{t('hero2_pb')}</b>{t('hero2_pe')}</p>
            <div className="hero-cta">
              <Link className="btn-primary" to="/login">{t('enter_console')}</Link>
              <Link className="btn-ghost" to="/signup">{t('ll_create')}</Link>
            </div>
            <div className="trust">
              <span><Icon name="check" size={13} /> {t('ld_trust1')}</span>
              <span><Icon name="check" size={13} /> {t('ld_trust2')}</span>
              <span><Icon name="check" size={13} /> {t('ld_trust3')}</span>
            </div>
          </div>
          <div className="livecard" id="live">
            <div className="lc-h">
              <span className={'srcchip ' + (pub?.status === 'live' ? 'live' : 'cached')}><i />{pub?.status === 'live' ? t('nat_live') : t('nat_cached')}</span>
              <span className="muted">{pub?.updated ? pub.updated.replace('T', ' ').slice(0, 16) + ' UTC' : t('ld_connecting')}</span>
            </div>
            <div className="lc-grid">
              <div><b style={{ color: 'var(--red)' }}>{pub ? pub.summary.red : '—'}</b><span>{t('nat_red')}</span></div>
              <div><b style={{ color: 'var(--orange)' }}>{pub ? pub.summary.orange : '—'}</b><span>{t('nat_orange')}</span></div>
              <div><b>{pub ? fmt(pub.summary.people_at_risk) : '—'}</b><span>{t('nat_pop_risk')}</span></div>
              <div><b>{pub ? pub.summary.sites : '—'}</b><span>{t('nat_sites')}</span></div>
            </div>
            <div className="lc-f">
              <span>{t('ld_lc_note')}</span>
              <Link to="/login">{t('ld_lc_open')} <Icon name="chevron" size={12} /></Link>
            </div>
          </div>
        </div>
      </section>

      <section className="statband">
        <div className="wrapx statrow2">
          <div><b>{pub ? pub.records.count : '—'}</b><span>{t('ld_st_rec')}</span></div>
          <div><b>{pub ? fmt(pub.records.deaths) : '—'}</b><span>{t('ld_st_deaths')}</span></div>
          <div><b>125</b><span>{t('nat_sites')}</span></div>
          <div><b>160 min</b><span>{t('st3')}</span></div>
          <div><b>&lt; 1 s</b><span>{t('st4')}</span></div>
        </div>
      </section>

      <section className="sec" id="features">
        <div className="wrapx">
          <h2>{t('what_it_does')}</h2>
          <p className="lead">{t('ld_feat_lead')}</p>
          <div className="fgrid">
            {FEATURES.map(([ic, ft, fd]) => (
              <div key={ft} className="fcard">
                <div className="fico"><Icon name={ic} size={20} /></div>
                <h3>{t(ft)}</h3><p>{t(fd)}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section className="sec alt" id="records">
        <div className="wrapx rec2">
          <div>
            <h2>{t('ld_rec_h')}</h2>
            <p className="lead">{t('ld_rec_p')}</p>
            <Link className="btn-ghost" to="/login">{t('ld_rec_btn')}</Link>
          </div>
          <div className="timeline">
            {(pub?.records.recent || []).map(e => (
              <div key={e.id} className="tl">
                <i style={{ background: TYPE_COLOR[e.type] || '#555' }} />
                <div><b>{e.title}</b><span className="muted">{e.date} · {e.state}{e.deaths ? ' · ' + t('n_dead', fmt(e.deaths)) : ''} · {e.source}</span></div>
              </div>
            ))}
            {!pub && <p className="muted">{t('ld_connecting')}</p>}
          </div>
        </div>
      </section>

      <section className="sec" id="how">
        <div className="wrapx how2">
          <div>
            <h2>{t('how_it_works')}</h2>
            <p className="lead">{t('ld_how_lead')}</p>
          </div>
          <ol className="steps2">
            {STEPS.map(([b, d], i) => (
              <li key={b}><span className="n">{String(i + 1).padStart(2, '0')}</span><div><b>{t(b)}</b><p>{t(d)}</p></div></li>
            ))}
          </ol>
        </div>
      </section>

      <section className="sec alt" id="data">
        <div className="wrapx">
          <h2>{t('ld_data_h')}</h2>
          <div className="dgrid">
            {[['rain', 'ld_d1t', 'ld_d1d'], ['globe', 'ld_d2t', 'ld_d2d'], ['history', 'ld_d3t', 'ld_d3d'], ['mountain', 'ld_d4t', 'ld_d4d'], ['layers', 'ld_d5t', 'ld_d5d'], ['send', 'ld_d6t', 'ld_d6d']].map(([ic, a, b]) => (
              <div key={a} className="dcard"><Icon name={ic} size={18} /><div><b>{t(a)}</b><span>{t(b)}</span></div></div>
            ))}
          </div>
        </div>
      </section>

      <section className="sec" id="faq">
        <div className="wrapx faqwrap">
          <h2>{t('ld_nav_faq')}</h2>
          <div className="faq">
            {FAQ.map(([q, a], i) => (
              <div key={q} className={'faqi' + (faq === i ? ' open' : '')}>
                <button onClick={() => setFaq(faq === i ? -1 : i)} aria-expanded={faq === i}><span>{t('ld_' + q)}</span><Icon name="chevron" size={14} /></button>
                {faq === i && <p>{t('ld_' + a)}</p>}
              </div>
            ))}
          </div>
        </div>
      </section>

      <section className="cta-band wrapx">
        <div>
          <h2>{t('cta_h')}</h2>
          <p>{t('cta_p')}</p>
        </div>
        <Link className="btn-primary" to="/signup">{t('ll_create')}</Link>
      </section>

      <footer className="govfoot">
        <div className="gf-cols">
          <div><h4>{t('gfa_h')}</h4><p>{t('gfa_p')}</p></div>
          <div><h4>{t('gfd_h')}</h4><p>{t('ld_foot_data')}</p></div>
          <div><h4>{t('gfi_h')}</h4><p>{t('gfi_p')}</p></div>
          <div>
            <h4>{t('ld_foot_links')}</h4>
            <p><Link to="/login">{t('sign_in')}</Link> · <Link to="/signup">{t('ll_create')}</Link> · <a href="https://github.com/N9601/Tarang" target="_blank" rel="noreferrer">GitHub</a> · <button className="lnk light" onClick={toggle}>{nextLabel}</button></p>
          </div>
        </div>
        <div className="gf-bar">
          <span>{t('gfb1')}</span>
          <span>{t('gfb2')}</span>
        </div>
      </footer>
    </div>
    </>
  )
}
