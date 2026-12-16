import { useId } from 'react'
import { formatPrice } from '../../lib/format'
import type { ModelSummary } from '../../lib/types'
import { QUALITY_LABELS, QUALITY_REQUIREMENTS, TASK_LABELS, TASK_TYPES } from '../../lib/types'
import type { DraftField, LineDraft, LineErrors } from './draft'

const inputClass =
  'mt-1.5 block w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-slate-900 shadow-sm placeholder:text-slate-400 focus:border-brand-600 focus:outline-2 focus:outline-brand-600/30 aria-[invalid=true]:border-red-500'

const QUALITY_HINTS = {
  frontier: 'Only tier-1 models',
  good_enough: 'Tier 1 or 2',
  cheapest: 'Any tier rated for the task',
} as const

/** Marks a value the AI estimated. It is part of the label, so screen readers announce it with the field. */
function AiGuess({ show }: { show: boolean }) {
  if (!show) return null
  return (
    <span className="ml-2 inline-block rounded bg-amber-100 px-1.5 py-0.5 align-middle text-xs font-medium text-amber-900">
      AI guess<span className="sr-only">, please check</span>
    </span>
  )
}

function FieldError({ id, message }: { id: string; message?: string }) {
  if (!message) return null
  return (
    <p id={id} className="mt-1 text-sm text-red-700">
      {message}
    </p>
  )
}

function groupByProvider(models: ModelSummary[]): [string, ModelSummary[]][] {
  const groups = new Map<string, ModelSummary[]>()
  for (const m of models) groups.set(m.provider_name, [...(groups.get(m.provider_name) ?? []), m])
  return [...groups.entries()]
}

function modelLabel(m: ModelSummary): string {
  const suffix = m.status === 'legacy' ? ' (older)' : m.status === 'preview' ? ' (preview)' : ''
  return `${m.name}${suffix}`
}

interface Props {
  index: number
  draft: LineDraft
  errors: LineErrors
  models: ModelSummary[]
  canRemove: boolean
  onChange: (patch: Partial<LineDraft>) => void
  onRemove: () => void
}

