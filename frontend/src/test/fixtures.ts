import type { LineResult, WorkloadReport } from '../lib/types'

export function makeLine(overrides: Partial<LineResult> = {}): LineResult {
  return {
    index: 0,
    label: 'Support bot',
    model_id: 'gpt-4o',
    model_name: 'GPT-4o',
    task_type: 'chat',
    quality: 'good_enough',
    current_monthly: 420,
    action: 'switch',
    target_model_id: 'gpt-6.1-terra',
    target_model_name: 'GPT-6.1 Terra',
    routed_model_id: null,
    routed_model_name: null,
    routing_share: 0,
    levers: { downgrade: 240, routing: 0, caching: 79.8, batch: 0 },
    optimized_monthly: 100.2,
    commitment_savings: 20.04,
    optimized_with_commitment: 80.16,
    reason: 'GPT-6.1 Terra is rated tier 2 for chat.',
    options: [
      {
        model_id: 'gpt-6.1-terra',
        model_name: 'GPT-6.1 Terra',
        provider: 'OpenAI',
        tier: 2,
        monthly_cost: 100.2,
        list_monthly_cost: 180,
        same_provider: true,
        tradeoff: 'Strong quality, a step below frontier; same provider.',
      },
    ],
    assumptions: ['GPT-6.1 Terra: estimated 100% cache hit rate.'],
    warnings: ['GPT-4o is a legacy model.'],
    ...overrides,
  }
}

export function makeReport(overrides: Partial<WorkloadReport> = {}): WorkloadReport {
  const line = makeLine()
  return {
    pricing_version: '2026-12-16',
    tiers_version: '2026-12-16',
    lines: [line],
    totals: {
      current_monthly: 420,
      optimized_monthly: 100.2,
      commitment_savings: 20.04,
      optimized_with_commitment: 80.16,
      monthly_savings: 319.8,
      monthly_savings_with_commitment: 339.84,
      annual_savings: 3837.6,
      annual_savings_with_commitment: 4078.08,
      levers: line.levers,
    },
    verdict: 'savings',
    lever_order: ['1. Model choice', '2. Caching', '3. Batch', '4. Meterline'],
    assumptions: ['A month is 30 days.'],
    ...overrides,
  }
}
