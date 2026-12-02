import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { Route, Routes } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { ProtectedRoute } from '@/components/common/RouteGuards'
import { LoginPage } from '@/pages/auth/AuthPages'
import { tokens } from '@/services/api'
import { authApi, userApi } from '@/services/endpoints'
import type { TokenResponse, User } from '@/types'
import { renderWithProviders } from './renderWithProviders'

vi.mock('@/services/endpoints', async (orig) => {
  const actual = await orig<typeof import('@/services/endpoints')>()
  return { ...actual, authApi: { ...actual.authApi, login: vi.fn(), logout: vi.fn() }, userApi: { ...actual.userApi, me: vi.fn() } }
})

const user: User = { id: 'u1', name: 'Ann', email: 'ann@example.com', role: 'user', is_active: true, organization: '', bio: '' }

describe('login page', () => {
  beforeEach(() => { vi.clearAllMocks() })

  it('shows validation errors without calling the API', async () => {
    renderWithProviders(<LoginPage />)
    await userEvent.click(screen.getByRole('button', { name: /sign in/i }))
    expect(await screen.findByText('Email is required')).toBeInTheDocument()
    expect(authApi.login).not.toHaveBeenCalled()
  })

  it('signs in and stores the tokens', async () => {
    vi.mocked(authApi.login).mockResolvedValue({ user, access_token: 'acc', refresh_token: 'ref' } satisfies TokenResponse)
    renderWithProviders(<LoginPage />)
    await userEvent.type(screen.getByLabelText('Email'), 'ann@example.com')
    await userEvent.type(screen.getByLabelText('Password'), 'secret-password')
    await userEvent.click(screen.getByRole('button', { name: /sign in/i }))
    await waitFor(() => expect(authApi.login).toHaveBeenCalledWith({ email: 'ann@example.com', password: 'secret-password' }))
    await waitFor(() => expect(tokens.access).toBe('acc'))
  })

  it('shows the server error message on failure', async () => {
    vi.mocked(authApi.login).mockRejectedValue(new Error('Invalid email or password'))
    renderWithProviders(<LoginPage />)
    await userEvent.type(screen.getByLabelText('Email'), 'ann@example.com')
    await userEvent.type(screen.getByLabelText('Password'), 'wrong')
    await userEvent.click(screen.getByRole('button', { name: /sign in/i }))
    expect(await screen.findByText('Invalid email or password')).toBeInTheDocument()
  })
})

describe('protected routes', () => {
  const tree = (
    <Routes>
      <Route path="/login" element={<p>login screen</p>} />
      <Route element={<ProtectedRoute />}><Route path="/app" element={<p>secret area</p>} /></Route>
    </Routes>
  )

  it('redirects anonymous visitors to the login page', async () => {
    renderWithProviders(tree, '/app')
    expect(await screen.findByText('login screen')).toBeInTheDocument()
  })

  it('lets signed-in users through', async () => {
    tokens.set('acc', 'ref')
    vi.mocked(userApi.me).mockResolvedValue(user)
    renderWithProviders(tree, '/app')
    expect(await screen.findByText('secret area')).toBeInTheDocument()
  })
})
