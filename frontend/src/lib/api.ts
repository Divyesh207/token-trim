export class ApiError extends Error {
  readonly status: number

  constructor(status: number, message: string) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

/** Fetch JSON from the TokenTrim API with a timeout; throws ApiError on non-2xx. */
export async function apiGet<T>(path: string, timeoutMs = 8000): Promise<T> {
  const res = await fetch(path, { signal: AbortSignal.timeout(timeoutMs), headers: { Accept: 'application/json' } })
  if (!res.ok) {
    const body: unknown = await res.json().catch(() => null)
    const detail = typeof body === 'object' && body !== null && 'detail' in body ? String(body.detail) : res.statusText
    throw new ApiError(res.status, detail)
  }
  return (await res.json()) as T
}
