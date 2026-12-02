import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useEffect, useState, type ChangeEvent, type ReactNode } from 'react'
import { ConfirmDialog } from '@/components/common/ConfirmDialog'
import { TicketHeader, TicketThread } from '@/components/common/TicketThread'
import { Badge, Banner, Button, Card, EmptyState, ErrorState, FormField, Input, PageHeader, ProgressBar, Select, Spinner, Tabs, useToast, statusTone } from '@/components/ui'
import { useAuth } from '@/context/AuthContext'
import { errorMessage } from '@/services/api'
import { adminApi, supportApi } from '@/services/endpoints'
import type { PlatformSettings, User } from '@/types'
import { formatDateTime, TASK_LABELS } from '@/utils/format'

type Tab = 'overview' | 'users' | 'projects' | 'ai' | 'errors' | 'tickets' | 'settings'

function Section<T>({ q, children }: { q: { isLoading: boolean; isError: boolean; error: unknown; data: T | undefined; refetch: () => unknown }; children: (d: T) => ReactNode }) {
  if (q.isLoading) return <Spinner />
  if (q.isError || q.data === undefined) return <ErrorState message={errorMessage(q.error)} onRetry={() => void q.refetch()} />
  return <>{children(q.data)}</>
}

const Stat = ({ label, value }: { label: string; value: ReactNode }) => <Card className="p-4"><p className="text-2xl font-semibold">{value}</p><p className="text-xs text-slate-500">{label}</p></Card>

function Overview() {
  const stats = useQuery({ queryKey: ['admin', 'stats'], queryFn: adminApi.stats })
  const health = useQuery({ queryKey: ['admin', 'health'], queryFn: adminApi.aiHealth, refetchInterval: 15000 })
  return (
    <div className="space-y-4">
      <Section q={stats}>{(s) => (
        <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
          <Stat label="Users" value={s.users} /><Stat label="Active users" value={s.active_users} /><Stat label="Projects" value={s.projects} /><Stat label="Open tickets" value={s.open_tickets} />
          <Stat label="AI requests (last 500)" value={s.ai_requests} /><Stat label="AI failures" value={s.ai_failures} /><Stat label="Avg latency" value={s.avg_latency_s === null ? '—' : `${s.avg_latency_s}s`} /><Stat label="Errors logged" value={s.errors_logged} />
        </div>)}</Section>
      <Section q={health}>{(h) => (
        <Card className="space-y-2 p-4">
          <div className="flex flex-wrap items-center gap-2"><h3 className="font-semibold">AI service health</h3><Badge tone={h.loaded && !h.error ? 'green' : h.error ? 'red' : 'amber'}>{h.loaded ? 'model loaded' : h.error ? 'error' : 'not loaded yet'}</Badge></div>
          <dl className="grid gap-x-6 gap-y-1 text-sm sm:grid-cols-2">
            <div className="flex justify-between"><dt className="text-slate-500">Provider</dt><dd>{h.provider}</dd></div><div className="flex justify-between"><dt className="text-slate-500">Model</dt><dd className="truncate">{h.model}</dd></div>
            <div className="flex justify-between"><dt className="text-slate-500">Device</dt><dd>{h.device ?? '—'} {h.dtype ? `(${h.dtype})` : ''}</dd></div><div className="flex justify-between"><dt className="text-slate-500">Load time</dt><dd>{h.load_seconds ? `${h.load_seconds}s` : '—'}</dd></div>
            <div className="flex justify-between"><dt className="text-slate-500">Process memory</dt><dd>{h.process_rss_mb ? `${h.process_rss_mb} MB` : '—'}</dd></div><div className="flex justify-between"><dt className="text-slate-500">System memory free</dt><dd>{h.system_available_mb ? `${h.system_available_mb} MB` : '—'}</dd></div>
          </dl>
          {h.error && <Banner tone="red">{h.error}</Banner>}
        </Card>)}</Section>
    </div>
  )
}

