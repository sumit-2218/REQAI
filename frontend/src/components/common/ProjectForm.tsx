import { zodResolver } from '@hookform/resolvers/zod'
import { useForm } from 'react-hook-form'
import { Button, FormField, Input, Select, Textarea } from '@/components/ui'
import { projectSchema, type ProjectFormValues } from '@/schemas'
import { PROJECT_TYPES } from '@/utils/format'

export function ProjectForm({ defaultValues, submitLabel, onSubmit }: { defaultValues?: Partial<ProjectFormValues>; submitLabel: string; onSubmit: (v: ProjectFormValues) => Promise<void> }) {
  const f = useForm<ProjectFormValues>({ resolver: zodResolver(projectSchema), defaultValues: { project_type: 'Web application', description: '', domain: '', target_users: '', ...defaultValues } })
  const e = f.formState.errors
  return (
    <form onSubmit={f.handleSubmit(onSubmit)} className="space-y-4" noValidate>
      <FormField label="Project name" error={e.name?.message}><Input placeholder="e.g. Library management system" {...f.register('name')} /></FormField>
      <FormField label="Software idea" hint="Describe what the software should do in plain language. More detail gives better results." error={e.idea?.message}>
        <Textarea rows={6} placeholder="A web app for small libraries to manage books, members, loans and fines…" {...f.register('idea')} />
      </FormField>
      <div className="grid gap-4 sm:grid-cols-2">
        <FormField label="Project type" error={e.project_type?.message}><Select {...f.register('project_type')}>{PROJECT_TYPES.map((t) => <option key={t}>{t}</option>)}</Select></FormField>
        <FormField label="Industry / domain" error={e.domain?.message}><Input placeholder="e.g. Education" {...f.register('domain')} /></FormField>
      </div>
      <FormField label="Target users" error={e.target_users?.message}><Input placeholder="e.g. Librarians and library members" {...f.register('target_users')} /></FormField>
      <FormField label="Additional description (optional)" error={e.description?.message}><Textarea rows={3} {...f.register('description')} /></FormField>
      <Button type="submit" loading={f.formState.isSubmitting}>{submitLabel}</Button>
    </form>
  )
}
