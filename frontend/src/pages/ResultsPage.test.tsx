import { render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import { beforeEach, describe, expect, it } from 'vitest'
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
})
