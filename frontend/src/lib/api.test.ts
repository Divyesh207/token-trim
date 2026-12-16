import { afterEach, describe, expect, it, vi } from 'vitest'
import { ApiError, errorCode, errorMessage, estimateWorkload, runIntake } from './api'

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

describe('runIntake', () => {
  it('surfaces the server code and message so the page can fall back to the form', async () => {
    const body = { detail: { code: 'daily_cap_reached', message: "Today's AI budget is used up." } }
    vi.stubGlobal('fetch', vi.fn(async () => new Response(JSON.stringify(body), { status: 503 })))
    const err = await runIntake('Support bot on GPT-4o, 40k chats a month').catch((e: unknown) => e)
    expect(err).toBeInstanceOf(ApiError)
    expect(err).toMatchObject({ status: 503, code: 'daily_cap_reached', message: "Today's AI budget is used up." })
  })

  it('reads {code, message} error bodies', () => {
    const body = { detail: { code: 'rate_limited', message: 'Too many requests.' } }
    expect(errorMessage(body, 'fallback')).toBe('Too many requests.')
    expect(errorCode(body)).toBe('rate_limited')
    expect(errorCode({ detail: 'plain' })).toBeNull()
  })
})
