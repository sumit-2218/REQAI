import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'
import { ConfirmDialog } from '@/components/common/ConfirmDialog'
import { RequirementView } from '@/components/common/RequirementView'
import { Banner, EmptyState, ErrorState, ProgressBar } from '@/components/ui'
import type { Requirement } from '@/types'

const req: Requirement = {
  id: '1', project_id: 'p', req_id: 'FR-001', kind: 'functional', title: 'User registration', description: 'The system shall let visitors register.', actor: 'Visitor',
  priority: 'High', category: 'Auth', acceptance_criteria: ['Given valid data then an account exists'], depends_on: ['FR-002'], status: 'approved', source: 'ai', created_at: '', updated_at: '',
}

describe('shared components', () => {
  it('renders a requirement with its metadata and acceptance criteria', () => {
    render(<RequirementView r={req} />)
    expect(screen.getByText('FR-001')).toBeInTheDocument()
    expect(screen.getByText('User registration')).toBeInTheDocument()
    expect(screen.getByText('approved')).toBeInTheDocument()
    expect(screen.getByText(/depends on FR-002/)).toBeInTheDocument()
    expect(screen.getByText('Given valid data then an account exists')).toBeInTheDocument()
  })

  it('confirm dialog calls the right callbacks', async () => {
    const onConfirm = vi.fn(); const onCancel = vi.fn()
    render(<ConfirmDialog open title="Delete?" message="Really?" confirmLabel="Yes, delete" danger onConfirm={onConfirm} onCancel={onCancel} />)
    await userEvent.click(screen.getByRole('button', { name: 'Yes, delete' }))
    expect(onConfirm).toHaveBeenCalledOnce()
    await userEvent.click(screen.getByRole('button', { name: 'Cancel' }))
    expect(onCancel).toHaveBeenCalledOnce()
  })

  it('error state offers a retry', async () => {
    const retry = vi.fn()
    render(<ErrorState message="Cannot reach the server" onRetry={retry} />)
    expect(screen.getByRole('alert')).toHaveTextContent('Cannot reach the server')
    await userEvent.click(screen.getByRole('button', { name: 'Try again' }))
    expect(retry).toHaveBeenCalled()
  })

  it('empty state, banner and progress bar render accessibly', () => {
    render(<><EmptyState title="Nothing here" description="Create one" /><Banner tone="red">Failed</Banner><ProgressBar value={140} /></>)
    expect(screen.getByText('Nothing here')).toBeInTheDocument()
    expect(screen.getByRole('alert')).toHaveTextContent('Failed')
    expect(screen.getByRole('progressbar')).toHaveAttribute('aria-valuenow', '100')
  })
})
