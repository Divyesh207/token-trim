import { afterEach, describe, expect, it, vi } from 'vitest'
import { ApiError, errorMessage, estimateWorkload } from './api'

afterEach(() => vi.unstubAllGlobals())

describe('errorMessage', () => {
  it('reads FastAPI string and validation-list errors', () => {
    expect(errorMessage({ detail: "Line 1: unknown model 'x'" }, 'fallback')).toBe("Line 1: unknown model 'x'")
    expect(errorMessage({ detail: [{ msg: 'too big' }, { msg: 'too small' }] }, 'fallback')).toBe('too big; too small')
    expect(errorMessage(null, 'fallback')).toBe('fallback')
  })
})

describe('estimateWorkload', () => {
  it('throws ApiError with the server message on 422', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => new Response(JSON.stringify({ detail: 'bad line' }), { status: 422 })))
    await expect(estimateWorkload([])).rejects.toEqual(new ApiError(422, 'bad line'))
  })

  it('turns a network failure into a readable message', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => Promise.reject(new TypeError('Failed to fetch'))))
    await expect(estimateWorkload([])).rejects.toThrow(/Could not reach the server/)
  })
})
