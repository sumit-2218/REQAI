import { clsx, type ClassValue } from 'clsx'

export const cn = (...v: ClassValue[]) => clsx(v)

export function formatDate(iso?: string | null): string {
  if (!iso) return '—'
  const d = new Date(iso)
  return Number.isNaN(d.getTime()) ? '—' : d.toLocaleDateString(undefined, { year: 'numeric', month: 'short', day: 'numeric' })
}

export function formatDateTime(iso?: string | null): string {
  if (!iso) return '—'
  const d = new Date(iso)
  return Number.isNaN(d.getTime()) ? '—' : d.toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' })
}

export function timeAgo(iso?: string | null): string {
  if (!iso) return ''
  const s = Math.max(0, (Date.now() - new Date(iso).getTime()) / 1000)
  if (s < 60) return 'just now'
  if (s < 3600) return `${Math.floor(s / 60)} min ago`
  if (s < 86400) return `${Math.floor(s / 3600)} h ago`
  if (s < 86400 * 30) return `${Math.floor(s / 86400)} d ago`
  return formatDate(iso)
}

export const lines = (s?: string): string[] => (s ?? '').split('\n').map((x) => x.trim()).filter(Boolean)

export const TASK_LABELS: Record<string, string> = {
  requirements: 'Requirements', clarifications: 'Clarification questions', delivery_plan: 'Budget and timeline plan', tech_stack: 'Technology stack', architecture: 'Architecture',
  database_design: 'Database design', api_design: 'API design', behavior: 'Behavior model', test_cases: 'Test cases', traceability: 'Traceability links',
}

export const PROJECT_TYPES = ['Web application', 'Mobile application', 'Desktop application', 'API / backend service', 'AI / ML system', 'Embedded / IoT', 'Data platform', 'Other']

export const STATUS_LABEL: Record<string, string> = { draft: 'Draft', in_progress: 'In progress', completed: 'Completed', archived: 'Archived' }
