import { zodResolver } from '@hookform/resolvers/zod'
import { useState, type ReactNode } from 'react'
import { useForm } from 'react-hook-form'
import { Link, useLocation, useNavigate, useSearchParams } from 'react-router-dom'
import type { z } from 'zod'
import { Logo } from '@/components/layout/Logo'
import { Banner, Button, FormField, Input } from '@/components/ui'
import { useAuth } from '@/context/AuthContext'
import { forgotSchema, loginSchema, registerSchema, resetSchema } from '@/schemas'
import { errorMessage } from '@/services/api'
import { authApi } from '@/services/endpoints'

function Shell({ title, subtitle, children }: { title: string; subtitle?: string; children: ReactNode }) {
  return (
    <div className="flex min-h-screen flex-col items-center justify-center bg-slate-50 px-4 py-10">
      <div className="mb-6"><Logo to="/" /></div>
      <div className="card w-full max-w-md p-6 sm:p-8">
        <h1 className="text-xl font-semibold">{title}</h1>
        {subtitle && <p className="mt-1 text-sm text-slate-500">{subtitle}</p>}
        <div className="mt-5">{children}</div>
      </div>
    </div>
  )
}

export function LoginPage() {
  const { login } = useAuth()
  const nav = useNavigate()
  const loc = useLocation()
  const [error, setError] = useState('')
  const f = useForm<z.infer<typeof loginSchema>>({ resolver: zodResolver(loginSchema) })
  const onSubmit = f.handleSubmit(async (v) => {
    setError('')
    try { await login(v.email, v.password); nav((loc.state as { from?: string } | null)?.from ?? '/app/dashboard', { replace: true }) } catch (e) { setError(errorMessage(e)) }
  })
  return (
    <Shell title="Welcome back" subtitle="Sign in to continue to your projects.">
      <form onSubmit={onSubmit} className="space-y-4" noValidate>
        {error && <Banner tone="red">{error}</Banner>}
        <FormField label="Email" error={f.formState.errors.email?.message}><Input type="email" autoComplete="email" {...f.register('email')} /></FormField>
        <FormField label="Password" error={f.formState.errors.password?.message}><Input type="password" autoComplete="current-password" {...f.register('password')} /></FormField>
        <Button type="submit" className="w-full" loading={f.formState.isSubmitting}>Sign in</Button>
        <div className="flex justify-between text-sm"><Link className="text-brand-600 hover:underline" to="/forgot-password">Forgot password?</Link><Link className="text-brand-600 hover:underline" to="/register">Create account</Link></div>
      </form>
    </Shell>
  )
}

export function RegisterPage() {
  const { register: signUp } = useAuth()
  const nav = useNavigate()
  const [error, setError] = useState('')
  const f = useForm<z.infer<typeof registerSchema>>({ resolver: zodResolver(registerSchema) })
  const onSubmit = f.handleSubmit(async (v) => {
    setError('')
    try { await signUp(v.name, v.email, v.password); nav('/app/dashboard', { replace: true }) } catch (e) { setError(errorMessage(e)) }
  })
  return (
    <Shell title="Create your account" subtitle="Start turning ideas into specifications.">
      <form onSubmit={onSubmit} className="space-y-4" noValidate>
        {error && <Banner tone="red">{error}</Banner>}
        <FormField label="Name" error={f.formState.errors.name?.message}><Input autoComplete="name" {...f.register('name')} /></FormField>
        <FormField label="Email" error={f.formState.errors.email?.message}><Input type="email" autoComplete="email" {...f.register('email')} /></FormField>
        <FormField label="Password" hint="At least 8 characters" error={f.formState.errors.password?.message}><Input type="password" autoComplete="new-password" {...f.register('password')} /></FormField>
        <FormField label="Confirm password" error={f.formState.errors.confirm?.message}><Input type="password" autoComplete="new-password" {...f.register('confirm')} /></FormField>
        <Button type="submit" className="w-full" loading={f.formState.isSubmitting}>Create account</Button>
        <p className="text-center text-sm text-slate-500">Already registered? <Link className="text-brand-600 hover:underline" to="/login">Sign in</Link></p>
      </form>
    </Shell>
  )
}

export function ForgotPasswordPage() {
  const [result, setResult] = useState<{ message: string; token: string | null } | null>(null)
  const [error, setError] = useState('')
  const f = useForm<z.infer<typeof forgotSchema>>({ resolver: zodResolver(forgotSchema) })
  const onSubmit = f.handleSubmit(async (v) => {
    setError('')
    try { const r = await authApi.forgot(v.email); setResult({ message: r.message, token: r.reset_token }) } catch (e) { setError(errorMessage(e)) }
  })
  return (
    <Shell title="Reset your password" subtitle="Enter your account email.">
      {result ? (
        <div className="space-y-3">
          <Banner tone="green">{result.message}</Banner>
          {result.token ? (
            <Banner tone="blue">Development mode (no email server configured). Your reset token:<code className="mt-1 block break-all rounded bg-white p-2 text-xs">{result.token}</code>
              <Link className="mt-2 inline-block text-brand-600 underline" to={`/reset-password?token=${encodeURIComponent(result.token)}`}>Continue to reset</Link></Banner>
          ) : <p className="text-sm text-slate-500">Ask your administrator for the reset token if email delivery is not set up.</p>}
          <Link className="text-sm text-brand-600 hover:underline" to="/login">Back to sign in</Link>
        </div>
      ) : (
        <form onSubmit={onSubmit} className="space-y-4" noValidate>
          {error && <Banner tone="red">{error}</Banner>}
          <FormField label="Email" error={f.formState.errors.email?.message}><Input type="email" {...f.register('email')} /></FormField>
          <Button type="submit" className="w-full" loading={f.formState.isSubmitting}>Send reset instructions</Button>
          <Link className="block text-center text-sm text-brand-600 hover:underline" to="/login">Back to sign in</Link>
        </form>
      )}
    </Shell>
  )
}

export function ResetPasswordPage() {
  const [params] = useSearchParams()
  const nav = useNavigate()
  const [error, setError] = useState('')
  const f = useForm<z.infer<typeof resetSchema>>({ resolver: zodResolver(resetSchema), defaultValues: { token: params.get('token') ?? '' } })
  const onSubmit = f.handleSubmit(async (v) => {
    setError('')
    try { await authApi.reset({ token: v.token, new_password: v.password }); nav('/login', { replace: true }) } catch (e) { setError(errorMessage(e)) }
  })
  return (
    <Shell title="Choose a new password">
      <form onSubmit={onSubmit} className="space-y-4" noValidate>
        {error && <Banner tone="red">{error}</Banner>}
        <FormField label="Reset token" error={f.formState.errors.token?.message}><Input {...f.register('token')} /></FormField>
        <FormField label="New password" error={f.formState.errors.password?.message}><Input type="password" autoComplete="new-password" {...f.register('password')} /></FormField>
        <FormField label="Confirm password" error={f.formState.errors.confirm?.message}><Input type="password" autoComplete="new-password" {...f.register('confirm')} /></FormField>
        <Button type="submit" className="w-full" loading={f.formState.isSubmitting}>Update password</Button>
      </form>
    </Shell>
  )
}
