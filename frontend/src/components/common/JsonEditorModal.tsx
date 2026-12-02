import { useEffect, useState } from 'react'
import { Banner, Button, Modal } from '@/components/ui'
import { errorMessage } from '@/services/api'

/** Advanced editing: users modify the artifact as JSON; the backend validates the schema and cross-references and rejects invalid edits. */
export function JsonEditorModal({ open, onClose, value, title, onSave }: { open: boolean; onClose: () => void; value: unknown; title: string; onSave: (parsed: unknown) => Promise<unknown> }) {
  const [text, setText] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  useEffect(() => { if (open) { setText(JSON.stringify(value, null, 2)); setError('') } }, [open, value])

  const save = async () => {
    let parsed: unknown
    try { parsed = JSON.parse(text) } catch (e) { setError(`Invalid JSON: ${(e as Error).message}`); return }
    setBusy(true); setError('')
    try { await onSave(parsed); onClose() } catch (e) { setError(errorMessage(e)) } finally { setBusy(false) }
  }

  return (
    <Modal open={open} onClose={onClose} title={title} wide footer={<><Button variant="secondary" onClick={onClose}>Cancel</Button><Button loading={busy} onClick={save}>Validate & save</Button></>}>
      <p className="mb-2 text-xs text-slate-500">Edit the structure directly. IDs, names and references are checked on save; a new version is recorded in the history.</p>
      {error && <div className="mb-2"><Banner tone="red">{error}</Banner></div>}
      <textarea aria-label="JSON editor" spellCheck={false} value={text} onChange={(e) => setText(e.target.value)} className="field h-[50vh] font-mono text-xs" />
    </Modal>
  )
}
