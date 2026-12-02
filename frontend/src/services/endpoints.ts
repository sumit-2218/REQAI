import { api, API_URL, tokens } from './api'
import type * as T from '@/types'

const d = <X,>(p: Promise<{ data: X }>): Promise<X> => p.then((r) => r.data)

export const authApi = {
  register: (b: { name: string; email: string; password: string }) => d<T.TokenResponse>(api.post('/auth/register', b)),
  login: (b: { email: string; password: string }) => d<T.TokenResponse>(api.post('/auth/login', b)),
  logout: (refresh_token: string) => d(api.post('/auth/logout', { refresh_token })),
  forgot: (email: string) => d<{ message: string; reset_token: string | null }>(api.post('/auth/forgot-password', { email })),
  reset: (b: { token: string; new_password: string }) => d(api.post('/auth/reset-password', b)),
}

export const userApi = {
  me: () => d<T.User>(api.get('/users/me')),
  update: (b: Partial<Pick<T.User, 'name' | 'organization' | 'bio'>>) => d<T.User>(api.patch('/users/me', b)),
  changePassword: (b: { current_password: string; new_password: string }) => d(api.post('/users/me/password', b)),
}

export const projectApi = {
  list: (p: { search?: string; status?: string; project_type?: string; sort?: string } = {}) => d<T.Project[]>(api.get('/projects', { params: p })),
  get: (id: string) => d<T.Project>(api.get(`/projects/${id}`)),
  create: (b: T.ProjectInput) => d<T.Project>(api.post('/projects', b)),
  update: (id: string, b: Partial<T.ProjectInput>) => d<T.Project>(api.patch(`/projects/${id}`, b)),
  remove: (id: string) => d(api.delete(`/projects/${id}`)),
  duplicate: (id: string) => d<T.Project>(api.post(`/projects/${id}/duplicate`)),
  summary: (id: string) => d<T.ProjectSummary>(api.get(`/projects/${id}/summary`)),
  dashboard: () => d<T.Dashboard>(api.get('/dashboard')),
}

export const chatApi = {
  conversations: (pid: string) => d<T.Conversation[]>(api.get(`/projects/${pid}/conversations`)),
  createConversation: (pid: string, title = 'New conversation') => d<T.Conversation>(api.post(`/projects/${pid}/conversations`, { title })),
  renameConversation: (pid: string, cid: string, title: string) => d<T.Conversation>(api.patch(`/projects/${pid}/conversations/${cid}`, { title })),
  deleteConversation: (pid: string, cid: string) => d(api.delete(`/projects/${pid}/conversations/${cid}`)),
  messages: (pid: string, cid: string) => d<T.ChatMessage[]>(api.get(`/projects/${pid}/conversations/${cid}/messages`)),
  deleteMessage: (pid: string, cid: string, mid: string) => d(api.delete(`/projects/${pid}/conversations/${cid}/messages/${mid}`)),
  decisions: (pid: string) => d<T.Decision[]>(api.get(`/projects/${pid}/decisions`)),
  addDecision: (pid: string, text: string, source_message_id?: string) => d<T.Decision>(api.post(`/projects/${pid}/decisions`, { text, source_message_id })),
  deleteDecision: (pid: string, id: string) => d(api.delete(`/projects/${pid}/decisions/${id}`)),
}

export type StreamEvent =
  | { type: 'user_message'; message: T.ChatMessage }
  | { type: 'token'; text: string }
  | { type: 'done'; message: T.ChatMessage }
  | { type: 'error'; message: string }

