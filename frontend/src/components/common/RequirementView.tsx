import type { ReactNode } from 'react'
import { Badge, priorityTone, statusTone } from '@/components/ui'
import type { Requirement } from '@/types'

export function RequirementView({ r, actions, compact }: { r: Requirement; actions?: ReactNode; compact?: boolean }) {
  return (
    <div className="card p-4">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            <span className="rounded bg-slate-100 px-1.5 py-0.5 font-mono text-xs text-slate-600">{r.req_id}</span>
            <h3 className="font-semibold text-slate-900">{r.title}</h3>
          </div>
          <div className="mt-1 flex flex-wrap gap-1.5">
            <Badge tone={priorityTone(r.priority)}>{r.priority}</Badge>
            <Badge tone="brand">{r.category}</Badge>
            {r.kind === 'functional' && r.actor && <Badge>{r.actor}</Badge>}
            <Badge tone={statusTone(r.status)}>{r.status}</Badge>
            {r.source === 'manual' && <Badge tone="blue">manual</Badge>}
            {r.depends_on.length > 0 && <Badge tone="amber">depends on {r.depends_on.join(', ')}</Badge>}
          </div>
        </div>
        {actions && <div className="flex flex-wrap items-center gap-1">{actions}</div>}
      </div>
      {!compact && (
        <>
          {r.description && <p className="mt-2 text-sm text-slate-700">{r.description}</p>}
          {r.acceptance_criteria.length > 0 && (
            <div className="mt-2">
              <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">Acceptance criteria</p>
              <ul className="mt-1 list-disc space-y-0.5 pl-5 text-sm text-slate-600">{r.acceptance_criteria.map((c, i) => <li key={i}>{c}</li>)}</ul>
            </div>
          )}
        </>
      )}
    </div>
  )
}
