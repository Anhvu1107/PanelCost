export type Calculation = {
  area_m2?: string
  sheet_m2?: string
  sheet_cost_vnd?: string
  direct_cost_vnd: string
  margin_pct: string
  contribution_vnd: string
  min_sale_vnd: string
  requires_review: boolean
}
export type Impact = Calculation & {
  verify: boolean
  review: boolean
  active: boolean
  price_id: number
  unit_price: string
  effective_date: string
  delta: string
  change: string
  exposed: string
  held: string
  other: string | null
  steel: string | null
  increase: string
}
export type Quote = {
  impact: Impact
  code: string
  project: string
  customer: string | null
  version: number
  latest: number
  status: string
  revision: number
  sent_at: string | null
  valid_until: string
  sale_vnd: string
  sheet_price: string
  sheet_m2: string
  target_pct: string
  locked_m2: string | null
  lock_ref: string | null
  snapshot: Calculation
  inputs: Record<string, string | number> | null
}
export type Summary = { review_count: number; total_delta: string; quotes: Quote[]; date: string }
