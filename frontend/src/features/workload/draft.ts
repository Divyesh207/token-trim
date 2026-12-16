import { QUALITY_REQUIREMENTS, TASK_TYPES } from '../../lib/types'
import type { QualityRequirement, TaskType, WorkloadLineInput } from '../../lib/types'

/** Form state for one workload line. Numbers are kept as strings so fields can be empty while typing. */
export interface LineDraft {
  id: string
  label: string
  modelId: string
  requests: string
  inputTokens: string
  outputTokens: string
  taskType: TaskType
  quality: QualityRequirement
  prefixPct: number
  batchPct: number
}

export type LineField = 'label' | 'modelId' | 'requests' | 'inputTokens' | 'outputTokens'
export type LineErrors = Partial<Record<LineField, string>>

export const LIMITS = {
  maxLines: 20,
  maxRequests: 10_000_000_000,
  maxInputTokens: 2_000_000,
  maxOutputTokens: 1_000_000,
  maxLabel: 80,
} as const

let counter = 0
export function newId(): string {
  counter += 1
  return `line-${Date.now().toString(36)}-${counter}`
}

export function emptyLine(): LineDraft {
  return {
    id: newId(),
    label: '',
    modelId: '',
    requests: '',
    inputTokens: '',
    outputTokens: '',
    taskType: 'chat',
    quality: 'good_enough',
    prefixPct: 0,
    batchPct: 0,
  }
}

/** The example from the brief: a support bot plus a nightly ticket-tagging job on a GPT-4-class model. */
export function exampleLines(): LineDraft[] {
  return [
    {
      id: newId(),
      label: 'Support bot',
      modelId: 'gpt-4o',
      requests: '40000',
      inputTokens: '3000',
      outputTokens: '300',
      taskType: 'chat',
      quality: 'good_enough',
      prefixPct: 70,
      batchPct: 0,
    },
    {
      id: newId(),
      label: 'Nightly ticket tagging',
      modelId: 'gpt-4o',
      requests: '200000',
      inputTokens: '800',
      outputTokens: '20',
      taskType: 'classification',
      quality: 'cheapest',
      prefixPct: 50,
      batchPct: 100,
    },
  ]
}

function parseWhole(raw: string): number | null {
  const cleaned = raw.replace(/[,_\s]/g, '')
  if (!/^\d+$/.test(cleaned)) return null
  return Number(cleaned)
}

function checkCount(raw: string, label: string, max: number): [number | null, string | undefined] {
  if (raw.trim() === '') return [null, `Enter ${label}.`]
  const value = parseWhole(raw)
  if (value === null) return [null, `${label[0].toUpperCase()}${label.slice(1)} must be a whole number.`]
  if (value < 1) return [null, `${label[0].toUpperCase()}${label.slice(1)} must be at least 1.`]
  if (value > max) return [null, `${label[0].toUpperCase()}${label.slice(1)} can be at most ${max.toLocaleString('en-US')}.`]
  return [value, undefined]
}

/** Validates one line; mirrors the backend limits so most errors are caught before a request. */
export function validateLine(draft: LineDraft): { errors: LineErrors; value: WorkloadLineInput | null } {
  const errors: LineErrors = {}
  if (draft.label.length > LIMITS.maxLabel) errors.label = `Keep the name under ${LIMITS.maxLabel} characters.`
  if (!draft.modelId) errors.modelId = 'Choose the model this workload uses today.'
  const [requests, requestsError] = checkCount(draft.requests, 'requests per month', LIMITS.maxRequests)
  const [input, inputError] = checkCount(draft.inputTokens, 'input tokens', LIMITS.maxInputTokens)
  const [output, outputError] = checkCount(draft.outputTokens, 'output tokens', LIMITS.maxOutputTokens)
  if (requestsError) errors.requests = requestsError
  if (inputError) errors.inputTokens = inputError
  if (outputError) errors.outputTokens = outputError
  if (Object.keys(errors).length || requests === null || input === null || output === null) {
    return { errors, value: null }
  }
  return {
    errors,
    value: {
      label: draft.label.trim() || null,
      model_id: draft.modelId,
      requests_per_month: requests,
      avg_input_tokens: input,
      avg_output_tokens: output,
      task_type: draft.taskType,
      quality: draft.quality,
      cached_prefix_share: draft.prefixPct / 100,
      batchable_share: draft.batchPct / 100,
    },
  }
}

const isString = (v: unknown): v is string => typeof v === 'string'
const isPct = (v: unknown): v is number => typeof v === 'number' && Number.isFinite(v) && v >= 0 && v <= 100

/** Accepts only well-formed drafts from storage; anything else is dropped rather than crashing the form. */
export function isLineDraft(value: unknown): value is LineDraft {
  if (typeof value !== 'object' || value === null) return false
  const v = value as Record<string, unknown>
  return (
    isString(v.id) &&
    isString(v.label) &&
    isString(v.modelId) &&
    isString(v.requests) &&
    isString(v.inputTokens) &&
    isString(v.outputTokens) &&
    (TASK_TYPES as readonly unknown[]).includes(v.taskType) &&
    (QUALITY_REQUIREMENTS as readonly unknown[]).includes(v.quality) &&
    isPct(v.prefixPct) &&
    isPct(v.batchPct)
  )
}
