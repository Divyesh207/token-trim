import { describe, expect, it } from 'vitest'
import type { IntakeLine } from '../../lib/types'
import { draftFromIntake, emptyLine, exampleLines, isLineDraft, validateLine, withoutInferred } from './draft'

describe('validateLine', () => {
  it('converts a valid draft into an API line, accepting thousands separators', () => {
    const draft = { ...emptyLine(), label: '  Bot ', modelId: 'gpt-4o', requests: '40,000', inputTokens: '3 000', outputTokens: '300', prefixPct: 70, batchPct: 25 }
    const { errors, value } = validateLine(draft)
    expect(errors).toEqual({})
    expect(value).toEqual({
      label: 'Bot',
      model_id: 'gpt-4o',
      requests_per_month: 40000,
      avg_input_tokens: 3000,
      avg_output_tokens: 300,
      task_type: 'chat',
      quality: 'good_enough',
      cached_prefix_share: 0.7,
      batchable_share: 0.25,
    })
  })

  it('reports every missing required field', () => {
    const { errors, value } = validateLine(emptyLine())
    expect(value).toBeNull()
    expect(Object.keys(errors).sort()).toEqual(['inputTokens', 'modelId', 'outputTokens', 'requests'])
  })

  it('rejects decimals, zero and values above the backend limits', () => {
    const base = { ...emptyLine(), modelId: 'gpt-4o', requests: '10', inputTokens: '10', outputTokens: '10' }
    expect(validateLine({ ...base, requests: '1.5' }).errors.requests).toMatch(/whole number/)
    expect(validateLine({ ...base, requests: '0' }).errors.requests).toMatch(/at least 1/)
    expect(validateLine({ ...base, inputTokens: '2000001' }).errors.inputTokens).toMatch(/at most/)
    expect(validateLine({ ...base, label: 'x'.repeat(81) }).errors.label).toBeDefined()
  })

  it('the built-in example is valid', () => {
    for (const line of exampleLines()) expect(validateLine(line).value).not.toBeNull()
  })
})

describe('isLineDraft', () => {
  it('accepts a real draft and rejects tampered data', () => {
    expect(isLineDraft(emptyLine())).toBe(true)
    expect(isLineDraft({ ...emptyLine(), taskType: 'poetry' })).toBe(false)
    expect(isLineDraft({ ...emptyLine(), prefixPct: 150 })).toBe(false)
    expect(isLineDraft(null)).toBe(false)
  })
})

describe('draftFromIntake', () => {
  const line: IntakeLine = {
    label: 'Nightly tagging',
    model_mentioned: null,
    model_id: null,
    requests_per_month: 6_000_000,
    avg_input_tokens: 500,
    avg_output_tokens: null,
    task_type: 'classification',
    quality: 'cheapest',
    cached_prefix_share: 0.33,
    batchable_share: 1,
    inferred: ['requests_per_month', 'avg_input_tokens', 'cached_prefix_share', 'batchable_share'],
    missing: ['model_id', 'avg_output_tokens'],
    note: 'Assumed 200k tickets x 30 nights.',
  }

  it('maps AI fields to form fields, leaving missing ones empty and marking guesses', () => {
    const draft = draftFromIntake(line)
    expect(draft).toMatchObject({
      label: 'Nightly tagging',
      modelId: '',
      requests: '6000000',
      inputTokens: '500',
      outputTokens: '',
      taskType: 'classification',
      quality: 'cheapest',
      prefixPct: 35, // snapped to the slider's 5% steps
      batchPct: 100,
      inferred: ['requests', 'inputTokens', 'prefixPct', 'batchPct'],
      aiNote: 'Assumed 200k tickets x 30 nights.',
    })
    expect(isLineDraft(draft)).toBe(true)
    // Missing values stay blocked by normal validation until the user fills them.
    expect(validateLine(draft).errors).toMatchObject({ modelId: expect.any(String), outputTokens: expect.any(String) })
  })

  it('drops the AI guess mark once the user edits that field', () => {
    const draft = draftFromIntake(line)
    expect(withoutInferred(draft, ['requests', 'label'])).toEqual(['inputTokens', 'prefixPct', 'batchPct'])
  })

  it('rejects stored drafts with unknown inferred fields', () => {
    expect(isLineDraft({ ...emptyLine(), inferred: ['cost'] })).toBe(false)
    expect(isLineDraft({ ...emptyLine(), inferred: ['requests'], aiNote: 'ok' })).toBe(true)
  })
})