function Users() {
  const { user: me } = useAuth()
  const qc = useQueryClient()
  const toast = useToast()
  const [del, setDel] = useState<User | null>(null)
  const q = useQuery({ queryKey: ['admin', 'users'], queryFn: adminApi.users })
  const refresh = () => qc.invalidateQueries({ queryKey: ['admin'] })
  const upd = useMutation({ mutationFn: (v: { id: string; body: { role?: 'user' | 'admin'; is_active?: boolean } }) => adminApi.updateUser(v.id, v.body), onSuccess: refresh, onError: (e) => toast.error(errorMessage(e)) })
  const rm = useMutation({ mutationFn: (id: string) => adminApi.deleteUser(id), onSuccess: () => { setDel(null); refresh(); toast.success('User deleted') }, onError: (e) => toast.error(errorMessage(e)) })
  return (
    <Section q={q}>{(users) => (
      <Card className="overflow-x-auto"><table className="w-full text-left text-sm"><thead className="bg-slate-50 text-xs uppercase text-slate-500"><tr><th className="px-3 py-2">User</th><th className="px-3 py-2">Role</th><th className="px-3 py-2">Status</th><th className="px-3 py-2">Last login</th><th className="px-3 py-2" /></tr></thead>
        <tbody className="divide-y divide-slate-100">{users.map((u) => (
          <tr key={u.id}><td className="px-3 py-2"><p className="font-medium">{u.name}</p><p className="text-xs text-slate-500">{u.email}</p></td>
            <td className="px-3 py-2"><Select aria-label={`Role of ${u.email}`} className="w-28" value={u.role} disabled={u.id === me?.id} onChange={(e) => upd.mutate({ id: u.id, body: { role: e.target.value as 'user' | 'admin' } })}><option value="user">user</option><option value="admin">admin</option></Select></td>
            <td className="px-3 py-2"><Badge tone={u.is_active ? 'green' : 'red'}>{u.is_active ? 'active' : 'deactivated'}</Badge></td><td className="px-3 py-2 text-xs text-slate-500">{formatDateTime(u.last_login_at)}</td>
            <td className="space-x-1 px-3 py-2 text-right">{u.id !== me?.id && <><Button size="sm" variant="secondary" onClick={() => upd.mutate({ id: u.id, body: { is_active: !u.is_active } })}>{u.is_active ? 'Deactivate' : 'Activate'}</Button><Button size="sm" variant="ghost" className="text-red-600" onClick={() => setDel(u)}>Delete</Button></>}</td></tr>))}</tbody></table>
        <ConfirmDialog open={Boolean(del)} danger title={`Delete ${del?.email ?? ''}?`} message="The account and all of its projects are permanently deleted." confirmLabel="Delete user" busy={rm.isPending} onConfirm={() => del && rm.mutate(del.id)} onCancel={() => setDel(null)} />
      </Card>)}</Section>
  )
}

function Projects() {
  const q = useQuery({ queryKey: ['admin', 'projects'], queryFn: adminApi.projects })
  return (
    <Section q={q}>{(ps) => !ps.length ? <EmptyState title="No projects yet" /> : (
      <div className="space-y-2"><Banner tone="blue">Administrators see project metadata only, not project content.</Banner>
        <Card className="overflow-x-auto"><table className="w-full text-left text-sm"><thead className="bg-slate-50 text-xs uppercase text-slate-500"><tr><th className="px-3 py-2">Project</th><th className="px-3 py-2">Owner</th><th className="px-3 py-2">Status</th><th className="px-3 py-2">Progress</th><th className="px-3 py-2">Updated</th></tr></thead>
          <tbody className="divide-y divide-slate-100">{ps.map((p) => <tr key={p.id}><td className="px-3 py-2 font-medium">{p.name}</td><td className="px-3 py-2 text-slate-600">{p.owner_email}</td><td className="px-3 py-2"><Badge tone={statusTone(p.status)}>{p.status}</Badge></td><td className="w-40 px-3 py-2"><ProgressBar value={p.progress} /></td><td className="px-3 py-2 text-xs text-slate-500">{formatDateTime(p.updated_at)}</td></tr>)}</tbody></table></Card></div>)}</Section>
  )
}

