import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { CheckCircle2, Circle, Copy, Pencil, Trash2 } from 'lucide-react'
import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { ConfirmDialog } from '@/components/common/ConfirmDialog'
import { ProjectForm } from '@/components/common/ProjectForm'
import { Badge, Banner, Button, Card, ErrorState, Modal, Select, Spinner, statusTone, useToast } from '@/components/ui'
import { useJobs } from '@/hooks/useGenerate'
import { useProject, useProjectId } from '@/hooks/useProject'
import { errorMessage } from '@/services/api'
import { projectApi } from '@/services/endpoints'
import type { ProjectStatus } from '@/types'
import { formatDate, formatDateTime, STATUS_LABEL, TASK_LABELS } from '@/utils/format'

const STEPS: { key: string; label: string; path: string; text: string }[] = [
  { key: 'requirements', label: 'Generate requirements', path: 'requirements', text: 'Analysis, functional and non-functional requirements.' },
  { key: 'approved', label: 'Review and approve', path: 'review', text: 'Edit, refine with AI, approve or reject.' },
  { key: 'delivery_plan', label: 'Budget and timeline', path: 'delivery-plan', text: 'Scope, cost range, milestones, risks and delivery strategy.' },
  { key: 'tech_stack', label: 'Technology stack', path: 'tech-stack', text: 'Recommended technologies with trade-offs.' },
  { key: 'architecture', label: 'System architecture', path: 'architecture', text: 'Components, data flow, deployment and diagrams.' },
  { key: 'database_design', label: 'Database design', path: 'database', text: 'Entities, fields, relationships and ER diagram.' },
  { key: 'api_design', label: 'API design', path: 'api-design', text: 'Endpoints and OpenAPI specification.' },
  { key: 'behavior', label: 'System behavior', path: 'behavior', text: 'State → Event → Condition → Action → Next state.' },
  { key: 'test_cases', label: 'Test cases', path: 'tests', text: 'Tests linked to requirements.' },
  { key: 'documents', label: 'Documentation', path: 'documents', text: 'SRS and technical documents; export PDF, DOCX, Markdown, JSON.' },
]

