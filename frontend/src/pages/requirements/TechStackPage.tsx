import { ThumbsDown, ThumbsUp } from 'lucide-react'
import { ArtifactPage } from '@/components/common/ArtifactPage'
import { Badge, Card } from '@/components/ui'
import type { TechStack } from '@/types'

export function TechStackPage() {
  return (
    <ArtifactPage<TechStack> type="tech_stack" task="tech_stack" title="Technology stack" noun="technology stack"
      description="Recommended technologies for each layer, with reasons and trade-offs based on your requirements."
      render={(d) => (
        <div className="space-y-4">
          {d.summary && <Card className="p-4 text-sm text-slate-700">{d.summary}</Card>}
          <div className="grid gap-3 md:grid-cols-2">
            {d.choices.map((c, i) => (
              <Card key={`${c.category}-${i}`} className="space-y-2 p-4">
                <div className="flex items-center justify-between"><Badge tone="brand">{c.category}</Badge><h3 className="font-semibold">{c.technology}</h3></div>
                <p className="text-sm text-slate-600">{c.reason}</p>
                {c.advantages.length > 0 && <ul className="space-y-0.5 text-sm">{c.advantages.map((a, j) => <li key={j} className="flex gap-2 text-emerald-700"><ThumbsUp className="mt-0.5 h-3.5 w-3.5 shrink-0" aria-label="Advantage" /><span className="text-slate-700">{a}</span></li>)}</ul>}
                {c.disadvantages.length > 0 && <ul className="space-y-0.5 text-sm">{c.disadvantages.map((a, j) => <li key={j} className="flex gap-2 text-amber-700"><ThumbsDown className="mt-0.5 h-3.5 w-3.5 shrink-0" aria-label="Disadvantage" /><span className="text-slate-700">{a}</span></li>)}</ul>}
              </Card>
            ))}
          </div>
          {d.considerations.length > 0 && (
            <Card className="p-4"><h3 className="mb-2 font-semibold">Key considerations</h3>
              <dl className="grid gap-2 sm:grid-cols-2">{d.considerations.map((c, i) => <div key={i}><dt className="text-sm font-medium">{c.factor}</dt><dd className="text-sm text-slate-600">{c.note}</dd></div>)}</dl></Card>
          )}
        </div>
      )} />
  )
}
