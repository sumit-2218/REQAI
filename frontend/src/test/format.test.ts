import { describe, expect, it } from 'vitest'
import { formatDate, lines, timeAgo } from '@/utils/format'

describe('format helpers', () => {
  it('splits non-empty trimmed lines', () => { expect(lines(' a \n\n b\n')).toEqual(['a', 'b']) })
  it('handles missing dates', () => { expect(formatDate(null)).toBe('—'); expect(formatDate('garbage')).toBe('—') })
  it('describes recent times', () => {
    expect(timeAgo(new Date().toISOString())).toBe('just now')
    expect(timeAgo(new Date(Date.now() - 5 * 60_000).toISOString())).toBe('5 min ago')
  })
})
