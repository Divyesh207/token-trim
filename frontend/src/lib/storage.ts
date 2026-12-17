import { isLineDraft } from '../features/workload/draft'
import type { LineDraft } from '../features/workload/draft'
import type { WorkloadLineInput, WorkloadReport } from './types'

const DRAFT_KEY = 'tokentrim:draft:v1'
const REPORT_KEY = 'tokentrim:report:v1'
const INTAKE_KEY = 'tokentrim:intake:v1'

function read(key: string): unknown {
  try {
    const raw = window.localStorage.getItem(key)
    return raw === null ? null : (JSON.parse(raw) as unknown)
  } catch {
    return null // private mode, quota or corrupt JSON: behave as if nothing was saved
  }
}

function write(key: string, value: unknown): void {
  try {
    window.localStorage.setItem(key, JSON.stringify(value))
  } catch {
    // Storage unavailable: the app still works, it just won't survive a reload.
  }
}

export function loadDraft(): LineDraft[] | null {
  const data = read(DRAFT_KEY)
  if (typeof data !== 'object' || data === null || !('lines' in data) || !Array.isArray(data.lines)) return null
  const lines = data.lines.filter(isLineDraft)
  return lines.length ? lines.slice(0, 20) : null
}

export function saveDraft(lines: LineDraft[]): void {
  write(DRAFT_KEY, { lines })
}

export function clearDraft(): void {
  try {
    window.localStorage.removeItem(DRAFT_KEY)
  } catch {
    // ignore
  }
}

export interface SavedReport {
  report: WorkloadReport
  createdAt: string
  /** Public id and URL when the report was saved on the server (absent if saving was unavailable). */
  id?: string | null
  url?: string | null
  workload?: WorkloadLineInput[]
}

export function loadReport(): SavedReport | null {
  const data = read(REPORT_KEY)
  if (typeof data !== 'object' || data === null || !('report' in data) || !('createdAt' in data)) return null
  const report = (data as { report: unknown }).report
  if (typeof report !== 'object' || report === null || !('totals' in report) || !('lines' in report)) return null
  return data as SavedReport
}

export function saveReport(
  report: WorkloadReport,
  saved: { id?: string | null; url?: string | null; workload?: WorkloadLineInput[] } = {},
): void {
  write(REPORT_KEY, { report, createdAt: new Date().toISOString(), ...saved })
}

/** The plain-English description, kept so a reload doesn't lose it. */
export function loadIntakeText(): string {
  const data = read(INTAKE_KEY)
  return typeof data === 'string' ? data.slice(0, 2_000) : ''
}

export function saveIntakeText(text: string): void {
  write(INTAKE_KEY, text)
}
