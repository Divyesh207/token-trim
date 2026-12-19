import { useEffect, useState } from 'react'
import { useParams } from 'react-router'
import { ButtonLink, Spinner } from '../components/ui'
import { ApiError, fetchPublicReport } from '../lib/api'
import { formatUsd } from '../lib/format'
import type { PublicReport } from '../lib/types'
import { ReportView } from '../features/report/ReportView'

type State = { status: 'loading' } | { status: 'ready'; data: PublicReport } | { status: 'missing' } | { status: 'error'; message: string }

/** /r/:id, the public report anyone with the link can open. The server adds the preview tags. */
export function SharedReportPage() {
  const { id = '' } = useParams()
  const [state, setState] = useState<State>({ status: 'loading' })

  useEffect(() => {
    let live = true
    fetchPublicReport(id)
      .then((data) => live && setState({ status: 'ready', data }))
      .catch((e: unknown) => {
        if (!live) return
        if (e instanceof ApiError && e.status === 404) setState({ status: 'missing' })
        else setState({ status: 'error', message: e instanceof Error ? e.message : 'Could not load this report.' })
      })
    return () => {
      live = false
    }
  }, [id])

  useEffect(() => {
    if (state.status === 'ready') {
      const { totals, verdict } = state.data.report
      document.title = verdict === 'efficient' ? 'An efficient LLM stack · TokenTrim' : `This team could save ${formatUsd(totals.monthly_savings)}/month on LLM APIs · TokenTrim`
    } else if (state.status === 'missing') {
      document.title = 'Report not found · TokenTrim'
    }
  }, [state])

  if (state.status === 'loading') {
    return (
      <div className="min-h-dvh px-6 py-20 text-center text-slate-600">
        <Spinner label="Loading report…" />
      </div>
    )
  }
  if (state.status !== 'ready') {
    return (
      <div className="mx-auto max-w-xl px-4 py-20 text-center sm:px-6">
        <h1 className="text-2xl font-bold text-slate-900">{state.status === 'missing' ? 'Report not found' : 'Couldn’t load this report'}</h1>
        <p className="mt-3 text-slate-600">
          {state.status === 'missing' ? 'This link doesn’t match a saved report. Check that it was copied in full.' : state.message}
        </p>
        <ButtonLink to="/audit" className="mt-6">
          Run your own audit
        </ButtonLink>
      </div>
    )
  }
  const { data } = state
  return <ReportView mode="public" report={data.report} workload={data.workload.lines} createdAt={data.created_at} />
}
