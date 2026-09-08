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
  const [notes, setNotes] = useState([])          // personal in-app notifications
  const lastId = useRef(0)
  const primed = useRef(false)
  const lastNote = useRef(0)
  const notesPrimed = useRef(false)

  // dispatch notifications addressed to this user (real channel)
  const pollNotes = useCallback(async () => {
    try {
      const d = await api.notifications(notesPrimed.current ? lastNote.current : 0)
      const fresh = d.notifications || []
      if (fresh.length) {
        lastNote.current = Math.max(lastNote.current, ...fresh.map(n => n.id))
        if (notesPrimed.current) {
          setNotes(p => [...fresh, ...p])
          setToasts(p => [...fresh.slice(0, 3).map(n => ({ id: 'n' + n.id, note: true, band: n.band || 'RED', name: n.title, text: n.text, site_id: n.site_id, nid: n.id })), ...p].slice(0, 5))
          if (getPrefs().sound) beep()
          if ('Notification' in window && Notification.permission === 'granted') {
            for (const n of fresh.slice(0, 2)) { try { new Notification(n.title, { body: n.text, tag: 'tarang-n' + n.id }) } catch {} }
          }
        } else setNotes(fresh)
      }
      notesPrimed.current = true
    } catch {}
  }, [])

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
    poll(); pollNotes()
    const t = setInterval(() => { poll(); pollNotes() }, 8000)
    return () => clearInterval(t)
  }, [enabled, poll, pollNotes])

  const dismiss = (id) => setToasts(p => p.filter(t => t.id !== id))
  const ack = async (id) => {
    try { await api.ack(id) } catch {}
    setAlerts(p => p.map(a => a.id === id ? { ...a, ack: 1 } : a))
    dismiss(id)
  }
  const readNote = async (nid) => {
    try { await api.notificationRead(nid) } catch {}
    setNotes(p => p.map(n => n.id === nid ? { ...n, is_read: 1 } : n))
    dismiss('n' + nid)
  }
  const unread = alerts.filter(a => !a.ack).length + notes.filter(n => !n.is_read).length
  return { alerts, notes, toasts, unread, dismiss, ack, readNote, refresh: () => { poll(); pollNotes() } }
}

export function askNotificationPermission() {
  try {
    if ('Notification' in window && Notification.permission === 'default') {
      Notification.requestPermission()
    }
  } catch {}
}
