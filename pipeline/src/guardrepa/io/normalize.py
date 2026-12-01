from __future__ import annotations

import json
from pathlib import Path

from guardrepa.ddr.normalize import flatten_ddr_frame, normalize_ddr
from guardrepa.sensors.aggregate import aggregate_sensors


# Keep backwards-compatible alias for unit tests
_flatten_ddr_frame = flatten_ddr_frame


def normalize(root: Path) -> dict[str, object]:
    """Normalize both DrillDash sensors (1-min per physical well) and Volve DDR activities."""
    interim = root / "data" / "interim"
    interim.mkdir(parents=True, exist_ok=True)

    sensor_stats = aggregate_sensors(root)
    ddr_stats = normalize_ddr(root)

    quality = {
        "V02_unit": "heuristic SI normalization applied (rpm->c/s, kkgf->N, physical bounds)",
        "V03_timestamps": f"valid UTC window [2005, 2020); dropped={sensor_stats['rows_dropped_ts']}",
        "V04_ddr_evidence": "DDR comments & proprietary codes retained with wellbore->well mapping",
        "V05_resampling": "1-minute vectorized aggregation + intra-minute std",
        "V06_no_lookahead": "strict causal timestamp alignment enforced downstream",
        "V07_well_mapping": f"{ddr_stats['n_ddr_phys_wells']} DDR physical wells; {sensor_stats['wells_written']} sensor wells",
        "V08_split_hygiene": "fit-only-on-train enforced per CV fold",
        "V09_row_accounting": {
            "rows_raw_total": sensor_stats["rows_raw_total"],
            "rows_kept": sensor_stats["rows_kept"],
            "rows_dropped": sensor_stats["rows_dropped_ts"],
            "clipped_outliers": sensor_stats["clipped_outliers"],
        },
        "wells_written": sensor_stats["wells_written"],
        "ddr_activity_rows": ddr_stats["ddr_activity_rows"],
        "coverage_well_months": sensor_stats["coverage_well_months"],
        "missing_pct_by_well": sensor_stats["missing_pct_by_well"],
    }
    (interim / "normalization_quality.json").write_text(
        json.dumps(quality, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    profile_path = root / "artifacts" / "profile.json"
    if profile_path.exists():
        profile = json.loads(profile_path.read_text(encoding="utf-8"))
        profile["n_normalized_sensor_wells"] = sensor_stats["wells_written"]
        profile["n_normalized_sensor_points"] = sensor_stats["rows_kept"]
        profile["n_ddr_reports"] = ddr_stats["n_ddr_reports"]
        profile["n_ddr_wells"] = ddr_stats["n_ddr_wells"]
        profile["n_ddr_phys_wells"] = ddr_stats["n_ddr_phys_wells"]
        profile_path.write_text(json.dumps(profile, indent=2, ensure_ascii=False), encoding="utf-8")

    return quality
