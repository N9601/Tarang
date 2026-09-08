import React, { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import Logo from '../components/Logo.jsx'
import GovStrip from '../components/GovStrip.jsx'
import Icon from '../components/Icons.jsx'
import { api, bandColor } from '../api.js'
import { useLang } from '../i18n.jsx'

// Public advisory board: the one page anyone in a danger area can open on a
// phone. No sign-in. Both languages on every card. Refreshes by itself.
export default function Advisories() {
  const { t, lang, toggle } = useLang()
  const [d, setD] = useState(null)
  useEffect(() => {
    const load = () => api.publicAdvisories().then(setD).catch(() => setD({ advisories: [] }))
    load(); const i = setInterval(load, 30000); return () => clearInterval(i)
  }, [])
  const list = d ? d.advisories : []
  return (
    <>
    <GovStrip />
    <div className="site">
      <header className="lnav sticky"><div className="wrapx">
        <Link className="brand" to="/"><Logo size={30} /><span className="bl"><i>तरंग</i> TARANG</span></Link>
        <div className="lnav-r"><button className="btn-ghost sm" onClick={toggle}>{lang === 'en' ? 'हिंदी' : 'English'}</button><Link className="btn-primary sm" to="/login">{t('sign_in')}</Link></div>
      </div></header>
      <section className="advhero"><div className="wrapx">
        <span className="eyebrow">{t('ad_eyebrow')}</span>
        <h1>{t('ad_h')}</h1>
        <p>{t('ad_p')}</p>
        <div className="helplines">
          {[['112', t('ad_112')], ['1077', t('ad_1077')], ['1070', t('ad_1070')], ['108', t('ad_108')]].map(([n, l]) => (
            <a key={n} href={'tel:' + n}><b>{n}</b><span>{l}</span></a>
          ))}
        </div>
      </div></section>
      <section className="sec"><div className="wrapx advlist">
        {d && list.length === 0 && <div className="advnone"><Icon name="check" size={22} /><h3>{t('ad_none_h')}</h3><p>{t('ad_none_p')}</p></div>}
        {list.map(a => (
          <article key={a.id} className="advcard" style={{ '--c': bandColor(a.band) }}>
            <div className="advcard-h">
              <span className="pill big" style={{ '--c': bandColor(a.band) }}>{a.band}</span>
              <div><h2>{lang === 'hi' ? a.headline_hi : a.headline_en}</h2>
                <span className="muted">{[a.name, a.district, a.state].filter(Boolean).join(', ')} · {t('ad_issued')} {(a.created_at || '').replace('T', ' ').slice(0, 16)} UTC · {a.issued_by}</span></div>
            </div>
            <h4>{t('ad_do')}</h4>
            <ol>{(lang === 'hi' ? a.steps_hi : a.steps_en).map((s, i) => <li key={i}>{s}</li>)}</ol>
            <details><summary>{lang === 'hi' ? 'English' : 'हिंदी'}</summary>
              <p><b>{lang === 'hi' ? a.headline_en : a.headline_hi}</b></p>
              <ol>{(lang === 'hi' ? a.steps_en : a.steps_hi).map((s, i) => <li key={i}>{s}</li>)}</ol>
            </details>
          </article>
        ))}
      </div></section>
      <footer className="govfoot"><div className="gf-bar"><span>{t('gfb1')}</span><span>{t('gfb2')}</span></div></footer>
    </div>
    </>
  )
}
