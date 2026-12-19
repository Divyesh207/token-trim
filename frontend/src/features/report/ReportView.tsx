import type { ReactNode } from 'react'
import { ButtonLink, Card } from '../../components/ui'
import { REPO_URL } from '../../components/Layout'
import { formatPercent, formatUsd } from '../../lib/format'
import type { WorkloadLineInput, WorkloadReport } from '../../lib/types'
import { LeverChart } from '../results/LeverChart'
import { LineCard } from '../results/LineCard'
import { savingsPercent } from '../results/levers'
import { VerdictBanner } from '../results/VerdictBanner'
import { LeadForm } from './LeadForm'
import { ShareBox } from './ShareBox'
import { WorkloadTable } from './WorkloadTable'

function Stat({ label, value, accent = false, hint }: { label: string; value: string; accent?: boolean; hint?: string }) {
  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-6">
      <dt className="text-sm font-medium text-slate-500">{label}</dt>
      <dd className={`mt-2 text-3xl font-bold tracking-tight tabular-nums sm:text-4xl ${accent ? 'text-brand-700' : 'text-slate-900'}`}>{value}</dd>
      {hint && <dd className="mt-1 text-sm text-slate-500">{hint}</dd>}
    </div>
  )
}

type Props =
  | { mode: 'owner'; report: WorkloadReport; workload?: WorkloadLineInput[]; reportId: string | null; shareUrl: string | null }
  | { mode: 'public'; report: WorkloadReport; workload: WorkloadLineInput[]; createdAt: string }

/** The report itself. The owner sees save, share and call actions; the public page sees a call to run their own. */
export function ReportView(props: Props) {
  const { report } = props
  const { totals } = report
  const pct = savingsPercent(totals)
  const owner = props.mode === 'owner'
  const reportId = owner ? props.reportId : null

  let verdictAction: ReactNode = null
  if (owner && reportId && report.verdict === 'meterline') {
    verdictAction = <LeadForm dark reportId={reportId} kind="meterline_call" submitLabel="Request a call with Meterline" />
  } else if (owner && reportId && report.verdict === 'efficient') {
    verdictAction = <LeadForm reportId={reportId} kind="price_alert" details={false} submitLabel="Tell me when prices drop for my stack" />
  } else if (owner && !reportId && report.verdict !== 'savings') {
    verdictAction = <p className="text-sm opacity-80">Saving is unavailable right now, so this can’t be requested yet. Please try again later.</p>
  } else if (!owner && report.verdict !== 'savings') {
    verdictAction = (
      <ButtonLink to="/audit" variant="secondary">
        Audit your own LLM spend
      </ButtonLink>
    )
  }

  const kicker = owner ? 'Your LLM cost audit' : `Shared LLM cost audit · ${new Date(props.createdAt).toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric' })}`
  const headline =
    totals.monthly_savings >= 0.5
      ? `${owner ? 'You' : 'This team'} could save ${formatUsd(totals.monthly_savings)} a month (${formatPercent(pct)})`
      : `${owner ? 'Your' : 'This'} setup is already close to optimal`

  return (
    <div className="mx-auto max-w-6xl px-4 py-10 sm:px-6 sm:py-14">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="text-sm font-semibold text-brand-700">{kicker}</p>
          <h1 className="mt-1 text-3xl font-bold tracking-tight text-balance text-slate-900 sm:text-4xl">{headline}</h1>
        </div>
        {owner ? (
          <ButtonLink to="/audit" variant="secondary">
            Edit workload
          </ButtonLink>
        ) : (
          <ButtonLink to="/audit">Audit your own spend, free</ButtonLink>
        )}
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
        <VerdictBanner report={report} action={verdictAction} />
      </div>

      {owner && (
        <section aria-labelledby="save-heading" className="mt-8 grid gap-6 lg:grid-cols-2">
          <Card className="p-5 sm:p-6">
            <h2 id="save-heading" className="text-lg font-semibold text-slate-900">
              Email me this report
            </h2>
            <p className="mt-1 text-sm text-slate-600">Get the link in your inbox so you can come back to it or forward it.</p>
            <div className="mt-4">
              {reportId ? (
                <LeadForm reportId={reportId} kind="save_report" submitLabel="Email me the report" />
              ) : (
                <p className="text-sm text-slate-600">Saving is unavailable right now. Your results are kept in this browser.</p>
              )}
            </div>
          </Card>
          <Card className="p-5 sm:p-6">
            <h2 className="text-lg font-semibold text-slate-900">Share it</h2>
            <p className="mt-1 text-sm text-slate-600">A public page with a preview image of your savings.</p>
            <div className="mt-4">
              {props.shareUrl ? (
                <ShareBox url={props.shareUrl} report={report} />
              ) : (
                <p className="text-sm text-slate-600">Sharing is unavailable right now. Recalculate later to get a public link.</p>
              )}
            </div>
          </Card>
        </section>
      )}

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

      {props.workload && props.workload.length > 0 && (
        <Card className="mt-8 p-5 sm:p-6">
          <h2 className="text-lg font-semibold text-slate-900">Workload</h2>
          <div className="mt-3">
            <WorkloadTable lines={props.workload} report={report} />
          </div>
        </Card>
      )}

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

      {!owner && (
        <div className="mt-10 rounded-2xl bg-slate-900 p-6 text-center text-white sm:p-8">
          <h2 className="text-2xl font-bold tracking-tight">What should your LLM bill be?</h2>
          <p className="mt-2 text-slate-300">Describe your workload in a sentence or fill in a form. Free, no sign-up, every price cited.</p>
          <ButtonLink to="/audit" className="mt-5">
            Run my free audit
          </ButtonLink>
        </div>
      )}
    </div>
  )
}
