import React from 'react'
import { useLang } from '../i18n.jsx'

// Government-portal style utility strip + tricolour rule, with the classic
// language toggle. Generic by design: no real emblem, prototype notice always on.
export default function GovStrip() {
  const { lang, toggle, t } = useLang()
  return (
    <>
      <div className="govstrip">
        <span>{t('strip_left')}</span>
        <span className="gs-r">
          {t('strip_right')}
          <button className="langbtn" onClick={toggle}>
            {lang === 'en' ? 'हिंदी' : 'English'}
          </button>
        </span>
      </div>
      <div className="tricolor" />
    </>
  )
}
