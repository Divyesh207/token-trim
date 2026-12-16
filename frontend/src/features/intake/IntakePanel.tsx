import { useEffect, useId, useState } from 'react'
import type { FormEvent } from 'react'
import { Button, Spinner } from '../../components/ui'
import { ApiError, runIntake } from '../../lib/api'
import { loadIntakeText, saveIntakeText } from '../../lib/storage'
import type { IntakeResponse } from '../../lib/types'

export const INTAKE_MIN = 15
export const INTAKE_MAX = 2_000

const PLACEHOLDER =
  'e.g. We run a support bot on GPT-4-class models, about 40k chats a month, long system prompt, and a nightly job that tags 200k tickets.'

type Status = { kind: 'idle' } | { kind: 'loading' } | { kind: 'error'; message: string } | { kind: 'empty'; message: string }

/** Why the AI couldn't help, always ending with the way forward: the form. */
function failureMessage(err: unknown): string {
  const fallback = 'You can fill in the form below instead; it works the same without AI.'
  if (err instanceof ApiError) {
    if (err.status === 422) return `Please write between ${INTAKE_MIN} and ${INTAKE_MAX.toLocaleString('en-US')} characters.`
    if (err.code === 'daily_cap_reached' || err.code === 'ai_unavailable' || err.code === 'rate_limited') return err.message
    return `${err.message.replace(/\s*Please fill in the form instead\.?$/, '')} ${fallback}`
  }
  return fallback
}

interface Props {
  onResult: (result: IntakeResponse) => void
}

export function IntakePanel({ onResult }: Props) {
  const uid = useId()
  const [text, setText] = useState(loadIntakeText)
  const [status, setStatus] = useState<Status>({ kind: 'idle' })

  useEffect(() => {
    saveIntakeText(text)
  }, [text])

  const length = text.trim().length

  async function onSubmit(event: FormEvent) {
    event.preventDefault()
    if (length < INTAKE_MIN) {
      setStatus({ kind: 'error', message: `Add a little more detail (at least ${INTAKE_MIN} characters): which model, what it does, roughly how often.` })
      return
    }
    setStatus({ kind: 'loading' })
    try {
      const result = await runIntake(text.trim())
      if (result.lines.length === 0) {
        setStatus({ kind: 'empty', message: result.warnings[0] ?? 'We could not find a workload in that description.' })
        return
      }
      setStatus({ kind: 'idle' })
      onResult(result)
    } catch (err: unknown) {
      setStatus({ kind: 'error', message: failureMessage(err) })
    }
  }

  const messageId = `${uid}-message`
  const showMessage = status.kind === 'error' || status.kind === 'empty'

  return (
    <form onSubmit={onSubmit} noValidate className="rounded-2xl border border-brand-100 bg-brand-50/60 p-5 sm:p-6" aria-labelledby={`${uid}-title`}>
      <h2 id={`${uid}-title`} className="text-base font-semibold text-slate-900">
        Describe it in plain English <span className="font-normal text-slate-500">(optional)</span>
      </h2>
      <p className="mt-1 text-sm text-slate-600">
        AI turns your description into the form below. You check every value before anything is calculated, and guesses are marked.
      </p>
      <label htmlFor={`${uid}-text`} className="sr-only">
        Workload description
      </label>
      <textarea
        id={`${uid}-text`}
        value={text}
        onChange={(e) => setText(e.target.value)}
        maxLength={INTAKE_MAX}
        rows={4}
        placeholder={PLACEHOLDER}
        aria-describedby={`${uid}-count${showMessage ? ` ${messageId}` : ''}`}
        aria-invalid={status.kind === 'error' ? true : undefined}
        className="mt-3 block w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-slate-900 shadow-sm placeholder:text-slate-400 focus:border-brand-600 focus:outline-2 focus:outline-brand-600/30"
      />
      <div className="mt-3 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <p id={`${uid}-count`} className="text-xs text-slate-500">
          {text.length.toLocaleString('en-US')} / {INTAKE_MAX.toLocaleString('en-US')} characters. Sent to Groq (gpt-oss-120b) only when you press the button. TokenTrim doesn't store it.
        </p>
        <Button type="submit" variant="secondary" disabled={status.kind === 'loading'} className="shrink-0">
          {status.kind === 'loading' ? <Spinner label="Reading your description…" /> : 'Fill in the form for me'}
        </Button>
      </div>
      <div aria-live="polite">
        {showMessage && (
          <p id={messageId} className={`mt-3 rounded-lg border p-3 text-sm ${status.kind === 'error' ? 'border-red-200 bg-red-50 text-red-800' : 'border-amber-200 bg-amber-50 text-amber-900'}`}>
            {status.message}
          </p>
        )}
      </div>
    </form>
  )
}
