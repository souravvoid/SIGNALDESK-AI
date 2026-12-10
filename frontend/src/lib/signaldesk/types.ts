// Mirrors docs/API_CONTRACTS.md — update in the same commit as contract changes.

export interface Stock {
  symbol: string
  company_name: string
  featured: boolean
}

export interface Statistics {
  last_close: number | null
  last_close_as_of: string | null
  returns_pct: Record<string, number>
  volatility_pct: number | null
  max_drawdown_pct: number | null
  points: number
}

export interface Snapshot {
  symbol: string
  company_name: string
  last_close: number | null
  last_close_as_of: string | null
  statistics: Statistics
  data_as_of: string | null
  gaps: string[]
  series: { date: string; close: number }[]
}

export interface Claim {
  text: string
  evidence_ids: string[]
}

export interface Stance {
  stance_summary: string
  claims: Claim[]
}

export interface RiskSection {
  risks: { text: string; severity: string; evidence_ids: string[] }[]
  conflicts: { text: string; evidence_ids: string[] }[]
  flags: { code: string; evidence_ids: string[]; note: string }[]
}

export interface Verdict {
  p_up_30d: number
  direction: "positive" | "neutral" | "negative"
  scenarios: { bull: number; base: number; bear: number }
  reasons: Claim[]
  risks: Claim[]
  disagreement_notes: string[]
  normalized_weights?: boolean
  disclaimer: string
}

export interface ShockOutcome {
  kind: string
  flagged: string | null
  held_by_guard: boolean
  direction_before: string | null
  direction_after: string | null
}

export interface Report {
  id: string
  symbol: string
  status: string
  provenance: "live" | "mock"
  model_id: string | null
  data_as_of: string | null
  statistics: Statistics
  gaps: string[]
  bull: Stance | null
  bear: Stance | null
  risk: RiskSection | null
  verdict: Verdict | null
  held_by_guard?: boolean
  shock_outcome: ShockOutcome | null
  created_at: string
  updated_at: string
}

export interface EvidenceItem {
  evidence_id: string
  kind: string
  source: string
  source_url: string | null
  trust: string
  title: string
  content: Record<string, unknown>
  observed_at: string | null
  rejected: boolean
  reason: string | null
}

export interface Position {
  symbol: string
  quantity: number
  avg_cost_inr: number
  last_close_inr: number | null
  last_close_as_of: string | null
  weight_pct: number | null
}

export interface Portfolio {
  cash_inr: number
  portfolio_value_inr: number
  positions: Position[]
  rules: { cash_start_inr: number; max_positions: number; max_weight_pct: number }
}

export interface OrderResult {
  status: "filled" | "rejected"
  reject_rule: string | null
  applied_price_inr: number | null
  portfolio: Portfolio
}
