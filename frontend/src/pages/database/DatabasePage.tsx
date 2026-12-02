import { Key } from 'lucide-react'
import { ArtifactPage } from '@/components/common/ArtifactPage'
import { DiagramLoader } from '@/components/common/DiagramLoader'
import { Badge, Card } from '@/components/ui'
import type { DatabaseDesign } from '@/types'

export function DatabasePage() {
  return (
    <ArtifactPage<DatabaseDesign> type="database_design" task="database_design" title="Database design" noun="database design"
      description="Entities, fields, keys, relationships, indexes and constraints, with an ER diagram."
      render={(d, { pid, version }) => (
        <div className="space-y-5">
          <Card className="flex items-center gap-2 p-4"><h2 className="font-semibold">Database</h2><Badge tone="brand">{d.database_type}</Badge><span className="text-sm text-slate-500">{d.entities.length} entities · {d.relationships.length} relationships</span></Card>
          <DiagramLoader pid={pid} kind="database_design" field="er" title="ER diagram" version={version} />
          {d.entities.map((e) => (
            <Card key={e.name} className="overflow-hidden">
              <div className="border-b border-slate-100 p-4"><div className="flex flex-wrap items-center gap-2"><h3 className="text-lg font-semibold">{e.name}</h3>{e.requirement_ids.map((r) => <Badge key={r} tone="blue">{r}</Badge>)}</div><p className="text-sm text-slate-600">{e.description}</p></div>
              <div className="overflow-x-auto"><table className="w-full text-left text-sm"><thead className="bg-slate-50 text-xs uppercase text-slate-500"><tr><th className="px-3 py-2">Field</th><th className="px-3 py-2">Type</th><th className="px-3 py-2">Flags</th><th className="px-3 py-2">Description</th></tr></thead>
                <tbody className="divide-y divide-slate-100">{e.fields.map((f) => (
                  <tr key={f.name}><td className="px-3 py-2 font-mono text-xs">{f.primary_key && <Key className="mr-1 inline h-3 w-3 text-amber-500" aria-label="Primary key" />}{f.name}</td><td className="px-3 py-2 text-slate-600">{f.type}</td>
                    <td className="space-x-1 px-3 py-2">{f.required && <Badge>required</Badge>}{f.unique && <Badge tone="blue">unique</Badge>}{f.primary_key && <Badge tone="amber">PK</Badge>}</td><td className="px-3 py-2 text-slate-600">{f.description}</td></tr>))}</tbody></table></div>
              {(e.indexes.length > 0 || e.constraints.length > 0) && (
                <div className="grid gap-3 p-4 text-sm md:grid-cols-2">
                  {e.indexes.length > 0 && <div><h4 className="font-semibold">Indexes</h4><ul className="list-disc pl-5 text-slate-600">{e.indexes.map((i, k) => <li key={k}><code>{i.fields.join(', ')}</code>{i.unique ? ' (unique)' : ''} — {i.reason}</li>)}</ul></div>}
                  {e.constraints.length > 0 && <div><h4 className="font-semibold">Constraints</h4><ul className="list-disc pl-5 text-slate-600">{e.constraints.map((c, k) => <li key={k}>{c}</li>)}</ul></div>}
                </div>
              )}
            </Card>
          ))}
          {d.relationships.length > 0 && (
            <Card className="overflow-x-auto"><table className="w-full text-left text-sm"><thead className="bg-slate-50 text-xs uppercase text-slate-500"><tr><th className="px-3 py-2">From</th><th className="px-3 py-2">Type</th><th className="px-3 py-2">To</th><th className="px-3 py-2">Via</th><th className="px-3 py-2">Description</th></tr></thead>
              <tbody className="divide-y divide-slate-100">{d.relationships.map((r, i) => <tr key={i}><td className="px-3 py-2">{r.from_entity}</td><td className="px-3 py-2"><Badge>{r.type}</Badge></td><td className="px-3 py-2">{r.to_entity}</td><td className="px-3 py-2 font-mono text-xs">{r.via_field}</td><td className="px-3 py-2 text-slate-600">{r.description}</td></tr>)}</tbody></table></Card>
          )}
        </div>
      )} />
  )
}
