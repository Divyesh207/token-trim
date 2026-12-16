const usd0 = new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD', maximumFractionDigits: 0 })
const usd2 = new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD', minimumFractionDigits: 2, maximumFractionDigits: 2 })
const compact = new Intl.NumberFormat('en-US', { notation: 'compact', maximumFractionDigits: 1 })

/** Dollar amount for headline figures: whole dollars at or above $100, cents below. */
export function formatUsd(value: number): string {
  if (!Number.isFinite(value)) return '—'
  return Math.abs(value) >= 100 ? usd0.format(value) : usd2.format(value)
}

/** Large counts such as requests per month: 40000 -> "40K". */
export function formatCompact(value: number): string {
  if (!Number.isFinite(value)) return '—'
  return compact.format(value)
}

/** Share in [0, 1] -> "35%". */
export function formatPercent(share: number): string {
  if (!Number.isFinite(share)) return '—'
  return `${Math.round(share * 100)}%`
}
