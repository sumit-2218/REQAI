import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Download, Eye, FileText, Trash2 } from 'lucide-react'
import { useState } from 'react'
import { ConfirmDialog } from '@/components/common/ConfirmDialog'
import { Banner, Button, Card, EmptyState, ErrorState, Modal, PageHeader, Spinner, useToast } from '@/components/ui'
import { useProject, useProjectId } from '@/hooks/useProject'
import { errorMessage } from '@/services/api'
import { documentApi } from '@/services/endpoints'
import type { DocMeta } from '@/types'
import { formatDateTime } from '@/utils/format'

const TYPES: { id: string; label: string; text: string }[] = [
  { id: 'srs', label: 'Software Requirements Specification', text: 'Overview, actors, rules, all requirements, open issues, traceability.' },
  { id: 'architecture', label: 'System architecture document', text: 'Components, communication, data flow, deployment, diagram.' },
  { id: 'database', label: 'Database design document', text: 'Entities, fields, indexes, relationships, ER diagram.' },
  { id: 'api', label: 'API documentation', text: 'Every endpoint with parameters, bodies, responses and errors. JSON export is OpenAPI.' },
  { id: 'behavior', label: 'Behavior specification', text: 'States, events, transitions, state diagram, validation.' },
  { id: 'tests', label: 'Test documentation', text: 'All test cases with steps and expected results.' },
]
const FORMATS = ['pdf', 'docx', 'md', 'json'] as const

export function DocumentsPage() {
  const pid = useProjectId()
  const project = useProject()
  const qc = useQueryClient()
  const toast = useToast()
  const [preview, setPreview] = useState<string | null>(null)
  const [deleting, setDeleting] = useState<DocMeta | null>(null)
  const [busy, setBusy] = useState('')
  const q = useQuery({ queryKey: ['p', pid, 'documents'], queryFn: () => documentApi.list(pid) })
  const doc = useQuery({ queryKey: ['p', pid, 'documents', preview], queryFn: () => documentApi.get(pid, preview as string), enabled: Boolean(preview) })
  const gen = useMutation({
    mutationFn: (t: string) => documentApi.generate(pid, t),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['p', pid] }); qc.invalidateQueries({ queryKey: ['project', pid] }); toast.success('Document generated') },
    onError: (e) => toast.error(errorMessage(e)),
  })
  const del = useMutation({ mutationFn: (id: string) => documentApi.remove(pid, id), onSuccess: () => { setDeleting(null); qc.invalidateQueries({ queryKey: ['p', pid, 'documents'] }) } })
  const download = async (d: DocMeta, f: (typeof FORMATS)[number]) => {
    setBusy(`${d.id}-${f}`)
    try { await documentApi.download(pid, d.id, f, `${project.data?.name ?? 'project'}-${d.doc_type}`.replace(/\W+/g, '_')) } catch (e) { toast.error(errorMessage(e, 'Download failed')) } finally { setBusy('') }
  }

  return (
    <div className="space-y-6">
      <PageHeader title="Documentation" description="Generate professional documents from your approved artifacts and export them as PDF, DOCX, Markdown or JSON." />
      <div className="grid gap-3 md:grid-cols-2">
        {TYPES.map((t) => (
          <Card key={t.id} className="flex items-start justify-between gap-3 p-4">
            <div><h3 className="font-semibold">{t.label}</h3><p className="text-sm text-slate-500">{t.text}</p></div>
            <Button size="sm" variant="secondary" loading={gen.isPending && gen.variables === t.id} onClick={() => gen.mutate(t.id)}><FileText className="h-4 w-4" /> Generate</Button>
          </Card>
        ))}
      </div>
      {gen.isError && <Banner tone="red">{errorMessage(gen.error)}</Banner>}
      <section>
        <h2 className="mb-3 text-lg font-semibold">Generated documents</h2>
        {q.isLoading ? <Spinner /> : q.isError ? <ErrorState message={errorMessage(q.error)} onRetry={() => q.refetch()} /> : !q.data?.length ? <EmptyState title="No documents yet" description="Generate a document above. Documents are snapshots — generate again after changes." /> : (
          <div className="space-y-2">{q.data.map((d) => (
            <Card key={d.id} className="flex flex-wrap items-center justify-between gap-3 p-3">
              <div className="min-w-0"><p className="truncate font-medium">{d.title}</p><p className="text-xs text-slate-400">{formatDateTime(d.created_at)}</p></div>
              <div className="flex flex-wrap items-center gap-1">
                <Button size="sm" variant="ghost" onClick={() => setPreview(d.id)}><Eye className="h-4 w-4" /> View</Button>
                {FORMATS.map((f) => <Button key={f} size="sm" variant="secondary" loading={busy === `${d.id}-${f}`} onClick={() => void download(d, f)}><Download className="h-3.5 w-3.5" /> {f.toUpperCase()}</Button>)}
                <Button size="sm" variant="ghost" aria-label="Delete document" onClick={() => setDeleting(d)}><Trash2 className="h-4 w-4 text-red-500" /></Button>
              </div>
            </Card>))}</div>
        )}
      </section>
      <Modal open={Boolean(preview)} onClose={() => setPreview(null)} title={doc.data?.title ?? 'Document'} wide>
        {doc.isLoading ? <Spinner /> : <pre className="whitespace-pre-wrap break-words font-sans text-sm text-slate-800">{doc.data?.markdown}</pre>}
      </Modal>
      <ConfirmDialog open={Boolean(deleting)} danger title="Delete document?" message="This removes the generated snapshot. You can generate it again at any time." confirmLabel="Delete" busy={del.isPending}
        onConfirm={() => deleting && del.mutate(deleting.id)} onCancel={() => setDeleting(null)} />
    </div>
  )
}
