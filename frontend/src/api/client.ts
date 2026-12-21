// frontend/src/api/client.ts
export interface StorageBucketStatus {
  available: boolean;
  writable: boolean;
}

export interface HealthResponse {
  status: string;
  app_name: string;
  version: string;
  stage: string;
  database_connected: boolean;
  storage: Record<string, StorageBucketStatus>;
  frontend_build_available: boolean;
}

export interface AppConfigResponse {
  app_name: string;
  version: string;
  stage: string;
  environment: string;
  api_v1_prefix: string;
  supported_languages: string[];
  default_language: string;
  offline_runtime: boolean;
  modules: Record<string, string>;
}

export interface RawWaterSnapshotPayload {
  water_temperature: number;
  inflow: number;
  turbidity: number;
  ph: number;
  ammonia_nitrogen: number;
  pre_ozonation: number;
}

export interface PredictionIntervalPayload {
  lower_bound: number;
  upper_bound: number;
  half_width_q: number;
  full_width_2q: number;
  is_safety_limit: false;
  interval_role: 'EMPIRICAL_HISTORICAL_DISPERSION_ONLY';
}

export interface CalibrationMetadataPayload {
  calibration_id: string;
  calibration_policy: string;
  calibration_window: Record<string, string>;
  calibration_sample_size: number;
  adaptive_conformal_enabled: boolean;
  disclaimers: string[];
}

export interface SingleForecastResponse {
  forecast_id: string;
  method: string;
  method_label: string;
  is_trained_ml_model: boolean;
  model_id: string;
  model_version: string;
  experiment_id: string;
  horizon_days: number;
  prediction: number;
  target_unit: 'dataset_units_unverified';
  is_optimal_or_safe_dose: false;
  prediction_interval: PredictionIntervalPayload;
  confidence_level: number;
  calibration_metadata: CalibrationMetadataPayload;
  routing_reason: string;
  input_availability: Record<string, unknown>;
  warnings: string[];
  limitations: string[];
  generated_at: string;
}

export interface MultiHorizonForecastResponse {
  batch_id: string;
  method: string;
  is_trained_ml_model: boolean;
  model_id: string;
  model_version: string;
  confidence_level: number;
  forecasts: SingleForecastResponse[];
  generated_at: string;
}

export async function getSystemHealth(): Promise<HealthResponse> {
  const res = await fetch('/api/v1/health');
  if (!res.ok) {
    throw new Error(`HTTP ${res.status}`);
  }
  return res.json() as Promise<HealthResponse>;
}

export async function getSystemConfig(): Promise<AppConfigResponse> {
  const res = await fetch('/api/v1/config');
  if (!res.ok) {
    throw new Error(`HTTP ${res.status}`);
  }
  return res.json() as Promise<AppConfigResponse>;
}

export async function postSequentialForecast(payload: {
  raw_water: RawWaterSnapshotPayload;
  dosage_history: number[];
  turbidity_lag1: number;
  inflow_lag1: number;
  confidence_level: 0.8 | 0.9 | 0.95;
}): Promise<SingleForecastResponse> {
  const res = await fetch('/api/v1/forecast/sequential', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: `HTTP ${res.status}` }));
    throw new Error(typeof err.detail === 'string' ? err.detail : `HTTP ${res.status}`);
  }
  return res.json() as Promise<SingleForecastResponse>;
}

export async function postRecursiveForecast(payload: {
  dosage_history: number[];
  horizons: Array<1 | 3 | 7>;
  confidence_level: 0.8 | 0.9 | 0.95;
}): Promise<MultiHorizonForecastResponse> {
  const res = await fetch('/api/v1/forecast/recursive', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: `HTTP ${res.status}` }));
    throw new Error(typeof err.detail === 'string' ? err.detail : `HTTP ${res.status}`);
  }
  return res.json() as Promise<MultiHorizonForecastResponse>;
}

export async function postPersistenceForecast(payload: {
  last_known_dosage: number;
  horizons: Array<1 | 3 | 7>;
  confidence_level: 0.8 | 0.9 | 0.95;
}): Promise<MultiHorizonForecastResponse> {
  const res = await fetch('/api/v1/forecast/persistence', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: `HTTP ${res.status}` }));
    throw new Error(typeof err.detail === 'string' ? err.detail : `HTTP ${res.status}`);
  }
  return res.json() as Promise<MultiHorizonForecastResponse>;
}

export interface OverviewStatsResponse {
  counts: {
    ingested_datasets: number;
    normalized_records: number;
    regulatory_benchmarks: number;
    assessed_samples: number;
    assessment_reports: number;
    forecast_runs: number;
  };
  latest_forecast: {
    forecast_id: string;
    prediction_value: number;
    horizon_days: number;
    method_key: string;
  } | null;
  treatment_train_stages: Array<{
    id: string;
    order: number;
    status: string;
  }>;
}

export async function getOverviewStats(): Promise<OverviewStatsResponse> {
  const res = await fetch('/api/v1/overview-stats');
  if (!res.ok) {
    throw new Error(`HTTP ${res.status}`);
  }
  return res.json() as Promise<OverviewStatsResponse>;
}

