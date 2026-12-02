import { zodResolver } from '@hookform/resolvers/zod'
import { useState } from 'react'
import { useForm } from 'react-hook-form'
import type { z } from 'zod'
import { Badge, Banner, Button, Card, FormField, Input, PageHeader, Textarea, useToast } from '@/components/ui'
import { useAuth } from '@/context/AuthContext'
import { passwordChangeSchema, profileSchema } from '@/schemas'
import { errorMessage } from '@/services/api'
import { userApi } from '@/services/endpoints'
import { formatDate } from '@/utils/format'

export function ProfilePage() {
  const { user, setUser } = useAuth()
  const toast = useToast()
  const [pwError, setPwError] = useState('')
  const [err, setErr] = useState('')
  const pf = useForm<z.infer<typeof profileSchema>>({ resolver: zodResolver(profileSchema), defaultValues: { name: user?.name ?? '', organization: user?.organization ?? '', bio: user?.bio ?? '' } })
  const pw = useForm<z.infer<typeof passwordChangeSchema>>({ resolver: zodResolver(passwordChangeSchema) })
  if (!user) return null
  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <PageHeader title="Profile" />
      <Card className="space-y-4 p-5">
        <div className="flex flex-wrap items-center gap-2"><h2 className="font-semibold">{user.email}</h2><Badge tone={user.role === 'admin' ? 'brand' : 'slate'}>{user.role}</Badge><span className="text-xs text-slate-400">Member since {formatDate(user.created_at)}</span></div>
        {err && <Banner tone="red">{err}</Banner>}
        <form className="space-y-3" noValidate onSubmit={pf.handleSubmit(async (v) => { setErr(''); try { setUser(await userApi.update(v)); toast.success('Profile saved') } catch (e) { setErr(errorMessage(e)) } })}>
          <FormField label="Name" error={pf.formState.errors.name?.message}><Input {...pf.register('name')} /></FormField>
          <FormField label="Organization"><Input {...pf.register('organization')} /></FormField>
          <FormField label="About you"><Textarea rows={3} {...pf.register('bio')} /></FormField>
          <Button type="submit" loading={pf.formState.isSubmitting}>Save profile</Button>
        </form>
      </Card>
      <Card className="space-y-3 p-5">
        <h2 className="font-semibold">Change password</h2>
        {pwError && <Banner tone="red">{pwError}</Banner>}
        <form className="space-y-3" noValidate onSubmit={pw.handleSubmit(async (v) => {
          setPwError('')
          try { await userApi.changePassword({ current_password: v.current_password, new_password: v.new_password }); toast.success('Password changed. Other sessions were signed out.'); pw.reset() } catch (e) { setPwError(errorMessage(e)) }
        })}>
          <FormField label="Current password" error={pw.formState.errors.current_password?.message}><Input type="password" autoComplete="current-password" {...pw.register('current_password')} /></FormField>
          <FormField label="New password" error={pw.formState.errors.new_password?.message}><Input type="password" autoComplete="new-password" {...pw.register('new_password')} /></FormField>
          <FormField label="Confirm new password" error={pw.formState.errors.confirm?.message}><Input type="password" autoComplete="new-password" {...pw.register('confirm')} /></FormField>
          <Button type="submit" variant="secondary" loading={pw.formState.isSubmitting}>Update password</Button>
        </form>
      </Card>
    </div>
  )
}
