import { formatCompact, formatPercent } from '../../lib/format'
import { QUALITY_LABELS, TASK_LABELS } from '../../lib/types'
import type { WorkloadLineInput, WorkloadReport } from '../../lib/types'

/** The inputs behind the report: models and volumes, so a shared report can be checked. */
export function WorkloadTable({ lines, report }: { lines: WorkloadLineInput[]; report: WorkloadReport }) {
  const names = new Map(report.lines.map((l) => [l.model_id, l.model_name]))
  return (
    <div className="overflow-x-auto" role="region" aria-label="Workload inputs, scrollable" tabIndex={0}>
      <table className="w-full min-w-[640px] text-left text-sm">
        <caption className="sr-only">Workload inputs</caption>
        <thead className="border-b border-slate-200 text-slate-500">
          <tr>
            <th scope="col" className="py-2 pr-4 font-medium">Workload</th>
            <th scope="col" className="py-2 pr-4 font-medium">Model</th>
            <th scope="col" className="py-2 pr-4 text-right font-medium">Requests/mo</th>
            <th scope="col" className="py-2 pr-4 text-right font-medium">Tokens in / out</th>
            <th scope="col" className="py-2 pr-4 text-right font-medium">Cached / batch</th>
            <th scope="col" className="py-2 font-medium">Quality</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-100 text-slate-700">
          {lines.map((line, i) => (
            <tr key={i}>
              <th scope="row" className="py-2 pr-4 font-medium text-slate-900">
                {line.label || `Line ${i + 1}`}
                <span className="block text-xs font-normal text-slate-500">{TASK_LABELS[line.task_type]}</span>
              </th>
              <td className="py-2 pr-4">{names.get(line.model_id) ?? line.model_id}</td>
              <td className="py-2 pr-4 text-right tabular-nums">{formatCompact(line.requests_per_month)}</td>
              <td className="py-2 pr-4 text-right tabular-nums">
                {formatCompact(line.avg_input_tokens)} / {formatCompact(line.avg_output_tokens)}
              </td>
              <td className="py-2 pr-4 text-right tabular-nums">
                {formatPercent(line.cached_prefix_share)} / {formatPercent(line.batchable_share)}
              </td>
              <td className="py-2">{QUALITY_LABELS[line.quality]}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
