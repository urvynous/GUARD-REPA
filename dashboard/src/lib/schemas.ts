import { z } from "zod";

export const EvidenceEnum = z.enum([
  "ACTUAL",
  "DERIVED",
  "MODEL",
  "ESTIMATE",
  "ILLUSTRATIVE",
  "UNAVAILABLE",
]);
export type Evidence = z.infer<typeof EvidenceEnum>;

export const ManifestSchema = z.object({
  schema_version: z.string(),
  fixture: z.boolean(),
  generated_by: z.string().optional(),
  pipeline_version: z.string().optional(),
  n_wells: z.number(),
  n_normalized_wells: z.number().optional(),
  n_points: z.number().optional(),
  n_events: z.number(),
  n_evaluable_events: z.number().optional(),
  n_ddr_wells: z.number().optional(),
  n_ddr_reports: z.number().optional(),
  n_ddr_reports_with_activities: z.number().optional(),
  evidence_badge: EvidenceEnum.optional(),
});

export const WellEntrySchema = z.object({
  id: z.string(),
  name: z.string().nullish(),
  stores: z.array(z.string()).optional(),
  raw_ids: z.array(z.string()).optional(),
  folder: z.string().nullish(),
  wellbores: z.array(z.string()).optional(),
  catalog_rows: z.number().optional(),
  available_channels: z.array(z.string()).optional(),
});

export const CoverageWellMonthSchema = z.object({
  well: z.string(),
  month: z.string(),
  minutes: z.number(),
  hours: z.number(),
  stores: z.array(z.string()).optional(),
});

export const ProfileSchema = z.object({
  schema_version: z.string(),
  source: z.string().optional(),
  n_wells: z.number(),
  n_events: z.number(),
  n_l1_events: z.number().optional(),
  n_l2_events: z.number().optional(),
  n_evaluable_events: z.number().optional(),
  n_points: z.number(),
  n_wellbores: z.number().optional(),
  n_normalized_sensor_wells: z.number().optional(),
  n_normalized_sensor_points: z.number().optional(),
  n_ddr_wells: z.number().optional(),
  n_ddr_phys_wells: z.number().optional(),
  n_ddr_reports: z.number().optional(),
  n_ddr_reports_with_activities: z.number().optional(),
  canonical_channels: z.array(z.string()).optional(),
  stores_found: z.array(z.string()).optional(),
  wells: z.array(WellEntrySchema),
  quality: z
    .object({
      V02_unit: z.string().optional(),
      V03_timestamps: z.string().optional(),
      V04_ddr_evidence: z.string().optional(),
      V05_resampling: z.string().optional(),
      V06_no_lookahead: z.string().optional(),
      V07_well_mapping: z.string().optional(),
      V08_split_hygiene: z.string().optional(),
      V09_row_accounting: z
        .object({
          rows_raw_total: z.number().optional(),
          rows_kept: z.number().optional(),
          rows_dropped: z.number().optional(),
          clipped_outliers: z.record(z.number()).optional(),
        })
        .optional(),
      wells_written: z.number().optional(),
      ddr_activity_rows: z.number().optional(),
      coverage_well_months: z.array(CoverageWellMonthSchema).optional(),
      missing_pct_by_well: z.record(z.record(z.number())).optional(),
    })
    .optional(),
});

export const EventItemSchema = z.object({
  event_id: z.string(),
  well: z.string(),
  raw_well: z.string().optional(),
  start: z.string().optional(),
  end: z.string().optional(),
  duration_h: z.number().optional(),
  category: z.string(),
  rule_l1: z.boolean().optional(),
  rule_l2: z.boolean().optional(),
  source_rule: z.string().optional(),
  source_activity_ids: z.array(z.string()).optional(),
  evidence_text: z.string(),
  merged_from: z.array(z.string()).optional(),
  evaluable: z.boolean().optional(),
  validation_status: z.string().optional(),
});

export const EventsSchema = z.object({
  schema_version: z.string().optional(),
  events: z.array(EventItemSchema),
  n_events: z.number(),
  n_l1_events: z.number().optional(),
  n_l2_events: z.number().optional(),
  n_evaluable: z.number().optional(),
  n_wells: z.number(),
  n_reports: z.number().optional(),
  n_reports_with_activities: z.number().optional(),
  evidence: EvidenceEnum.or(z.string()),
});

export const RunIndexItemSchema = z.object({
  run_id: z.string(),
  config: z.string(),
  split: z.string(),
  horizon: z.number(),
  seed: z.number(),
  pr_auc: z.number().optional(),
  roc_auc: z.number().optional(),
  ci95: z.tuple([z.number(), z.number()]).optional(),
  prevalence: z.number().optional(),
  n_wells: z.number().optional(),
  n_events: z.number().optional(),
  n_points: z.number().optional(),
  bss: z.number().nullish(),
  ece_10: z.number().nullish(),
});