function Ai() {
  const q = useQuery({ queryKey: ['admin', 'usage'], queryFn: adminApi.aiUsage })
  return (
    <Section q={q}>{(u) => !u.recent.length ? <EmptyState title="No AI usage recorded yet" /> : (
      <div className="space-y-4">
        <Card className="overflow-x-auto"><table className="w-full text-left text-sm"><thead className="bg-slate-50 text-xs uppercase text-slate-500"><tr><th className="px-3 py-2">Task</th><th className="px-3 py-2">Requests</th><th className="px-3 py-2">Failures</th><th className="px-3 py-2">Avg latency</th><th className="px-3 py-2">Output tokens</th></tr></thead>
          <tbody className="divide-y divide-slate-100">{u.summary.map((s) => <tr key={s.task}><td className="px-3 py-2">{TASK_LABELS[s.task] ?? s.task}</td><td className="px-3 py-2">{s.requests}</td><td className="px-3 py-2">{s.failures || '—'}</td><td className="px-3 py-2">{s.avg_latency_s}s</td><td className="px-3 py-2">{s.completion_tokens}</td></tr>)}</tbody></table></Card>
        <Card className="overflow-x-auto"><table className="w-full text-left text-xs"><thead className="bg-slate-50 uppercase text-slate-500"><tr><th className="px-3 py-2">When</th><th className="px-3 py-2">Task</th><th className="px-3 py-2">Model</th><th className="px-3 py-2">Latency</th><th className="px-3 py-2">Tokens in/out</th><th className="px-3 py-2">tok/s</th><th className="px-3 py-2">RSS MB</th><th className="px-3 py-2">Result</th></tr></thead>
          <tbody className="divide-y divide-slate-100">{u.recent.map((r) => <tr key={r.id}><td className="px-3 py-1.5">{formatDateTime(r.created_at)}</td><td className="px-3 py-1.5">{r.task}</td><td className="max-w-[140px] truncate px-3 py-1.5">{r.model}</td><td className="px-3 py-1.5">{r.latency_s}s</td><td className="px-3 py-1.5">{r.prompt_tokens}/{r.completion_tokens}</td><td className="px-3 py-1.5">{r.tokens_per_s ?? '—'}</td><td className="px-3 py-1.5">{r.rss_mb ?? '—'}</td><td className="px-3 py-1.5">{r.success ? <Badge tone="green">ok</Badge> : <Badge tone="red">failed</Badge>}</td></tr>)}</tbody></table></Card>
      </div>)}</Section>
  )
}

function Errors() {
  const q = useQuery({ queryKey: ['admin', 'errors'], queryFn: adminApi.errors })
  return (
    <Section q={q}>{(errs) => !errs.length ? <EmptyState title="No errors logged" description="Application and AI errors appear here with technical details that users never see." /> : (
      <div className="space-y-2">{errs.map((e) => (
        <Card key={e.id} className="p-3 text-sm"><div className="flex flex-wrap items-center justify-between gap-2"><div className="flex items-center gap-2"><Badge tone="red">{e.where}</Badge><span>{e.error}</span></div><span className="text-xs text-slate-400">{formatDateTime(e.created_at)}</span></div>
          {e.details && <pre className="mt-2 overflow-x-auto whitespace-pre-wrap rounded bg-slate-50 p-2 text-xs text-slate-600">{e.details}</pre>}</Card>))}</div>)}</Section>
  )
}

