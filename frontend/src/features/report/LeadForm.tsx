import { useId, useState } from 'react'
import type { FormEvent } from 'react'
import { Button, Spinner } from '../../components/ui'
import { submitLead } from '../../lib/api'
import { ROLE_OPTIONS, SPEND_BAND_OPTIONS } from '../../lib/types'
import type { LeadKind, LeadResponse, Role, SpendBand } from '../../lib/types'

type State = { status: 'idle' } | { status: 'sending' } | { status: 'done'; result: LeadResponse } | { status: 'error'; message: string }

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/

/**
 * Email capture for one of three purposes on a saved report. Company, role and spend band are
 * optional. A hidden "website" field catches bots: people never see or fill it.
 */
export function LeadForm({
  reportId,
  kind,
  submitLabel,
  details = true,
  dark = false,
}: {
  reportId: string
  kind: LeadKind
  submitLabel: string
  details?: boolean
  dark?: boolean
}) {
  const id = useId()
  const [email, setEmail] = useState('')
  const [company, setCompany] = useState('')
  const [role, setRole] = useState<Role | ''>('')
  const [band, setBand] = useState<SpendBand | ''>('')
  const [website, setWebsite] = useState('')
  const [emailError, setEmailError] = useState<string | null>(null)
  const [state, setState] = useState<State>({ status: 'idle' })

  const label = dark ? 'text-slate-200' : 'text-slate-700'
  const hint = dark ? 'text-slate-300' : 'text-slate-500'
  const input =
    'mt-1.5 block w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-slate-900 shadow-sm focus:border-brand-600 focus:outline-2 focus:outline-brand-600/30 aria-[invalid=true]:border-red-500'

  async function onSubmit(event: FormEvent) {
    event.preventDefault()
    const trimmed = email.trim()
    if (!EMAIL_RE.test(trimmed)) {
      setEmailError('Enter a valid email address, like name@company.com.')
      return
    }
    setEmailError(null)
    setState({ status: 'sending' })
    try {
      const result = await submitLead({
        report_id: reportId,
        kind,
        email: trimmed,
        company: company.trim() || null,
        role: role || null,
        spend_band: band || null,
        website,
      })
      setState({ status: 'done', result })
    } catch (e: unknown) {
      setState({ status: 'error', message: e instanceof Error ? e.message : 'Something went wrong. Please try again.' })
    }
  }

  if (state.status === 'done') {
    const { result } = state
    return (
      <div role="status" className={`rounded-lg px-4 py-3 text-sm ${dark ? 'bg-white/10 text-white' : 'bg-brand-50 text-brand-900'}`}>
        <p className="font-semibold">{result.message}</p>
        {result.email_status !== 'sent' && !result.duplicate && (
          <p className="mt-1 break-all">
            Your report: <a className="underline underline-offset-2" href={result.report_url}>{result.report_url}</a>
          </p>
        )}
      </div>
    )
  }

  return (
    <form onSubmit={onSubmit} noValidate className="space-y-3">
      <div>
        <label htmlFor={`${id}-email`} className={`block text-sm font-medium ${label}`}>
          Work email
        </label>
        <input
          id={`${id}-email`}
          type="email"
          autoComplete="email"
          required
          maxLength={254}
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          aria-invalid={emailError ? true : undefined}
          aria-describedby={emailError ? `${id}-email-error` : undefined}
          className={input}
        />
        {emailError && (
          <p id={`${id}-email-error`} className={`mt-1 text-sm ${dark ? 'text-red-200' : 'text-red-700'}`}>
            {emailError}
          </p>
        )}
      </div>
      {details && (
        <div className="grid gap-3 sm:grid-cols-3">
          <div>
            <label htmlFor={`${id}-company`} className={`block text-sm font-medium ${label}`}>
              Company <span className={`font-normal ${hint}`}>(optional)</span>
            </label>
            <input
              id={`${id}-company`}
              autoComplete="organization"
              maxLength={100}
              value={company}
              onChange={(e) => setCompany(e.target.value)}
              className={input}
            />
          </div>
          <div>
            <label htmlFor={`${id}-role`} className={`block text-sm font-medium ${label}`}>
              Role <span className={`font-normal ${hint}`}>(optional)</span>
            </label>
            <select id={`${id}-role`} value={role} onChange={(e) => setRole(e.target.value as Role | '')} className={input}>
              <option value="">Choose…</option>
              {ROLE_OPTIONS.map(([value, text]) => (
                <option key={value} value={value}>
                  {text}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label htmlFor={`${id}-band`} className={`block text-sm font-medium ${label}`}>
              Monthly LLM spend <span className={`font-normal ${hint}`}>(optional)</span>
            </label>
            <select id={`${id}-band`} value={band} onChange={(e) => setBand(e.target.value as SpendBand | '')} className={input}>
              <option value="">Choose…</option>
              {SPEND_BAND_OPTIONS.map(([value, text]) => (
                <option key={value} value={value}>
                  {text}
                </option>
              ))}
            </select>
          </div>
        </div>
      )}
      {/* Honeypot: off-screen and hidden from assistive tech, so only bots fill it in. */}
      <div aria-hidden="true" className="absolute -left-[9999px] h-px w-px overflow-hidden">
        <label htmlFor={`${id}-website`}>Website</label>
        <input id={`${id}-website`} name="website" tabIndex={-1} autoComplete="off" value={website} onChange={(e) => setWebsite(e.target.value)} />
      </div>
      <div className="flex flex-wrap items-center gap-3">
        <Button type="submit" disabled={state.status === 'sending'}>
          {state.status === 'sending' ? <Spinner label="Sending…" /> : submitLabel}
        </Button>
        <p className={`text-xs ${hint}`}>We only use this for what you asked for. Your email is never shown on the public report.</p>
      </div>
      {state.status === 'error' && (
        <p role="alert" className={`text-sm ${dark ? 'text-red-200' : 'text-red-700'}`}>
          {state.message}
        </p>
      )}
    </form>
  )
}
