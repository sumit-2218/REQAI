import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Bookmark, MessageSquarePlus, Pencil, Send, Square, Trash2 } from 'lucide-react'
import { useEffect, useRef, useState, type KeyboardEvent } from 'react'
import { ConfirmDialog } from '@/components/common/ConfirmDialog'
import { Banner, Button, Card, EmptyState, ErrorState, Input, Modal, Spinner, Textarea, useToast } from '@/components/ui'
import { useProjectId } from '@/hooks/useProject'
import { errorMessage } from '@/services/api'
import { chatApi, streamChat } from '@/services/endpoints'
import { cn, timeAgo } from '@/utils/format'

export function ChatPage() {
  const pid = useProjectId()
  const qc = useQueryClient()
  const toast = useToast()
  const [activeId, setActiveId] = useState<string | null>(null)
  const [input, setInput] = useState('')
  const [streaming, setStreaming] = useState(false)
  const [streamText, setStreamText] = useState('')
  const [pendingUser, setPendingUser] = useState<string | null>(null)
  const [error, setError] = useState('')
  const [renaming, setRenaming] = useState<{ id: string; title: string } | null>(null)
  const [deleting, setDeleting] = useState<string | null>(null)
  const [decisionText, setDecisionText] = useState('')
  const abortRef = useRef<AbortController | null>(null)
  const endRef = useRef<HTMLDivElement | null>(null)

  const convs = useQuery({ queryKey: ['p', pid, 'chat', 'list'], queryFn: () => chatApi.conversations(pid) })
  useEffect(() => { if (!activeId && convs.data?.length) setActiveId(convs.data[0].id) }, [convs.data, activeId])
  const msgs = useQuery({ queryKey: ['p', pid, 'chat', 'messages', activeId], queryFn: () => chatApi.messages(pid, activeId as string), enabled: Boolean(activeId) })
  const decisions = useQuery({ queryKey: ['p', pid, 'chat', 'decisions'], queryFn: () => chatApi.decisions(pid) })
  useEffect(() => { endRef.current?.scrollIntoView({ behavior: 'smooth', block: 'end' }) }, [msgs.data, streamText, pendingUser])
  useEffect(() => () => abortRef.current?.abort(), [])

  const invalidate = () => qc.invalidateQueries({ queryKey: ['p', pid, 'chat'] })
  const newConv = useMutation({ mutationFn: () => chatApi.createConversation(pid), onSuccess: (c) => { setActiveId(c.id); invalidate() }, onError: (e) => toast.error(errorMessage(e)) })
  const rename = useMutation({ mutationFn: (v: { id: string; title: string }) => chatApi.renameConversation(pid, v.id, v.title), onSuccess: () => { setRenaming(null); invalidate() }, onError: (e) => toast.error(errorMessage(e)) })
  const delConv = useMutation({ mutationFn: (id: string) => chatApi.deleteConversation(pid, id), onSuccess: (_d, id) => { if (activeId === id) setActiveId(null); setDeleting(null); invalidate() }, onError: (e) => toast.error(errorMessage(e)) })
  const delMsg = useMutation({ mutationFn: (mid: string) => chatApi.deleteMessage(pid, activeId as string, mid), onSuccess: invalidate, onError: (e) => toast.error(errorMessage(e)) })
  const addDecision = useMutation({ mutationFn: (v: { text: string; source?: string }) => chatApi.addDecision(pid, v.text, v.source), onSuccess: () => { setDecisionText(''); invalidate(); toast.success('Decision saved — the AI will use it as context') }, onError: (e) => toast.error(errorMessage(e)) })
  const delDecision = useMutation({ mutationFn: (id: string) => chatApi.deleteDecision(pid, id), onSuccess: invalidate })

  const send = async () => {
    const content = input.trim()
    if (!content || streaming) return
    setError(''); setInput(''); setStreaming(true); setStreamText(''); setPendingUser(content)
    const ac = new AbortController()
    abortRef.current = ac
    try {
      let cid = activeId
      if (!cid) { const c = await chatApi.createConversation(pid); cid = c.id; setActiveId(c.id) }
      await streamChat(pid, cid, content, (ev) => {
        if (ev.type === 'token') setStreamText((t) => t + ev.text)
        else if (ev.type === 'error') setError(ev.message)
      }, ac.signal)
    } catch (e) {
      if (!(e instanceof DOMException && e.name === 'AbortError')) setError(errorMessage(e))
    } finally {
      setStreaming(false); setPendingUser(null); setStreamText('')
      invalidate()
    }
  }
  const onKey = (e: KeyboardEvent<HTMLTextAreaElement>) => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); void send() } }

  if (convs.isLoading) return <Spinner />
  if (convs.isError) return <ErrorState message={errorMessage(convs.error)} onRetry={() => convs.refetch()} />

  return (
    <div className="grid gap-4 lg:grid-cols-[280px_1fr]">
      <div className="space-y-4">
        <Card className="p-3">
          <div className="mb-2 flex items-center justify-between"><h2 className="text-sm font-semibold">Conversations</h2>
            <Button size="sm" variant="secondary" loading={newConv.isPending} onClick={() => newConv.mutate()}><MessageSquarePlus className="h-4 w-4" /> New</Button></div>
          {!convs.data?.length ? <p className="py-2 text-xs text-slate-500">No conversations yet. Type a message to start one.</p> : (
            <ul className="max-h-60 space-y-1 overflow-y-auto">
              {convs.data.map((c) => (
                <li key={c.id} className={cn('group flex items-center gap-1 rounded-lg px-2 py-1.5', c.id === activeId ? 'bg-brand-50' : 'hover:bg-slate-50')}>
                  <button className="min-w-0 flex-1 text-left" onClick={() => setActiveId(c.id)}><p className="truncate text-sm font-medium">{c.title}</p><p className="text-[11px] text-slate-400">{timeAgo(c.updated_at)}</p></button>
                  <button aria-label={`Rename ${c.title}`} className="rounded p-1 text-slate-400 hover:text-slate-700" onClick={() => setRenaming({ id: c.id, title: c.title })}><Pencil className="h-3.5 w-3.5" /></button>
                  <button aria-label={`Delete ${c.title}`} className="rounded p-1 text-slate-400 hover:text-red-600" onClick={() => setDeleting(c.id)}><Trash2 className="h-3.5 w-3.5" /></button>
                </li>
              ))}
            </ul>
          )}
        </Card>
        <Card className="p-3">
          <h2 className="mb-1 text-sm font-semibold">Saved decisions</h2>
          <p className="mb-2 text-xs text-slate-500">Decisions are included in the AI's context for this project.</p>
          <ul className="space-y-1">
            {decisions.data?.map((d) => (
              <li key={d.id} className="flex items-start gap-2 rounded bg-slate-50 px-2 py-1.5 text-xs"><span className="flex-1">{d.text}</span>
                <button aria-label="Delete decision" className="text-slate-400 hover:text-red-600" onClick={() => delDecision.mutate(d.id)}><Trash2 className="h-3.5 w-3.5" /></button></li>
            ))}
          </ul>
          <form className="mt-2 flex gap-1" onSubmit={(e) => { e.preventDefault(); if (decisionText.trim()) addDecision.mutate({ text: decisionText.trim() }) }}>
            <Input aria-label="New decision" placeholder="Add a decision…" value={decisionText} onChange={(e) => setDecisionText(e.target.value)} />
            <Button type="submit" size="sm" variant="secondary" disabled={!decisionText.trim()}>Add</Button>
          </form>
        </Card>
      </div>

      <Card className="flex h-[70vh] min-h-[420px] flex-col">
        <div className="flex-1 space-y-3 overflow-y-auto p-4" aria-live="polite">
          {msgs.isLoading && activeId ? <Spinner /> : !msgs.data?.length && !pendingUser ? (
            <EmptyState title="Explore your idea with AI" description="Ask about features, users, risks or scope. The assistant knows your project, requirements and saved decisions." />
          ) : null}
          {msgs.data?.map((m) => (
            <div key={m.id} className={cn('group flex', m.role === 'user' ? 'justify-end' : 'justify-start')}>
              <div className={cn('max-w-[85%] rounded-2xl px-4 py-2 text-sm', m.role === 'user' ? 'bg-brand-600 text-white' : 'bg-slate-100 text-slate-800')}>
                <p className="whitespace-pre-wrap break-words">{m.content}</p>
                <div className={cn('mt-1 flex gap-2 text-[11px] opacity-0 transition group-hover:opacity-100 focus-within:opacity-100', m.role === 'user' ? 'text-brand-100' : 'text-slate-500')}>
                  <button className="flex items-center gap-1 hover:underline" onClick={() => addDecision.mutate({ text: m.content.slice(0, 1000), source: m.id })}><Bookmark className="h-3 w-3" /> Save as decision</button>
                  <button className="flex items-center gap-1 hover:underline" onClick={() => delMsg.mutate(m.id)}><Trash2 className="h-3 w-3" /> Delete</button>
                </div>
              </div>
            </div>
          ))}
          {pendingUser && <div className="flex justify-end"><div className="max-w-[85%] rounded-2xl bg-brand-600 px-4 py-2 text-sm text-white"><p className="whitespace-pre-wrap">{pendingUser}</p></div></div>}
          {streaming && (
            <div className="flex justify-start"><div className="max-w-[85%] rounded-2xl bg-slate-100 px-4 py-2 text-sm text-slate-800">
              {streamText ? <p className="whitespace-pre-wrap break-words">{streamText}<span className="ml-0.5 inline-block h-4 w-1 animate-pulse bg-slate-400 align-middle" /></p> : <p className="text-slate-400">Thinking… the first reply may take a moment while the model warms up.</p>}
            </div></div>
          )}
          <div ref={endRef} />
        </div>
        {error && <div className="px-4"><Banner tone="red">{error}</Banner></div>}
        <div className="flex items-end gap-2 border-t border-slate-200 p-3">
          <Textarea aria-label="Message" rows={2} className="resize-none" placeholder="Ask about your project…  (Enter to send, Shift+Enter for a new line)" value={input} onChange={(e) => setInput(e.target.value)} onKeyDown={onKey} disabled={streaming} />
          {streaming ? <Button variant="secondary" onClick={() => abortRef.current?.abort()} aria-label="Stop generating"><Square className="h-4 w-4" /> Stop</Button>
            : <Button onClick={() => void send()} disabled={!input.trim()} aria-label="Send message"><Send className="h-4 w-4" /></Button>}
        </div>
      </Card>

      <Modal open={Boolean(renaming)} onClose={() => setRenaming(null)} title="Rename conversation"
        footer={<><Button variant="secondary" onClick={() => setRenaming(null)}>Cancel</Button><Button loading={rename.isPending} disabled={!renaming?.title.trim()} onClick={() => renaming && rename.mutate(renaming)}>Save</Button></>}>
        <Input aria-label="Conversation title" value={renaming?.title ?? ''} onChange={(e) => setRenaming((r) => (r ? { ...r, title: e.target.value } : r))} />
      </Modal>
      <ConfirmDialog open={Boolean(deleting)} danger title="Delete conversation?" message="The conversation and its messages will be permanently deleted." confirmLabel="Delete" busy={delConv.isPending}
        onConfirm={() => deleting && delConv.mutate(deleting)} onCancel={() => setDeleting(null)} />
    </div>
  )
}
