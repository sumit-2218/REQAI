import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Trash2 } from 'lucide-react'
import { useState } from 'react'
import { GenerateButton } from '@/components/common/GenerateButton'
import { Badge, Banner, Button, Card, EmptyState, ErrorState, Input, PageHeader, ProgressBar, Select, Spinner, useToast } from '@/components/ui'
import { useProjectId } from '@/hooks/useProject'
import { errorMessage } from '@/services/api'
import { artifactApi } from '@/services/endpoints'
import type { TraceLink } from '@/types'

const LEVELS: [keyof ReturnType<typeof levelKeys>, string][] = [['behavior', 'Behavior'], ['api', 'API'], ['database', 'Database'], ['test', 'Tests']]
function levelKeys() { return { behavior: 0, api: 0, database: 0, test: 0 } }

function Chips({ items, tone }: { items: string[]; tone: 'blue' | 'green' | 'amber' | 'brand' }) {
  return items.length ? <div className="flex flex-wrap gap-1">{items.map((i) => <Badge key={i} tone={tone}>{i}</Badge>)}</div> : <span className="text-slate-300">—</span>
}

export function TraceabilityPage() {
  const pid = useProjectId()
  const qc = useQueryClient()
  const toast = useToast()
  const [impactId, setImpactId] = useState('')
  const [link, setLink] = useState<{ requirement_id: string; kind: TraceLink['kind']; target: string }>({ requirement_id: '', kind: 'behavior', target: '' })

  const m = useQuery({ queryKey: ['p', pid, 'matrix'], queryFn: () => artifactApi.matrix(pid) })
  const stored = useQuery({ queryKey: ['p', pid, 'artifact', 'traceability'], queryFn: () => artifactApi.get<{ links: TraceLink[] }>(pid, 'traceability') })
  const impact = useQuery({ queryKey: ['p', pid, 'impact', impactId], queryFn: () => artifactApi.impact(pid, impactId), enabled: Boolean(impactId) })
  const saveLinks = useMutation({
    mutationFn: (links: TraceLink[]) => artifactApi.put(pid, 'traceability', { links }, 'Edited trace links'),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['p', pid] }); toast.success('Links saved') }, onError: (e) => toast.error(errorMessage(e)),
  })

  if (m.isLoading) return <Spinner />
  if (m.isError || !m.data) return <ErrorState message={errorMessage(m.error)} onRetry={() => m.refetch()} />
  const mx = m.data
  if (mx.rows.length === 0) return <EmptyState title="No requirements to trace" description="Generate or add requirements first." />
  const links = stored.data?.data?.links ?? []

  return (
    <div className="space-y-5">
      <PageHeader title="Traceability" description="Requirement → Behavior → API → Database → Test case. The matrix is computed live from your artifacts; the AI can suggest links for gaps."
        actions={<GenerateButton pid={pid} task="traceability" label="Suggest links for gaps" variant="secondary" />} />
      <Card className="p-4">
        <h2 className="mb-3 font-semibold">Coverage — {mx.coverage.overall}% overall</h2>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">{LEVELS.map(([k, label]) => (
          <div key={k}><div className="mb-1 flex justify-between text-sm"><span>{label}</span><span className="text-slate-500">{mx.coverage[k]}%</span></div><ProgressBar value={mx.coverage[k]} /></div>))}</div>
      </Card>
      {mx.missing.length > 0 && <Banner tone="amber"><strong>{mx.missing.length} requirement(s) have gaps:</strong> {mx.missing.slice(0, 8).map((x) => `${x.req_id} (no ${x.missing.join(', ')})`).join('; ')}{mx.missing.length > 8 ? '…' : ''}</Banner>}
      <Card className="overflow-x-auto"><table className="w-full text-left text-sm"><thead className="bg-slate-50 text-xs uppercase text-slate-500"><tr><th className="px-3 py-2">Requirement</th><th className="px-3 py-2">Behavior</th><th className="px-3 py-2">API</th><th className="px-3 py-2">Database</th><th className="px-3 py-2">Tests</th></tr></thead>
        <tbody className="divide-y divide-slate-100">{mx.rows.map((r) => (
          <tr key={r.req_id} className={r.missing.length ? 'bg-amber-50/40' : ''}>
            <td className="px-3 py-2"><span className="font-mono text-xs">{r.req_id}</span> <span className="text-slate-700">{r.title}</span></td>
            <td className="px-3 py-2"><Chips items={r.behaviors} tone="blue" /></td><td className="px-3 py-2"><Chips items={r.apis} tone="green" /></td>
            <td className="px-3 py-2"><Chips items={r.entities} tone="amber" /></td><td className="px-3 py-2"><Chips items={r.tests} tone="brand" /></td>
          </tr>))}</tbody></table></Card>
      {Object.values(mx.orphans).some((x) => x.length) && (
        <Card className="p-4 text-sm"><h3 className="mb-1 font-semibold">Items not linked to any requirement</h3>
          {Object.entries(mx.orphans).filter(([, v]) => v.length).map(([k, v]) => <p key={k}><span className="capitalize text-slate-500">{k}:</span> {v.join(', ')}</p>)}</Card>
      )}

      <div className="grid gap-4 lg:grid-cols-2">
        <Card className="space-y-3 p-4">
          <h3 className="font-semibold">Change impact analysis</h3>
          <Select aria-label="Requirement to analyse" value={impactId} onChange={(e) => setImpactId(e.target.value)}><option value="">Choose a requirement…</option>{mx.rows.map((r) => <option key={r.req_id} value={r.req_id}>{r.req_id} — {r.title}</option>)}</Select>
          {impact.isLoading && <Spinner />}
          {impact.data && (
            <div className="space-y-2 text-sm">
              <p className="text-slate-500">Changing <strong>{impact.data.requirement}</strong> affects:</p>
              {([['Dependent requirements', impact.data.dependent_requirements, 'amber'], ['Behavior transitions', impact.data.behaviors, 'blue'], ['API endpoints', impact.data.apis, 'green'], ['Database entities', impact.data.entities, 'amber'], ['Test cases', impact.data.tests, 'brand']] as const).map(([label, items, tone]) => (
                <div key={label}><p className="mb-1 text-xs font-semibold uppercase text-slate-500">{label}</p><Chips items={[...items]} tone={tone} /></div>))}
            </div>
          )}
        </Card>
        <Card className="space-y-3 p-4">
          <h3 className="font-semibold">Manual & suggested links</h3>
          <form className="grid grid-cols-2 gap-2" onSubmit={(e) => { e.preventDefault(); if (link.requirement_id && link.target.trim()) saveLinks.mutate([...links, { ...link, target: link.target.trim(), source: 'manual' }]) }}>
            <Select aria-label="Link requirement" value={link.requirement_id} onChange={(e) => setLink({ ...link, requirement_id: e.target.value })}><option value="">Requirement…</option>{mx.rows.map((r) => <option key={r.req_id}>{r.req_id}</option>)}</Select>
            <Select aria-label="Link kind" value={link.kind} onChange={(e) => setLink({ ...link, kind: e.target.value as TraceLink['kind'] })}><option value="behavior">Behavior (T-001)</option><option value="api">API (API-001)</option><option value="database">Database (entity)</option><option value="test">Test (TC-001)</option></Select>
            <Input aria-label="Link target" className="col-span-2" placeholder="Target id or entity name" value={link.target} onChange={(e) => setLink({ ...link, target: e.target.value })} />
            <Button type="submit" size="sm" className="col-span-2" loading={saveLinks.isPending}>Add link</Button>
          </form>
          {links.length === 0 ? <p className="text-sm text-slate-500">No manual or AI-suggested links yet.</p> : (
            <ul className="divide-y divide-slate-100 text-sm">{links.map((l, i) => (
              <li key={i} className="flex items-center justify-between gap-2 py-1.5"><span><Badge tone="blue">{l.requirement_id}</Badge> → {l.kind}: <code>{l.target}</code> <Badge>{l.source}</Badge></span>
                <button aria-label="Remove link" className="text-slate-400 hover:text-red-600" onClick={() => saveLinks.mutate(links.filter((_, k) => k !== i))}><Trash2 className="h-4 w-4" /></button></li>))}</ul>
          )}
        </Card>
      </div>
    </div>
  )
}
