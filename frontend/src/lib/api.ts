import type {
  CatalogResponse,
  CreateReportResponse,
  IntakeResponse,
  LeadRequest,
  LeadResponse,
  PublicReport,
  WorkloadLineInput,
  WorkloadReport,
} from './types'

export class ApiError extends Error {
  readonly status: number
  readonly code: string | null

  constructor(status: number, message: string, code: string | null = null) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.code = code
  }
}

/** The machine-readable `code` from a `{detail: {code, message}}` error body, if there is one. */
export function errorCode(body: unknown): string | null {
  if (typeof body !== 'object' || body === null || !('detail' in body)) return null
  const { detail } = body
  if (typeof detail === 'object' && detail !== null && 'code' in detail && typeof detail.code === 'string') return detail.code
  return null
}

/** Turns FastAPI error bodies (string detail, {code, message}, or a list of validation errors) into one readable message. */
export function errorMessage(body: unknown, fallback: string): string {
  if (typeof body !== 'object' || body === null || !('detail' in body)) return fallback
  const { detail } = body
  if (typeof detail === 'string') return detail
  if (typeof detail === 'object' && detail !== null && 'message' in detail && typeof detail.message === 'string') {
    return detail.message
  }
  if (Array.isArray(detail)) {
    const messages = detail
      .map((d: unknown) => (typeof d === 'object' && d !== null && 'msg' in d ? String(d.msg) : null))
      .filter((m): m is string => m !== null)
    if (messages.length) return messages.join('; ')
  }
  return fallback
}

async function request<T>(path: string, init: RequestInit = {}, timeoutMs = 10_000): Promise<T> {
  let res: Response
  try {
    res = await fetch(path, {
      ...init,
      signal: AbortSignal.timeout(timeoutMs),
      headers: { Accept: 'application/json', ...(init.body ? { 'Content-Type': 'application/json' } : {}) },
    })
  } catch (err) {
    const timedOut = err instanceof DOMException && err.name === 'TimeoutError'
    throw new ApiError(0, timedOut ? 'The server took too long to respond. Please try again.' : 'Could not reach the server. Check your connection and try again.')
  }
  if (!res.ok) {
    const body: unknown = await res.json().catch(() => null)
    throw new ApiError(res.status, errorMessage(body, `Request failed (${res.status}).`), errorCode(body))
  }
  return (await res.json()) as T
}

export function apiGet<T>(path: string): Promise<T> {
  return request<T>(path)
}

export function fetchCatalog(): Promise<CatalogResponse> {
  return request<CatalogResponse>('/api/models')
}

export function estimateWorkload(lines: WorkloadLineInput[]): Promise<WorkloadReport> {
  return request<WorkloadReport>('/api/estimate', { method: 'POST', body: JSON.stringify({ lines }) })
}

/** Plain-English description to reviewable form lines. Allows for the server's 15 s model timeout. */
export function runIntake(description: string): Promise<IntakeResponse> {
  return request<IntakeResponse>('/api/intake', { method: 'POST', body: JSON.stringify({ description }) }, 25_000)
}

/** Run the engine server-side and save the result under a new public id. */
export function createReport(lines: WorkloadLineInput[]): Promise<CreateReportResponse> {
  return request<CreateReportResponse>('/api/reports', { method: 'POST', body: JSON.stringify({ lines }) })
}

export function fetchPublicReport(id: string): Promise<PublicReport> {
  return request<PublicReport>(`/api/reports/${encodeURIComponent(id)}`)
}

export function submitLead(lead: LeadRequest): Promise<LeadResponse> {
  return request<LeadResponse>('/api/leads', { method: 'POST', body: JSON.stringify(lead) }, 15_000)
}
