// Lightweight bilingual layer (English / Hindi), the way government portals do
// it: a toggle in the top strip, choice remembered. t(key) falls back to
// English for anything untranslated, so partial coverage never breaks the UI.
import { createContext, useContext, useState } from 'react'

const STR = {
  en: {
    strip_left: 'An early-warning initiative for State & District Disaster Management Authorities',
    strip_right: 'Prototype · SIH 2026 · Team Prahari',
    sub_console: 'Flash-flood & landslide early warning · Mandakini valley',
    sign_in: 'Official sign-in', sign_out: 'Sign out',
    enter_console: 'Enter the console', how_it_works: 'How it works',
    eyebrow: 'For State & District Disaster Management Authorities',
    hero_h1a: 'Minutes of warning,', hero_h1b: 'before the water reaches the village.',
    hero_p: 'Himalayan flash floods are a lead-time problem, not a forecasting one. The rain is measured; what is missing is turning it into',
    hero_pb: ' how much water is coming to this settlement, and in how many minutes.',
    hero_pe: ' Tarang is that step.',
    what_it_does: 'What it does',
    tab_forecast: 'Forecast', tab_live: 'Live Monitor', tab_hindcast: '2013 Hindcast',
    tab_glof: 'Lake Burst', tab_history: 'History',
    quick: 'Quick scenarios', custom: 'Custom storm',
    rain_at: 'Rain at centre', over: 'Over', centred: 'Storm centred on',
    soil: 'Soil already wet', run: 'Run forecast', running: 'Running…',
    valley_head: 'valley head (default)',
    set_storm: 'Set a storm and run the forecast.',
    no_flood: 'No significant flooding across the valley.',
    alert_line: (w, n) => `${w} alert. ${n} settlement${n !== 1 ? 's' : ''} at risk.`,
    s_red: 'settlements RED', s_pop: 'people at risk',
    s_lead: 'longest lead time', s_peak: 'peak discharge',
    peak: 'Peak discharge', lead: 'Lead time', catchment: 'Catchment',
    unstable: 'Unstable slope',
    play_wave: '▶ Play wave', terrain: 'Terrain', satellite: 'Satellite',
    show_cap: 'Show alert message (CAP)', hide_cap: 'Hide alert message',
    copy: 'Copy', copied: '✓ Copied',
    dispatch_btn: 'Dispatch alert to residents',
    sitrep: '⭳ Situation report (PDF)', preparing: 'Preparing…',
    cap_note: 'CAP for SACHET · SMS/cell-broadcast dispatch · SITREP',
    email: 'Official email', password: 'Password', role: 'Role', district: 'District',
    sign_in_btn: 'Sign in', demo_btn: 'Continue with demo access',
    login_h: 'Official sign-in', login_sub: 'Use your department email and password.',
    back: '← Back to overview',
    start_sim: '▶ Start simulation', pause: 'Pause', reset: 'Reset',
    live_h: 'Live monitoring — real-time field telemetry',
    alert_timeline: 'Alert timeline', no_alerts: 'No alerts yet.',
    rain_gauges: 'Rain gauges', stage_sensors: 'River-stage sensors',
    history_h: 'Event history & audit trail', refresh: 'Refresh',
    hindcast_h: '2013 Kedarnath hindcast — the strongest test',
    run_hindcast: 'Run the 2013 hindcast',
    glof_h: 'Glacial-lake-burst trigger — catching what rainfall misses',
    run_glof: 'Trigger the lake burst', burst_src: 'Burst source',
    evac_btn: 'Evacuation routes', extent_btn: 'Flood extent',
    evac: 'Evacuation', feasible: 'FEASIBLE', tight: 'TIGHT',
    not_feasible: 'NOT FEASIBLE', safe_zone: 'safe zone',
  },
  hi: {
    strip_left: 'राज्य एवं जिला आपदा प्रबंधन प्राधिकरणों हेतु पूर्व-चेतावनी पहल',
    strip_right: 'प्रोटोटाइप · SIH 2026 · टीम प्रहरी',
    sub_console: 'आकस्मिक बाढ़ एवं भूस्खलन पूर्व चेतावनी · मंदाकिनी घाटी',
    sign_in: 'आधिकारिक साइन-इन', sign_out: 'साइन आउट',
    enter_console: 'कंसोल खोलें', how_it_works: 'यह कैसे काम करता है',
    eyebrow: 'राज्य एवं जिला आपदा प्रबंधन प्राधिकरणों के लिए',
    hero_h1a: 'चेतावनी के कुछ मिनट,', hero_h1b: 'पानी के गाँव पहुँचने से पहले।',
    hero_p: 'हिमालयी आकस्मिक बाढ़ पूर्वानुमान की नहीं, चेतावनी-समय की समस्या है। वर्षा मापी जाती है; कमी इस बात की है कि उसे बदला जाए —',
    hero_pb: ' इस बस्ती तक कितना पानी आ रहा है, और कितने मिनट में।',
    hero_pe: ' तरंग वही कड़ी है।',
    what_it_does: 'यह क्या करता है',
    tab_forecast: 'पूर्वानुमान', tab_live: 'लाइव निगरानी', tab_hindcast: '2013 पुनरावलोकन',
    tab_glof: 'झील विस्फोट', tab_history: 'इतिहास',
    quick: 'त्वरित परिदृश्य', custom: 'अनुकूलित तूफ़ान',
    rain_at: 'केंद्र पर वर्षा', over: 'अवधि', centred: 'तूफ़ान का केंद्र',
    soil: 'मिट्टी की नमी', run: 'पूर्वानुमान चलाएँ', running: 'चल रहा है…',
    valley_head: 'घाटी शीर्ष (डिफ़ॉल्ट)',
    set_storm: 'तूफ़ान चुनें और पूर्वानुमान चलाएँ।',
    no_flood: 'घाटी में कोई गंभीर बाढ़ नहीं।',
    alert_line: (w, n) => `${w} अलर्ट। ${n} बस्तियाँ जोखिम में।`,
    s_red: 'बस्तियाँ RED', s_pop: 'जोखिम में लोग',
    s_lead: 'अधिकतम चेतावनी समय', s_peak: 'अधिकतम प्रवाह',
    peak: 'अधिकतम प्रवाह', lead: 'चेतावनी समय', catchment: 'जलग्रहण क्षेत्र',
    unstable: 'अस्थिर ढलान',
    play_wave: '▶ लहर चलाएँ', terrain: 'भू-आकृति', satellite: 'उपग्रह',
    show_cap: 'अलर्ट संदेश देखें (CAP)', hide_cap: 'अलर्ट संदेश छिपाएँ',
    copy: 'कॉपी', copied: '✓ कॉपी हुआ',
    dispatch_btn: 'निवासियों को अलर्ट भेजें',
    sitrep: '⭳ स्थिति रिपोर्ट (PDF)', preparing: 'तैयार हो रही है…',
    cap_note: 'SACHET हेतु CAP · SMS/सेल-ब्रॉडकास्ट · स्थिति रिपोर्ट',
    email: 'आधिकारिक ईमेल', password: 'पासवर्ड', role: 'भूमिका', district: 'जिला',
    sign_in_btn: 'साइन इन करें', demo_btn: 'डेमो एक्सेस से जारी रखें',
    login_h: 'आधिकारिक साइन-इन', login_sub: 'अपना विभागीय ईमेल और पासवर्ड उपयोग करें।',
    back: '← मुख्य पृष्ठ पर लौटें',
    start_sim: '▶ सिमुलेशन शुरू करें', pause: 'रोकें', reset: 'रीसेट',
    live_h: 'लाइव निगरानी — वास्तविक-समय फ़ील्ड टेलीमेट्री',
    alert_timeline: 'अलर्ट समय-रेखा', no_alerts: 'अभी कोई अलर्ट नहीं।',
    rain_gauges: 'वर्षा मापी', stage_sensors: 'नदी जल-स्तर सेंसर',
    history_h: 'घटना इतिहास एवं ऑडिट अभिलेख', refresh: 'रीफ़्रेश',
    hindcast_h: '2013 केदारनाथ पुनरावलोकन — सबसे कठोर परीक्षण',
    run_hindcast: '2013 पुनरावलोकन चलाएँ',
    glof_h: 'हिमनद-झील विस्फोट ट्रिगर — जो वर्षा मॉडल से छूट जाता है',
    run_glof: 'झील विस्फोट ट्रिगर करें', burst_src: 'विस्फोट स्रोत',
    evac_btn: 'निकासी मार्ग', extent_btn: 'बाढ़ विस्तार',
    evac: 'निकासी', feasible: 'संभव', tight: 'सीमित समय',
    not_feasible: 'संभव नहीं', safe_zone: 'सुरक्षित क्षेत्र',
  },
}

const Ctx = createContext(null)

export function LangProvider({ children }) {
  const [lang, setLang] = useState(() => {
    try { return localStorage.getItem('tarang_lang') || 'en' } catch { return 'en' }
  })
  const toggle = () => {
    const next = lang === 'en' ? 'hi' : 'en'
    try { localStorage.setItem('tarang_lang', next) } catch {}
    setLang(next)
  }
  const t = (key, ...args) => {
    const v = (STR[lang] && STR[lang][key]) ?? STR.en[key] ?? key
    return typeof v === 'function' ? v(...args) : v
  }
  return <Ctx.Provider value={{ lang, toggle, t }}>{children}</Ctx.Provider>
}

export const useLang = () => useContext(Ctx)
