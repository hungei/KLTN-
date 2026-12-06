import { createContext, useContext, useEffect, useState } from 'react'
import * as AuthService from '../services/auth.service.js'

const AuthContext = createContext(null)
const USER_CACHE_KEY = 'techshop_user_cache'

function readCachedUser() {
  try {
    if (!localStorage.getItem('token')) return null
    const raw = localStorage.getItem(USER_CACHE_KEY)
    return raw ? JSON.parse(raw) : null
  } catch {
    return null
  }
}

export function AuthProvider({ children }) {
  const [user, setUser] = useState(readCachedUser)
  const [loading, setLoading] = useState(() => Boolean(localStorage.getItem('token')))

  useEffect(() => {
    const token = localStorage.getItem('token')
    if (!token) {
      localStorage.removeItem(USER_CACHE_KEY)
      setUser(null)
      setLoading(false)
      return
    }
    AuthService.me()
      .then((u) => {
        setUser(u)
        try { localStorage.setItem(USER_CACHE_KEY, JSON.stringify(u)) } catch {}
      })
      .catch(() => {
        localStorage.removeItem('token')
        localStorage.removeItem(USER_CACHE_KEY)
        setUser(null)
      })
      .finally(() => {
        setLoading(false)
      })
  }, [])

  const login = async (email, password) => {
    const res = await AuthService.login(email, password)
    localStorage.setItem('token', res.token)
    try { localStorage.setItem(USER_CACHE_KEY, JSON.stringify(res.user)) } catch {}
    setUser(res.user)
    return res
  }

  const register = async (payload) => {
    const res = await AuthService.register(payload)
    localStorage.setItem('token', res.token)
    try { localStorage.setItem(USER_CACHE_KEY, JSON.stringify(res.user)) } catch {}
    localStorage.removeItem('techshop_ai_build_3d')
    setUser(res.user)
    return res
  }

  const logout = () => {
    localStorage.removeItem('token')
    localStorage.removeItem(USER_CACHE_KEY)
    localStorage.removeItem('techshop_chat_messages')
    localStorage.removeItem('techshop_chat_session_id')
    localStorage.removeItem('techshop_chat_open')
    localStorage.removeItem('techshop_ai_build_3d')
    setUser(null)
    window.dispatchEvent(new CustomEvent('auth:logout'))
  }

  // Allow updating user info locally (e.g. after profile update)
  const updateUserLocal = (updater) => {
    setUser(prev => {
      const next = typeof updater === 'function' ? updater(prev) : { ...prev, ...updater }
      try {
        if (next) localStorage.setItem(USER_CACHE_KEY, JSON.stringify(next))
      } catch {}
      return next
    })
  }

  return (
    <AuthContext.Provider value={{ user, setUser, loading, login, register, logout, updateUserLocal }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  return useContext(AuthContext)
}
