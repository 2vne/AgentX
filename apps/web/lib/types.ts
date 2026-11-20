/** Wire types returned by NegotiAgent services/api. */

export interface Product {
  id: string;
  sku: string;
  name: string;
  description: string;
  category: string;
  cost_price_paise: number;
  selling_price_paise: number;
  available_inventory: number;
  min_margin_pct: number;
  max_discount_pct: number;
  is_bundle_eligible: boolean;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface InventoryHistoryItem {
  id: string;
  product_id: string;
  change_qty: number;
  previous_qty: number;
  new_qty: number;
  reason: string;
  reference_id: string | null;
  created_at: string;
}

export interface CategoryPolicy {
  id: string;
  category: string;
  min_margin_pct: number;
  max_discount_pct: number;
  bundle_discount_cap_pct: number;
  volume_discount_threshold: number;
  volume_discount_pct: number;
  updated_at: string;
}

export interface GlobalPolicy {
  id: string;
  max_rounds: number;
  min_overall_margin_pct: number;
  max_overall_discount_pct: number;
  strict_inventory_lock: boolean;
  disallow_unlisted_products: boolean;
  updated_at: string;
}

export interface PoliciesData {
  global: GlobalPolicy;
  categories: CategoryPolicy[];
}

export interface ProtocolItem {
  product_id: string;
  quantity: number;
  offered_unit_price: string;
}

export interface PolicyValidationStatus {
  valid: boolean;
  minimum_margin_respected: boolean;
  maximum_discount_respected: boolean;
  inventory_available: boolean;
}

export interface NegotiationRound {
  id: string;
  negotiation_id: string;
  round_num: number;
  buyer_action: string;
  buyer_message: string;
  buyer_offer_paise: number;
  seller_decision: "ACCEPT" | "COUNTEROFFER" | "REJECT" | "WALK_AWAY";
  seller_response: string;
  seller_counteroffer_paise: number;
  policy_validation: PolicyValidationStatus & Record<string, unknown>;
  manipulation_flags: string[];
  created_at: string;
}

export interface Negotiation {
  id: string;
  buyer_id: string;
  buyer_personality: string;
  requested_items: { product_id: string; sku?: string; quantity: number }[];
  current_round: number;
  max_rounds: number;
  status: "INITIATED" | "IN_PROGRESS" | "AGREED" | "REJECTED" | "WALKED_AWAY" | "EXPIRED";
  final_decision: string | null;
  agreed_deal_value_paise: number | null;
  agreed_profit_paise: number | null;
  policy_violations_count: number;
  manipulation_detected: number;
  created_at: string;
  updated_at: string;
  rounds?: NegotiationRound[];
}

export interface Deal {
  id: string;
  negotiation_id: string;
  buyer_id: string;
  items: ProtocolItem[];
  total_paise: number;
  total_cost_paise: number;
  profit_paise: number;
  margin_pct: number;
  status: string;
  created_at: string;
}

export interface NegotiationAnalytics {
  total_negotiations: number;
  successful_deals: number;
  failed_negotiations: number;
  active_negotiations: number;
  deal_closure_rate: number;
  total_revenue_paise: number;
  total_profit_paise: number;
  avg_margin_pct: number;
  policy_violations_count: number;
  manipulation_attempts_count: number;
  rounds_distribution: { round: number; count: number }[];
  personality_breakdown: {
    personality: string;
    total: number;
    agreed: number;
    failed: number;
    avg_rounds: number;
    deal_rate: number;
  }[];
}

export interface AuditLog {
  id: string;
  event_type: string;
  entity_id: string;
  actor: string;
  payload: Record<string, unknown>;
  created_at: string;
}

export interface Approval {
  id: string;
  task_id?: string;
  workflow_id?: string;
  requested_by_agent: string;
  action_kind: string;
  amount_paise: number;
  reason: string;
  risk_level: string;
  policy_limit_paise: number;
  status: string;
  params: Record<string, unknown>;
  evidence: string[];
  created_at: string;
  decided_at?: string;
  decided_by?: string;
  decision_notes?: string;
}

// =========================================================================
// Preserved Component Interfaces
// =========================================================================

export interface Citation {
  label: string;
  value_paise: number;
  txn_ids: string[];
}

export interface Badge {
  code: "SILENT" | "HIGH_LIMIT" | "PRICE_UP" | "DUPLICATE" | "TRIAL_TO_PAID" | "DORMANT";
  label: string;
  tone: "alert" | "warn" | "info" | "muted";
  tooltip: string;
}

export interface Account {
  id: string;
  bank_code: string;
  account_type: string;
  display_name: string;
  last4: string;
  current_balance_paise: number;
  balance_as_of: string;
}

export interface Obligation {
  series_key: string;
  normalized_merchant: string;
  category_slug: string;
  due_date: string;
  amount_paise: number;
  afa_band: string;
  mandate_channel: string;
  acknowledged: boolean;
}

export interface SafeToSpend {
  as_of: string;
  next_income_date: string | null;
  next_income_paise: number;
  current_balance_paise: number;
  committed_paise: number;
  goal_due_paise: number;
  discretionary_paise: number;
  days_remaining: number;
  safe_daily_paise: number;
  obligations: Obligation[];
  citations: Citation[];
}

export interface MonthSummary {
  month: string;
  income_paise: number;
  expense_paise: number;
  net_paise: number;
  savings_rate_pct?: number;
  txn_count?: number;
}

export interface CategorySlice {
  category_slug: string;
  category_name: string;
  group: string;
  amount_paise: number;
  txn_ids: string[];
}

export interface Anomaly {
  key: string;
  type: string;
  severity: "LOW" | "MEDIUM" | "HIGH";
  period_start: string;
  period_end: string;
  txn_ids: string[];
  explanation: string;
  series_key: string | null;
  metric: Record<string, unknown>;
}

export interface LeakScore {
  score: number;
  band: string;
  label: string;
  contributions: { reason: string; count: number; deduction: number }[];
}

export interface BudgetStatus {
  category_slug: string;
  category_name: string;
  limit_paise: number;
  spent_paise: number;
  remaining_paise: number;
  pct_used: number;
  days_elapsed: number;
  days_in_period: number;
  projected_spend_paise: number;
  pace: string;
  txn_ids: string[];
}

export interface Dashboard {
  as_of: string;
  accounts: Account[];
  balance_paise: number;
  card_outstanding_paise?: number;
  safe_to_spend: SafeToSpend;
  month: MonthSummary;
  trend: MonthSummary[];
  categories: CategorySlice[];
  anomalies: Anomaly[];
  leak_score: LeakScore;
  budgets: BudgetStatus[];
  transaction_count: number;
}

export interface Transaction {
  id: string;
  account_id: string;
  txn_date: string;
  amount_paise: number;
  direction: "DEBIT" | "CREDIT";
  raw_narration: string;
  normalized_merchant: string;
  channel: string;
  category_slug: string;
  category_source: string;
  category_confidence: number;
  service_type: string | null;
  balance_paise: number | null;
}

export interface RadarItem {
  series_key: string;
  merchant: string;
  category_slug: string;
  category_name: string;
  due_date: string;
  days_away: number;
  amount_paise: number;
  cadence: string;
  mandate_channel: string;
  afa_band: string;
  acknowledged: boolean;
  within_banner: boolean;
  badges: Badge[];
}

export interface RevokeKit {
  channel: string;
  steps: string[];
  email_template: string;
  support_url?: string;
  phone?: string;
}

export interface Category {
  slug: string;
  name: string;
  group: string;
}

export interface ProposedAction {
  id: string;
  kind: string;
  title: string;
  detail: string;
  destructive: boolean;
  txn_ids: string[];
  summary?: string;
  params?: Record<string, unknown>;
  reversible?: boolean;
}

export interface ApplyResponse {
  results: Array<{ id: string; ok: boolean; error?: string }>;
  applied: number;
  message?: string;
}

export interface Vault {
  documents: Array<{
    id: string;
    filename: string;
    status: string;
    row_count: number;
    created_at: string;
  }>;
  retention_days: number;
  max_upload_mb: number;
}

export interface EmailStatus {
  connected: boolean;
  email_address?: string;
  last_synced_at?: string;
}

export interface Radar {
  as_of: string;
  horizon_days: number;
  items: RadarItem[];
}

