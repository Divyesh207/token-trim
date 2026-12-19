import { useEffect, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import { useNavigate, useSearchParams } from 'react-router'
import { Button, Spinner } from '../components/ui'
import { ApiError, createReport, estimateWorkload, fetchCatalog } from '../lib/api'
import { saveReport } from '../lib/storage'
import type { IntakeResponse, ModelSummary, WorkloadLineInput } from '../lib/types'
import { IntakePanel } from '../features/intake/IntakePanel'
import { draftFromIntake, LIMITS, validateLine } from '../features/workload/draft'
import type { LineDraft, LineErrors } from '../features/workload/draft'
import { LineEditor } from '../features/workload/LineEditor'
import { useWorkloadDraft } from '../features/workload/useWorkloadDraft'

type CatalogState = { status: 'loading' } | { status: 'ready'; models: ModelSummary[] } | { status: 'error'; message: string }

export function AuditPage() {
  const [params, setParams] = useSearchParams()
  const navigate = useNavigate()
  const draft = useWorkloadDraft(params.get('example') === '1')
  const [catalog, setCatalog] = useState<CatalogState>({ status: 'loading' })
  const [errors, setErrors] = useState<Record<string, LineErrors>>({})
  const [submitError, setSubmitError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)
  const summaryRef = useRef<HTMLDivElement>(null)
  const filledRef = useRef<HTMLDivElement>(null)
  const [filled, setFilled] = useState<{ count: number; warnings: string[]; previous: LineDraft[] } | null>(null)

  useEffect(() => {
    // The example is loaded once into state; drop the flag so a reload keeps the user's edits.
    if (params.get('example')) setParams({}, { replace: true })
  }, [params, setParams])

  useEffect(() => {
    document.title = 'Audit your LLM spend · TokenTrim'
    fetchCatalog()
      .then((c) => setCatalog({ status: 'ready', models: c.models }))
      .catch((e: unknown) => setCatalog({ status: 'error', message: e instanceof Error ? e.message : 'Could not load models.' }))
  }, [])

  async function onSubmit(event: FormEvent) {
    event.preventDefault()
    setSubmitError(null)
    const nextErrors: Record<string, LineErrors> = {}
    const values: WorkloadLineInput[] = []
    for (const line of draft.lines) {
      const { errors: lineErrors, value } = validateLine(line)
      if (value) values.push(value)
      else nextErrors[line.id] = lineErrors
    }
    setErrors(nextErrors)
    if (Object.keys(nextErrors).length) {
      requestAnimationFrame(() => summaryRef.current?.focus())
      return
    }
    setSubmitting(true)
    try {
      try {
        const saved = await createReport(values)
        saveReport(saved.report, { id: saved.id, url: saved.url, workload: values })
      } catch (e: unknown) {
        // Saving is optional: if storage is off or busy, still show the results, just without a share link.
        if (!(e instanceof ApiError) || e.status === 422) throw e
        saveReport(await estimateWorkload(values), { workload: values })
      }
      navigate('/results')
    } catch (e: unknown) {
      setSubmitError(e instanceof Error ? e.message : 'Something went wrong. Please try again.')
      requestAnimationFrame(() => summaryRef.current?.focus())
    } finally {
      setSubmitting(false)
    }
  }

  function clearErrors(lineId: string, fields: string[]) {
    setErrors((prev) => {
      const current = prev[lineId]
      if (!current || !fields.some((f) => f in current)) return prev
      const next = { ...current }
      for (const f of fields) delete next[f as keyof LineErrors]
      return { ...prev, [lineId]: next }
    })
  }

  function onIntake(result: IntakeResponse) {
    setFilled({ count: result.lines.length, warnings: result.warnings, previous: draft.lines })
    draft.replaceAll(result.lines.map(draftFromIntake))
    setErrors({})
    setSubmitError(null)
    requestAnimationFrame(() => filledRef.current?.focus())
  }

  function undoIntake() {
    if (!filled) return
    draft.replaceAll(filled.previous)
    setFilled(null)
  }

  const errorCount = Object.values(errors).reduce((n, e) => n + Object.keys(e).length, 0)

  return (
    <div className="mx-auto max-w-4xl px-4 py-10 sm:px-6 sm:py-14">
      <h1 className="text-3xl font-bold tracking-tight text-slate-900">Describe your LLM workload</h1>
      <p className="mt-3 text-slate-600">
        Add one line per distinct use: a chat assistant, a nightly job, an agent. Averages are fine. Your draft is saved in this browser as you type.
      </p>
      <p className="mt-2 text-sm text-slate-500">
        Not sure what to enter?{' '}
        <button type="button" onClick={draft.loadExample} className="font-medium text-brand-700 underline underline-offset-4 hover:text-brand-800">
          Load the example workload
        </button>
        .
      </p>

      <div className="mt-6">
        <IntakePanel onResult={onIntake} />
      </div>

      <div ref={filledRef} tabIndex={-1} aria-live="polite" className="outline-none">
        {filled && (
          <div className="mt-6 rounded-lg border border-amber-200 bg-amber-50 p-4 text-sm text-amber-950">
            <p>
              <span className="font-semibold">
                Filled in {filled.count === 1 ? '1 workload' : `${filled.count} workloads`} from your description.
              </span>{' '}
              Fields marked <span className="rounded bg-amber-100 px-1 font-medium">AI guess</span> were estimated, and empty fields
              need you. Check them, then press Calculate.
            </p>
            {filled.warnings.length > 0 && (
              <ul className="mt-2 list-disc space-y-1 pl-5">
                {filled.warnings.map((w) => (
                  <li key={w}>{w}</li>
                ))}
              </ul>
            )}
            <button type="button" onClick={undoIntake} className="mt-2 font-medium text-amber-950 underline underline-offset-4">
              Undo and restore my previous form
            </button>
          </div>
        )}
      </div>

      <div ref={summaryRef} tabIndex={-1} aria-live="polite" className="mt-6 outline-none">
        {errorCount > 0 && (
          <div className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-800">
            Please fix {errorCount === 1 ? '1 field' : `${errorCount} fields`} below before calculating.
          </div>
        )}
        {submitError && <div className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-800">{submitError}</div>}
      </div>

      {catalog.status === 'loading' && (
        <p className="mt-8 text-slate-600">
          <Spinner label="Loading models…" />
        </p>
      )}
      {catalog.status === 'error' && (
        <div className="mt-8 rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-800">
          Could not load the model list: {catalog.message}{' '}
          <button type="button" className="font-semibold underline" onClick={() => window.location.reload()}>
            Retry
          </button>
        </div>
      )}

      {catalog.status === 'ready' && (
        <form onSubmit={onSubmit} noValidate className="mt-6 space-y-6">
          {draft.lines.map((line, i) => (
            <LineEditor
              key={line.id}
              index={i}
              draft={line}
              errors={errors[line.id] ?? {}}
              models={catalog.models}
              canRemove={draft.lines.length > 1}
              onChange={(patch) => {
                draft.update(line.id, patch)
                clearErrors(line.id, Object.keys(patch))
              }}
              onRemove={() => draft.remove(line.id)}
            />
          ))}

          <div className="flex flex-col-reverse gap-3 sm:flex-row sm:items-center sm:justify-between">
            <div className="flex gap-2">
              <Button variant="secondary" onClick={draft.add} disabled={draft.lines.length >= LIMITS.maxLines}>
                + Add workload
              </Button>
              <Button variant="ghost" onClick={draft.reset}>
                Clear all
              </Button>
            </div>
            <Button type="submit" className="px-6 py-3 text-base" disabled={submitting}>
              {submitting ? <Spinner label="Calculating…" /> : 'Calculate my savings'}
            </Button>
          </div>
          <p className="text-xs text-slate-500">
            Calculated with deterministic code from list prices checked 16 Dec 2026. No AI is involved in the maths. The workload and results are saved under a random link so you can share them, without your name or email.
          </p>
        </form>
      )}
    </div>
  )
}
