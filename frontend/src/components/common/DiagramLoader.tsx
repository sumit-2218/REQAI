import { useQuery } from '@tanstack/react-query'
import { MermaidDiagram } from './MermaidDiagram'
import { Spinner } from '@/components/ui'
import { artifactApi } from '@/services/endpoints'

type Kind = 'architecture' | 'database_design' | 'behavior'

/** Fetches backend-generated Mermaid source for an artifact and renders it. `version` busts the cache when the artifact changes. */
export function DiagramLoader({ pid, kind, field, title, version }: { pid: string; kind: Kind; field: string; title: string; version: number }) {
  const q = useQuery({ queryKey: ['p', pid, 'diagram', kind, version], queryFn: () => artifactApi.diagram(pid, kind) })
  if (q.isLoading) return <Spinner label="Building diagram…" />
  const code = q.data?.[field]
  if (!code) return null
  return <MermaidDiagram code={code} title={title} />
}
