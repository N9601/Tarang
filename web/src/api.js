// Thin fetch helpers. Same-origin in production (Vercel); proxied in dev.
async function jpost(path, body) {
  const r = await fetch(path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body || {}),
  })
  if (!r.ok) throw new Error(await r.text())
  return r.json()
}

export const api = {
  settlements: () => fetch('/api/settlements').then(r => r.json()),
  run: (body) => jpost('/api/run', body),
  glof: (body) => jpost('/api/glof', body),
  hindcast: (body) => jpost('/api/hindcast', body),
  live: () => fetch('/api/live').then(r => r.json()),
  dispatch: (body) => jpost('/api/dispatch', body),
  cap: async (body) => {
    const r = await fetch('/api/cap', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    })
    return r.text()
  },
}

export const BAND = {
  RED: '#e5484d', ORANGE: '#f5a524', YELLOW: '#e9d54a', GREEN: '#30a46c',
}
export const bandColor = (b) => BAND[b] || BAND.GREEN

// Thousands-separated integer (1234.5 -> "1,235").
export const fmt = (n) => Math.round(n).toLocaleString('en-IN')