export const RunsSchema = z.object({
  schema_version: z.string().optional(),
  runs: z.array(RunIndexItemSchema),
  n_runs: z.number(),
});

export const CalibrationCurvePointSchema = z.object({
  bin_mid: z.number(),
  mean_pred: z.number(),
  frac_pos: z.number(),
  count: z.number(),
});

export const AlarmBudgetRowSchema = z.object({
  budget_pct: z.number(),
  threshold: z.number(),
  n_alarms: z.number(),
  tp: z.number(),
  fp: z.number(),
  capture_rate: z.number(),
  fa_per_hr: z.number(),
  null_mean_capture: z.number(),
  null_p95_capture: z.number(),
  null_distribution: z.array(z.number()),
  p_value: z.number(),
});

export const RunDetailSchema = z.object({
  schema_version: z.string(),
  run_id: z.string(),
  config: z.string(),
  split: z.string(),
  horizon: z.number(),
  label_rule: z.string().optional(),
  seed: z.number(),
  metrics: z.object({
    evidence: EvidenceEnum.or(z.string()),
    n_wells: z.number(),
    n_events: z.number(),
    n_points: z.number(),
    n_positive: z.number().optional(),
    prevalence: z.number(),
    pr_auc: z.number(),
    roc_auc: z.number(),
    ci95: z.tuple([z.number(), z.number()]),
    lift: z.number(),
    pr_curve: z.array(z.object({ recall: z.number(), precision: z.number() })).optional(),
  }),
  per_well: z.array(
    z.object({
      well: z.string(),
      n_points: z.number(),
      n_pos: z.number(),
      prevalence: z.number(),
      pr_auc: z.number(),
      roc_auc: z.number(),
      ci95: z.tuple([z.number(), z.number()]),
    })
  ),
  calibration: z.object({
    status: z.string(),
    prevalence: z.number().optional(),
    ece: z.record(z.number().nullable()),
    brier: z.number().nullable(),
    brier_raw: z.number().nullable().optional(),
    brier_climatology: z.number().nullable().optional(),
    bss: z.number().nullable(),
    pre_curve: z.array(CalibrationCurvePointSchema).optional(),
    post_curve: z.array(CalibrationCurvePointSchema).optional(),
  }),
  alarms: z.object({
    budgets: z.array(z.number()),
    n_shifts: z.number().optional(),
    total_hours: z.number().optional(),
    rows: z.array(AlarmBudgetRowSchema),
    status: z.string(),
  }),
});

export const SensitivitySchema = z.object({
  schema_version: z.string().optional(),
  rows: z.array(
    z.object({
      label_rule: z.string(),
      horizon_min: z.number(),
      window_min: z.number(),
      n_events: z.number(),
      n_positive_points: z.number(),
      prevalence: z.number(),
      pr_auc_lowo: z.number(),
      delta_over_prev: z.number(),
    })
  ),
});

export const ReplaySchema = z.object({
  schema_version: z.string(),
  well: z.string(),
  evidence: EvidenceEnum.or(z.string()),
  n_points: z.number().optional(),
  n_events: z.number().optional(),
  alarm_threshold: z.number(),
  channels: z.array(z.object({ id: z.string(), label: z.string(), unit: z.string() })),
  points: z.array(z.record(z.union([z.string(), z.number(), z.null()]))),
  events: z.array(
    z.object({
      event_id: z.string(),
      start: z.string(),
      end: z.string(),
      category: z.string(),
      duration_h: z.number(),
      evidence_text: z.string(),
    })
  ),
});

export const DdrWellSchema = z.object({
  schema_version: z.string().optional(),
  well: z.string(),
  n_activities: z.number().optional(),
  activities: z.array(z.record(z.unknown())),
  evidence: z.string(),
});

export const AssumptionsSchema = z.object({
  schema_version: z.string().optional(),
  source: z.string(),
  access_date: z.string(),
  verification_status: z.string(),
  kg_co2_per_l: z.number(),
  diesel_idle_lph: z.number(),
  diesel_work_lph: z.number(),
  rig_usd_per_day: z.number(),
  exchange_rp_per_usd: z.number(),
  industrial_solar_rp_per_l: z.number(),
});

export const ActionMatrixSchema = z.object({
  schema_version: z.string().optional(),
  status: z.string(),
  actions: z.array(
    z.object({
      risk_band: z.string(),
      operational_posture: z.string(),
      draft_action: z.string(),
      validation: z.string(),
    })
  ),
});

export const FeaturesCatalogSchema = z.object({
  schema_version: z.string().optional(),
  features: z.array(
    z.object({
      id: z.string(),
      group: z.string().optional(),
      availability: z.string(),
      leakage_risk: z.string(),
      desc: z.string().optional(),
    })
  ),
});
