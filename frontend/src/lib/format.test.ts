import { describe, expect, it } from 'vitest'
import { formatCompact, formatPercent, formatUsd } from './format'

describe('formatUsd', () => {
  it('uses whole dollars for large amounts', () => {
    expect(formatUsd(12345.67)).toBe('$12,346')
  })
  it('keeps cents for small amounts', () => {
    expect(formatUsd(4.5)).toBe('$4.50')
  })
  it('renders a dash for non-finite input', () => {
    expect(formatUsd(Number.NaN)).toBe('—')
  })
})

describe('formatCompact / formatPercent', () => {
  it('compacts large counts', () => {
    expect(formatCompact(40000)).toBe('40K')
  })
  it('rounds shares to whole percents', () => {
    expect(formatPercent(0.354)).toBe('35%')
  })
})
