import type { ReactNode } from 'react'
import { Link } from 'react-router'
import { buttonClass } from './styles'

export const REPO_URL = 'https://github.com/Divyesh207/token-trim'

function Logo() {
  return (
    <Link to="/" className="flex items-center gap-2 rounded-md font-bold tracking-tight text-slate-900 focus-visible:outline-2 focus-visible:outline-brand-600">
      <svg viewBox="0 0 32 32" className="size-7" aria-hidden="true">
        <rect width="32" height="32" rx="7" fill="#047857" />
        <path d="M9 10h14M16 10v13M11 18l5 5 5-5" stroke="#fff" strokeWidth="3" fill="none" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
      <span className="text-lg">TokenTrim</span>
    </Link>
  )
}

export function Layout({ children }: { children: ReactNode }) {
  const navClass = 'rounded-md px-3 py-2 text-sm font-medium text-slate-600 hover:text-slate-900'
  return (
    <div className="flex min-h-dvh flex-col">
      <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:left-4 focus:top-4 focus:z-50 focus:rounded-md focus:bg-white focus:px-3 focus:py-2 focus:shadow">
        Skip to content
      </a>
      <header className="sticky top-0 z-40 border-b border-slate-200/80 bg-white/90 backdrop-blur">
        <div className="mx-auto flex h-16 max-w-6xl items-center justify-between gap-4 px-4 sm:px-6">
          <Logo />
          <nav aria-label="Main" className="flex items-center gap-1">
            <Link to="/#how-it-works" className={navClass + ' hidden sm:inline-flex'}>
              How it works
            </Link>
            <a href={`${REPO_URL}/blob/main/PRICING_SOURCES.md`} className={navClass + ' hidden sm:inline-flex'}>
              Price sources
            </a>
            <Link to="/audit" className={buttonClass('primary', 'ml-2 py-2')}>
              Audit my spend
            </Link>
          </nav>
        </div>
      </header>
      <main id="main" className="flex-1">
        {children}
      </main>
      <footer className="border-t border-slate-200 bg-white">
        <div className="mx-auto flex max-w-6xl flex-col gap-3 px-4 py-8 text-sm text-slate-600 sm:flex-row sm:items-center sm:justify-between sm:px-6">
          <p>
            TokenTrim is a free tool by Meterline (a fictional company for the Credex assignment). Prices checked 16 Dec 2026.
          </p>
          <div className="flex gap-4">
            <a className="py-1 underline-offset-4 hover:underline" href={`${REPO_URL}/blob/main/PRICING_SOURCES.md`}>
              Pricing sources
            </a>
            <a className="py-1 underline-offset-4 hover:underline" href={`${REPO_URL}/blob/main/MODEL_TIERS.md`}>
              Model tiers
            </a>
            <a className="py-1 underline-offset-4 hover:underline" href={REPO_URL}>
              Source code
            </a>
          </div>
        </div>
      </footer>
    </div>
  )
}
