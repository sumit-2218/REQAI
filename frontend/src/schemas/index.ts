import { z } from 'zod'

export const loginSchema = z.object({
  email: z.string().trim().min(1, 'Email is required').email('Enter a valid email address'),
  password: z.string().min(1, 'Password is required'),
})

export const registerSchema = z
  .object({
    name: z.string().trim().min(1, 'Name is required').max(100),
    email: z.string().trim().min(1, 'Email is required').email('Enter a valid email address'),
    password: z.string().min(8, 'Use at least 8 characters').max(128),
    confirm: z.string(),
  })
  .refine((v) => v.password === v.confirm, { path: ['confirm'], message: 'Passwords do not match' })

export const forgotSchema = z.object({ email: z.string().trim().email('Enter a valid email address') })

export const resetSchema = z
  .object({ token: z.string().min(10, 'Paste the reset token'), password: z.string().min(8, 'Use at least 8 characters'), confirm: z.string() })
  .refine((v) => v.password === v.confirm, { path: ['confirm'], message: 'Passwords do not match' })

export const projectSchema = z.object({
  name: z.string().trim().min(1, 'Project name is required').max(120),
  idea: z.string().trim().min(10, 'Describe your idea in at least a sentence').max(6000),
  description: z.string().max(6000).optional(),
  project_type: z.string().max(100).optional(),
  domain: z.string().max(100).optional(),
  target_users: z.string().max(500).optional(),
})
export type ProjectFormValues = z.infer<typeof projectSchema>

export const profileSchema = z.object({ name: z.string().trim().min(1, 'Name is required').max(100), organization: z.string().max(200).optional(), bio: z.string().max(1000).optional() })

export const passwordChangeSchema = z
  .object({ current_password: z.string().min(1, 'Required'), new_password: z.string().min(8, 'Use at least 8 characters'), confirm: z.string() })
  .refine((v) => v.new_password === v.confirm, { path: ['confirm'], message: 'Passwords do not match' })

export const requirementSchema = z.object({
  title: z.string().trim().min(1, 'Title is required').max(200),
  description: z.string().max(3000).optional(),
  actor: z.string().max(100).optional(),
  priority: z.enum(['High', 'Medium', 'Low']),
  category: z.string().max(100).optional(),
  acceptance: z.string().optional(),
  depends_on: z.string().optional(),
})
export type RequirementFormValues = z.infer<typeof requirementSchema>

export const ticketSchema = z.object({
  subject: z.string().trim().min(3, 'Subject is too short').max(200),
  description: z.string().trim().min(3, 'Please describe the problem').max(5000),
  category: z.enum(['bug', 'question', 'feature', 'account', 'other']),
})
export type TicketFormValues = z.infer<typeof ticketSchema>
