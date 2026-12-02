import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { GenerateButton } from '@/components/common/GenerateButton'
import { RequirementView } from '@/components/common/RequirementView'
import { Badge, Banner, Button, Card, EmptyState, ErrorState, ListBlock, PageHeader, Spinner } from '@/components/ui'
import { useProject, useProjectId } from '@/hooks/useProject'
import { errorMessage } from '@/services/api'
import { requirementApi } from '@/services/endpoints'

export function RequirementsPage() {
  const pid = useProjectId()
  const project = useProject()
  const q = useQuery({ queryKey: ['p', pid, 'requirements'], queryFn: () => requirementApi.list(pid) })
  if (q.isLoading) return <Spinner />
  if (q.isError || !q.data) return <ErrorState message={errorMessage(q.error)} onRetry={() => q.refetch()} />
  const { analysis, functional, non_functional: nonFunctional } = q.data
  const all = [...functional, ...nonFunctional]
  const approved = all.filter((r) => r.status === 'approved').length
  const empty = all.length === 0

  return (
    <div className="space-y-6">
      <PageHeader title="Requirements" description="AI-generated analysis, functional and non-functional requirements. Review and approve them on the Review tab."
        actions={!empty ? <Link to={`/app/projects/${pid}/review`}><Button variant="secondary">Review & approve</Button></Link> : undefined} />
      {empty ? (
        <EmptyState title="No requirements yet" description={`REQAI will analyze ${project.data ? `“${project.data.name}”` : 'your idea'}, then write functional and non-functional requirements with acceptance criteria. This runs on your local model and can take a few minutes.`}
          action={<GenerateButton pid={pid} task="requirements" label="Generate requirements" />} />
      ) : (
        <>
          {q.data.stale && <Banner tone="amber">Requirements changed since the technical designs were generated. Open each design tab to regenerate it.</Banner>}
          <div className="flex flex-wrap items-start gap-3">
            <GenerateButton pid={pid} task="requirements" variant="secondary" label="Regenerate requirements"
              confirmText={approved ? `Approved and manually added requirements (${approved} approved) are kept. All other requirements are replaced by a new AI result.` : 'The current AI-generated requirements will be replaced by a new result. Earlier versions stay in the version history.'} />
            {approved > 0 && <GenerateButton pid={pid} task="requirements" variant="secondary" label="Replace including approved" options={{ overwrite_approved: true }}
              confirmText={`This will overwrite ALL requirements, including the ${approved} you approved. They remain available in the version history. Continue?`} />}
          </div>
          {analysis && (
            <Card className="space-y-4 p-5">
              <div><h2 className="text-lg font-semibold">Project analysis</h2><p className="mt-1 text-sm text-slate-700">{analysis.project_overview}</p></div>
              {analysis.actors.length > 0 && (
                <div><h4 className="mb-1 text-sm font-semibold">Actors</h4>
                  <div className="flex flex-wrap gap-2">{analysis.actors.map((a) => <div key={a.name} className="rounded-lg bg-slate-50 px-3 py-1.5 text-sm"><Badge tone="brand">{a.name}</Badge> <span className="text-slate-600">{a.description}</span></div>)}</div></div>
              )}
              <div className="grid gap-4 md:grid-cols-2">
                <ListBlock title="Business rules" items={analysis.business_rules} /><ListBlock title="Assumptions" items={analysis.assumptions} />
                <ListBlock title="Constraints" items={analysis.constraints} /><ListBlock title="Dependencies" items={analysis.dependencies} />
                <ListBlock title="Missing requirements" items={analysis.missing_requirements} /><ListBlock title="Potential conflicts" items={analysis.potential_conflicts} />
                <ListBlock title="Ambiguities" items={analysis.ambiguities} />
              </div>
              {analysis.ambiguities.length + analysis.missing_requirements.length > 0 && <Link className="text-sm text-brand-600 hover:underline" to={`/app/projects/${pid}/clarifications`}>Answer clarification questions →</Link>}
            </Card>
          )}
          <section><h2 className="mb-3 text-lg font-semibold">Functional requirements ({functional.length})</h2><div className="space-y-3">{functional.map((r) => <RequirementView key={r.id} r={r} />)}</div></section>
          <section><h2 className="mb-3 text-lg font-semibold">Non-functional requirements ({nonFunctional.length})</h2><div className="space-y-3">{nonFunctional.map((r) => <RequirementView key={r.id} r={r} />)}</div></section>
        </>
      )}
    </div>
  )
}
