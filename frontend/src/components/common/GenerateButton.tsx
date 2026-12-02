import { Sparkles } from 'lucide-react'
import { useState } from 'react'
import { Banner, Button, Modal, ProgressBar } from '@/components/ui'
import { useGenerate } from '@/hooks/useGenerate'
import type { GenerateOptions } from '@/types'

interface Props {
  pid: string
  task: string
  label: string
  options?: GenerateOptions
  /** When set, the user must confirm (used before overwriting existing content). */
  confirmText?: string
  variant?: 'primary' | 'secondary'
  disabled?: boolean
  size?: 'sm' | 'md'
}

export function GenerateButton({ pid, task, label, options, confirmText, variant = 'primary', disabled, size = 'md' }: Props) {
  const g = useGenerate(pid, task)
  const [confirm, setConfirm] = useState(false)
  const go = () => { setConfirm(false); g.start(options ?? {}) }
  return (
    <div className="space-y-2">
      <Button variant={variant} size={size} disabled={disabled || g.running} loading={g.running} onClick={() => (confirmText ? setConfirm(true) : go())}>
        {!g.running && <Sparkles className="h-4 w-4" aria-hidden />} {g.running ? 'Generating…' : label}
      </Button>
      {g.running && (
        <div className="w-full min-w-[220px] max-w-sm" aria-live="polite">
          <ProgressBar value={g.job?.progress ?? 3} />
          <p className="mt-1 text-xs text-slate-500">{g.job?.message ?? 'Starting'} — local models can take a few minutes</p>
        </div>
      )}
      {g.error && !g.running && <Banner tone="red">{g.error}</Banner>}
      <Modal open={confirm} onClose={() => setConfirm(false)} title="Please confirm"
        footer={<><Button variant="secondary" onClick={() => setConfirm(false)}>Cancel</Button><Button onClick={go}>Continue</Button></>}>
        <p className="text-sm text-slate-600">{confirmText}</p>
      </Modal>
    </div>
  )
}