/** Streams an AI reply over Server-Sent Events (fetch is used because axios cannot stream in browsers). */
export async function streamChat(pid: string, cid: string, content: string, onEvent: (e: StreamEvent) => void, signal?: AbortSignal): Promise<void> {
  const res = await fetch(`${API_URL}/projects/${pid}/conversations/${cid}/stream`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${tokens.access ?? ''}` },
    body: JSON.stringify({ content }),
    signal,
  })
  if (!res.ok || !res.body) {
    let detail = `Request failed (${res.status})`
    try { detail = ((await res.json()) as { detail?: string }).detail ?? detail } catch { /* ignore */ }
    throw new Error(detail)
  }
  const reader = res.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''
  for (;;) {
    const { value, done } = await reader.read()
    if (done) break
    buffer += decoder.decode(value, { stream: true })
    let idx: number
    while ((idx = buffer.indexOf('\n\n')) >= 0) {
      const frame = buffer.slice(0, idx)
      buffer = buffer.slice(idx + 2)
      const line = frame.split('\n').find((l) => l.startsWith('data: '))
      if (line) onEvent(JSON.parse(line.slice(6)) as StreamEvent)
    }
  }
}

export const requirementApi = {
  list: (pid: string) => d<T.RequirementsResponse>(api.get(`/projects/${pid}/requirements`)),
  create: (pid: string, b: Partial<T.Requirement> & { kind: 'functional' | 'non_functional'; title: string }) => d<T.Requirement>(api.post(`/projects/${pid}/requirements`, b)),
  update: (pid: string, id: string, b: Partial<T.Requirement>) => d<T.Requirement>(api.patch(`/projects/${pid}/requirements/${id}`, b)),
  remove: (pid: string, id: string) => d(api.delete(`/projects/${pid}/requirements/${id}`)),
  bulkStatus: (pid: string, status: T.ReqStatus, ids?: string[]) => d<{ updated: number }>(api.post(`/projects/${pid}/requirements/bulk-status`, { status, ids })),
  refine: (pid: string, id: string, instruction: string) => d<T.RefineResult>(api.post(`/projects/${pid}/requirements/${id}/refine`, { instruction }, { timeout: 300_000 })),
  changes: (pid: string) => d<T.RequirementChange[]>(api.get(`/projects/${pid}/requirements/changes`)),
}

export const clarificationApi = {
  list: (pid: string) => d<T.Clarification[]>(api.get(`/projects/${pid}/clarifications`)),
  answer: (pid: string, id: string, answer: string, status?: 'open' | 'answered' | 'skipped') => d<T.Clarification>(api.patch(`/projects/${pid}/clarifications/${id}`, { answer, status })),
  remove: (pid: string, id: string) => d(api.delete(`/projects/${pid}/clarifications/${id}`)),
}

export const artifactApi = {
  get: <X,>(pid: string, type: string) => d<T.Artifact<X>>(api.get(`/projects/${pid}/artifacts/${type}`)),
  put: <X,>(pid: string, type: string, data: unknown, note?: string) => d<T.Artifact<X>>(api.put(`/projects/${pid}/artifacts/${type}`, { data, note })),
  diagram: (pid: string, type: 'architecture' | 'database_design' | 'behavior') => d<Record<string, string>>(api.get(`/projects/${pid}/artifacts/${type}/diagram`)),
  openapi: (pid: string) => d<Record<string, unknown>>(api.get(`/projects/${pid}/artifacts/api_design/openapi`)),
  validateBehavior: (pid: string) => d<{ valid: boolean; issues: { severity: string; message: string }[] }>(api.post(`/projects/${pid}/artifacts/behavior/validate`)),
  matrix: (pid: string) => d<T.TraceMatrix>(api.get(`/projects/${pid}/traceability`)),
  impact: (pid: string, reqId: string) => d<T.Impact>(api.get(`/projects/${pid}/traceability/impact/${reqId}`)),
}

export const jobApi = {
  start: (pid: string, task: string, options: T.GenerateOptions = {}) => d<T.Job>(api.post(`/projects/${pid}/generate/${task}`, options)),
  list: (pid: string) => d<T.Job[]>(api.get(`/projects/${pid}/jobs`)),
}

export const versionApi = {
  list: (pid: string, type?: string) => d<T.VersionMeta[]>(api.get(`/projects/${pid}/versions`, { params: { type } })),
  compare: (pid: string, vid: string, to = 'current') => d<T.VersionCompare>(api.get(`/projects/${pid}/versions/${vid}/compare`, { params: { to } })),
  restore: (pid: string, vid: string) => d(api.post(`/projects/${pid}/versions/${vid}/restore`)),
}

export const documentApi = {
  list: (pid: string) => d<T.DocMeta[]>(api.get(`/projects/${pid}/documents`)),
  generate: (pid: string, doc_type: string) => d<T.DocFull>(api.post(`/projects/${pid}/documents`, { doc_type })),
  get: (pid: string, id: string) => d<T.DocFull>(api.get(`/projects/${pid}/documents/${id}`)),
  remove: (pid: string, id: string) => d(api.delete(`/projects/${pid}/documents/${id}`)),
  /** Downloads through axios so the Authorization header is sent. */
  download: async (pid: string, id: string, format: 'pdf' | 'docx' | 'md' | 'json', filenameBase: string) => {
    const r = await api.get(`/projects/${pid}/documents/${id}/export`, { params: { format }, responseType: 'blob' })
    saveBlob(r.data as Blob, `${filenameBase}.${format}`)
  },
}

export function saveBlob(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  document.body.appendChild(a)
  a.click()
  a.remove()
  URL.revokeObjectURL(url)
}

export const supportApi = {
  list: (all = false) => d<T.Ticket[]>(api.get('/support/tickets', { params: { all } })),
  create: (b: { subject: string; description: string; category: string }) => d<T.Ticket>(api.post('/support/tickets', b)),
  reply: (id: string, content: string) => d<T.Ticket>(api.post(`/support/tickets/${id}/messages`, { content })),
  setStatus: (id: string, status: T.Ticket['status']) => d<T.Ticket>(api.patch(`/support/tickets/${id}`, { status })),
}

export const adminApi = {
  stats: () => d<T.AdminStats>(api.get('/admin/stats')),
  users: () => d<T.User[]>(api.get('/admin/users')),
  updateUser: (id: string, b: { role?: T.Role; is_active?: boolean }) => d<T.User>(api.patch(`/admin/users/${id}`, b)),
  deleteUser: (id: string) => d(api.delete(`/admin/users/${id}`)),
  projects: () => d<T.AdminProject[]>(api.get('/admin/projects')),
  aiUsage: () => d<T.AiUsage>(api.get('/admin/ai/usage')),
  aiHealth: () => d<T.AiHealth>(api.get('/admin/ai/health')),
  errors: () => d<T.ErrorLog[]>(api.get('/admin/errors')),
  settings: () => d<T.PlatformSettings>(api.get('/admin/settings')),
  saveSettings: (b: T.PlatformSettings) => d<T.PlatformSettings>(api.put('/admin/settings', b)),
}
