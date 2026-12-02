import { describe, expect, it } from 'vitest'
import { errorMessage, tokens } from '@/services/api'

describe('api client helpers', () => {
  it('stores and clears tokens', () => {
    tokens.set('a', 'r')
    expect(tokens.access).toBe('a')
    expect(tokens.refresh).toBe('r')
    tokens.clear()
    expect(tokens.access).toBeNull()
  })
  it('turns thrown values into readable messages', () => {
    expect(errorMessage(new Error('boom'))).toBe('boom')
    expect(errorMessage('weird', 'fallback')).toBe('fallback')
  })
})
