import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Check, Pencil, Plus, RotateCcw, Sparkles, Trash2, X } from 'lucide-react'
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { ConfirmDialog } from '@/components/common/ConfirmDialog'
import { RequirementForm } from '@/components/common/RequirementForm'
import { RequirementView } from '@/components/common/RequirementView'
import { Badge, Banner, Button, EmptyState, ErrorState, Input, Modal, PageHeader, Select, Spinner, Tabs, useToast } from '@/components/ui'
import { useProjectId } from '@/hooks/useProject'
import { errorMessage } from '@/services/api'
import { requirementApi } from '@/services/endpoints'
import type { RefineResult, ReqStatus, Requirement } from '@/types'
import { formatDateTime } from '@/utils/format'

type Tab = 'functional' | 'non_functional' | 'changes'

function Compare({ label, before, after }: { label: string; before?: string; after?: string }) {
  if ((before ?? '') === (after ?? '')) return null
  return (
    <div className="grid gap-2 sm:grid-cols-2">
      <div className="rounded bg-red-50 p-2 text-sm"><p className="text-[11px] font-semibold uppercase text-red-700">Current {label}</p><p className="whitespace-pre-wrap">{before || '—'}</p></div>
      <div className="rounded bg-emerald-50 p-2 text-sm"><p className="text-[11px] font-semibold uppercase text-emerald-700">Proposed {label}</p><p className="whitespace-pre-wrap">{after || '—'}</p></div>
    </div>
  )
}

