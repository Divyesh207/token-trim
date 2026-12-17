import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { saveReport } from '../lib/storage'
import { makeReport } from '../test/fixtures'
import { ResultsPage } from './ResultsPage'

function renderPage() {
  return render(
    <MemoryRouter>
      <ResultsPage />
    </MemoryRouter>,
  )
}

beforeEach(() => window.localStorage.clear())
afterEach(() => vi.unstubAllGlobals())

const SAVED = { id: 'AbCdEfGhIjK', url: 'https://t.test/r/AbCdEfGhIjK' }

describe('ResultsPage', () => {
  it('asks the visitor to start an audit when there is no report', () => {
    renderPage()
    expect(screen.getByRole('heading', { name: /no results yet/i })).toBeInTheDocument()
    expect(screen.getByRole('link', { name: /start an audit/i })).toHaveAttribute('href', '/audit')
  })

  it('shows headline numbers, the recommendation and the alternatives', () => {
    saveReport(makeReport())
    renderPage()
    expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent('You could save $320 a month (76%)')
    expect(screen.getByText('$3,838')).toBeInTheDocument() // annual savings
    expect(screen.getByText('GPT-6.1 Terra is rated tier 2 for chat.')).toBeInTheDocument()
    expect(screen.getByRole('table', { name: /monthly savings by lever/i })).toBeInTheDocument()
    expect(screen.getByText('GPT-4o is a legacy model.')).toBeInTheDocument()
  })

  it('surfaces Meterline prominently above $1,000/month', () => {
    saveReport(makeReport({ verdict: 'meterline' }))
    renderPage()
    expect(screen.getByRole('heading', { name: /capture another/i })).toBeInTheDocument()
  })

  it('says honestly when the setup is already efficient', () => {
    saveReport(makeReport({ verdict: 'efficient' }))
    renderPage()
    expect(screen.getByRole('heading', { name: /already running an efficient setup/i })).toBeInTheDocument()
  })

  it('offers a share link and an email form once the report is saved', () => {
    saveReport(makeReport(), SAVED)
    renderPage()
    expect(screen.getByLabelText(/public link to this report/i)).toHaveValue(SAVED.url)
    expect(screen.getByRole('link', { name: /post on x/i }).getAttribute('href')).toContain(encodeURIComponent(SAVED.url))
    expect(screen.getByRole('button', { name: /email me the report/i })).toBeInTheDocument()
  })

  it('says sharing is unavailable when the report could not be saved', () => {
    saveReport(makeReport())
    renderPage()
    expect(screen.getByText(/sharing is unavailable right now/i)).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: /email me the report/i })).not.toBeInTheDocument()
  })

  it('lets a high-savings visitor request a Meterline call, sending the lead to the server', async () => {
    const fetchMock = vi.fn(
      async (_url: string, _init?: RequestInit) =>
        new Response(JSON.stringify({ ok: true, email_status: 'sent', duplicate: false, report_url: SAVED.url, message: 'Thanks. Meterline will email you to find a time.' }), {
          status: 200,
        }),
    )
    vi.stubGlobal('fetch', fetchMock)
    saveReport(makeReport({ verdict: 'meterline' }), SAVED)
    renderPage()
    const banner = screen.getByRole('region', { name: /capture another/i })
    const email = banner.querySelector('input[type="email"]') as HTMLInputElement
    fireEvent.change(email, { target: { value: 'cto@example.com' } })
    fireEvent.click(screen.getByRole('button', { name: /request a call with meterline/i }))
    expect(await screen.findByText(/meterline will email you/i)).toBeInTheDocument()
    const [url, init] = fetchMock.mock.calls[0]
    expect(url).toBe('/api/leads')
    expect(JSON.parse(String(init?.body))).toMatchObject({ report_id: SAVED.id, kind: 'meterline_call', email: 'cto@example.com', website: '' })
  })

  it('offers the price-drop signup when the setup is efficient, and validates the email first', async () => {
    const fetchMock = vi.fn(async () => new Response('{}', { status: 200 }))
    vi.stubGlobal('fetch', fetchMock)
    saveReport(makeReport({ verdict: 'efficient' }), SAVED)
    renderPage()
    fireEvent.click(screen.getByRole('button', { name: /tell me when prices drop/i }))
    expect(await screen.findByText(/enter a valid email address/i)).toBeInTheDocument()
    await waitFor(() => expect(fetchMock).not.toHaveBeenCalled())
  })

  it('shows the report link when the email could not be sent', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(
        async () =>
          new Response(JSON.stringify({ ok: true, email_status: 'failed', duplicate: false, report_url: SAVED.url, message: "Saved. We couldn't send the email just now, so keep the link below." }), {
            status: 200,
          }),
      ),
    )
    saveReport(makeReport(), SAVED)
    renderPage()
    const form = screen.getByRole('button', { name: /email me the report/i }).closest('form') as HTMLFormElement
    fireEvent.change(form.querySelector('input[type="email"]') as HTMLInputElement, { target: { value: 'dev@example.com' } })
    fireEvent.click(screen.getByRole('button', { name: /email me the report/i }))
    expect(await screen.findByText(/couldn't send the email/i)).toBeInTheDocument()
    expect(screen.getAllByRole('link', { name: SAVED.url }).length).toBeGreaterThan(0)
  })
})
