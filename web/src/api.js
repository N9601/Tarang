// Thin fetch helpers. Same-origin; protected routes carry the session token.
const TKEY = 'tarang_token'
export const getToken = () => { try { return localStorage.getItem(TKEY) } catch { return null } }
export const setToken = (t) => {
  try { t ? localStorage.setItem(TKEY, t) : localStorage.removeItem(TKEY) } catch {}
}

function headers(json = true) {
  const h = {}
  if (json) h['Content-Type'] = 'application/json'
  const t = getToken()
  if (t) h['Authorization'] = 'Bearer ' + t
  return h
}

async function handle(r) {
  if (r.status === 401) {
    window.dispatchEvent(new Event('tarang:logout'))
  }
  if (!r.ok) {
    let msg = r.statusText
    try { const j = await r.json(); msg = j.error || msg } catch {}
    throw new Error(msg)
  }
  return r.json()
}

const jget = (path) => fetch(path, { headers: headers(false) }).then(handle)
const jpost = (path, body) => fetch(path, {
  method: 'POST', headers: headers(), body: JSON.stringify(body || {}),
}).then(handle)

export const api = {
  // valley model
  settlements: () => jget('/api/settlements'),
  run: (body) => jpost('/api/run', body),
  glof: (body) => jpost('/api/glof', body),
  hindcast: (body) => jpost('/api/hindcast', body),
  live: () => jget('/api/live'),
  dispatch: (body) => jpost('/api/dispatch', body),
  cap: async (body) => {
    const r = await fetch('/api/cap', { method: 'POST', headers: headers(), body: JSON.stringify(body) })
    if (!r.ok) throw new Error((await r.text()) || r.statusText)
    return r.text()
  },
  // accounts
  signup: (body) => jpost('/api/auth/signup', body),
  login: (body) => jpost('/api/auth/login', body),
  logout: () => jpost('/api/auth/logout'),
  me: () => jget('/api/auth/me'),
  roles: () => jget('/api/auth/roles'),
  // national watch + alerts
  national: () => jget('/api/national'),
  nationalSite: (id) => jget('/api/national/site/' + encodeURIComponent(id)),
  nationalRefresh: () => jpost('/api/national/refresh'),
  drill: (body) => jpost('/api/national/drill', body),
  locate: (q) => jget('/api/national/locate?q=' + encodeURIComponent(q)),
  locateAt: (lat, lon) => jget(`/api/national/locate?lat=${lat}&lon=${lon}`),
  alerts: (after = 0) => jget('/api/alerts?after=' + after),
  ack: (id) => jpost(`/api/alerts/${id}/ack`),
  // disaster records + public landing data
  records: () => jget('/api/national/records'),
  recordsRefresh: () => jpost('/api/national/records/refresh'),
  publicSummary: () => jget('/api/public/summary'),
  // profile, dispatch, directory, notifications, advisories
  profile: (body) => jpost('/api/auth/profile', body),
  dispatchPreview: (body) => jpost('/api/dispatch/preview', body),
  dispatchSend: (body) => jpost('/api/dispatch/send', body),
  dispatchLog: () => jget('/api/dispatch/log'),
  contacts: (state) => jget('/api/contacts' + (state ? '?state=' + encodeURIComponent(state) : '')),
  contactAdd: (body) => jpost('/api/contacts', body),
  contactDelete: (id) => fetch('/api/contacts/' + id, { method: 'DELETE', headers: headers(false) }).then(handle),
  notifications: (after = 0) => jget('/api/notifications?after=' + after),
  notificationRead: (id) => jpost(`/api/notifications/${id}/read`),
  publicAdvisories: () => jget('/api/public/advisories'),
  advisoryWithdraw: (id) => jpost(`/api/advisories/${id}/withdraw`),
}

export const BAND = {
  RED: '#e5484d', ORANGE: '#f5a524', YELLOW: '#e9d54a', GREEN: '#30a46c',
}
export const bandColor = (b) => BAND[b] || BAND.GREEN

// Thousands-separated integer (1234.5 -> "1,235").
export const fmt = (n) => Math.round(n).toLocaleString('en-IN')
