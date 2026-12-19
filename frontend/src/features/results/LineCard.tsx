import { Badge, Card } from '../../components/ui'
import { formatPercent, formatUsd } from '../../lib/format'
import { QUALITY_LABELS, TASK_LABELS } from '../../lib/types'
import type { LineResult } from '../../lib/types'
import { LEVER_KEYS, LEVER_META } from './levers'

function ActionHeadline({ line }: { line: LineResult }) {
  if (line.action === 'switch') {
    return (
      <>
        <span className="text-slate-500 line-through decoration-slate-300">{line.model_name}</span>
        <span aria-hidden="true" className="text-slate-400">→</span>
        <span className="sr-only">switch to</span>
        <span>{line.target_model_name}</span>
      </>
    )
  }
  if (line.action === 'route') {
    return (
      <>
        <span>Keep {line.model_name}</span>
        <span className="text-slate-500">+</span>
        <span>
          route {formatPercent(line.routing_share)} to {line.routed_model_name}
        </span>
      </>
    )
  }
  return <span>Keep {line.model_name}</span>
}

export function LineCard({ line }: { line: LineResult }) {
  const saved = line.current_monthly - line.optimized_monthly
  const pct = line.current_monthly > 0 ? saved / line.current_monthly : 0
  const usedLevers = LEVER_KEYS.filter((k) => line.levers[k] > 0.005)
  return (
    <Card className="p-5 sm:p-6">
      <div className="flex flex-wrap items-center gap-2">
        <h3 className="text-lg font-semibold text-slate-900">{line.label || `Workload ${line.index + 1}`}</h3>
        <Badge>{TASK_LABELS[line.task_type]}</Badge>
        <Badge tone="blue">{QUALITY_LABELS[line.quality]}</Badge>
      </div>

      <p className="mt-3 flex flex-wrap items-center gap-x-2 gap-y-1 text-base font-medium text-slate-900">
        <ActionHeadline line={line} />
      </p>
      <p className="mt-2 text-slate-600">{line.reason}</p>

      <dl className="mt-5 grid grid-cols-3 gap-3 rounded-xl bg-slate-50 p-4">
        <div>
          <dt className="text-xs text-slate-500">Today</dt>
          <dd className="text-lg font-semibold tabular-nums text-slate-900">{formatUsd(line.current_monthly)}</dd>
        </div>
        <div>
          <dt className="text-xs text-slate-500">Optimised</dt>
          <dd className="text-lg font-semibold tabular-nums text-slate-900">{formatUsd(line.optimized_monthly)}</dd>
        </div>
        <div>
          <dt className="text-xs text-slate-500">Saving / month</dt>
          <dd className="text-lg font-semibold tabular-nums text-brand-700">
            {formatUsd(saved)} <span className="text-sm font-medium">({formatPercent(pct)})</span>
          </dd>
        </div>
      </dl>

      {usedLevers.length > 0 && (
        <ul className="mt-4 flex flex-wrap gap-2" aria-label="Savings by lever">
          {usedLevers.map((k) => (
            <li key={k} className="inline-flex items-center gap-1.5 rounded-full border border-slate-200 px-2.5 py-1 text-xs text-slate-700">
              <span className="size-2 rounded-full" style={{ backgroundColor: LEVER_META[k].color }} aria-hidden="true" />
              {LEVER_META[k].label} {formatUsd(line.levers[k])}
            </li>
          ))}
        </ul>
      )}

      {line.routing_alternative && (
        <p className="mt-4 rounded-lg border border-slate-200 p-3 text-sm text-slate-600">
          <span className="font-medium text-slate-900">Also considered:</span> keep {line.model_name} and route an assumed{' '}
          {formatPercent(line.routing_alternative.routing_share)} of easy requests to {line.routing_alternative.routed_model_name}, for{' '}
          {formatUsd(line.routing_alternative.monthly_cost)}/mo (saves {formatUsd(line.routing_alternative.monthly_savings)}). The
          recommendation above is cheaper.
        </p>
      )}

      {line.warnings.length > 0 && (
        <ul className="mt-4 space-y-1 rounded-lg border border-amber-200 bg-amber-50 p-3 text-sm text-amber-900">
          {line.warnings.map((w) => (
            <li key={w}>{w}</li>
          ))}
        </ul>
      )}

      {line.options.length > 0 && (
        <div className="mt-6">
          <h4 className="text-sm font-semibold text-slate-900">Top {line.options.length} alternatives</h4>
          <p className="text-xs text-slate-500">
            Monthly cost if all of this workload moved there, with caching and batch applied. List price in grey.
          </p>
          <div className="mt-3 overflow-x-auto" role="region" aria-label={`Alternatives for ${line.label ?? `workload ${line.index + 1}`}, scrollable`} tabIndex={0}>
            <table className="w-full min-w-[520px] text-sm">
              <thead>
                <tr className="border-b border-slate-200 text-left text-xs text-slate-500">
                  <th scope="col" className="py-2 pr-3 font-medium">Model</th>
                  <th scope="col" className="py-2 pr-3 font-medium">Tier</th>
                  <th scope="col" className="py-2 pr-3 text-right font-medium">Monthly</th>
                  <th scope="col" className="py-2 font-medium">Trade-off</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {line.options.map((o) => (
                  <tr key={o.model_id}>
                    <td className="py-2.5 pr-3 align-top">
                      <span className="font-medium text-slate-900">{o.model_name}</span>
                      <span className="block text-xs text-slate-500">{o.provider}</span>
                    </td>
                    <td className="py-2.5 pr-3 align-top">
                      <Badge tone={o.tier === 1 ? 'green' : 'slate'}>Tier {o.tier}</Badge>
                    </td>
                    <td className="py-2.5 pr-3 text-right align-top tabular-nums">
                      <span className="font-semibold text-slate-900">{formatUsd(o.monthly_cost)}</span>
                      <span className="block text-xs text-slate-500">{formatUsd(o.list_monthly_cost)} list</span>
                    </td>
                    <td className="py-2.5 align-top text-slate-600">{o.tradeoff}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {line.assumptions.length > 0 && (
        <details className="mt-5 text-sm">
          <summary className="cursor-pointer rounded font-medium text-slate-700 focus-visible:outline-2 focus-visible:outline-brand-600">
            Assumptions for this line
          </summary>
          <ul className="mt-2 list-disc space-y-1 pl-5 text-slate-600">
            {line.assumptions.map((a) => (
              <li key={a}>{a}</li>
            ))}
          </ul>
        </details>
      )}
    </Card>
  )
}
