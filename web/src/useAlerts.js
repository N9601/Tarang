// Alert feed: polls the server, surfaces new alerts as toasts, browser
// notifications and a short tone, and tracks the unread (unacknowledged) count.
// Per-user preferences (sound, only my state, RED only) live in localStorage.
import { useCallback, useEffect, useRef, useState } from 'react'
import { api } from './api.js'

const PKEY = 'tarang_prefs'
const DEFAULTS = { sound: true, onlyMine: false, minBand: 'ORANGE' }
export function getPrefs() {
  try { return { ...DEFAULTS, ...(JSON.parse(localStorage.getItem(PKEY) || '{}')) } } catch { return { ...DEFAULTS } }
}
export function setPrefs(p) { try { localStorage.setItem(PKEY, JSON.stringify(p)) } catch {} }

function beep() {
  try {
    const ctx = new (window.AudioContext || window.webkitAudioContext)()
    const o = ctx.createOscillator(), g = ctx.createGain()
    o.type = 'sine'; o.frequency.value = 880
    g.gain.value = 0.0001
    o.connect(g); g.connect(ctx.destination); o.start()
    g.gain.exponentialRampToValueAtTime(0.2, ctx.currentTime + 0.02)
    g.gain.exponentialRampToValueAtTime(0.0001, ctx.currentTime + 0.6)
    o.stop(ctx.currentTime + 0.65)
  } catch {}
}

export function useAlerts(enabled, user) {
  const [alerts, setAlerts] = useState([])
  const [toasts, setToasts] = useState([])
  const lastId = useRef(0)
  const primed = useRef(false)

  const poll = useCallback(async () => {
    try {
      const d = await api.alerts(primed.current ? lastId.current : 0)
      const fresh = d.alerts || []
      if (!fresh.length) { primed.current = true; return }
      const newest = Math.max(...fresh.map(a => a.id))
      if (primed.current) {
        setAlerts(p => [...fresh, ...p])
        const prefs = getPrefs()
        const show = fresh.filter(a =>
          (!prefs.onlyMine || !user?.state || a.state === user.state) &&
          (prefs.minBand !== 'RED' || a.band === 'RED'))
        if (show.length) {
          setToasts(p => [...show.slice(0, 4), ...p].slice(0, 5))
          if (prefs.sound) beep()
          if ('Notification' in window && Notification.permission === 'granted') {
            for (const a of show.slice(0, 3)) {
              try {
                new Notification(`${a.band} ${a.hazard} alert: ${a.name}`, { body: a.text, tag: 'tarang-' + a.id })
              } catch {}
            }
          }
        }
      } else {
        setAlerts(fresh)
        primed.current = true
      }
      lastId.current = Math.max(lastId.current, newest)
    } catch {}
  }, [user && user.state])

  useEffect(() => {
    if (!enabled) return
    poll()
    const t = setInterval(poll, 8000)
    return () => clearInterval(t)
  }, [enabled, poll])

  const dismiss = (id) => setToasts(p => p.filter(t => t.id !== id))
  const ack = async (id) => {
    try { await api.ack(id) } catch {}
    setAlerts(p => p.map(a => a.id === id ? { ...a, ack: 1 } : a))
    dismiss(id)
  }
  const unread = alerts.filter(a => !a.ack).length
  return { alerts, toasts, unread, dismiss, ack, refresh: poll }
}

export function askNotificationPermission() {
  try {
    if ('Notification' in window && Notification.permission === 'default') {
      Notification.requestPermission()
    }
  } catch {}
}
