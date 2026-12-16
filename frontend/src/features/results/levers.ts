import type { LeverSavings, WorkloadTotals } from '../../lib/types'

export const LEVER_META: Record<keyof LeverSavings, { label: string; color: string; description: string }> = {
  downgrade: { label: 'Model downgrade', color: '#047857', description: 'Cheaper model that meets your quality requirement' },
  routing: { label: 'Routing', color: '#0d9488', description: 'Easy share of requests sent to a small model' },
  caching: { label: 'Prompt caching', color: '#0369a1', description: 'Repeated prefix billed at cache rates' },
  batch: { label: 'Batch / off-peak', color: '#7c3aed', description: 'Requests that can wait, at batch rates' },
}

export const LEVER_KEYS = ['downgrade', 'routing', 'caching', 'batch'] as const

export interface ChartSegment {
  key: keyof LeverSavings | 'remaining'
  label: string
  value: number
  share: number
  color: string
}

/** Splits today's spend into what is still spent and what each lever saves. Shares sum to 1. */
export function leverSegments(totals: WorkloadTotals): ChartSegment[] {
  const current = totals.current_monthly
  if (current <= 0) return []
  const levers = LEVER_KEYS.map((key) => ({
    key,
    label: LEVER_META[key].label,
    value: Math.max(0, totals.levers[key]),
    share: Math.max(0, totals.levers[key]) / current,
    color: LEVER_META[key].color,
  }))
  const saved = levers.reduce((sum, l) => sum + l.value, 0)
  const remaining = Math.max(0, current - saved)
  return [{ key: 'remaining', label: 'Still spent (optimised)', value: remaining, share: remaining / current, color: '#cbd5e1' }, ...levers]
}

export function savingsPercent(totals: WorkloadTotals): number {
  return totals.current_monthly > 0 ? totals.monthly_savings / totals.current_monthly : 0
}