export interface SimulationScenarioInputPayload {
  scenario_id: string;
  label: string;
  inflow_m3_day: number;
  raw_turbidity_ntu: number;
  temperature_c: number;
  ph: number;
  coagulant_dose_mg_l: number;
}

export interface SimulationAlternativeResult {
  scenario_id: string;
  label: string;
  inputs: {
    inflow_m3_day: number;
    raw_turbidity_ntu: number;
    temperature_c: number;
    ph: number;
    coagulant_dose_mg_l: number;
  };
  hydraulics: {
    rapid_mix_hrt_sec: number;
    flocculation_hrt_min: number;
    sedimentation_hrt_hr: number;
    surface_overflow_rate_m_day: number;
    filtration_rate_m_hr: number;
    dynamic_viscosity_mpa_s: number;
  };
  process_outcomes: {
    clarifier_removal_pct: number;
    settled_turbidity_ntu: number;
    filtered_turbidity_ntu: number;
    overall_turbidity_removal_pct: number;
    chemical_consumption_kg_day: number;
    sludge_dry_kg_day: number;
  };
  evaluation: {
    compliant_decree_182_2025: boolean;
    decree_turbidity_limit_ntu: number;
    engineering_score: number;
    engineering_flags: string[];
  };
}

export interface CompareAlternativesResponse {
  compared_count: number;
  recommended_scenario_id: string;
  recommended_label: string;
  alternatives: SimulationAlternativeResult[];
  engineering_disclaimer: string;
  generated_at: string;
}

export async function compareSimulationAlternatives(
  scenarios: SimulationScenarioInputPayload[],
): Promise<CompareAlternativesResponse> {
  const res = await fetch('/api/v1/simulation/compare', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ scenarios }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: `HTTP ${res.status}` }));
    throw new Error(typeof err.detail === 'string' ? err.detail : `HTTP ${res.status}`);
  }
  return res.json() as Promise<CompareAlternativesResponse>;
}

export interface SchematicVillage {
  code: string;
  name_en: string;
  name_ar: string;
  pipe_label: string;
  is_simulated: boolean;
  complaint_count: number;
  active_incidents: number;
  high_priority_incidents: number;
  indicator: 'normal' | 'watch' | 'alert';
}

export interface CommunityDashboardResponse {
  station: {
    station_name: string;
    governorate: string;
    is_simulated: boolean;
    simulation_notice: string;
  };
  metrics: {
    total_complaints: number;
    open_complaints: number;
    active_incidents: number;
    high_priority_incidents: number;
    pending_lab_tests: number;
    resolved_incidents: number;
  };
  distribution_by_category: Record<string, number>;
  incident_status_summary: Record<string, number>;
  schematic_villages: SchematicVillage[];
}

export interface CommunityComplaintRecord {
  id: number;
  complaint_ref: string;
  village_code: string;
  village_label: string;
  category: string;
  description: string;
  affected_households: number | null;
  observed_at: string;
  suggested_priority: string;
  priority_reason: string;
  status: string;
  incident_id: number | null;
  is_simulated: boolean;
  created_at: string;
}

export interface SimilarComplaintCandidate {
  id: number;
  complaint_ref: string;
  village_code: string;
  category: string;
  observed_at: string;
  affected_households: number | null;
  description: string;
  match_reason: string;
}

export interface CreateComplaintResponse {
  complaint: CommunityComplaintRecord;
  similar_complaints: SimilarComplaintCandidate[];
  grouping_requires_human_confirmation: boolean;
  simulation_notice: string;
}

export interface IncidentLabTestRecord {
  id: number;
  incident_id: number;
  test_name: string;
  test_scope: string;
  reason: string;
  sampling_point: string;
  priority: string;
  scheduled_for: string | null;
  status: string;
  result_value: string | null;
  result_unit: string | null;
  test_method: string | null;
  engineer_decision: string;
  decision_reason: string | null;
  responsible_person: string | null;
  is_simulated: boolean;
  updated_at: string;
  incident_ref?: string;
  village_label?: string;
}

export interface IncidentTimelineRecord {
  id: number;
  event_type: string;
  description: string;
  detail_note: string | null;
  occurred_at: string;
}

export interface CommunityIncidentDetail {
  id: number;
  incident_ref: string;
  station_name: string;
  village_code: string;
  village_label: string;
  title: string;
  priority: string;
  priority_reason: string;
  status: string;
  linked_assessment_ref: string | null;
  linked_simulation_scenario: string | null;
  linked_forecast_ref: string | null;
  engineering_notes: string | null;
  engineer_approval: string | null;
  is_simulated: boolean;
  created_at: string;
  updated_at: string;
  complaints: CommunityComplaintRecord[];
  lab_tests: IncidentLabTestRecord[];
  timeline: IncidentTimelineRecord[];
  ds001_disclaimer: string;
}

export async function getCommunityDashboard(): Promise<CommunityDashboardResponse> {
  const res = await fetch('/api/v1/community/dashboard');
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json() as Promise<CommunityDashboardResponse>;
}

