export type Lang = 'en' | 'ta' | 'hi' | 'te' | 'ml';
export type Localized = Partial<Record<Lang, string>> & Record<string, any>;

export interface SessionUser {
  id: string;
  email: string;
  role: 'user' | 'admin' | 'nutritionist';
  full_name: string;
  date_of_birth: string;
  age: number;
  preferred_language: Lang;
  requires_guardian_consent: boolean;
  guardian_consent_granted: boolean;
  profile_completion_pct: number;
}

export interface LabResult {
  id: string;
  parameter_code: string | null;
  raw_name: string;
  raw_value: string;
  value: number | null;
  unit: string | null;
  canonical_value: number | null;
  canonical_unit: string | null;
  ref_low: number | null;
  ref_high: number | null;
  flag: 'LOW' | 'NORMAL' | 'HIGH' | 'UNKNOWN';
  confidence: number | null;
  needs_review: boolean;
  user_corrected: boolean;
  original_value: string | null;
  allowed_units: string[];
}

export interface Report {
  id: string;
  original_filename: string;
  mime_type: string;
  report_date: string | null;
  lab_name: string | null;
  status: 'uploaded' | 'processing' | 'needs_review' | 'confirmed' | 'failed';
  engine: string;
  uploaded_at: string;
  results_count: number;
  needs_review_count: number;
  warnings: string[];
  results?: LabResult[];
  key_values?: Record<string, number>;
  has_text_layer?: boolean;
  ai_used?: boolean;
}

export interface Finding {
  rule_id: string;
  severity: 'ok' | 'caution' | 'refer_to_doctor' | 'blocked';
  message_key: string;
  detail: string;
  parameter?: string;
  observed_value?: number | string;
  threshold?: number;
}

export interface Assessment {
  id: string;
  report_id: string | null;
  created_at: string;
  age: number;
  life_stage: string;
  pregnancy_status: string;
  safety_status: 'ok' | 'caution' | 'refer_to_doctor' | 'blocked';
  anaemia_severity: 'none' | 'mild' | 'moderate' | 'severe' | 'unknown';
  patterns: string[];
  labs_used: Record<string, number>;
  findings: Finding[];
  nutrient_targets: Record<string, any>;
  rule_version: string;
  generation_allowed: boolean;
}

export interface FormulationIngredient {
  ingredient_id: string;
  name: string;
  local_names: Localized;
  category: string;
  grams_per_serving: number;
  pct_of_mix: number;
  purpose: string;
  iron_mg: number;
  vit_c_mg: number;
  cost_inr: number;
  allergens: string[];
  data_status: string;
}

export interface CheckResult { code: string; passed: boolean; observed: any; limit: any; hard: boolean }

export interface FormulationCard {
  id: string;
  code: string;
  name: Localized;
  format: { slug: string; name: Localized };
  strategy: 'balanced' | 'budget' | 'absorption' | null;
  serving_size_g: number;
  cost_per_serving_inr: number;
  cost_per_pack_inr: number;
  pack_size_servings: number;
  iron_mg: number;
  vit_c_mg: number;
  absorbable_iron_mg: number | null;
  is_catalog: boolean;
  validation_status: string;
  created_at: string;
}

export interface FormulationDetail extends FormulationCard {
  ingredients: FormulationIngredient[];
  nutrients: { key: string; unit: string; per_serving: number; per_100g: number | null; pct_rda: number | null }[];
  bioavailability: Record<string, any>;
  validation: { passed?: boolean; checks?: CheckResult[] };
  targets: Record<string, any>;
  excluded_allergens: string[];
  diet_type: string | null;
  preparation_instructions: Localized;
  storage_instructions: Localized;
}

export interface Reason { code: string; params: Record<string, any> }

export interface Recommendation {
  id: string;
  assessment_id: string;
  rank: number;
  saved: boolean;
  generated_at: string;
  reasons: Reason[];
  explanation: Record<string, { summary: string; highlights: string[]; tip: string; generated_by: string }>;
  formulation: FormulationDetail;
}

export interface ProgressData {
  plan: null | {
    id: string; formulation_id: string; product_name: Localized; start_date: string; end_date: string;
    total_servings: number; servings_consumed: number; days_elapsed: number; adherence_pct: number;
    streak_days: number; today_logged: boolean;
  };
  calendar: { date: string; logged: boolean; in_plan: boolean }[];
  lab_trend: { report_id: string; date: string; hb?: number; ferritin?: number }[];
  reminder: { reminder_time: string; is_enabled: boolean } | null;
}

export interface CartView {
  items: { id: string; quantity: number; line_total: number; product: FormulationCard }[];
  subtotal: number; delivery_fee: number; total: number; free_delivery_above: number; count: number;
}

export interface Order {
  id: string; order_number: string; status: string; subtotal: number; delivery_fee: number; total: number;
  shipping_address: Record<string, string>; created_at: string;
  items: { id: string; product_name: string; unit_price: number; quantity: number; total_price: number }[];
  events: { status: string; note: string; at: string }[];
}

export interface ProfileData {
  user: SessionUser;
  profile: { full_name: string; phone: string | null; city: string | null; state: string | null; pin_code: string | null };
  preferences: { diet_type: string; disliked_foods: string[]; budget_per_serving_inr: number; allergens: string[]; pregnancy_status: string };
  latest_measurement: { height_cm: number; weight_kg: number; bmi: number; measured_on: string } | null;
  options: { diets: string[]; allergens: string[]; pregnancy_status: string[] };
}

export interface FormatOption { slug: string; name: Localized; description: Localized; serving_size_g: number; preparation: string; storage: string }

export interface VitaminDFacts {
  requirements: { group: string; ear_iu: number; rda_iu: number; tul_iu: number }[];
  requirements_source: string;
  cutoffs: { deficient: number; sufficient: number; high: number; source: string };
  prevalence: { items: { key: string; value: number }[]; source: string; definition: string };
}
export interface VitaminDContext {
  age: number; sex: 'female' | 'male'; status: string; vitd_ng_ml: number | null; calcium_mg_dl: number | null; labs_at: string | null;
  diet_type: string; allergens: string[]; budget_inr: number;
}
export interface VitaminDFinding { code: string; level: 'ok' | 'caution' | 'refer' | 'blocked'; params: Record<string, number> }
export interface VitaminDDesignSummary {
  id: string; created_at: string; format: string; dose_iu: number; age: number; sex: string; for_self: boolean; status: string; cost_per_serving_inr: number;
}
export interface VitaminDOption {
  strategy: string;
  cost_per_serving_inr: number;
  ingredients: { name: string; local_names: Record<string, string>; category: string; grams_per_serving: number; pct_of_mix: number; g_per_batch: number; allergens: string[]; source_ref: string | null }[];
  nutrients: { key: string; unit: string; per_serving: number; pct_rda: number | null }[];
  vitamin_d: {
    label_iu: number; label_ug: number; pct_rda: number; overage_pct: number; added_iu: number; potency_iu_per_g: number; mg_per_serving: number;
    g_per_batch: number; batch_servings: number; natural_iu_unverified: number; worst_case_iu: number; tul_iu: number; pct_tul: number;
  };
  checks: { code: string; passed: boolean; observed: number; limit: number; unit: string }[];
}
export interface VitaminDDesign {
  id: string; created_at: string; format: string; dose_iu: number; serving_g: number; liquid_ml: number;
  request: { age: number; sex: string; [k: string]: unknown };
  assessment: { status: string; findings: VitaminDFinding[] };
  options: VitaminDOption[];
}
