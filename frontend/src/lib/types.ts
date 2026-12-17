// Mirrors backend/app/engine/types.py and app/api/routes/engine.py. Keep in sync.

export const TASK_TYPES = ['chat', 'classification', 'summarization', 'code_generation', 'rag_qa', 'agentic'] as const
export type TaskType = (typeof TASK_TYPES)[number]

export const QUALITY_REQUIREMENTS = ['frontier', 'good_enough', 'cheapest'] as const
export type QualityRequirement = (typeof QUALITY_REQUIREMENTS)[number]

export const TASK_LABELS: Record<TaskType, string> = {
  chat: 'Chat',
  classification: 'Classification / extraction',
  summarization: 'Summarisation',
  code_generation: 'Code generation',
  rag_qa: 'RAG / Q&A',
  agentic: 'Agentic / multi-step',
}

export const QUALITY_LABELS: Record<QualityRequirement, string> = {
  frontier: 'Must stay frontier',
  good_enough: 'Good enough is fine',
  cheapest: 'Cheapest that works',
}

export interface ModelSummary {
  id: string
  name: string
  provider: string
  provider_name: string
  tier_label: 'flagship' | 'mid' | 'small'
  status: 'current' | 'legacy' | 'preview'
  context_window: number | null
  recommendable: boolean
  input_price: number
  output_price: number
}

export interface CatalogResponse {
  pricing_version: string
  models: ModelSummary[]
}

export interface WorkloadLineInput {
  label: string | null
  model_id: string
  requests_per_month: number
  avg_input_tokens: number
  avg_output_tokens: number
  task_type: TaskType
  quality: QualityRequirement
  cached_prefix_share: number
  batchable_share: number
}

export interface LeverSavings {
  downgrade: number
  routing: number
  caching: number
  batch: number
}

export interface ModelOption {
  model_id: string
  model_name: string
  provider: string
  tier: number
  monthly_cost: number
  list_monthly_cost: number
  same_provider: boolean
  tradeoff: string
}

export interface RoutingAlternative {
  routed_model_id: string
  routed_model_name: string
  routing_share: number
  monthly_cost: number
  monthly_savings: number
}

export interface LineResult {
  index: number
  label: string | null
  model_id: string
  model_name: string
  task_type: TaskType
  quality: QualityRequirement
  current_monthly: number
  action: 'keep' | 'switch' | 'route'
  target_model_id: string
  target_model_name: string
  routed_model_id: string | null
  routed_model_name: string | null
  routing_share: number
  levers: LeverSavings
  optimized_monthly: number
  commitment_savings: number
  optimized_with_commitment: number
  reason: string
  options: ModelOption[]
  routing_alternative?: RoutingAlternative | null
  assumptions: string[]
  warnings: string[]
}

export interface WorkloadTotals {
  current_monthly: number
  optimized_monthly: number
  commitment_savings: number
  optimized_with_commitment: number
  monthly_savings: number
  monthly_savings_with_commitment: number
  annual_savings: number
  annual_savings_with_commitment: number
  levers: LeverSavings
}

export interface WorkloadReport {
  pricing_version: string
  tiers_version: string
  lines: LineResult[]
  totals: WorkloadTotals
  verdict: 'meterline' | 'savings' | 'efficient'
  lever_order: string[]
  assumptions: string[]
}

/** Field names the AI intake can fill (backend names). */
export type IntakeFieldName =
  | 'model_id'
  | 'requests_per_month'
  | 'avg_input_tokens'
  | 'avg_output_tokens'
  | 'task_type'
  | 'quality'
  | 'cached_prefix_share'
  | 'batchable_share'

export interface IntakeLine {
  label: string | null
  model_mentioned: string | null
  model_id: string | null
  requests_per_month: number | null
  avg_input_tokens: number | null
  avg_output_tokens: number | null
  task_type: TaskType
  quality: QualityRequirement
  cached_prefix_share: number
  batchable_share: number
  inferred: IntakeFieldName[]
  missing: IntakeFieldName[]
  note: string | null
}

export interface IntakeResponse {
  lines: IntakeLine[]
  warnings: string[]
  llm_model: string
}

/** A saved report (POST /api/reports). */
export interface CreateReportResponse {
  id: string
  url: string
  report: WorkloadReport
}

/** The public version of a saved report (GET /api/reports/{id}): no email or company, labels redacted. */
export interface PublicReport {
  id: string
  created_at: string
  pricing_version: string
  workload: { lines: WorkloadLineInput[] }
  report: WorkloadReport
}

export type LeadKind = 'save_report' | 'meterline_call' | 'price_alert'

export const ROLE_OPTIONS = [
  ['engineer', 'Engineer'],
  ['eng_lead', 'Engineering lead / CTO'],
  ['founder', 'Founder / CEO'],
  ['product', 'Product'],
  ['finance', 'Finance / ops'],
  ['other', 'Other'],
] as const
export type Role = (typeof ROLE_OPTIONS)[number][0]

export const SPEND_BAND_OPTIONS = [
  ['under_1k', 'Under $1k a month'],
  ['1k_5k', '$1k–5k a month'],
  ['5k_20k', '$5k–20k a month'],
  ['20k_100k', '$20k–100k a month'],
  ['over_100k', 'Over $100k a month'],
  ['not_sure', 'Not sure'],
] as const
export type SpendBand = (typeof SPEND_BAND_OPTIONS)[number][0]

export interface LeadRequest {
  report_id: string
  kind: LeadKind
  email: string
  company?: string | null
  role?: Role | null
  spend_band?: SpendBand | null
  /** Honeypot: always empty for people. */
  website?: string
}

export interface LeadResponse {
  ok: boolean
  email_status: 'pending' | 'sent' | 'failed' | 'not_configured' | 'limited' | 'skipped'
  duplicate: boolean
  report_url: string
  message: string
}
