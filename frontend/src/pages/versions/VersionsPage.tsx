import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { GitCompare, RotateCcw } from 'lucide-react'
import { useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { ConfirmDialog } from '@/components/common/ConfirmDialog'
import { Badge, Banner, Button, Card, EmptyState, ErrorState, Modal, PageHeader, Select, Spinner, useToast } from '@/components/ui'
import { useProjectId } from '@/hooks/useProject'
import { errorMessage } from '@/services/api'
import { versionApi } from '@/services/endpoints'
import type { VersionMeta } from '@/types'
import { formatDateTime } from '@/utils/format'

const TYPE_LABEL: Record<string, string> = {
  requirements: 'Requirements', requirements_analysis: 'Analysis', tech_stack: 'Technology stack', architecture: 'Architecture', database_design: 'Database design',
  api_design: 'API design', behavior: 'Behavior', test_cases: 'Test cases', traceability: 'Trace links',
}
const short = (v: unknown) => { const s = typeof v === 'string' ? v : JSON.stringify(v); return s && s.length > 160 ? `${s.slice(0, 160)}…` : (s ?? '') }

export function VersionsPage() {
  const pid = useProjectId()
  const qc = useQueryClient()
  const toast = useToast()
  const [params, setParams] = useSearchParams()
  const type = params.get('type') ?? ''
  const [compareWith, setCompareWith] = useState<VersionMeta | null>(null)
  const [restoring, setRestoring] = useState<VersionMeta | null>(null)

  const q = useQuery({ queryKey: ['p', pid, 'versions', type], queryFn: () => versionApi.list(pid, type || undefined) })
  const cmp = useQuery({ queryKey: ['p', pid, 'versions', 'compare', compareWith?.id], queryFn: () => versionApi.compare(pid, compareWith?.id as string), enabled: Boolean(compareWith) })
  const restore = useMutation({
    mutationFn: (v: VersionMeta) => versionApi.restore(pid, v.id),
    onSuccess: () => { toast.success('Version restored'); setRestoring(null); qc.invalidateQueries({ queryKey: ['p', pid] }) }, onError: (e) => toast.error(errorMessage(e)),
  })

  return (
    <div className="space-y-4">
      <PageHeader title="Version history" description="Every AI generation, manual edit and restore is recorded. Compare any version with the current state and restore it." />
      <Select aria-label="Filter by artifact" className="w-56" value={type} onChange={(e) => (e.target.value ? setParams({ type: e.target.value }) : setParams({}))}>
        <option value="">All artifacts</option>{Object.entries(TYPE_LABEL).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
      </Select>
      {q.isLoading ? <Spinner /> : q.isError ? <ErrorState message={errorMessage(q.error)} onRetry={() => q.refetch()} /> : !q.data?.length ? <EmptyState title="No versions yet" description="Versions appear as soon as you generate or edit something." /> : (
        <Card className="divide-y divide-slate-100">
          {q.data.map((v) => (
            <div key={v.id} className="flex flex-wrap items-center justify-between gap-2 px-4 py-3">
              <div className="min-w-0"><div className="flex flex-wrap items-center gap-2"><span className="font-medium">{TYPE_LABEL[v.type] ?? v.type}</span><Badge tone="brand">v{v.version}</Badge><Badge tone={v.source === 'ai' ? 'blue' : v.source === 'user' ? 'green' : 'amber'}>{v.source}</Badge></div>
                <p className="text-xs text-slate-500">{v.note} · {formatDateTime(v.created_at)}</p></div>
              <div className="flex gap-1"><Button size="sm" variant="secondary" onClick={() => setCompareWith(v)}><GitCompare className="h-4 w-4" /> Compare to current</Button><Button size="sm" variant="ghost" onClick={() => setRestoring(v)}><RotateCcw className="h-4 w-4" /> Restore</Button></div>
            </div>))}
        </Card>
      )}

      <Modal open={Boolean(compareWith)} onClose={() => setCompareWith(null)} title={compareWith ? `${TYPE_LABEL[compareWith.type] ?? compareWith.type} v${compareWith.version} → current` : ''} wide>
        {cmp.isLoading ? <Spinner /> : cmp.isError ? <Banner tone="red">{errorMessage(cmp.error)}</Banner> : cmp.data && (
          <div className="space-y-3">
            {cmp.data.changes.length === 0 ? <Banner tone="green">This version is identical to the current state.</Banner> : <p className="text-sm text-slate-600">{cmp.data.changes.length} difference(s) between {cmp.data.from} and {cmp.data.to}.</p>}
            {cmp.data.affected.length > 0 && <Banner tone="amber"><strong>Potentially affected artifacts:</strong> {cmp.data.affected.map((a) => TYPE_LABEL[a] ?? a).join(', ')}</Banner>}
            <ul className="space-y-2">{cmp.data.changes.slice(0, 80).map((c, i) => (
              <li key={i} className="rounded border border-slate-200 p-2 text-xs"><div className="mb-1 flex items-center gap-2"><Badge tone={c.op === 'added' ? 'green' : c.op === 'removed' ? 'red' : 'amber'}>{c.op}</Badge><code className="break-all">{c.path}</code></div>
                {c.op !== 'added' && <p className="break-words text-red-700">− {short(c.before)}</p>}{c.op !== 'removed' && <p className="break-words text-emerald-700">+ {short(c.after)}</p>}</li>))}</ul>
          </div>
        )}
      </Modal>
      <ConfirmDialog open={Boolean(restoring)} title="Restore this version?" confirmLabel="Restore" busy={restore.isPending} onConfirm={() => restoring && restore.mutate(restoring)} onCancel={() => setRestoring(null)}
        message={`The current ${restoring ? TYPE_LABEL[restoring.type] ?? restoring.type : ''} will be replaced by version ${restoring?.version ?? ''}. The replaced state is also kept in history, and downstream artifacts may be marked as out of date.`} />
    </div>
  )
}
