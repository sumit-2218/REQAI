import { zodResolver } from '@hookform/resolvers/zod'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { TicketHeader, TicketThread } from '@/components/common/TicketThread'
import { Banner, Button, Card, EmptyState, ErrorState, FormField, Input, PageHeader, Select, Spinner, Textarea, useToast } from '@/components/ui'
import { ticketSchema, type TicketFormValues } from '@/schemas'
import { errorMessage } from '@/services/api'
import { supportApi } from '@/services/endpoints'

export function SupportPage() {
  const qc = useQueryClient()
  const toast = useToast()
  const [open, setOpen] = useState<string | null>(null)
  const [err, setErr] = useState('')
  const key = ['support', 'mine']
  const q = useQuery({ queryKey: key, queryFn: () => supportApi.list(false) })
  const f = useForm<TicketFormValues>({ resolver: zodResolver(ticketSchema), defaultValues: { category: 'question', subject: '', description: '' } })
  const e = f.formState.errors
  return (
    <div className="space-y-6">
      <PageHeader title="Support" description="Report a problem or ask a question. Administrators will reply here." />
      <Card className="p-5">
        <h2 className="mb-3 font-semibold">New request</h2>
        {err && <div className="mb-3"><Banner tone="red">{err}</Banner></div>}
        <form className="space-y-3" noValidate onSubmit={f.handleSubmit(async (v) => {
          setErr('')
          try { const t = await supportApi.create(v); toast.success('Request submitted'); f.reset(); setOpen(t.id); qc.invalidateQueries({ queryKey: key }) } catch (x) { setErr(errorMessage(x)) }
        })}>
          <div className="grid gap-3 sm:grid-cols-[1fr_200px]">
            <FormField label="Subject" error={e.subject?.message}><Input {...f.register('subject')} /></FormField>
            <FormField label="Category"><Select {...f.register('category')}><option value="question">Question</option><option value="bug">Problem / bug</option><option value="feature">Feature request</option><option value="account">Account</option><option value="other">Other</option></Select></FormField>
          </div>
          <FormField label="Describe the problem" error={e.description?.message}><Textarea rows={4} {...f.register('description')} /></FormField>
          <Button type="submit" loading={f.formState.isSubmitting}>Submit request</Button>
        </form>
      </Card>
      <section>
        <h2 className="mb-3 text-lg font-semibold">Your requests</h2>
        {q.isLoading ? <Spinner /> : q.isError ? <ErrorState message={errorMessage(q.error)} onRetry={() => q.refetch()} /> : !q.data?.length ? <EmptyState title="No requests yet" /> : (
          <div className="space-y-2">{q.data.map((t) => (
            <Card key={t.id}>
              <button className="w-full px-4 py-3" aria-expanded={open === t.id} onClick={() => setOpen(open === t.id ? null : t.id)}><TicketHeader t={t} /></button>
              {open === t.id && <TicketThread t={t} queryKey={key} />}
            </Card>))}</div>
        )}
      </section>
    </div>
  )
}