export function ProjectWorkspacePage() {
  const pid = useProjectId()
  const nav = useNavigate()
  const qc = useQueryClient()
  const toast = useToast()
  const project = useProject()
  const summary = useQuery({ queryKey: ['p', pid, 'summary'], queryFn: () => projectApi.summary(pid) })
  const jobs = useJobs(pid)
  const [editing, setEditing] = useState(false)
  const [deleting, setDeleting] = useState(false)
  const [editError, setEditError] = useState('')

  const refresh = () => { qc.invalidateQueries({ queryKey: ['project', pid] }); qc.invalidateQueries({ queryKey: ['projects'] }); qc.invalidateQueries({ queryKey: ['dashboard'] }) }
  const setStatus = useMutation({ mutationFn: (s: ProjectStatus) => projectApi.update(pid, { status: s }), onSuccess: refresh, onError: (e) => toast.error(errorMessage(e)) })
  const dup = useMutation({ mutationFn: () => projectApi.duplicate(pid), onSuccess: (p) => { refresh(); toast.success('Project duplicated'); nav(`/app/projects/${p.id}`) }, onError: (e) => toast.error(errorMessage(e)) })
  const del = useMutation({ mutationFn: () => projectApi.remove(pid), onSuccess: () => { qc.removeQueries({ queryKey: ['p', pid] }); refresh(); toast.success('Project deleted'); nav('/app/dashboard') }, onError: (e) => toast.error(errorMessage(e)) })

  const p = project.data
  if (!p) return <Spinner />
  const next = STEPS.find((s) => !summary.data?.steps[s.key])

  return (
    <div className="grid gap-6 lg:grid-cols-3">
      <div className="space-y-4 lg:col-span-2">
        {next && <Banner tone="blue">Next step: <Link className="font-semibold underline" to={`/app/projects/${pid}/${next.path}`}>{next.label}</Link></Banner>}
        <Card className="divide-y divide-slate-100">
          {summary.isLoading ? <Spinner /> : summary.isError ? <ErrorState message={errorMessage(summary.error)} onRetry={() => summary.refetch()} /> : STEPS.map((s, i) => {
            const done = Boolean(summary.data?.steps[s.key])
            return (
              <Link key={s.key} to={`/app/projects/${pid}/${s.path}`} className="flex items-center gap-3 px-4 py-3 hover:bg-slate-50">
                {done ? <CheckCircle2 className="h-5 w-5 shrink-0 text-emerald-500" aria-label="Done" /> : <Circle className="h-5 w-5 shrink-0 text-slate-300" aria-label="Not done" />}
                <div className="min-w-0"><p className="text-sm font-medium text-slate-900">{i + 1}. {s.label}</p><p className="truncate text-xs text-slate-500">{s.text}</p></div>
              </Link>
            )
          })}
        </Card>
        <Card className="p-4">
          <h2 className="mb-2 text-sm font-semibold">Recent generation jobs</h2>
          {!jobs.data?.length ? <p className="text-sm text-slate-500">No generation jobs yet.</p> : (
            <ul className="divide-y divide-slate-100 text-sm">
              {jobs.data.slice(0, 6).map((j) => (
                <li key={j.id} className="flex items-center justify-between gap-2 py-2">
                  <span>{TASK_LABELS[j.task] ?? j.task}</span>
                  <span className="flex items-center gap-2"><Badge tone={j.status === 'succeeded' ? 'green' : j.status === 'failed' ? 'red' : 'blue'}>{j.status}</Badge><span className="text-xs text-slate-400">{formatDateTime(j.created_at)}</span></span>
                </li>
              ))}
            </ul>
          )}
        </Card>
      </div>

      <div className="space-y-4">
        <Card className="space-y-3 p-4">
          <div className="flex items-center justify-between"><h2 className="text-sm font-semibold">Project details</h2><Badge tone={statusTone(p.status)}>{STATUS_LABEL[p.status]}</Badge></div>
          <p className="whitespace-pre-wrap text-sm text-slate-700">{p.idea}</p>
          <dl className="space-y-1 text-xs text-slate-500">
            <div className="flex justify-between"><dt>Type</dt><dd className="text-slate-800">{p.project_type || '—'}</dd></div>
            <div className="flex justify-between"><dt>Domain</dt><dd className="text-slate-800">{p.domain || '—'}</dd></div>
            <div className="flex justify-between"><dt>Target users</dt><dd className="max-w-[60%] truncate text-slate-800">{p.target_users || '—'}</dd></div>
            <div className="flex justify-between"><dt>Created</dt><dd className="text-slate-800">{formatDate(p.created_at)}</dd></div>
            <div className="flex justify-between"><dt>Modified</dt><dd className="text-slate-800">{formatDate(p.updated_at)}</dd></div>
          </dl>
          <Select aria-label="Project status" value={p.status} onChange={(e) => setStatus.mutate(e.target.value as ProjectStatus)}>
            {Object.entries(STATUS_LABEL).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
          </Select>
          <div className="flex flex-wrap gap-2">
            <Button variant="secondary" size="sm" onClick={() => { setEditError(''); setEditing(true) }}><Pencil className="h-4 w-4" /> Edit</Button>
            <Button variant="secondary" size="sm" loading={dup.isPending} onClick={() => dup.mutate()}><Copy className="h-4 w-4" /> Duplicate</Button>
            <Button variant="ghost" size="sm" className="text-red-600" onClick={() => setDeleting(true)}><Trash2 className="h-4 w-4" /> Delete</Button>
          </div>
        </Card>
      </div>

      <Modal open={editing} onClose={() => setEditing(false)} title="Edit project" wide>
        {editError && <div className="mb-3"><Banner tone="red">{editError}</Banner></div>}
        <ProjectForm submitLabel="Save changes" defaultValues={p} onSubmit={async (v) => {
          try { await projectApi.update(pid, v); refresh(); toast.success('Project updated'); setEditing(false) } catch (e) { setEditError(errorMessage(e)) }
        }} />
      </Modal>
      <ConfirmDialog open={deleting} danger title="Delete project?" message="This permanently deletes the project with all its conversations, requirements, designs, versions and documents."
        confirmLabel="Delete project" busy={del.isPending} onConfirm={() => del.mutate()} onCancel={() => setDeleting(false)} />
    </div>
  )
}
