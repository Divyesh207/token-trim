import { formatUsd } from '../../lib/format'
import type { WorkloadReport } from '../../lib/types'

/** The brief's two honest edges: a prominent Meterline offer above $1,000/month, and no invented savings below $50. */
export function VerdictBanner({ report }: { report: WorkloadReport }) {
  const { totals, verdict } = report
  if (verdict === 'meterline') {
    return (
      <section aria-labelledby="meterline-heading" className="rounded-2xl bg-slate-900 p-6 text-white sm:p-8">
        <p className="text-sm font-semibold text-emerald-300">Meterline committed capacity</p>
        <h2 id="meterline-heading" className="mt-2 text-2xl font-bold tracking-tight">
          Capture another {formatUsd(totals.commitment_savings)}/month on top
        </h2>
        <p className="mt-3 max-w-2xl text-slate-300">
          At your volume, Meterline’s committed-use capacity and routing gateway can take a further 20% off the optimised bill (an assumed flat rate),
          and do the routing for you. That is {formatUsd(totals.commitment_savings * 12)} a year beyond the self-serve savings above.
        </p>
        <p className="mt-5 inline-flex rounded-lg bg-white/10 px-4 py-2.5 text-sm font-medium text-slate-200">
          Booking a call with Meterline arrives with report saving (in progress).
        </p>
      </section>
    )
  }
  if (verdict === 'efficient') {
    return (
      <section aria-labelledby="efficient-heading" className="rounded-2xl border border-brand-600/30 bg-brand-50 p-6 sm:p-8">
        <h2 id="efficient-heading" className="text-2xl font-bold tracking-tight text-slate-900">
          You’re already running an efficient setup
        </h2>
        <p className="mt-3 max-w-2xl text-slate-700">
          We found under $50/month of savings you could capture yourself ({formatUsd(totals.monthly_savings)}). We won’t pretend otherwise. Prices
          change often, so it’s worth checking again when they do.
        </p>
        <p className="mt-5 inline-flex rounded-lg bg-white px-4 py-2.5 text-sm font-medium text-slate-600 shadow-sm">
          “Tell me when prices drop for my stack” alerts arrive with report saving (in progress).
        </p>
      </section>
    )
  }
  return null
}
