import { describe, expect, it } from "vitest";
import { readdirSync, readFileSync } from "node:fs";
import { resolve } from "node:path";
import { ManifestSchema, ProfileSchema, ReplaySchema, RunDetailSchema } from "./schemas";
import { verdict } from "./verdict";
import { defaultEmissionKgPerLiter, hypotheticalCost } from "./scenario";

describe("artifact schemas", () => {
  it("accepts a valid manifest", () => {
    expect(ManifestSchema.parse({ schema_version: "1.0", fixture: false, n_wells: 15, n_events: 989 })).toMatchObject({
      schema_version: "1.0",
      fixture: false,
      n_wells: 15,
      n_events: 989,
    });
  });

  it("accepts profile", () => {
    expect(
      ProfileSchema.parse({ schema_version: "1.0", n_wells: 15, n_events: 989, n_points: 1000, wells: [] }).n_wells,
    ).toBe(15);
  });

  it("accepts replay payload with 6 channels", () => {
    const parsed = ReplaySchema.parse({
      schema_version: "1.0",
      well: "15-9-F-5",
      evidence: "MODEL",
      alarm_threshold: 0.25,
      channels: [{ id: "hookload", label: "Hookload", unit: "N" }],
      points: [{ t: "2008-01-01T00:00:00Z", risk: 0.12, hookload: 600000 }],
      events: [],
    });
    expect(parsed.well).toBe("15-9-F-5");
  });

  it("accepts run detail schema", () => {
    const parsed = RunDetailSchema.parse({
      schema_version: "1.0",
      run_id: "abc-lowo",
      config: "HGB_sensor_hist",
      split: "lowo",
      horizon: 360,
      seed: 2026,
      metrics: {
        evidence: "MODEL",
        n_wells: 15,
        n_events: 542,
        n_points: 45000,
        prevalence: 0.1,
        pr_auc: 0.14,
        roc_auc: 0.62,
        ci95: [0.11, 0.17],
        lift: 1.4,
      },
      per_well: [],
      calibration: { status: "MODEL", ece: { "10": 0.03 }, brier: 0.08, bss: 0.05 },
      alarms: { budgets: [10], rows: [], status: "MODEL" },
    });
    expect(parsed.run_id).toBe("abc-lowo");
  });
});

describe("verdict and scenario", () => {
  it("flags CI crossing prevalence as unreliable", () => {
    expect(verdict({ lowoIncludesPrevalence: true, ciLowo: [0.08, 0.18], prevalence: 0.12 })).toBe(
      "Tidak dapat dinyatakan andal",
    );
  });

  it("calculates IPCC 2006 emission factor and hypothetical cost", () => {
    expect(defaultEmissionKgPerLiter(74100, 43, 0.84)).toBeCloseTo(2.676, 2);
    expect(hypotheticalCost(24, 1, 94000, 18375)).toBe(94000 * 18375);
  });
});

describe("scientific claim safety", () => {
  it("keeps prohibited outcome language out of all UI source files", () => {
    const srcRoot = resolve(process.cwd(), "src");
    const collectTsx = (dir: string): string[] => {
      const entries = readdirSync(dir, { withFileTypes: true });
      return entries.flatMap(ent => {
        const full = resolve(dir, ent.name);
        if (ent.isDirectory()) return collectTsx(full);
        if (ent.name.endsWith(".tsx") && !ent.name.endsWith(".test.tsx")) return [full];
        return [];
      });
    };
    const combined = collectTsx(srcRoot)
      .map(file => readFileSync(file, "utf8"))
      .join("\n")
      .replace(/ILUSTRASI — bukan hasil, bukan penghematan/g, "");
    expect(combined).not.toMatch(/berhasil memprediksi|mengurangi emisi|penghematan/i);
  });
});
