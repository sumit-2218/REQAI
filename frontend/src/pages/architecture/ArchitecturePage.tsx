import { ArtifactPage } from '@/components/common/ArtifactPage'
import { DiagramLoader } from '@/components/common/DiagramLoader'
import { Badge, Card } from '@/components/ui'
import type { Architecture } from '@/types'

export function ArchitecturePage() {
  return (
    <ArtifactPage<Architecture> type="architecture" task="architecture" title="System architecture" noun="architecture"
      description="High-level components, responsibilities, communication, data flow and deployment."
      render={(d, { pid, version }) => {
        const name = (id: string) => d.components.find((c) => c.id === id)?.name ?? id
        return (
          <div className="space-y-5">
            <Card className="p-4"><div className="flex flex-wrap items-center gap-2"><h2 className="font-semibold">Overview</h2>{d.style && <Badge tone="brand">{d.style}</Badge>}</div><p className="mt-1 text-sm text-slate-700">{d.summary}</p></Card>
            <DiagramLoader pid={pid} kind="architecture" field="architecture" title="Architecture diagram" version={version} />
            <section><h2 className="mb-2 text-lg font-semibold">Components</h2>
              <div className="grid gap-3 md:grid-cols-2">{d.components.map((c) => (
                <Card key={c.id} className="p-4"><div className="flex items-center justify-between gap-2"><h3 className="font-semibold">{c.name}</h3><Badge>{c.type}</Badge></div>
                  <p className="mt-1 text-sm text-slate-600">{c.responsibility}</p>
                  {c.technologies.length > 0 && <div className="mt-2 flex flex-wrap gap-1">{c.technologies.map((t) => <Badge key={t} tone="blue">{t}</Badge>)}</div>}</Card>
              ))}</div></section>
            {d.connections.length > 0 && (
              <section><h2 className="mb-2 text-lg font-semibold">Communication</h2>
                <Card className="overflow-x-auto"><table className="w-full text-left text-sm"><thead className="bg-slate-50 text-xs uppercase text-slate-500"><tr><th className="px-3 py-2">From</th><th className="px-3 py-2">To</th><th className="px-3 py-2">Protocol</th><th className="px-3 py-2">Description</th></tr></thead>
                  <tbody className="divide-y divide-slate-100">{d.connections.map((c, i) => <tr key={i}><td className="px-3 py-2">{name(c.source)}</td><td className="px-3 py-2">{name(c.target)}</td><td className="px-3 py-2">{c.protocol}</td><td className="px-3 py-2 text-slate-600">{c.description}</td></tr>)}</tbody></table></Card></section>
            )}
            {d.data_flows.length > 0 && (
              <section><h2 className="mb-2 text-lg font-semibold">Data flow</h2><div className="grid gap-3 md:grid-cols-2">{d.data_flows.map((f) => (
                <Card key={f.name} className="p-4"><h3 className="font-semibold">{f.name}</h3><ol className="mt-1 list-decimal space-y-0.5 pl-5 text-sm text-slate-700">{f.steps.map((s, i) => <li key={i}>{s}</li>)}</ol></Card>))}</div></section>
            )}
            <section><h2 className="mb-2 text-lg font-semibold">Deployment</h2>
              {d.deployment_description && <p className="mb-2 text-sm text-slate-700">{d.deployment_description}</p>}
              <div className="grid gap-3 md:grid-cols-3">{d.deployment_nodes.map((n) => (
                <Card key={n.name} className="p-4"><h3 className="font-semibold">{n.name}</h3><p className="text-sm text-slate-600">{n.description}</p>
                  <div className="mt-2 flex flex-wrap gap-1">{n.components.map((c) => <Badge key={c}>{c}</Badge>)}</div></Card>))}</div></section>
          </div>
        )
      }} />
  )
}
