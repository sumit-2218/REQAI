import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { Badge, Button, Select, Textarea, statusTone, useToast } from '@/components/ui'
import { errorMessage } from '@/services/api'
import { supportApi } from '@/services/endpoints'
import type { Ticket } from '@/types'
import { formatDateTime } from '@/utils/format'

export function TicketThread({ t, staff, queryKey }: { t: Ticket; staff?: boolean; queryKey: unknown[] }) {
  const qc = useQueryClient()
  const toast = useToast()
  const [text, setText] = useState('')
  const refresh = () => qc.invalidateQueries({ queryKey })
  const reply = useMutation({ mutationFn: () => supportApi.reply(t.id, text.trim()), onSuccess: () => { setText(''); refresh() }, onError: (e) => toast.error(errorMessage(e)) })
  const status = useMutation({ mutationFn: (s: Ticket['status']) => supportApi.setStatus(t.id, s), onSuccess: refresh, onError: (e) => toast.error(errorMessage(e)) })
  return (
    <div className="space-y-3 border-t border-slate-100 px-4 py-3">
      <div className="rounded-lg bg-slate-50 p-3 text-sm"><p className="mb-1 text-xs text-slate-500">{t.user_name} · {formatDateTime(t.created_at)}</p><p className="whitespace-pre-wrap">{t.description}</p></div>
      {t.messages.map((m) => (
        <div key={m.id} className={m.is_staff ? 'rounded-lg bg-brand-50 p-3 text-sm' : 'rounded-lg bg-slate-50 p-3 text-sm'}>
          <p className="mb-1 text-xs text-slate-500">{m.author_name}{m.is_staff && ' (support)'} · {formatDateTime(m.created_at)}</p><p className="whitespace-pre-wrap">{m.content}</p></div>
      ))}
      {t.status !== 'closed' ? (
        <div className="space-y-2">
          <Textarea aria-label="Reply" rows={2} placeholder="Write a reply…" value={text} onChange={(e) => setText(e.target.value)} />
          <div className="flex flex-wrap items-center gap-2">
            <Button size="sm" disabled={!text.trim()} loading={reply.isPending} onClick={() => reply.mutate()}>Send reply</Button>
            {staff ? <Select aria-label="Ticket status" className="w-40" value={t.status} onChange={(e) => status.mutate(e.target.value as Ticket['status'])}><option value="open">Open</option><option value="in_progress">In progress</option><option value="resolved">Resolved</option><option value="closed">Closed</option></Select>
              : <Button size="sm" variant="ghost" onClick={() => status.mutate('closed')}>Close ticket</Button>}
          </div>
        </div>
      ) : <Badge>closed</Badge>}
    </div>
  )
}

export const TicketHeader = ({ t }: { t: Ticket }) => (
  <div className="flex w-full flex-wrap items-center justify-between gap-2 text-left">
    <span className="font-medium">{t.subject}</span>
    <span className="flex items-center gap-2"><Badge>{t.category}</Badge><Badge tone={statusTone(t.status)}>{t.status.replace('_', ' ')}</Badge><span className="text-xs text-slate-400">{formatDateTime(t.updated_at)}</span></span>
  </div>
)
