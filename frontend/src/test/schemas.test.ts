import { describe, expect, it } from 'vitest'
import { loginSchema, passwordChangeSchema, projectSchema, registerSchema, requirementSchema } from '@/schemas'

describe('form schemas', () => {
  it('rejects an invalid login email and accepts a valid one', () => {
    expect(loginSchema.safeParse({ email: 'nope', password: 'x' }).success).toBe(false)
    expect(loginSchema.safeParse({ email: 'a@b.co', password: 'x' }).success).toBe(true)
  })

  it('requires matching, long-enough passwords on registration', () => {
    const base = { name: 'Ann', email: 'ann@example.com' }
    expect(registerSchema.safeParse({ ...base, password: 'short', confirm: 'short' }).success).toBe(false)
    const mismatch = registerSchema.safeParse({ ...base, password: 'longenough1', confirm: 'different1' })
    expect(mismatch.success).toBe(false)
    if (!mismatch.success) expect(mismatch.error.issues[0].path).toEqual(['confirm'])
    expect(registerSchema.safeParse({ ...base, password: 'longenough1', confirm: 'longenough1' }).success).toBe(true)
  })

  it('requires a meaningful project idea', () => {
    expect(projectSchema.safeParse({ name: 'X', idea: 'too short' }).success).toBe(false)
    expect(projectSchema.safeParse({ name: 'X', idea: 'A web app for managing a small library' }).success).toBe(true)
    expect(projectSchema.safeParse({ name: '  ', idea: 'A web app for managing a small library' }).success).toBe(false)
  })

  it('validates requirement priority values', () => {
    expect(requirementSchema.safeParse({ title: 'T', priority: 'High' }).success).toBe(true)
    expect(requirementSchema.safeParse({ title: 'T', priority: 'Urgent' }).success).toBe(false)
  })

  it('validates password change confirmation', () => {
    expect(passwordChangeSchema.safeParse({ current_password: 'a', new_password: 'newpassword1', confirm: 'newpassword2' }).success).toBe(false)
  })
})
