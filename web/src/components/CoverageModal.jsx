import React, { useState } from 'react'
import { api } from '../api.js'
import { useLang } from '../i18n.jsx'
import { STATES } from '../states.js'
import Icon from './Icons.jsx'

// Asked once after sign-in: which state and district does this user cover?
// The console never guesses a location; it uses what the user tells it.
export default function CoverageModal({ user, onDone }) {
  const { t } = useLang()
  const [state, setState] = useState(user?.state || '')
  const [district, setDistrict] = useState(user?.district || '')
  const [busy, setBusy] = useState(false)
  const [err, setErr] = useState('')
  const [locMsg, setLocMsg] = useState('')

  async function useLocation() {
    if (!navigator.geolocation) { setLocMsg(t('cv_noloc')); return }
    setLocMsg(t('cv_locating'))
    navigator.geolocation.getCurrentPosition(async (pos) => {
      try {
        const snap = await api.national()
        const { latitude: la, longitude: lo } = pos.coords
        let best = null, bd = 1e9
        for (const s of snap.sites) {
          const d = Math.hypot(s.lat - la, (s.lon - lo) * Math.cos(la * Math.PI / 180))
          if (d < bd) { bd = d; best = s }
        }
        if (best) { setState(best.state); setDistrict(best.district); setLocMsg(t('cv_located', best.name)) }
      } catch { setLocMsg(t('cv_noloc')) }
    }, () => setLocMsg(t('cv_noloc')), { timeout: 8000 })
  }

  async function save(e) {
    e.preventDefault()
    if (!state) { setErr(t('cv_need_state')); return }
    setBusy(true); setErr('')
    try { const d = await api.profile({ state, district }); onDone(d.user) } catch (ex) { setErr(ex.message) }
    setBusy(false)
  }

  return (
    <div className="modal-back">
      <form className="modal" onSubmit={save} role="dialog" aria-modal="true" aria-labelledby="cv-title">
        <div className="modal-h"><Icon name="map" size={18} /><h3 id="cv-title">{t('cv_h')}</h3></div>
        <p className="muted">{t('cv_p')}</p>
        <label htmlFor="cv-state">{t('su_state')}</label>
        <select id="cv-state" value={state} onChange={e => setState(e.target.value)}>
          <option value="">{t('cv_pick')}</option>
          {STATES.map(s => <option key={s} value={s}>{s}</option>)}
        </select>
        <label htmlFor="cv-district">{t('district')}</label>
        <input id="cv-district" value={district} onChange={e => setDistrict(e.target.value)} placeholder={t('cv_district_ph')} />
        <div className="modal-loc">
          <button type="button" className="btn-ghost sm" onClick={useLocation}><Icon name="globe" size={13} /> {t('cv_use_loc')}</button>
          <span className="muted">{locMsg}</span>
        </div>
        {err && <p className="ferr">{err}</p>}
        <div className="modal-a">
          <button type="submit" className="btn-primary" disabled={busy}>{busy ? t('running') : t('cv_save')}</button>
        </div>
        <p className="disclaimer">{t('cv_note')}</p>
      </form>
    </div>
  )
}
