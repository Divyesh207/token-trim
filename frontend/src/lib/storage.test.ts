import { beforeEach, describe, expect, it } from 'vitest'
import { emptyLine } from '../features/workload/draft'
import { makeReport } from '../test/fixtures'
import { loadDraft, loadReport, saveDraft, saveReport } from './storage'

beforeEach(() => window.localStorage.clear())

describe('draft persistence', () => {
  it('round-trips the form state so it survives a reload', () => {
    const lines = [{ ...emptyLine(), label: 'Bot', requests: '500' }]
    saveDraft(lines)
    expect(loadDraft()).toEqual(lines)
  })

  it('ignores corrupt JSON and drops malformed lines', () => {
    window.localStorage.setItem('tokentrim:draft:v1', '{not json')
    expect(loadDraft()).toBeNull()
    window.localStorage.setItem('tokentrim:draft:v1', JSON.stringify({ lines: [emptyLine(), { id: 1 }] }))
    expect(loadDraft()).toHaveLength(1)
  })
})

describe('report persistence', () => {
  it('stores the last report for the results page', () => {
    saveReport(makeReport())
    expect(loadReport()?.report.totals.current_monthly).toBe(420)
  })

  it('returns null when nothing usable is stored', () => {
    expect(loadReport()).toBeNull()
    window.localStorage.setItem('tokentrim:report:v1', JSON.stringify({ report: {}, createdAt: 'x' }))
    expect(loadReport()).toBeNull()
  })
})
