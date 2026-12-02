import { zodResolver } from '@hookform/resolvers/zod'
import { useForm } from 'react-hook-form'
import { Button, FormField, Input, Select, Textarea } from '@/components/ui'
import { requirementSchema, type RequirementFormValues } from '@/schemas'
import { lines } from '@/utils/format'
import type { Requirement } from '@/types'

export interface RequirementPayload { title: string; description: string; actor: string; priority: 'High' | 'Medium' | 'Low'; category: string; acceptance_criteria: string[]; depends_on: string[] }

export function toPayload(v: RequirementFormValues): RequirementPayload {
  return {
    title: v.title.trim(), description: v.description ?? '', actor: v.actor?.trim() || 'User', priority: v.priority, category: v.category?.trim() || 'General',
    acceptance_criteria: lines(v.acceptance), depends_on: (v.depends_on ?? '').split(/[,\s]+/).map((x) => x.trim().toUpperCase()).filter(Boolean),
  }
}

export function RequirementForm({ initial, functional, submitLabel, onSubmit }: { initial?: Requirement; functional: boolean; submitLabel: string; onSubmit: (p: RequirementPayload) => Promise<void> }) {
  const f = useForm<RequirementFormValues>({
    resolver: zodResolver(requirementSchema),
    defaultValues: initial
      ? { title: initial.title, description: initial.description, actor: initial.actor, priority: initial.priority, category: initial.category, acceptance: initial.acceptance_criteria.join('\n'), depends_on: initial.depends_on.join(', ') }
      : { title: '', description: '', actor: 'User', priority: 'Medium', category: 'General', acceptance: '', depends_on: '' },
  })
  const e = f.formState.errors
  return (
    <form onSubmit={f.handleSubmit((v) => onSubmit(toPayload(v)))} className="space-y-3" noValidate>
      <FormField label="Title" error={e.title?.message}><Input {...f.register('title')} /></FormField>
      <FormField label="Description" error={e.description?.message}><Textarea rows={3} {...f.register('description')} /></FormField>
      <div className="grid gap-3 sm:grid-cols-3">
        {functional && <FormField label="Actor"><Input {...f.register('actor')} /></FormField>}
        <FormField label="Priority"><Select {...f.register('priority')}><option>High</option><option>Medium</option><option>Low</option></Select></FormField>
        <FormField label="Category"><Input {...f.register('category')} /></FormField>
      </div>
      <FormField label="Acceptance criteria" hint="One per line"><Textarea rows={4} {...f.register('acceptance')} /></FormField>
      <FormField label="Depends on" hint="Requirement IDs, comma separated (e.g. FR-001, FR-003)"><Input {...f.register('depends_on')} /></FormField>
      <Button type="submit" loading={f.formState.isSubmitting}>{submitLabel}</Button>
    </form>
  )
}
