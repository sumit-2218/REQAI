import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Activity, CheckCircle2, FolderKanban, Gauge, Plus, Search } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Badge, Banner, Button, Card, EmptyState, ErrorState, Input, PageHeader, ProgressBar, Select, Spinner, Textarea, statusTone, useToast } from '@/components/ui'
import { errorMessage } from '@/services/api'
import { projectApi } from '@/services/endpoints'
import { formatDate, STATUS_LABEL, timeAgo } from '@/utils/format'

function Stat({ icon: Icon, label, value }: { icon: typeof Gauge; label: string; value: string | number }) {
  return (
    <Card className="flex items-center gap-3 p-4">
      <div className="rounded-lg bg-brand-50 p-2 text-brand-600"><Icon className="h-5 w-5" aria-hidden /></div>
      <div><p className="text-2xl font-semibold leading-none">{value}</p><p className="mt-1 text-xs text-slate-500">{label}</p></div>
    </Card>
  )
}

function QuickCreate() {
  const nav = useNavigate()
  const qc = useQueryClient()
  const toast = useToast()
  const [name, setName] = useState('')
  const [idea, setIdea] = useState('')
  const m = useMutation({
    mutationFn: () => projectApi.create({ name: name.trim(), idea: idea.trim() }),
    onSuccess: (p) => { qc.invalidateQueries({ queryKey: ['projects'] }); qc.invalidateQueries({ queryKey: ['dashboard'] }); toast.success('Project created'); nav(`/app/projects/${p.id}`) },
  })
  const valid = name.trim().length > 0 && idea.trim().length >= 10
  return (
    <Card className="p-4">
      <h2 className="mb-3 text-sm font-semibold text-slate-800">Quick start</h2>
      <div className="grid gap-3 md:grid-cols-[1fr_2fr_auto] md:items-start">
        <Input aria-label="Project name" placeholder="Project name" value={name} onChange={(e) => setName(e.target.value)} />
        <Textarea aria-label="Software idea" rows={2} placeholder="Describe your software idea…" value={idea} onChange={(e) => setIdea(e.target.value)} />
        <Button disabled={!valid} loading={m.isPending} onClick={() => m.mutate()}><Plus className="h-4 w-4" /> Create</Button>
      </div>
      {m.isError && <div className="mt-3"><Banner tone="red">{errorMessage(m.error)}</Banner></div>}
    </Card>
  )
}

export function DashboardPage() {
  const [search, setSearch] = useState('')
  const [debounced, setDebounced] = useState('')
  const [status, setStatus] = useState('')
  useEffect(() => { const t = setTimeout(() => setDebounced(search), 300); return () => clearTimeout(t) }, [search])

  const dash = useQuery({ queryKey: ['dashboard'], queryFn: projectApi.dashboard })
  const list = useQuery({ queryKey: ['projects', { search: debounced, status }], queryFn: () => projectApi.list({ search: debounced || undefined, status: status || undefined }) })

  return (
    <div className="space-y-6">
      <PageHeader title="Dashboard" description="Your projects and recent AI activity." actions={<Link to="/app/projects/new"><Button><Plus className="h-4 w-4" /> New project</Button></Link>} />
      {dash.isLoading ? <Spinner /> : dash.isError ? <ErrorState message={errorMessage(dash.error)} onRetry={() => dash.refetch()} /> : dash.data && (
        <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
          <Stat icon={FolderKanban} label="Total projects" value={dash.data.total_projects} />
          <Stat icon={Gauge} label="Average progress" value={`${dash.data.average_progress}%`} />
          <Stat icon={CheckCircle2} label={`Requirements approved (${dash.data.requirements.approved}/${dash.data.requirements.total})`} value={`${dash.data.requirements.completion_percent}%`} />
          <Stat icon={Activity} label="In progress" value={dash.data.status_counts.in_progress ?? 0} />
        </div>
      )}
      <QuickCreate />

      <div>
        <div className="mb-3 flex flex-wrap items-center gap-2">
          <h2 className="mr-auto text-lg font-semibold">Projects</h2>
          <div className="relative">
            <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" aria-hidden />
            <Input aria-label="Search projects" className="w-56 pl-9" placeholder="Search projects" value={search} onChange={(e) => setSearch(e.target.value)} />
          </div>
          <Select aria-label="Filter by status" className="w-40" value={status} onChange={(e) => setStatus(e.target.value)}>
            <option value="">All statuses</option>
            {Object.entries(STATUS_LABEL).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
          </Select>
        </div>
        {list.isLoading ? <Spinner /> : list.isError ? <ErrorState message={errorMessage(list.error)} onRetry={() => list.refetch()} /> : !list.data?.length ? (
          <EmptyState title={debounced || status ? 'No projects match your filters' : 'No projects yet'} description={debounced || status ? 'Try a different search or clear the filter.' : 'Create your first project to generate requirements and designs.'}
            action={!debounced && !status ? <Link to="/app/projects/new"><Button>Create a project</Button></Link> : undefined} />
        ) : (
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {list.data.map((p) => (
              <Link key={p.id} to={`/app/projects/${p.id}`} className="card block p-4 transition hover:border-brand-200 hover:shadow">
                <div className="flex items-start justify-between gap-2"><h3 className="truncate font-semibold">{p.name}</h3><Badge tone={statusTone(p.status)}>{STATUS_LABEL[p.status]}</Badge></div>
                <p className="mt-1 line-clamp-2 text-sm text-slate-500">{p.idea}</p>
                <div className="mt-3 flex items-center gap-2"><ProgressBar value={p.progress} /><span className="text-xs text-slate-500">{p.progress}%</span></div>
                <p className="mt-2 text-xs text-slate-400">{p.project_type} · created {formatDate(p.created_at)} · updated {timeAgo(p.updated_at)}</p>
              </Link>
            ))}
          </div>
        )}
      </div>

      {dash.data && (
        <Card className="p-4">
          <h2 className="mb-3 text-sm font-semibold text-slate-800">Recent AI activity</h2>
          {dash.data.recent_activity.length === 0 ? <p className="text-sm text-slate-500">Nothing yet — generate requirements or chat with the AI to see activity here.</p> : (
            <ul className="divide-y divide-slate-100">
              {dash.data.recent_activity.map((a) => (
                <li key={a.id} className="flex items-center justify-between gap-3 py-2 text-sm">
                  <span className="min-w-0 truncate"><Link className="font-medium text-brand-700 hover:underline" to={`/app/projects/${a.project_id}`}>{a.project_name}</Link> — {a.message}</span>
                  <span className="shrink-0 text-xs text-slate-400">{timeAgo(a.created_at)}</span>
                </li>
              ))}
            </ul>
          )}
        </Card>
      )}
    </div>
  )
}