export async function submitCommunityComplaint(payload: {
  village_code: string;
  category: string;
  description: string;
  affected_households?: number;
  observed_at?: string;
}): Promise<CreateComplaintResponse> {
  const res = await fetch('/api/v1/community/complaints', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: `HTTP ${res.status}` }));
    throw new Error(typeof err.detail === 'string' ? err.detail : `HTTP ${res.status}`);
  }
  return res.json() as Promise<CreateComplaintResponse>;
}

export async function listCommunityComplaints(openOnly = false): Promise<CommunityComplaintRecord[]> {
  const res = await fetch(`/api/v1/community/complaints?open_only=${openOnly ? 'true' : 'false'}`);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json() as Promise<CommunityComplaintRecord[]>;
}

export async function createConfirmedIncident(payload: {
  complaint_ids: number[];
  title?: string;
  reviewer_note?: string;
}): Promise<CommunityIncidentDetail> {
  const res = await fetch('/api/v1/community/incidents', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: `HTTP ${res.status}` }));
    throw new Error(typeof err.detail === 'string' ? err.detail : `HTTP ${res.status}`);
  }
  return res.json() as Promise<CommunityIncidentDetail>;
}

export async function listCommunityIncidents(): Promise<CommunityIncidentDetail[]> {
  const res = await fetch('/api/v1/community/incidents');
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json() as Promise<CommunityIncidentDetail[]>;
}

export async function updateIncidentStatus(
  incidentId: number,
  payload: { status: string; note?: string; engineer_approval?: string },
): Promise<CommunityIncidentDetail> {
  const res = await fetch(`/api/v1/community/incidents/${incidentId}/status`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: `HTTP ${res.status}` }));
    throw new Error(typeof err.detail === 'string' ? err.detail : `HTTP ${res.status}`);
  }
  return res.json() as Promise<CommunityIncidentDetail>;
}

export async function updateIncidentLinks(
  incidentId: number,
  payload: {
    linked_assessment_ref?: string;
    linked_simulation_scenario?: string;
    linked_forecast_ref?: string;
    engineering_notes?: string;
  },
): Promise<CommunityIncidentDetail> {
  const res = await fetch(`/api/v1/community/incidents/${incidentId}/links`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: `HTTP ${res.status}` }));
    throw new Error(typeof err.detail === 'string' ? err.detail : `HTTP ${res.status}`);
  }
  return res.json() as Promise<CommunityIncidentDetail>;
}

export async function getLabSchedule(): Promise<IncidentLabTestRecord[]> {
  const res = await fetch('/api/v1/community/lab-schedule');
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json() as Promise<IncidentLabTestRecord[]>;
}

export async function updateLabTest(
  testId: number,
  payload: {
    status?: string;
    scheduled_for?: string;
    result_value?: string;
    result_unit?: string;
    test_method?: string;
    engineer_decision?: string;
    decision_reason?: string;
    responsible_person?: string;
  },
): Promise<IncidentLabTestRecord> {
  const res = await fetch(`/api/v1/community/lab-tests/${testId}`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: `HTTP ${res.status}` }));
    throw new Error(typeof err.detail === 'string' ? err.detail : `HTTP ${res.status}`);
  }
  return res.json() as Promise<IncidentLabTestRecord>;
}

export interface ChemicalDosingBreakdown {
  coagulant: { name: string; dose_mg_l: number; kg_day: number; cost_egp_day: number };
  polymer: { name: string; dose_mg_l: number; kg_day: number; cost_egp_day: number };
  ph_adjuster: { name: string; dose_mg_l: number; kg_day: number; cost_egp_day: number };
  chlorination: {
    name: string;
    pre_dose_mg_l: number;
    post_dose_mg_l: number;
    total_dose_mg_l: number;
    free_residual_mg_l: number;
    kg_day: number;
    cost_egp_day: number;
  };
}

export interface CostBreakdown {
  currency: string;
  chemicals_egp_day: number;
  sludge_egp_day: number;
  power_egp_day: number;
  total_opex_egp_day: number;
  total_opex_egp_month: number;
  cost_per_m3_egp: number;
}

export interface OptimizeSimulationResponse {
  feasible: boolean;
  target_filtered_turbidity_ntu: number;
  optimal_scenario: SimulationAlternativeResult & {
    chemical_dosing?: ChemicalDosingBreakdown;
    cost_breakdown?: CostBreakdown;
  };
  generated_at: string;
}

export async function optimizeSimulationOperation(payload: {
  inflow_m3_day: number;
  raw_turbidity_ntu: number;
  temperature_c: number;
  ph: number;
  target_filtered_turbidity_ntu?: number;
}): Promise<OptimizeSimulationResponse> {
  const res = await fetch('/api/v1/simulation/optimize', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: `HTTP ${res.status}` }));
    throw new Error(typeof err.detail === 'string' ? err.detail : `HTTP ${res.status}`);
  }
  return res.json() as Promise<OptimizeSimulationResponse>;
}
