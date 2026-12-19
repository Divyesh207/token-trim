import { formatPercent, formatUsd } from '../../lib/format'
import type { WorkloadTotals } from '../../lib/types'
import { LEVER_META, leverSegments } from './levers'

/** One stacked bar of today's monthly spend: the part still spent, plus what each lever removes. */
export function LeverChart({ totals }: { totals: WorkloadTotals }) {
  const segments = leverSegments(totals)
  if (!segments.length) return null
  const levers = segments.filter((s) => s.key !== 'remaining')
  return (
    <figure>
      <figcaption className="text-sm text-slate-600">
        Where today’s {formatUsd(totals.current_monthly)}/month goes after optimisation
      </figcaption>
      <div className="mt-4 flex h-10 w-full overflow-hidden rounded-lg bg-slate-100" aria-hidden="true">
        {segments.map((s) =>
          s.share > 0 ? <div key={s.key} style={{ width: `${s.share * 100}%`, backgroundColor: s.color }} title={`${s.label}: ${formatUsd(s.value)}`} /> : null,
        )}
      </div>
      <table className="mt-5 w-full text-sm">
        <caption className="sr-only">Monthly savings by lever</caption>
        <thead className="sr-only">
          <tr>
            <th scope="col">Lever</th>
            <th scope="col">Monthly saving</th>
            <th scope="col">Share of today’s spend</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-100">
          {levers.map((s) => (
            <tr key={s.key}>
              <th scope="row" className="py-2 text-left font-normal">
                <span className="flex items-center gap-2.5">
                  <span className="size-3 shrink-0 rounded-sm" style={{ backgroundColor: s.color }} aria-hidden="true" />
                  <span className="font-medium text-slate-900">{s.label}</span>
                  <span className="hidden text-slate-500 md:inline">· {s.key !== 'remaining' && LEVER_META[s.key].description}</span>
                </span>
              </th>
              <td className="py-2 whitespace-nowrap text-right font-semibold tabular-nums text-slate-900">{s.value > 0 ? `−${formatUsd(s.value)}` : '—'}</td>
              <td className="w-16 py-2 text-right tabular-nums text-slate-500">{s.value > 0 ? formatPercent(s.share) : ''}</td>
            </tr>
          ))}
          <tr>
            <th scope="row" className="py-2 text-left font-normal">
              <span className="flex items-center gap-2.5">
                <span className="size-3 shrink-0 rounded-sm bg-slate-300" aria-hidden="true" />
                <span className="font-medium text-slate-900">Optimised monthly spend</span>
              </span>
            </th>
            <td className="py-2 text-right font-semibold tabular-nums text-slate-900">{formatUsd(totals.optimized_monthly)}</td>
            <td className="w-16 py-2 text-right tabular-nums text-slate-500">{formatPercent(totals.optimized_monthly / totals.current_monthly)}</td>
          </tr>
        </tbody>
      </table>
    </figure>
  )
}
