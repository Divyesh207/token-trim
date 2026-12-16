import { describe, expect, it } from 'vitest'
import { makeReport } from '../../test/fixtures'
import { leverSegments } from './levers'

describe('leverSegments', () => {
  it('splits today’s spend into remaining spend plus each lever, summing to the whole', () => {
    const { totals } = makeReport()
    const segments = leverSegments(totals)
    const total = segments.reduce((sum, s) => sum + s.value, 0)
    expect(total).toBeCloseTo(totals.current_monthly)
    expect(segments.reduce((sum, s) => sum + s.share, 0)).toBeCloseTo(1)
    expect(segments[0]).toMatchObject({ key: 'remaining' })
    expect(segments.find((s) => s.key === 'downgrade')?.value).toBe(240)
  })

  it('returns nothing for a zero-spend workload', () => {
    const { totals } = makeReport()
    expect(leverSegments({ ...totals, current_monthly: 0 })).toEqual([])
  })
})
