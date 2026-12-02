import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { GenerateButton } from '@/components/common/GenerateButton'
import { Badge, Button, Card, EmptyState, ErrorState, PageHeader, Spinner, Textarea, statusTone, useToast } from '@/components/ui'
import { useProjectId } from '@/hooks/useProject'
import { errorMessage } from '@/services/api'
import { clarificationApi, requirementApi } from '@/services/endpoints'
import type { Clarification } from '@/types'
import { formatDateTime } from '@/utils/format'

function QuestionCard({ c, pid }: { c: Clarification; pid: string }) {
  const qc = useQueryClient()
  const toast = useToast()
  const [answer, setAnswer] = useState(c.answer)
  const save = useMutation({
    mutationFn: (status?: 'answered' | 'skipped' | 'open') => clarificationApi.answer(pid, c.id, answer, status),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['p', pid, 'clarifications'] }); toast.success('Saved') },
    onError: (e) => toast.error(errorMessage(e)),
  })
  const del = useMutation({ mutationFn: () => clarificationApi.remove(pid, c.id), onSuccess: () => qc.invalidateQueries({ queryKey: ['p', pid, 'clarifications'] }) })
  return (
    <Card className="space-y-3 p-4">
      <div className="flex items-start justify-between gap-2"><h3 className="font-semibold text-slate-900">{c.question}</h3><Badge tone={statusTone(c.status === 'answered' ? 'approved' : c.status === 'skipped' ? 'draft' : 'open')}>{c.status}</Badge></div>
      {c.reason && <p className="text-sm text-slate-500"><span className="font-medium text-slate-700">Why we ask:</span> {c.reason}</p>}
      {c.suggested_answers.length > 0 && (
        <div className="flex flex-wrap gap-2" aria-label="Suggested answers">
          {c.suggested_answers.map((s) => <button key={s} type="button" onClick={() => setAnswer(s)} className="rounded-full border border-slate-300 bg-white px-3 py-1 text-xs text-slate-700 hover:border-brand-500 hover:text-brand-700">{s}</button>)}
        </div>
      )}
      <Textarea aria-label={`Answer to: ${c.question}`} rows={2} placeholder="Your answer…" value={answer} onChange={(e) => setAnswer(e.target.value)} />
      <div className="flex flex-wrap items-center gap-2">
        <Button size="sm" disabled={!answer.trim()} loading={save.isPending} onClick={() => save.mutate('answered')}>Save answer</Button>
        {c.status !== 'skipped' && <Button size="sm" variant="secondary" onClick={() => save.mutate('skipped')}>Skip</Button>}
        {c.status !== 'open' && <Button size="sm" variant="ghost" onClick={() => save.mutate('open')}>Reopen</Button>}
        <Button size="sm" variant="ghost" className="ml-auto text-red-600" onClick={() => del.mutate()}>Delete</Button>
        {c.answered_at && <span className="text-xs text-slate-400">answered {formatDateTime(c.answered_at)}</span>}
      </div>
    </Card>
  )
}

export function ClarificationsPage() {
  const pid = useProjectId()
  const reqs = useQuery({ queryKey: ['p', pid, 'requirements'], queryFn: () => requirementApi.list(pid) })
  const q = useQuery({ queryKey: ['p', pid, 'clarifications'], queryFn: () => clarificationApi.list(pid) })
  if (q.isLoading || reqs.isLoading) return <Spinner />
  if (q.isError) return <ErrorState message={errorMessage(q.error)} onRetry={() => q.refetch()} />
  const items = q.data ?? []
  const open = items.filter((c) => c.status === 'open')
  const history = items.filter((c) => c.status !== 'open')
  const answered = items.filter((c) => c.status === 'answered').length
  const hasReqs = (reqs.data?.functional.length ?? 0) > 0

  return (
    <div className="space-y-6">
      <PageHeader title="Clarifications" description="Questions the AI needs answered to remove ambiguity. Your answers are used when requirements are regenerated."
        actions={hasReqs ? <GenerateButton pid={pid} task="clarifications" label={items.length ? 'Ask more questions' : 'Generate questions'} variant="secondary" /> : undefined} />
      {!hasReqs ? (
        <EmptyState title="Generate requirements first" description="Clarification questions are based on the analysis of your requirements." action={<Link to={`/app/projects/${pid}/requirements`}><Button>Go to requirements</Button></Link>} />
      ) : items.length === 0 ? (
        <EmptyState title="No questions yet" description="Let the AI inspect the requirements for gaps, conflicts and unclear points." action={<GenerateButton pid={pid} task="clarifications" label="Generate questions" />} />
      ) : (
        <>
          <section className="space-y-3"><h2 className="text-lg font-semibold">Open questions ({open.length})</h2>
            {open.length === 0 ? <p className="text-sm text-slate-500">All questions are answered or skipped.</p> : open.map((c) => <QuestionCard key={c.id} c={c} pid={pid} />)}</section>
          <Card className="flex flex-wrap items-center justify-between gap-3 p-4">
            <div><h3 className="font-semibold">Apply your answers</h3><p className="text-sm text-slate-500">{answered} answered question(s) will guide the regenerated requirements. Approved requirements are never overwritten without confirmation.</p></div>
            <GenerateButton pid={pid} task="requirements" label="Regenerate requirements with answers" options={{ use_clarifications: true }} disabled={answered === 0}
              confirmText="Requirements will be regenerated using your answers. Approved and manually added requirements are kept; all other requirements are replaced." />
          </Card>
          {history.length > 0 && <section className="space-y-3"><h2 className="text-lg font-semibold">History ({history.length})</h2>{history.map((c) => <QuestionCard key={c.id} c={c} pid={pid} />)}</section>}
        </>
      )}
    </div>
  )
}
