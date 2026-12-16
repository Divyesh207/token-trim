import { useEffect, useState } from 'react'
import { apiGet } from '../lib/api'

type Health = { status: string; version: string }

/** Phase 1 placeholder: proves the static site and the API are deployed together. */
export function HomePage() {
  const [api, setApi] = useState<'checking' | 'up' | 'down'>('checking')

  useEffect(() => {
    apiGet<Health>('/api/health')
      .then((h) => setApi(h.status === 'ok' ? 'up' : 'down'))
      .catch(() => setApi('down'))
  }, [])

  return (
    <main className="mx-auto flex min-h-dvh max-w-2xl flex-col justify-center px-6 py-16">
      <p className="text-sm font-semibold tracking-wide text-brand-700 uppercase">TokenTrim</p>
      <h1 className="mt-3 text-4xl font-bold tracking-tight text-balance sm:text-5xl">
        Find out what your LLM API bill should be.
      </h1>
      <p className="mt-4 text-lg text-slate-600">
        The cost optimizer is under construction. This page checks that the app and its API are deployed.
      </p>
      <p className="mt-8 text-sm text-slate-700" role="status" aria-live="polite">
        API status:{' '}
        <span className={api === 'up' ? 'font-semibold text-brand-700' : api === 'down' ? 'font-semibold text-red-700' : ''}>
          {api === 'checking' ? 'checking…' : api === 'up' ? 'online' : 'unreachable'}
        </span>
      </p>
    </main>
  )
}