function Tickets() {
  const [open, setOpen] = useState<string | null>(null)
  const key = ['admin', 'tickets']
  const q = useQuery({ queryKey: key, queryFn: () => supportApi.list(true) })
  return (
    <Section q={q}>{(ts) => !ts.length ? <EmptyState title="No support tickets" /> : (
      <div className="space-y-2">{ts.map((t) => (
        <Card key={t.id}><button className="w-full px-4 py-3" aria-expanded={open === t.id} onClick={() => setOpen(open === t.id ? null : t.id)}><TicketHeader t={t} /><p className="mt-0.5 text-left text-xs text-slate-500">from {t.user_name}</p></button>
          {open === t.id && <TicketThread t={t} staff queryKey={key} />}</Card>))}</div>)}</Section>
  )
}

function Settings() {
  const toast = useToast()
  const qc = useQueryClient()
  const q = useQuery({ queryKey: ['admin', 'settings'], queryFn: adminApi.settings })
  const [s, setS] = useState<PlatformSettings | null>(null)
  useEffect(() => { if (q.data) setS(q.data) }, [q.data])
  const save = useMutation({ mutationFn: (v: PlatformSettings) => adminApi.saveSettings(v), onSuccess: () => { toast.success('Settings saved'); qc.invalidateQueries({ queryKey: ['admin', 'settings'] }) }, onError: (e) => toast.error(errorMessage(e)) })
  if (q.isLoading || !s) return <Spinner />
  if (q.isError) return <ErrorState message={errorMessage(q.error)} onRetry={() => q.refetch()} />
  const num = (k: keyof PlatformSettings) => (e: ChangeEvent<HTMLInputElement>) => setS({ ...s, [k]: Number(e.target.value) })
  return (
    <Card className="max-w-xl space-y-4 p-5">
      <label className="flex items-center gap-3 text-sm"><input type="checkbox" className="h-4 w-4" checked={s.registration_enabled} onChange={(e) => setS({ ...s, registration_enabled: e.target.checked })} /> Allow new user registration</label>
      <FormField label="Maximum projects per user"><Input type="number" min={1} value={s.max_projects_per_user} onChange={num('max_projects_per_user')} /></FormField>
      <h3 className="pt-2 text-sm font-semibold">AI generation (applies immediately)</h3>
      <div className="grid gap-3 sm:grid-cols-2">
        <FormField label="Max new tokens — structured output"><Input type="number" min={256} max={4096} value={s.ai_max_new_tokens_json} onChange={num('ai_max_new_tokens_json')} /></FormField>
        <FormField label="Temperature — structured output"><Input type="number" step={0.05} min={0} max={1} value={s.ai_temperature_json} onChange={num('ai_temperature_json')} /></FormField>
        <FormField label="Max new tokens — chat"><Input type="number" min={64} max={2048} value={s.ai_max_new_tokens_chat} onChange={num('ai_max_new_tokens_chat')} /></FormField>
        <FormField label="Temperature — chat"><Input type="number" step={0.05} min={0} max={1.5} value={s.ai_temperature_chat} onChange={num('ai_temperature_chat')} /></FormField>
      </div>
      <Button loading={save.isPending} onClick={() => save.mutate(s)}>Save settings</Button>
    </Card>
  )
}

export function AdminPage() {
  const [tab, setTab] = useState<Tab>('overview')
  return (
    <div className="space-y-4">
      <PageHeader title="Administration" description="Users, projects, AI service, errors, support tickets and platform settings." />
      <Tabs<Tab> value={tab} onChange={setTab} tabs={[{ id: 'overview', label: 'Overview' }, { id: 'users', label: 'Users' }, { id: 'projects', label: 'Projects' }, { id: 'ai', label: 'AI usage' }, { id: 'errors', label: 'Errors' }, { id: 'tickets', label: 'Support tickets' }, { id: 'settings', label: 'Settings' }]} />
      {tab === 'overview' && <Overview />}{tab === 'users' && <Users />}{tab === 'projects' && <Projects />}{tab === 'ai' && <Ai />}{tab === 'errors' && <Errors />}{tab === 'tickets' && <Tickets />}{tab === 'settings' && <Settings />}
    </div>
  )
}
