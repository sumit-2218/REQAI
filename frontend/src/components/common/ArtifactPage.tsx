import { useQuery, useQueryClient } from '@tanstack/react-query'
import { Code2, History } from 'lucide-react'
import { useState, type ReactNode } from 'react'
import { Link } from 'react-router-dom'
import { Badge, Banner, Button, EmptyState, ErrorState, PageHeader, Spinner, useToast } from '@/components/ui'
import { GenerateButton } from './GenerateButton'
import { JsonEditorModal } from './JsonEditorModal'
import { useProjectId } from '@/hooks/useProject'
import { errorMessage } from '@/services/api'
import { artifactApi } from '@/services/endpoints'
import { formatDateTime } from '@/utils/format'

interface Props<T> {
  type: string
  task: string
  title: string
  description: string
  noun: string
  render: (data: T, ctx: { pid: string; version: number }) => ReactNode
  extraActions?: ReactNode
}

/** Shared shell for every generated artifact: loading/empty/error states, generate/regenerate, stale warning, JSON editing, version link. */
export function ArtifactPage<T>({ type, task, title, description, noun, render, extraActions }: Props<T>) {
  const pid = useProjectId()
  const qc = useQueryClient()
  const toast = useToast()
  const [editing, setEditing] = useState(false)
  const q = useQuery({ queryKey: ['p', pid, 'artifact', type], queryFn: () => artifactApi.get<T>(pid, type) })
  const art = q.data

  const header = (
    <PageHeader title={title} description={description}
      actions={art?.data ? (
        <>
          <Badge tone="brand">v{art.version}</Badge>
          {art.updated_at && <span className="text-xs text-slate-400">{formatDateTime(art.updated_at)}</span>}
          <Link to={`/app/projects/${pid}/versions?type=${type}`}><Button variant="ghost" size="sm"><History className="h-4 w-4" /> History</Button></Link>
          <Button variant="secondary" size="sm" onClick={() => setEditing(true)}><Code2 className="h-4 w-4" /> Edit</Button>
          {extraActions}
        </>
      ) : undefined} />
  )

  if (q.isLoading) return <Spinner />
  if (q.isError) return <ErrorState message={errorMessage(q.error)} onRetry={() => q.refetch()} />

  if (!art?.data) {
    return (
      <>
        {header}
        <EmptyState title={`No ${noun} yet`} description={`Generate the ${noun} with the local AI model. It is built from your project's requirements and validated before it is saved.`}
          action={<GenerateButton pid={pid} task={task} label={`Generate ${noun}`} />} />
      </>
    )
  }

  return (
    <>
      {header}
      {art.stale && (
        <div className="mb-4"><Banner tone="amber">Requirements changed after this {noun} was generated, so it may be out of date. Regenerate it, or review it and save an edit to dismiss this notice.</Banner></div>
      )}
      {render(art.data, { pid, version: art.version })}
      <div className="mt-6 border-t border-slate-200 pt-4">
        <GenerateButton pid={pid} task={task} label={`Regenerate ${noun}`} variant="secondary" confirmText={`Regenerating replaces the current ${noun} with a new AI result. Your current version stays available in the version history.`} />
      </div>
      <JsonEditorModal open={editing} onClose={() => setEditing(false)} value={art.data} title={`Edit ${noun}`}
        onSave={async (parsed) => {
          await artifactApi.put(pid, type, parsed, 'Edited manually')
          await qc.invalidateQueries({ queryKey: ['p', pid] })
          toast.success(`${title} saved`)
        }} />
    </>
  )
}