export function LineEditor({ index, draft, errors, models, canRemove, onChange, onRemove }: Props) {
  const uid = useId()
  const id = (name: string) => `${uid}-${name}`
  const selected = models.find((m) => m.id === draft.modelId)
  const invalid = (field: keyof LineErrors) => (errors[field] ? true : undefined)
  const guessed = (field: DraftField) => draft.inferred?.includes(field) ?? false
  const describedBy = (field: keyof LineErrors, hint?: string) =>
    [errors[field] ? id(`${field}-error`) : null, hint ?? null].filter(Boolean).join(' ') || undefined

  return (
    <fieldset className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-6">
      <div className="flex items-start justify-between gap-4">
        <legend className="text-base font-semibold text-slate-900">Workload {index + 1}</legend>
        {canRemove && (
          <button
            type="button"
            onClick={onRemove}
            className="rounded-md px-2 py-1 text-sm font-medium text-slate-500 hover:bg-slate-100 hover:text-slate-800 focus-visible:outline-2 focus-visible:outline-brand-600"
          >
            Remove<span className="sr-only"> workload {index + 1}</span>
          </button>
        )}
      </div>

      {draft.aiNote && (
        <p className="mt-2 rounded-lg bg-amber-50 px-3 py-2 text-sm text-amber-900">
          <span className="font-medium">AI assumption:</span> {draft.aiNote}
        </p>
      )}

      <div className="mt-4 grid gap-5 sm:grid-cols-2">
        <div>
          <label htmlFor={id('label')} className="text-sm font-medium text-slate-700">
            Name <span className="font-normal text-slate-500">(optional)</span>
          </label>
          <input
            id={id('label')}
            className={inputClass}
            value={draft.label}
            maxLength={80}
            placeholder="e.g. Support bot"
            onChange={(e) => onChange({ label: e.target.value })}
          />
        </div>

        <div>
          <label htmlFor={id('modelId')} className="text-sm font-medium text-slate-700">
            Current model
            <AiGuess show={guessed('modelId')} />
          </label>
          <select
            id={id('modelId')}
            className={inputClass}
            value={draft.modelId}
            aria-invalid={invalid('modelId')}
            aria-describedby={describedBy('modelId', selected ? id('model-hint') : undefined)}
            onChange={(e) => onChange({ modelId: e.target.value })}
          >
            <option value="">Choose a model…</option>
            {groupByProvider(models).map(([provider, list]) => (
              <optgroup key={provider} label={provider}>
                {list.map((m) => (
                  <option key={m.id} value={m.id}>
                    {modelLabel(m)}
                  </option>
                ))}
              </optgroup>
            ))}
          </select>
          {selected && (
            <p id={id('model-hint')} className="mt-1 text-xs text-slate-500">
              List price {formatPrice(selected.input_price)} in / {formatPrice(selected.output_price)} out per 1M tokens
            </p>
          )}
          <FieldError id={id('modelId-error')} message={errors.modelId} />
        </div>

        <div>
          <label htmlFor={id('requests')} className="text-sm font-medium text-slate-700">
            Requests per month
            <AiGuess show={guessed('requests')} />
          </label>
          <input
            id={id('requests')}
            className={inputClass}
            inputMode="numeric"
            autoComplete="off"
            placeholder="40,000"
            value={draft.requests}
            aria-invalid={invalid('requests')}
            aria-describedby={describedBy('requests')}
            onChange={(e) => onChange({ requests: e.target.value })}
          />
          <FieldError id={id('requests-error')} message={errors.requests} />
        </div>

        <div>
          <label htmlFor={id('taskType')} className="text-sm font-medium text-slate-700">
            Task type
            <AiGuess show={guessed('taskType')} />
          </label>
          <select
            id={id('taskType')}
            className={inputClass}
            value={draft.taskType}
            onChange={(e) => onChange({ taskType: e.target.value as LineDraft['taskType'] })}
          >
            {TASK_TYPES.map((t) => (
              <option key={t} value={t}>
                {TASK_LABELS[t]}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label htmlFor={id('inputTokens')} className="text-sm font-medium text-slate-700">
            Avg input tokens per request
            <AiGuess show={guessed('inputTokens')} />
          </label>
          <input
            id={id('inputTokens')}
            className={inputClass}
            inputMode="numeric"
            autoComplete="off"
            placeholder="3,000"
            value={draft.inputTokens}
            aria-invalid={invalid('inputTokens')}
            aria-describedby={describedBy('inputTokens', id('tokens-hint'))}
            onChange={(e) => onChange({ inputTokens: e.target.value })}
          />
          <p id={id('tokens-hint')} className="mt-1 text-xs text-slate-500">
            Include the system prompt and context. Roughly 750 English words ≈ 1,000 tokens.
          </p>
          <FieldError id={id('inputTokens-error')} message={errors.inputTokens} />
        </div>

        <div>
          <label htmlFor={id('outputTokens')} className="text-sm font-medium text-slate-700">
            Avg output tokens per request
            <AiGuess show={guessed('outputTokens')} />
          </label>
          <input
            id={id('outputTokens')}
            className={inputClass}
            inputMode="numeric"
            autoComplete="off"
            placeholder="300"
            value={draft.outputTokens}
            aria-invalid={invalid('outputTokens')}
            aria-describedby={describedBy('outputTokens')}
            onChange={(e) => onChange({ outputTokens: e.target.value })}
          />
          <FieldError id={id('outputTokens-error')} message={errors.outputTokens} />
        </div>
      </div>

      <fieldset className="mt-6">
        <legend className="text-sm font-medium text-slate-700">
          Quality requirement
          <AiGuess show={guessed('quality')} />
        </legend>
        <div className="mt-2 grid gap-2 sm:grid-cols-3">
          {QUALITY_REQUIREMENTS.map((q) => (
            <label
              key={q}
              className="flex cursor-pointer flex-col rounded-lg border border-slate-300 px-3 py-2.5 text-sm has-checked:border-brand-600 has-checked:bg-brand-50 has-focus-visible:outline-2 has-focus-visible:outline-brand-600"
            >
              <span className="flex items-center gap-2 font-medium text-slate-900">
                <input
                  type="radio"
                  name={id('quality')}
                  value={q}
                  checked={draft.quality === q}
                  onChange={() => onChange({ quality: q })}
                  className="accent-brand-700"
                />
                {QUALITY_LABELS[q]}
              </span>
              <span className="mt-0.5 pl-6 text-xs text-slate-500">{QUALITY_HINTS[q]}</span>
            </label>
          ))}
        </div>
      </fieldset>

      <div className="mt-6 grid gap-5 sm:grid-cols-2">
        <div>
          <div className="flex items-baseline justify-between">
            <label htmlFor={id('prefix')} className="text-sm font-medium text-slate-700">
              Repeated prefix
              <AiGuess show={guessed('prefixPct')} />
            </label>
            <output htmlFor={id('prefix')} className="text-sm font-semibold tabular-nums text-slate-900">
              {draft.prefixPct}%
            </output>
          </div>
          <input
            id={id('prefix')}
            type="range"
            min={0}
            max={100}
            step={5}
            value={draft.prefixPct}
            aria-describedby={id('prefix-hint')}
            onChange={(e) => onChange({ prefixPct: Number(e.target.value) })}
            className="mt-2 w-full accent-brand-700"
          />
          <p id={id('prefix-hint')} className="mt-1 text-xs text-slate-500">
            Share of input that is identical on every request (system prompt, shared context). Used for caching.
          </p>
        </div>
        <div>
          <div className="flex items-baseline justify-between">
            <label htmlFor={id('batch')} className="text-sm font-medium text-slate-700">
              Can wait up to 24 hours
              <AiGuess show={guessed('batchPct')} />
            </label>
            <output htmlFor={id('batch')} className="text-sm font-semibold tabular-nums text-slate-900">
              {draft.batchPct}%
            </output>
          </div>
          <input
            id={id('batch')}
            type="range"
            min={0}
            max={100}
            step={5}
            value={draft.batchPct}
            aria-describedby={id('batch-hint')}
            onChange={(e) => onChange({ batchPct: Number(e.target.value) })}
            className="mt-2 w-full accent-brand-700"
          />
          <p id={id('batch-hint')} className="mt-1 text-xs text-slate-500">
            Share of requests nobody is waiting on (nightly jobs, back-office). Used for batch pricing.
          </p>
        </div>
      </div>
    </fieldset>
  )
}
