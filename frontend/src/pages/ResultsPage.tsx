import { useEffect, useMemo } from 'react'
import { ButtonLink } from '../components/ui'
import { formatUsd } from '../lib/format'
import { loadReport } from '../lib/storage'
import { ReportView } from '../features/report/ReportView'

/** The visitor's own results, read from this browser, with save, share and call actions. */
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

  return <ReportView mode="owner" report={saved.report} workload={saved.workload} reportId={saved.id ?? null} shareUrl={saved.url ?? null} />
}
