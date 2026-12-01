import { z } from "zod";
import {
  ActionMatrixSchema,
  AssumptionsSchema,
  DdrWellSchema,
  EventsSchema,
  FeaturesCatalogSchema,
  ManifestSchema,
  ProfileSchema,
  ReplaySchema,
  RunDetailSchema,
  RunsSchema,
  SensitivitySchema,
} from "./schemas";

export async function loadJson<T>(url: string, schema: z.ZodType<T>): Promise<T> {
  const response = await fetch(url);
  if (!response.ok) {
    throw new Error(`Artefak tidak tersedia: ${url} (HTTP ${response.status})`);
  }
  const value: unknown = await response.json();
  return schema.parse(value);
}

export const api = {
  manifest: () => loadJson("/data/manifest.json", ManifestSchema),
  profile: () => loadJson("/data/profile.json", ProfileSchema),
  events: () => loadJson("/data/events/events.json", EventsSchema),
  validationSample: () => loadJson("/data/events/validation_sample.json", EventsSchema.partial().extend({ events: EventsSchema.shape.events, n_events: z.number() })),
  runsIndex: () => loadJson("/data/runs/index.json", RunsSchema),
  runDetail: (runId: string) => loadJson(`/data/runs/${encodeURIComponent(runId)}.json`, RunDetailSchema),
  sensitivity: () => loadJson("/data/runs/sensitivity.json", SensitivitySchema),
  replay: (wellId: string) => loadJson(`/data/replay/${encodeURIComponent(wellId)}.json`, ReplaySchema),
  ddrWell: (wellId: string) => loadJson(`/data/ddr/${encodeURIComponent(wellId)}.json`, DdrWellSchema),
  assumptions: () => loadJson("/data/catalog/assumptions.json", AssumptionsSchema),
  actionMatrix: () => loadJson("/data/catalog/action_matrix.json", ActionMatrixSchema),
  featuresCatalog: () => loadJson("/data/catalog/features.json", FeaturesCatalogSchema),
};
