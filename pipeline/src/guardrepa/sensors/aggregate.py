from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from guardrepa.ddr.wells import normalize_physical_well


STORE_NAMES = ("slb-geoservices", "bakerhughes-1", "bakerhughes-2")

CANONICAL_CHANNELS = [
    "hole_depth",
    "bit_depth",
    "block_pos",
    "hookload",
    "wob",
    "rpm",
    "torque",
    "spp",
    "flow_in",
    "flow_out",
    "flow_out_pct",
    "rop",
    "mw_in",
    "mw_out",
    "pit_vol",
    "gain_loss",
    "gas",
    "spm",
    "choke_p",
    "mse",
    "bit_rpm",
    "temp_in",
    "temp_out",
    "ecd",
    "rig_code",
    "rig_state",
]

INTRA_STD_CHANNELS = ["hookload", "wob", "rpm", "torque", "spp", "rop"]

# Heuristic sanity bounds (SI units as standardized in DrillDash drilling.parquet)
SANITY_BOUNDS: dict[str, tuple[float, float]] = {
    "hole_depth": (0.0, 12000.0),
    "bit_depth": (0.0, 12000.0),
    "block_pos": (-5.0, 100.0),
    "hookload": (0.0, 1.5e7),
    "wob": (-2.0e6, 3.0e6),
    "rpm": (0.0, 100.0),  # c/s or rps; some logs in rpm up to 500
    "torque": (-1.0e5, 5.0e5),
    "spp": (-1.0e5, 1.0e8),
    "flow_in": (0.0, 1.0),
    "rop": (-0.1, 0.5),
    "pit_vol": (0.0, 2000.0),
    "gas": (0.0, 100.0),
}


def _standardize_heuristics(df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, int]]:
    """Apply vectorized heuristic unit checks & physical sanity clipping (V02-V03)."""
    clipped_counts: dict[str, int] = {}
    # Heuristic: if rpm median > 25, values are likely RPM instead of c/s -> convert to c/s (Hz)
    if "rpm" in df.columns:
        valid_rpm = df["rpm"].dropna()
        if len(valid_rpm) and float(valid_rpm.median()) > 25.0:
            df["rpm"] = df["rpm"] / 60.0
    # Heuristic: if hookload median in (10, 1000), likely tonnes/kkgf -> N (* 9806.65)
    if "hookload" in df.columns:
        valid_hk = df["hookload"].dropna()
        if len(valid_hk) and 5.0 < float(valid_hk.median()) < 1000.0:
            df["hookload"] = df["hookload"] * 9806.65

    for col, (lo, hi) in SANITY_BOUNDS.items():
        if col not in df.columns:
            continue
        series = df[col]
        bad = (series < lo) | (series > hi)
        n_bad = int(bad.sum())
        if n_bad > 0:
            df.loc[bad, col] = np.nan
            clipped_counts[col] = n_bad
    return df, clipped_counts


