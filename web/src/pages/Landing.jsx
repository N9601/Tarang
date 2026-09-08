import React from 'react'
import { Link } from 'react-router-dom'
import Logo from '../components/Logo.jsx'
import GovStrip from '../components/GovStrip.jsx'
import { useLang } from '../i18n.jsx'

const STATS = [
  ['~5,700', 'st1'],
  ['700+', 'st2'],
  ['160 min', 'st3'],
  ['< 1 s', 'st4'],
]

const FEATURES = [
  ['f0t', 'f0d'],
  ['f1t', 'f1d'],
  ['f2t', 'f2d'],
  ['f3t', 'f3d'],
  ['f4t', 'f4d'],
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
          <span className="tag">{t('l_tag')}</span>
          <Link className="btn-primary sm" to="/login">{t('sign_in')}</Link>
        </div>
      </header>

      <section className="hero">
        <div className="hero-in">
          <span className="eyebrow">{t('eyebrow2')}</span>
          <h1>{t('hero2_h1a')}<br />{t('hero2_h1b')}</h1>
          <p>{t('hero2_p')}<b>{t('hero2_pb')}</b>{t('hero2_pe')}</p>
          <div className="hero-cta">
            <Link className="btn-primary" to="/login">{t('enter_console')}</Link>
            <Link className="btn-ghost" to="/signup">{t('ll_create')}</Link>
            <a className="btn-ghost" href="#how">{t('how_it_works')}</a>
          </div>
        </div>
      </section>

      <section className="statrow">
        {STATS.map(([n, l]) => (
          <div key={l} className="st"><b>{n}</b><span>{t(l)}</span></div>
        ))}
      </section>

      <section className="feat" id="how">
        <h2>{t('what_it_does')}</h2>
        <div className="featlist">
          {FEATURES.map(([ft, d], i) => (
            <div key={ft} className="featrow">
              <span className="fnum">{String(i + 1).padStart(2, '0')}</span>
              <div><h3>{t(ft)}</h3><p>{t(d)}</p></div>
            </div>
          ))}
        </div>
      </section>

      <section className="how">
        <h2>{t('how_it_works')}</h2>
        <ol className="steps">
          <li><b>{t('s1b')}</b> {t('s1')}</li>
          <li><b>{t('s2b')}</b> {t('s2')}</li>
          <li><b>{t('s3b')}</b> {t('s3')}</li>
          <li><b>{t('s4b')}</b> {t('s4')}</li>
          <li><b>{t('s5b')}</b> {t('s5')}</li>
        </ol>
        <p className="note">{t('how_note')}</p>
      </section>

      <section className="cta-band">
        <div>
          <h2>{t('cta_h')}</h2>
          <p>{t('cta_p')}</p>
        </div>
        <Link className="btn-primary" to="/login">{t('sign_in')}</Link>
      </section>

      <footer className="govfoot">
        <div className="gf-cols">
          <div>
            <h4>{t('gfa_h')}</h4>
            <p>{t('gfa_p')}</p>
          </div>
          <div>
            <h4>{t('gfd_h')}</h4>
            <p>{t('gfd_p')}</p>
          </div>
          <div>
            <h4>{t('gfi_h')}</h4>
            <p>{t('gfi_p')}</p>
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
