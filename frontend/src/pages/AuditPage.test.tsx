import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import type { CatalogResponse, IntakeResponse } from '../lib/types'
import { loadReport } from '../lib/storage'
import { makeReport } from '../test/fixtures'
import { AuditPage } from './AuditPage'

const catalog: CatalogResponse = {
  pricing_version: '2026-12-16',
  models: [
    {
      id: 'gpt-4o',
      name: 'GPT-4o',
      provider: 'openai',
      provider_name: 'OpenAI',
      tier_label: 'flagship',
      status: 'legacy',
      context_window: null,
      recommendable: false,
      input_price: 2.5,
      output_price: 10,
    },
  ],
}

beforeEach(() => {
  window.localStorage.clear()
  vi.stubGlobal('fetch', vi.fn(async () => new Response(JSON.stringify(catalog), { status: 200 })))
})
afterEach(() => vi.unstubAllGlobals())

const intake: IntakeResponse = {
  llm_model: 'openai/gpt-oss-120b',
  warnings: [],
  lines: [
    {
      label: 'Support bot',
      model_mentioned: 'GPT-4o',
      model_id: 'gpt-4o',
      requests_per_month: 40_000,
      avg_input_tokens: 3_000,
      avg_output_tokens: 300,
      task_type: 'chat',
      quality: 'good_enough',
      cached_prefix_share: 0.7,
      batchable_share: 0,
      inferred: ['avg_input_tokens', 'avg_output_tokens'],
      missing: [],
      note: 'Assumed a long system prompt.',
    },
  ],
}

/** fetch mock: the catalogue for /api/models, the given response for /api/intake. */
function mockApi(intakeResponse: Response) {
  vi.stubGlobal(
    'fetch',
    vi.fn(async (url: string) => (url === '/api/intake' ? intakeResponse : new Response(JSON.stringify(catalog), { status: 200 }))),
  )
}

const DESCRIPTION = 'Support bot on GPT-4o, about 40k chats a month.'

function renderPage(path = '/audit') {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <AuditPage />
    </MemoryRouter>,
  )
}

describe('AuditPage', () => {
  it('blocks submission and lists errors when required fields are empty', async () => {
    renderPage()
    fireEvent.click(await screen.findByRole('button', { name: /calculate my savings/i }))
    expect(await screen.findByText(/please fix 4 fields/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/current model/i)).toHaveAttribute('aria-invalid', 'true')
    expect(fetch).toHaveBeenCalledTimes(1) // only the catalogue: no estimate request was sent
  })

  it('loads the example and saves edits to localStorage as the visitor types', async () => {
    renderPage('/audit?example=1')
    const names = await screen.findAllByLabelText(/^name/i)
    expect(names).toHaveLength(2)
    fireEvent.change(names[0], { target: { value: 'Renamed bot' } })
    expect(window.localStorage.getItem('tokentrim:draft:v1')).toContain('Renamed bot')
  })

  it('fills the form from the AI intake, marks guesses, and can undo', async () => {
    mockApi(new Response(JSON.stringify(intake), { status: 200 }))
    renderPage()
    await screen.findByRole('button', { name: /calculate my savings/i })
    fireEvent.change(screen.getByLabelText(/workload description/i), { target: { value: DESCRIPTION } })
    fireEvent.click(screen.getByRole('button', { name: /fill in the form for me/i }))
    expect(await screen.findByText(/filled in 1 workload/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/^name/i)).toHaveValue('Support bot')
    expect(screen.getByLabelText(/requests per month/i)).toHaveValue('40000')
    expect(screen.getByLabelText(/avg input tokens.*ai guess/i)).toHaveValue('3000')
    expect(screen.getByLabelText(/^requests per month$/i)).toBeInTheDocument() // stated: no guess mark
    expect(screen.getByText(/assumed a long system prompt/i)).toBeInTheDocument()

    fireEvent.click(screen.getByRole('button', { name: /undo/i }))
    expect(screen.getByLabelText(/^name/i)).toHaveValue('')
  })

  it('keeps the manual form usable with a clear message when the AI is unavailable', async () => {
    const body = { detail: { code: 'daily_cap_reached', message: "Today's AI budget is used up. The form below works the same." } }
    mockApi(new Response(JSON.stringify(body), { status: 503 }))
    renderPage()
    await screen.findByRole('button', { name: /calculate my savings/i })
    fireEvent.change(screen.getByLabelText(/workload description/i), { target: { value: DESCRIPTION } })
    fireEvent.click(screen.getByRole('button', { name: /fill in the form for me/i }))
    expect(await screen.findByText(/today's ai budget is used up/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/current model/i)).toBeEnabled()
    expect(screen.getByRole('button', { name: /calculate my savings/i })).toBeEnabled()
  })

  it('saves the report on the server so it gets a share link', async () => {
    const report = makeReport()
    const fetchMock = vi.fn(async (url: string) => {
      if (url === '/api/reports') return new Response(JSON.stringify({ id: 'AbCdEfGhIjK', url: 'https://t.test/r/AbCdEfGhIjK', report }), { status: 201 })
      return new Response(JSON.stringify(catalog), { status: 200 })
    })
    vi.stubGlobal('fetch', fetchMock)
    renderPage('/audit?example=1')
    await screen.findAllByLabelText(/^name/i)
    fireEvent.click(screen.getByRole('button', { name: /calculate my savings/i }))
    await waitFor(() => expect(loadReport()?.id).toBe('AbCdEfGhIjK'))
    expect(loadReport()?.url).toBe('https://t.test/r/AbCdEfGhIjK')
    expect(loadReport()?.workload).toHaveLength(2)
  })

  it('still shows results, without a share link, when saving is unavailable', async () => {
    const report = makeReport()
    vi.stubGlobal(
      'fetch',
      vi.fn(async (url: string) => {
        if (url === '/api/reports') return new Response(JSON.stringify({ detail: { code: 'storage_unavailable', message: 'off' } }), { status: 503 })
        if (url === '/api/estimate') return new Response(JSON.stringify(report), { status: 200 })
        return new Response(JSON.stringify(catalog), { status: 200 })
      }),
    )
    renderPage('/audit?example=1')
    await screen.findAllByLabelText(/^name/i)
    fireEvent.click(screen.getByRole('button', { name: /calculate my savings/i }))
    await waitFor(() => expect(loadReport()?.report.totals.monthly_savings).toBe(319.8))
    expect(loadReport()?.id).toBeUndefined()
  })
})
