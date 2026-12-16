import { fireEvent, render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import type { CatalogResponse } from '../lib/types'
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
})
