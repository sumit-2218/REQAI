import { useQueryClient } from '@tanstack/react-query'
import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from 'react'
import { SESSION_EXPIRED_EVENT, tokens } from '@/services/api'
import { authApi, userApi } from '@/services/endpoints'
import type { TokenResponse, User } from '@/types'

interface AuthState {
  user: User | null
  loading: boolean
  login: (email: string, password: string) => Promise<void>
  register: (name: string, email: string, password: string) => Promise<void>
  logout: () => Promise<void>
  setUser: (u: User) => void
}

const AuthCtx = createContext<AuthState | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [loading, setLoading] = useState<boolean>(() => Boolean(tokens.access || tokens.refresh))
  const qc = useQueryClient()

  useEffect(() => {
    if (!tokens.access && !tokens.refresh) return
    let alive = true
    userApi.me().then((u) => alive && setUser(u)).catch(() => tokens.clear()).finally(() => alive && setLoading(false))
    return () => { alive = false }
  }, [])

  useEffect(() => {
    const onExpired = () => { tokens.clear(); setUser(null); qc.clear() }
    window.addEventListener(SESSION_EXPIRED_EVENT, onExpired)
    return () => window.removeEventListener(SESSION_EXPIRED_EVENT, onExpired)
  }, [qc])

  const accept = useCallback((r: TokenResponse) => { tokens.set(r.access_token, r.refresh_token); qc.clear(); setUser(r.user) }, [qc])

  const value = useMemo<AuthState>(() => ({
    user, loading, setUser,
    login: async (email, password) => accept(await authApi.login({ email, password })),
    register: async (name, email, password) => accept(await authApi.register({ name, email, password })),
    logout: async () => {
      const r = tokens.refresh
      if (r) { try { await authApi.logout(r) } catch { /* already invalid */ } }
      tokens.clear(); setUser(null); qc.clear()
    },
  }), [user, loading, accept, qc])

  return <AuthCtx.Provider value={value}>{children}</AuthCtx.Provider>
}

export function useAuth(): AuthState {
  const c = useContext(AuthCtx)
  if (!c) throw new Error('useAuth must be used inside AuthProvider')
  return c
}
