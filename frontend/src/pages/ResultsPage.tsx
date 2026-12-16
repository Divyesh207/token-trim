import { useEffect, useMemo } from 'react'
import { ButtonLink, Card } from '../components/ui'
import { REPO_URL } from '../components/Layout'
import { formatPercent, formatUsd } from '../lib/format'
import { loadReport } from '../lib/storage'
import { LeverChart } from '../features/results/LeverChart'
import { LineCard } from '../features/results/LineCard'
import { savingsPercent } from '../features/results/levers'
import { VerdictBanner } from '../features/results/VerdictBanner'

function Stat({ label, value, accent = false, hint }: { label: string; value: string; accent?: boolean; hint?: string }) {
  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-6">
      <dt className="text-sm font-medium text-slate-500">{label}</dt>
      <dd className={`mt-2 text-3xl font-bold tracking-tight tabular-nums sm:text-4xl ${accent ? 'text-brand-700' : 'text-slate-900'}`}>{value}</dd>
      {hint && <dd className="mt-1 text-sm text-slate-500">{hint}</dd>}
    </div>
  )
}

export function ResultsPage() {
  const saved = useMemo(() => loadReport(), [])

  useEffect(() => {
    document.title = saved ? `Save ${formatUsd(saved.report.totals.annual_savings)}/year on LLM APIs · TokenTrim` : 'Your results · TokenTrim'
  }, [saved])

  if (!saved) {
    return (
      <div className="mx-auto max-w-xl px-4 py-20 text-center sm:px-6">
        <h1 className="text-2xl font-bold text-slate-900">No results yet</h1>
        <p className="mt-3 text-slate-600">Describe your workload first and we’ll calculate what it should cost.</p>
        <ButtonLink to="/audit" className="mt-6">
          Start an audit
        </ButtonLink>
      </div>
    )
  }

  const { report } = saved
  const { totals } = report
  const pct = savingsPercent(totals)

  return (
    <div className="mx-auto max-w-6xl px-4 py-10 sm:px-6 sm:py-14">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="text-sm font-semibold text-brand-700">Your LLM cost audit</p>
          <h1 className="mt-1 text-3xl font-bold tracking-tight text-balance text-slate-900 sm:text-4xl">
            {totals.monthly_savings >= 0.5
              ? `You could save ${formatUsd(totals.monthly_savings)} a month (${formatPercent(pct)})`
              : 'Your setup is already close to optimal'}
          </h1>
        </div>
        <ButtonLink to="/audit" variant="secondary">
          Edit workload
        </ButtonLink>
      </div>

      <dl className="mt-8 grid gap-4 sm:grid-cols-3">
        <Stat label="Current monthly spend" value={formatUsd(totals.current_monthly)} hint="List price, incl. automatic caching" />
        <Stat label="Optimised monthly spend" value={formatUsd(totals.optimized_monthly)} hint="With the changes below" />
        <Stat
          label="Annual savings"
          value={formatUsd(totals.annual_savings)}
          accent
          hint={totals.commitment_savings > 0 ? `${formatUsd(totals.annual_savings_with_commitment)} with Meterline` : undefined}
        />
      </dl>

      <div className="mt-8">
        <VerdictBanner report={report} />
      </div>

      <Card className="mt-8 p-5 sm:p-6">
        <h2 className="text-lg font-semibold text-slate-900">Savings by lever</h2>
        <div className="mt-4">
          <LeverChart totals={totals} />
        </div>
        {totals.commitment_savings > 0 && (
          <p className="mt-4 border-t border-slate-100 pt-4 text-sm text-slate-600">
            Not included above: Meterline committed capacity would take a further{' '}
            <span className="font-semibold text-slate-900">{formatUsd(totals.commitment_savings)}/month</span> off the optimised spend (assumed flat 20%).
          </p>
        )}
      </Card>

      <section className="mt-10" aria-labelledby="lines-heading">
        <h2 id="lines-heading" className="text-xl font-bold tracking-tight text-slate-900">
          Per-workload breakdown
        </h2>
        <div className="mt-4 space-y-6">
          {report.lines.map((line) => (
            <LineCard key={line.index} line={line} />
          ))}
        </div>
      </section>

      <section className="mt-10 grid gap-6 lg:grid-cols-2" aria-label="Method">
        <Card className="p-5 sm:p-6">
          <h2 className="text-base font-semibold text-slate-900">How savings are counted</h2>
          <ol className="mt-3 space-y-1.5 text-sm text-slate-600">
            {report.lever_order.map((step) => (
              <li key={step}>{step}</li>
            ))}
          </ol>
        </Card>
        <Card className="p-5 sm:p-6">
          <h2 className="text-base font-semibold text-slate-900">Assumptions</h2>
          <ul className="mt-3 list-disc space-y-1.5 pl-5 text-sm text-slate-600">
            {report.assumptions.map((a) => (
              <li key={a}>{a}</li>
            ))}
          </ul>
          <p className="mt-4 text-xs text-slate-500">
            Prices version {report.pricing_version} ·{' '}
            <a className="underline underline-offset-2" href={`${REPO_URL}/blob/main/PRICING_SOURCES.md`}>
              every price and its source
            </a>{' '}
            ·{' '}
            <a className="underline underline-offset-2" href={`${REPO_URL}/blob/main/MODEL_TIERS.md`}>
              model tiers and benchmarks
            </a>
          </p>
        </Card>
      </section>
    </div>
  )
}
