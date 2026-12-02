import { Copy, Download, Lock, LockOpen } from 'lucide-react'
import { ArtifactPage } from '@/components/common/ArtifactPage'
import { Badge, Button, Card, useToast, type Tone } from '@/components/ui'
import { useProjectId } from '@/hooks/useProject'
import { errorMessage } from '@/services/api'
import { artifactApi, saveBlob } from '@/services/endpoints'
import type { ApiDesign, ApiField } from '@/types'

const methodTone: Record<string, Tone> = { GET: 'blue', POST: 'green', PUT: 'amber', PATCH: 'amber', DELETE: 'red' }

function Fields({ title, fields }: { title: string; fields: ApiField[] }) {
  if (!fields.length) return null
  return (
    <div><h4 className="mb-1 text-sm font-semibold">{title}</h4>
      <table className="w-full text-left text-xs"><thead className="text-slate-500"><tr><th className="py-1 pr-3">Name</th><th className="py-1 pr-3">Type</th><th className="py-1 pr-3">Required</th><th className="py-1">Description</th></tr></thead>
        <tbody className="divide-y divide-slate-100">{fields.map((f) => <tr key={f.name}><td className="py-1 pr-3 font-mono">{f.name}</td><td className="py-1 pr-3">{f.type}</td><td className="py-1 pr-3">{f.required ? 'yes' : ''}</td><td className="py-1 text-slate-600">{f.description}</td></tr>)}</tbody></table></div>
  )
}

export function ApiDesignPage() {
  const pid = useProjectId()
  const toast = useToast()
  const spec = async (mode: 'download' | 'copy') => {
    try {
      const s = JSON.stringify(await artifactApi.openapi(pid), null, 2)
      if (mode === 'copy') { await navigator.clipboard.writeText(s); toast.success('OpenAPI spec copied') } else saveBlob(new Blob([s], { type: 'application/json' }), 'openapi.json')
    } catch (e) { toast.error(errorMessage(e)) }
  }
  return (
    <ArtifactPage<ApiDesign> type="api_design" task="api_design" title="API design" noun="API design"
      description="REST endpoints with parameters, bodies, responses, authentication, validation and errors. Export as OpenAPI 3."
      extraActions={<><Button variant="secondary" size="sm" onClick={() => void spec('download')}><Download className="h-4 w-4" /> OpenAPI</Button><Button variant="ghost" size="sm" onClick={() => void spec('copy')}><Copy className="h-4 w-4" /> Copy</Button></>}
      render={(d) => (
        <div className="space-y-3">
          <Card className="flex flex-wrap items-center gap-x-4 gap-y-1 p-4 text-sm"><h2 className="font-semibold">{d.title}</h2><Badge tone="brand">v{d.version}</Badge><span>Base: <code>{d.base_path}</code></span><span>Auth: {d.auth_scheme}</span><span className="text-slate-500">{d.endpoints.length} endpoints</span></Card>
          {d.endpoints.map((e) => (
            <details key={e.id} className="card group">
              <summary className="flex cursor-pointer list-none flex-wrap items-center gap-2 px-4 py-3">
                <Badge tone={methodTone[e.method] ?? 'slate'} className="w-16 justify-center">{e.method}</Badge><code className="text-sm">{e.path}</code>
                <span className="text-sm text-slate-600">{e.summary}</span><span className="ml-auto flex items-center gap-2">{e.auth_required ? <Lock className="h-4 w-4 text-slate-400" aria-label="Authentication required" /> : <LockOpen className="h-4 w-4 text-slate-400" aria-label="Public" />}<Badge>{e.id}</Badge></span>
              </summary>
              <div className="space-y-3 border-t border-slate-100 px-4 py-3">
                {e.description && <p className="text-sm text-slate-700">{e.description}</p>}
                <div className="flex flex-wrap gap-1">{e.requirement_ids.map((r) => <Badge key={r} tone="blue">{r}</Badge>)}{e.entities.map((x) => <Badge key={x} tone="amber">{x}</Badge>)}<Badge tone="green">success {e.success_status}</Badge></div>
                <Fields title="Parameters" fields={e.request_params} /><Fields title="Request body" fields={e.request_body} /><Fields title="Response" fields={e.response_fields} />
                {e.validation_rules.length > 0 && <div><h4 className="text-sm font-semibold">Validation rules</h4><ul className="list-disc pl-5 text-sm text-slate-600">{e.validation_rules.map((v, i) => <li key={i}>{v}</li>)}</ul></div>}
                {e.error_responses.length > 0 && <div><h4 className="text-sm font-semibold">Errors</h4><ul className="text-sm text-slate-600">{e.error_responses.map((x, i) => <li key={i}><code>{x.status}</code> — {x.description}</li>)}</ul></div>}
              </div>
            </details>
          ))}
        </div>
      )} />
  )
}
