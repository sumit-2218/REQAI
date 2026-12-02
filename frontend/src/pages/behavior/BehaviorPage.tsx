import { useMutation } from '@tanstack/react-query'
import { CheckCircle2, ShieldCheck } from 'lucide-react'
import { ArtifactPage } from '@/components/common/ArtifactPage'
import { DiagramLoader } from '@/components/common/DiagramLoader'
import { Badge, Banner, Button, Card } from '@/components/ui'
import { useProjectId } from '@/hooks/useProject'
import { errorMessage } from '@/services/api'
import { artifactApi } from '@/services/endpoints'
import type { BehaviorModel } from '@/types'

function Validator({ pid, version }: { pid: string; version: number }) {
  const m = useMutation({ mutationFn: () => artifactApi.validateBehavior(pid), mutationKey: ['validate', pid, version] })
  return (
    <Card className="space-y-2 p-4">
      <div className="flex items-center justify-between"><h3 className="font-semibold">Model validation</h3><Button size="sm" variant="secondary" loading={m.isPending} onClick={() => m.mutate()}><ShieldCheck className="h-4 w-4" /> Validate model</Button></div>
      <p className="text-xs text-slate-500">Checks for unknown states, missing initial state, non-deterministic transitions, unreachable states and dead ends.</p>
      {m.isError && <Banner tone="red">{errorMessage(m.error)}</Banner>}
      {m.data && (m.data.issues.length === 0 ? <Banner tone="green"><CheckCircle2 className="mr-1 inline h-4 w-4" /> No structural issues found.</Banner> : (
        <ul className="space-y-1">{m.data.issues.map((i, k) => <li key={k} className="flex gap-2 text-sm"><Badge tone={i.severity === 'error' ? 'red' : 'amber'}>{i.severity}</Badge>{i.message}</li>)}</ul>
      ))}
    </Card>
  )
}

export function BehaviorPage() {
  const pid = useProjectId()
  return (
    <ArtifactPage<BehaviorModel> type="behavior" task="behavior" title="System behavior" noun="behavior model"
      description="How the system reacts to events: Current state → Event → Condition → Action → Next state."
      render={(d, { version }) => (
        <div className="space-y-5">
          <Card className="flex flex-wrap items-center gap-2 p-4"><h2 className="font-semibold">{d.name}</h2><Badge tone="brand">initial: {d.initial_state}</Badge><span className="text-sm text-slate-500">{d.states.length} states · {d.events.length} events · {d.transitions.length} transitions</span></Card>
          <DiagramLoader pid={pid} kind="behavior" field="state" title="State diagram" version={version} />
          <Validator pid={pid} version={version} />
          <div className="grid gap-3 md:grid-cols-2">
            <Card className="p-4"><h3 className="mb-2 font-semibold">States</h3><ul className="space-y-1 text-sm">{d.states.map((s) => <li key={s.name}><span className="font-medium">{s.name}</span> {s.is_final && <Badge tone="green">final</Badge>} <span className="text-slate-500">{s.description}</span></li>)}</ul></Card>
            <Card className="p-4"><h3 className="mb-2 font-semibold">Events</h3><ul className="space-y-1 text-sm">{d.events.map((e) => <li key={e.name}><span className="font-medium">{e.name}</span> <span className="text-slate-500">{e.description}</span></li>)}</ul></Card>
          </div>
          <Card className="overflow-x-auto"><table className="w-full text-left text-sm"><thead className="bg-slate-50 text-xs uppercase text-slate-500"><tr><th className="px-3 py-2">ID</th><th className="px-3 py-2">Current state</th><th className="px-3 py-2">Event</th><th className="px-3 py-2">Condition</th><th className="px-3 py-2">Action</th><th className="px-3 py-2">Next state</th><th className="px-3 py-2">Req.</th></tr></thead>
            <tbody className="divide-y divide-slate-100">{d.transitions.map((t) => <tr key={t.id}><td className="px-3 py-2 font-mono text-xs">{t.id}</td><td className="px-3 py-2">{t.from_state}</td><td className="px-3 py-2">{t.event}</td><td className="px-3 py-2 text-slate-600">{t.condition || '—'}</td><td className="px-3 py-2 text-slate-600">{t.action || '—'}</td><td className="px-3 py-2">{t.to_state}</td><td className="space-x-1 px-3 py-2">{t.requirement_ids.map((r) => <Badge key={r} tone="blue">{r}</Badge>)}</td></tr>)}</tbody></table></Card>
        </div>
      )} />
  )
}
