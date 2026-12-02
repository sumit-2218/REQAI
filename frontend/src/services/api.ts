import axios, { AxiosError, type InternalAxiosRequestConfig } from 'axios'

export const API_URL: string = import.meta.env.VITE_API_URL ?? '/api/v1'
const ACCESS = 'reqai.access'
const REFRESH = 'reqai.refresh'

export const tokens = {
  get access() { return localStorage.getItem(ACCESS) },
  get refresh() { return localStorage.getItem(REFRESH) },
  set(access: string, refresh: string) { localStorage.setItem(ACCESS, access); localStorage.setItem(REFRESH, refresh) },
  clear() { localStorage.removeItem(ACCESS); localStorage.removeItem(REFRESH) },
}

export const SESSION_EXPIRED_EVENT = 'reqai:session-expired'

export const api = axios.create({ baseURL: API_URL, timeout: 120_000 })

api.interceptors.request.use((config: InternalAxiosRequestConfig) => {
  const t = tokens.access
  if (t) config.headers.Authorization = `Bearer ${t}`
  return config
})

let refreshing: Promise<string | null> | null = null

async function refreshAccessToken(): Promise<string | null> {
  const refresh = tokens.refresh
  if (!refresh) return null
  try {
    const { data } = await axios.post(`${API_URL}/auth/refresh`, { refresh_token: refresh })
    tokens.set(data.access_token, data.refresh_token)
    return data.access_token as string
  } catch {
    tokens.clear()
    return null
  }
}

api.interceptors.response.use(
  (r) => r,
  async (error: AxiosError) => {
    const original = error.config as (InternalAxiosRequestConfig & { _retried?: boolean }) | undefined
    const isAuthCall = original?.url?.startsWith('/auth/')
    if (error.response?.status === 401 && original && !original._retried && !isAuthCall && tokens.refresh) {
      original._retried = true
      refreshing ??= refreshAccessToken().finally(() => { refreshing = null })
      const token = await refreshing
      if (token) {
        original.headers.Authorization = `Bearer ${token}`
        return api(original)
      }
      window.dispatchEvent(new Event(SESSION_EXPIRED_EVENT))
    }
    return Promise.reject(error)
  },
)

/** Human-readable message from any thrown value (FastAPI returns {detail: string}). */
export function errorMessage(e: unknown, fallback = 'Something went wrong. Please try again.'): string {
  if (axios.isAxiosError(e)) {
    const d = e.response?.data as { detail?: unknown } | undefined
    if (typeof d?.detail === 'string') return d.detail
    if (e.code === 'ECONNABORTED') return 'The request timed out.'
    if (!e.response) return 'Cannot reach the server. Is the backend running?'
    return fallback
  }
  return e instanceof Error ? e.message : fallback
}
