import { render, screen } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router'
import { afterEach, describe, expect, it, vi } from 'vitest'
import type { PublicReport } from '../lib/types'
import { makeReport } from '../test/fixtures'
import { SharedReportPage } from './SharedReportPage'

afterEach(() => vi.unstubAllGlobals())

function renderAt(id: string) {
  return render(
    <MemoryRouter initialEntries={[`/r/${id}`]}>
      <Routes>
        <Route path="/r/:id" element={<SharedReportPage />} />
      </Routes>
    </MemoryRouter>,
  )
}

const publicReport: PublicReport = {
  id: 'AbCdEfGhIjK',
  created_at: '2026-12-18T10:00:00Z',
  pricing_version: '2026-12-17',
  workload: {
    lines: [
      {
        label: '[company] support bot',
        model_id: 'gpt-4o',
        requests_per_month: 40_000,
        avg_input_tokens: 3_000,
        avg_output_tokens: 300,
        task_type: 'chat',
        quality: 'good_enough',
        cached_prefix_share: 0.7,
        batchable_share: 0,
      },
    ],
  },
  report: makeReport({ verdict: 'meterline' }),
}

describe('SharedReportPage', () => {
  it('shows the saved models, volumes and savings, with no lead form', async () => {
    const fetchMock = vi.fn(async () => new Response(JSON.stringify(publicReport), { status: 200 }))
    vi.stubGlobal('fetch', fetchMock)
    renderAt('AbCdEfGhIjK')
    expect(await screen.findByRole('heading', { level: 1 })).toHaveTextContent('This team could save $320 a month (76%)')
    expect(fetchMock).toHaveBeenCalledWith('/api/reports/AbCdEfGhIjK', expect.anything())
    expect(screen.getByRole('table', { name: /workload inputs/i })).toHaveTextContent('40K')
    expect(screen.getByText('[company] support bot')).toBeInTheDocument()
    expect(screen.queryByLabelText(/work email/i)).not.toBeInTheDocument()
    expect(screen.getAllByRole('link', { name: /audit your own/i })[0]).toHaveAttribute('href', '/audit')
  })

  it('says so when the report does not exist', async () => {
    const body = { detail: { code: 'report_not_found', message: "We couldn't find that report." } }
    vi.stubGlobal('fetch', vi.fn(async () => new Response(JSON.stringify(body), { status: 404 })))
    renderAt('aaaaaaaaaaa')
    expect(await screen.findByRole('heading', { name: /report not found/i })).toBeInTheDocument()
  })
})
