import { ArrowLeft } from 'lucide-react'
import { Link, NavLink, Outlet } from 'react-router-dom'
import { Badge, ErrorState, ProgressBar, Spinner, statusTone } from '@/components/ui'
import { useProject, useProjectId } from '@/hooks/useProject'
import { errorMessage } from '@/services/api'
import { cn, STATUS_LABEL } from '@/utils/format'

const TABS: [string, string][] = [
  ['', 'Overview'], ['chat', 'AI chat'], ['requirements', 'Requirements'], ['clarifications', 'Clarify'], ['review', 'Review'], ['delivery-plan', 'Plan'], ['tech-stack', 'Tech stack'],
  ['architecture', 'Architecture'], ['database', 'Database'], ['api-design', 'API'], ['behavior', 'Behavior'], ['traceability', 'Traceability'],
  ['tests', 'Tests'], ['documents', 'Docs'], ['versions', 'Versions'],
]

export function ProjectLayout() {
  const pid = useProjectId()
  const q = useProject()
  if (q.isLoading) return <Spinner label="Loading project…" />
  if (q.isError || !q.data) {
    return (
      <div className="space-y-4">
        <ErrorState message={errorMessage(q.error, 'Project not found')} onRetry={() => q.refetch()} />
        <Link to="/app/dashboard" className="text-sm text-brand-600 hover:underline">Back to dashboard</Link>
      </div>
    )
  }
  const p = q.data
  return (
    <div>
      <Link to="/app/dashboard" className="mb-2 inline-flex items-center gap-1 text-sm text-slate-500 hover:text-slate-800"><ArrowLeft className="h-4 w-4" /> Projects</Link>
      <div className="mb-3 flex flex-wrap items-center gap-3">
        <h1 className="min-w-0 truncate text-xl font-semibold sm:text-2xl">{p.name}</h1>
        <Badge tone={statusTone(p.status)}>{STATUS_LABEL[p.status] ?? p.status}</Badge>
        <div className="ml-auto flex w-40 items-center gap-2" title="Workflow progress"><ProgressBar value={p.progress} /><span className="text-xs text-slate-500">{p.progress}%</span></div>
      </div>
      <nav aria-label="Project sections" className="-mx-4 mb-6 flex gap-1 overflow-x-auto border-b border-slate-200 px-4 sm:mx-0 sm:px-0">
        {TABS.map(([path, label]) => (
          <NavLink key={path} end={path === ''} to={`/app/projects/${pid}${path ? `/${path}` : ''}`}
            className={({ isActive }) => cn('whitespace-nowrap border-b-2 px-3 py-2 text-sm font-medium', isActive ? 'border-brand-600 text-brand-700' : 'border-transparent text-slate-500 hover:text-slate-800')}>
            {label}
          </NavLink>
        ))}
      </nav>
      <Outlet />
    </div>
  )
}
