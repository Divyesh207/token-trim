import { describe, expect, it } from 'vitest'
import { emptyLine, exampleLines, isLineDraft, validateLine } from './draft'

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
