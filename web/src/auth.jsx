// Session auth against the backend: the server issues a token on sign-up or
// sign-in, the browser keeps it, and every protected request carries it.
import { createContext, useContext, useEffect, useState } from 'react'
import { api, setToken, getToken } from './api.js'

const KEY = 'tarang_user'
const Ctx = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    try { return JSON.parse(localStorage.getItem(KEY) || 'null') } catch { return null }
  })
  const [ready, setReady] = useState(false)

  // verify the stored session on load; drop it if the server rejects it
  useEffect(() => {
    if (!getToken()) { setReady(true); return }
    api.me().then(d => { setUser(d.user); persist(d.user) })
      .catch(() => { clear() })
      .finally(() => setReady(true))
  }, [])

  useEffect(() => {
    const h = () => clear()
    window.addEventListener('tarang:logout', h)
    return () => window.removeEventListener('tarang:logout', h)
  }, [])

  function persist(u) { try { localStorage.setItem(KEY, JSON.stringify(u)) } catch {} }
  function clear() { setToken(null); try { localStorage.removeItem(KEY) } catch {}; setUser(null) }

  async function login(email, password) {
    const d = await api.login({ email, password })
    setToken(d.token); persist(d.user); setUser(d.user)
    return d.user
  }
  async function signup(form) {
    const d = await api.signup(form)
    setToken(d.token); persist(d.user); setUser(d.user)
    return d.user
  }
  async function logout() {
    try { await api.logout() } catch {}
    clear()
  }
  function updateUser(u) { persist(u); setUser(u) }
  return <Ctx.Provider value={{ user, ready, login, signup, logout, updateUser }}>{children}</Ctx.Provider>
}

export const useAuth = () => useContext(Ctx)
