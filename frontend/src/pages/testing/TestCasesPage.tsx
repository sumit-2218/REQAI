import { useMemo, useState } from 'react'
import { ArtifactPage } from '@/components/common/ArtifactPage'
import { Badge, Card, Select, priorityTone } from '@/components/ui'
import type { TestCases } from '@/types'

function List({ d }: { d: TestCases }) {
  const [prio, setPrio] = useState('')
  const [type, setType] = useState('')
  const [req, setReq] = useState('')
  const types = useMemo(() => [...new Set(d.test_cases.map((t) => t.test_type))], [d])
  const reqs = useMemo(() => [...new Set(d.test_cases.map((t) => t.requirement_id))].sort(), [d])
  const shown = d.test_cases.filter((t) => (!prio || t.priority === prio) && (!type || t.test_type === type) && (!req || t.requirement_id === req))
  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center gap-2">
        <Select aria-label="Filter by requirement" className="w-40" value={req} onChange={(e) => setReq(e.target.value)}><option value="">All requirements</option>{reqs.map((r) => <option key={r}>{r}</option>)}</Select>
        <Select aria-label="Filter by priority" className="w-36" value={prio} onChange={(e) => setPrio(e.target.value)}><option value="">All priorities</option><option>High</option><option>Medium</option><option>Low</option></Select>
        <Select aria-label="Filter by type" className="w-40" value={type} onChange={(e) => setType(e.target.value)}><option value="">All types</option>{types.map((t) => <option key={t}>{t}</option>)}</Select>
        <span className="text-sm text-slate-500">{shown.length} of {d.test_cases.length} tests</span>
      </div>
      {shown.map((t) => (
        <Card key={t.id} className="p-4">
          <div className="flex flex-wrap items-center gap-2"><span className="rounded bg-slate-100 px-1.5 py-0.5 font-mono text-xs">{t.id}</span><h3 className="font-semibold">{t.scenario}</h3></div>
          <div className="mt-1 flex flex-wrap gap-1.5"><Badge tone="blue">{t.requirement_id}</Badge><Badge tone={priorityTone(t.priority)}>{t.priority}</Badge><Badge tone="brand">{t.test_type}</Badge></div>
          <div className="mt-3 grid gap-3 text-sm md:grid-cols-3">
            <div><h4 className="font-semibold">Preconditions</h4><ul className="list-disc pl-5 text-slate-600">{t.preconditions.map((x, i) => <li key={i}>{x}</li>)}</ul></div>
            <div><h4 className="font-semibold">Steps</h4><ol className="list-decimal pl-5 text-slate-600">{t.steps.map((x, i) => <li key={i}>{x}</li>)}</ol></div>
            <div><h4 className="font-semibold">Expected results</h4><ul className="list-disc pl-5 text-slate-600">{t.expected_results.map((x, i) => <li key={i}>{x}</li>)}</ul></div>
          </div>
        </Card>
      ))}
    </div>
  )
}

export function TestCasesPage() {
  return <ArtifactPage<TestCases> type="test_cases" task="test_cases" title="Test cases" noun="test cases" description="Test cases derived from your requirements: scenario, preconditions, steps, expected results, priority and type." render={(d) => <List d={d} />} />
}