export function ReviewPage() {
  const pid = useProjectId()
  const qc = useQueryClient()
  const toast = useToast()
  const [tab, setTab] = useState<Tab>('functional')
  const [filter, setFilter] = useState<'all' | ReqStatus>('all')
  const [editing, setEditing] = useState<Requirement | null>(null)
  const [adding, setAdding] = useState(false)
  const [deleting, setDeleting] = useState<Requirement | null>(null)
  const [refining, setRefining] = useState<Requirement | null>(null)
  const [instruction, setInstruction] = useState('Make it clearer and more testable')
  const [proposal, setProposal] = useState<RefineResult | null>(null)

  const q = useQuery({ queryKey: ['p', pid, 'requirements'], queryFn: () => requirementApi.list(pid) })
  const changes = useQuery({ queryKey: ['p', pid, 'requirements', 'changes'], queryFn: () => requirementApi.changes(pid), enabled: tab === 'changes' })
  const refresh = () => qc.invalidateQueries({ queryKey: ['p', pid] })

  const setStatus = useMutation({ mutationFn: (v: { id: string; status: ReqStatus }) => requirementApi.update(pid, v.id, { status: v.status }), onSuccess: refresh, onError: (e) => toast.error(errorMessage(e)) })
  const bulk = useMutation({ mutationFn: (s: ReqStatus) => requirementApi.bulkStatus(pid, s), onSuccess: (r) => { toast.success(`${r.updated} requirement(s) approved`); refresh() }, onError: (e) => toast.error(errorMessage(e)) })
  const del = useMutation({ mutationFn: (id: string) => requirementApi.remove(pid, id), onSuccess: () => { setDeleting(null); refresh() }, onError: (e) => toast.error(errorMessage(e)) })
  const refine = useMutation({ mutationFn: (v: { id: string; instruction: string }) => requirementApi.refine(pid, v.id, v.instruction), onSuccess: setProposal })
  const apply = useMutation({
    mutationFn: (p: RefineResult) => { const was = refining; return requirementApi.update(pid, was?.id ?? '', { ...p.proposal, ...(was?.status === 'approved' ? { status: 'draft' as const } : {}) }) },
    onSuccess: () => { toast.success('Refinement applied'); closeRefine(); refresh() }, onError: (e) => toast.error(errorMessage(e)),
  })
  const closeRefine = () => { setRefining(null); setProposal(null); refine.reset() }

  if (q.isLoading) return <Spinner />
  if (q.isError || !q.data) return <ErrorState message={errorMessage(q.error)} onRetry={() => q.refetch()} />
  const all = [...q.data.functional, ...q.data.non_functional]
  if (all.length === 0) return <EmptyState title="Nothing to review yet" description="Generate requirements first, or add your own manually." action={<div className="flex gap-2"><Link to={`/app/projects/${pid}/requirements`}><Button>Generate requirements</Button></Link><Button variant="secondary" onClick={() => setAdding(true)}>Add manually</Button></div>} />
  const list = (tab === 'non_functional' ? q.data.non_functional : q.data.functional).filter((r) => filter === 'all' || r.status === filter)
  const drafts = all.filter((r) => r.status === 'draft').length
  const approved = all.filter((r) => r.status === 'approved').length

  return (
    <div className="space-y-4">
      <PageHeader title="Review & approval" description="Edit, refine with AI, approve or reject each requirement. Approved requirements are protected from being overwritten."
        actions={<><Badge tone="green">{approved} approved</Badge><Badge>{drafts} draft</Badge><Button variant="secondary" size="sm" onClick={() => setAdding(true)}><Plus className="h-4 w-4" /> Add</Button>
          <Button size="sm" disabled={drafts === 0} loading={bulk.isPending} onClick={() => bulk.mutate('approved')}><Check className="h-4 w-4" /> Approve all drafts</Button></>} />
      <Tabs<Tab> value={tab} onChange={setTab} tabs={[{ id: 'functional', label: `Functional (${q.data.functional.length})` }, { id: 'non_functional', label: `Non-functional (${q.data.non_functional.length})` }, { id: 'changes', label: 'Change history' }]} />

      {tab === 'changes' ? (
        changes.isLoading ? <Spinner /> : !changes.data?.length ? <EmptyState title="No changes recorded" /> : (
          <ul className="divide-y divide-slate-100 rounded-xl border border-slate-200 bg-white">
            {changes.data.map((c) => (
              <li key={c.id} className="flex items-center justify-between gap-3 px-4 py-2.5 text-sm"><span><Badge tone="brand" className="mr-2">{c.action}</Badge>{c.summary}</span><span className="shrink-0 text-xs text-slate-400">{formatDateTime(c.created_at)}</span></li>
            ))}
          </ul>
        )
      ) : (
        <>
          <div className="flex items-center gap-2"><label htmlFor="status-filter" className="text-sm text-slate-500">Show</label>
            <Select id="status-filter" className="w-40" value={filter} onChange={(e) => setFilter(e.target.value as 'all' | ReqStatus)}><option value="all">All</option><option value="draft">Draft</option><option value="approved">Approved</option><option value="rejected">Rejected</option></Select></div>
          {list.length === 0 ? <p className="py-6 text-center text-sm text-slate-500">No requirements match this filter.</p> : list.map((r) => (
            <RequirementView key={r.id} r={r} actions={<>
              {r.status !== 'approved' && <Button size="sm" variant="secondary" onClick={() => setStatus.mutate({ id: r.id, status: 'approved' })}><Check className="h-4 w-4 text-emerald-600" /> Approve</Button>}
              {r.status !== 'rejected' && <Button size="sm" variant="secondary" onClick={() => setStatus.mutate({ id: r.id, status: 'rejected' })}><X className="h-4 w-4 text-red-600" /> Reject</Button>}
              {r.status !== 'draft' && <Button size="sm" variant="ghost" aria-label={`Reset ${r.req_id} to draft`} onClick={() => setStatus.mutate({ id: r.id, status: 'draft' })}><RotateCcw className="h-4 w-4" /></Button>}
              <Button size="sm" variant="ghost" aria-label={`Edit ${r.req_id}`} onClick={() => setEditing(r)}><Pencil className="h-4 w-4" /></Button>
              <Button size="sm" variant="ghost" aria-label={`Refine ${r.req_id} with AI`} onClick={() => { setRefining(r); setProposal(null); refine.reset() }}><Sparkles className="h-4 w-4 text-brand-600" /></Button>
              <Button size="sm" variant="ghost" aria-label={`Delete ${r.req_id}`} onClick={() => setDeleting(r)}><Trash2 className="h-4 w-4 text-red-500" /></Button>
            </>} />
          ))}
        </>
      )}

      <Modal open={Boolean(editing)} onClose={() => setEditing(null)} title={`Edit ${editing?.req_id ?? ''}`} wide>
        {editing && <>
          {editing.status === 'approved' && <div className="mb-3"><Banner tone="amber">This requirement is approved. Saving changes keeps its status; review whether it still needs approval.</Banner></div>}
          <RequirementForm initial={editing} functional={editing.kind === 'functional'} submitLabel="Save changes" onSubmit={async (p) => {
            try { await requirementApi.update(pid, editing.id, p); toast.success('Requirement updated'); setEditing(null); refresh() } catch (e) { toast.error(errorMessage(e)) }
          }} />
        </>}
      </Modal>
      <Modal open={adding} onClose={() => setAdding(false)} title={`Add ${tab === 'non_functional' ? 'non-functional' : 'functional'} requirement`} wide>
        <RequirementForm functional={tab !== 'non_functional'} submitLabel="Add requirement" onSubmit={async (p) => {
          try { await requirementApi.create(pid, { ...p, kind: tab === 'non_functional' ? 'non_functional' : 'functional' }); toast.success('Requirement added'); setAdding(false); refresh() } catch (e) { toast.error(errorMessage(e)) }
        }} />
      </Modal>
      <ConfirmDialog open={Boolean(deleting)} danger title={`Delete ${deleting?.req_id ?? ''}?`} message="The requirement is removed from this project. The deletion is recorded in the change history and the previous state can be restored from the version history."
        confirmLabel="Delete" busy={del.isPending} onConfirm={() => deleting && del.mutate(deleting.id)} onCancel={() => setDeleting(null)} />

      <Modal open={Boolean(refining)} onClose={closeRefine} title={`Refine ${refining?.req_id ?? ''} with AI`} wide
        footer={proposal ? <><Button variant="secondary" onClick={() => setProposal(null)}>Try another instruction</Button><Button loading={apply.isPending} onClick={() => apply.mutate(proposal)}>Apply proposal</Button></> : undefined}>
        {!proposal ? (
          <form className="space-y-3" onSubmit={(e) => { e.preventDefault(); if (refining && instruction.trim()) refine.mutate({ id: refining.id, instruction: instruction.trim() }) }}>
            <p className="text-sm text-slate-600">Tell the AI how to improve this requirement. You will see a proposal and decide whether to apply it — nothing is changed until you do.</p>
            <Input aria-label="Refinement instruction" value={instruction} onChange={(e) => setInstruction(e.target.value)} />
            {refine.isError && <Banner tone="red">{errorMessage(refine.error)}</Banner>}
            <Button type="submit" loading={refine.isPending}><Sparkles className="h-4 w-4" /> Generate proposal</Button>
            {refine.isPending && <p className="text-xs text-slate-500">The local model is working — this can take up to a minute.</p>}
          </form>
        ) : (
          <div className="space-y-3">
            {proposal.status_warning && <Banner tone="amber">{proposal.status_warning}</Banner>}
            <Compare label="title" before={proposal.current.title} after={proposal.proposal.title} />
            <Compare label="description" before={proposal.current.description} after={proposal.proposal.description} />
            <Compare label="priority" before={proposal.current.priority} after={proposal.proposal.priority} />
            <Compare label="acceptance criteria" before={proposal.current.acceptance_criteria?.join('\n')} after={proposal.proposal.acceptance_criteria?.join('\n')} />
          </div>
        )}
      </Modal>
    </div>
  )
}
