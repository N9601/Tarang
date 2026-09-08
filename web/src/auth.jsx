// Prototype auth: a client-side session gate for the demo. There is no real
// user database. A production deployment would replace this with the
// government's own single sign-on (e.g. NIC Parichay) and a real backend.
import { createContext, useContext, useState } from 'react'

const KEY = 'tarang_session'
const Ctx = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    try { return JSON.parse(localStorage.getItem(KEY) || 'null') } catch { return null }
  })
  const login = (u) => {
    try { localStorage.setItem(KEY, JSON.stringify(u)) } catch {}
    setUser(u)
  }
  const logout = () => {
    try { localStorage.removeItem(KEY) } catch {}
    setUser(null)
  }
  return <Ctx.Provider value={{ user, login, logout }}>{children}</Ctx.Provider>
}

export const useAuth = () => useContext(Ctx)