def aggregate_sensors(root: Path) -> dict[str, object]:
    """Vectorized 1-minute aggregation of DrillDash drilling.parquet across SLB + Baker Hughes stores."""
    sensor_root = root / "data" / "raw" / "sensors"
    interim = root / "data" / "interim"
    sensor_out = interim / "sensor_1min"
    sensor_out.mkdir(parents=True, exist_ok=True)

    # Remove stale files so physical-well outputs match current run
    for old_pq in sensor_out.glob("*.parquet"):
        old_pq.unlink()

    # Map each physical well to its drilling.parquet files across all stores
    well_files: dict[str, list[tuple[str, Path]]] = {}
    for store_name in STORE_NAMES:
        store_dir = sensor_root / store_name
        catalog_path = store_dir / "catalog.json"
        if not catalog_path.exists():
            continue
        catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
        for well in catalog.get("wells", []):
            raw_id = str(well.get("id", ""))
            phys_id = normalize_physical_well(well.get("info", {}).get("name") or raw_id)
            well_dir = store_dir / raw_id
            if not well_dir.exists():
                continue
            for dp in sorted(well_dir.rglob("drilling.parquet")):
                well_files.setdefault(phys_id, []).append((store_name, dp))

    rows_kept = 0
    rows_raw_total = 0
    rows_dropped_ts = 0
    wells_written = 0
    coverage_rows: list[dict[str, object]] = []
    missing_summary: dict[str, dict[str, float]] = {}
    clipped_totals: dict[str, int] = {}

    for phys_id, entries in sorted(well_files.items()):
        parts: list[pd.DataFrame] = []
        stores_used: set[str] = set()
        for store_name, pq_path in entries:
            try:
                df = pd.read_parquet(pq_path)
            except Exception:
                continue
            if "t" not in df.columns or df.empty:
                continue
            rows_raw_total += len(df)
            stores_used.add(store_name)
            # Timestamp in DrillDash drilling.parquet is epoch milliseconds
            ts_ns = pd.to_datetime(df["t"], unit="ms", errors="coerce", utc=True)
            valid_mask = ts_ns.notna() & (ts_ns >= pd.Timestamp("2005-01-01", tz="UTC")) & (ts_ns <= pd.Timestamp("2020-01-01", tz="UTC"))
            rows_dropped_ts += int((~valid_mask).sum())
            if not valid_mask.any():
                continue
            df = df.loc[valid_mask].copy()
            # Floor directly to 1-minute integer epoch (fast vectorized groupby!)
            df["ts_min"] = ts_ns.loc[valid_mask].dt.floor("1min")

            keep_cols = [c for c in CANONICAL_CHANNELS if c in df.columns]
            for c in keep_cols:
                df[c] = pd.to_numeric(df[c], errors="coerce").astype("float32")
            df, clipped = _standardize_heuristics(df)
            for k, v in clipped.items():
                clipped_totals[k] = clipped_totals.get(k, 0) + v

            agg_dict: dict[str, tuple[str, str]] = {c: (c, "mean") for c in keep_cols}
            for c in INTRA_STD_CHANNELS:
                if c in keep_cols:
                    agg_dict[f"{c}_intra_std"] = (c, "std")

            grouped = df.groupby("ts_min", sort=False).agg(**agg_dict).reset_index()
            parts.append(grouped)

        if not parts:
            continue

        combined = pd.concat(parts, ignore_index=True, sort=False)
        # If multiple wellbores/stores overlap on the same minute, average across them
        num_cols = [c for c in combined.columns if c != "ts_min"]
        one_min = (
            combined.groupby("ts_min", sort=True)[num_cols]
            .mean()
            .reset_index()
            .rename(columns={"ts_min": "timestamp"})
        )
        # Ensure all canonical columns exist
        for c in CANONICAL_CHANNELS:
            if c not in one_min.columns:
                one_min[c] = np.nan
        for c in INTRA_STD_CHANNELS:
            std_col = f"{c}_intra_std"
            if std_col not in one_min.columns:
                one_min[std_col] = np.nan
        one_min.insert(0, "well", phys_id)

        out_path = sensor_out / f"{phys_id}.parquet"
        one_min.to_parquet(out_path, index=False)
        rows_kept += len(one_min)
        wells_written += 1

        # Monthly coverage
        months = one_min["timestamp"].dt.strftime("%Y-%m")
        for month_str, grp in one_min.groupby(months):
            coverage_rows.append(
                {
                    "well": phys_id,
                    "month": str(month_str),
                    "minutes": int(len(grp)),
                    "hours": round(len(grp) / 60.0, 2),
                    "stores": sorted(stores_used),
                }
            )

        # Missingness rate for core channels
        core_ch = ["hole_depth", "bit_depth", "hookload", "wob", "rpm", "torque", "spp", "flow_in", "rop", "pit_vol", "gas"]
        missing_summary[phys_id] = {
            ch: round(float(one_min[ch].isna().mean() * 100.0), 2) if ch in one_min.columns else 100.0
            for ch in core_ch
        }

    return {
        "wells_written": wells_written,
        "rows_raw_total": rows_raw_total,
        "rows_kept": rows_kept,
        "rows_dropped_ts": rows_dropped_ts,
        "clipped_outliers": clipped_totals,
        "coverage_well_months": coverage_rows,
        "missing_pct_by_well": missing_summary,
    }
