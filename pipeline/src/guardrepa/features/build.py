from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd


CORE_SENSOR_COLS = ["hookload", "wob", "rpm", "torque", "spp", "flow_in", "rop", "pit_vol", "gas"]
WINDOWS_MIN = (30, 60, 180)


def build_causal_well_features(
    sensor_df: pd.DataFrame,
    ddr_df: pd.DataFrame,
    events_df: pd.DataFrame,
    well_id: str,
    step_minutes: int = 30,
    windows: tuple[int, ...] = WINDOWS_MIN,
) -> pd.DataFrame:
    """
    Build strictly causal (no-lookahead) features at time t using ONLY sensor data <= t
    and DDR reports/events whose end timestamp <= t.
    """
    if sensor_df.empty:
        return pd.DataFrame()

    df = sensor_df.copy()
    df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True)
    df = df.sort_values("timestamp").drop_duplicates(subset=["timestamp"]).reset_index(drop=True)

    # Create regular 1-minute grid over active span (capped per contiguous block or min/max)
    # Using native sorted index with time-based rolling preserves exact causality even across gaps!
    df = df.set_index("timestamp")

    feat_cols: dict[str, pd.Series] = {}
    avail_cols = [c for c in CORE_SENSOR_COLS if c in df.columns]

    for col in avail_cols:
        series = pd.to_numeric(df[col], errors="coerce")
        for w in windows:
            win_str = f"{w}min"
            rolled = series.rolling(win_str, min_periods=1)
            feat_cols[f"{col}_{w}_mean"] = rolled.mean().astype("float32")
            feat_cols[f"{col}_{w}_std"] = rolled.std(ddof=0).fillna(0.0).astype("float32")
        # Short trend: 30min mean - 180min mean (strictly backward-looking)
        feat_cols[f"{col}_trend_30_180"] = (
            feat_cols[f"{col}_30_mean"] - feat_cols[f"{col}_180_mean"]
        ).astype("float32")

    # Intra-minute variation features already computed during 1-min aggregation
    for col in ("hookload", "wob", "rpm", "torque", "spp", "rop"):
        std_col = f"{col}_intra_std"
        if std_col in df.columns:
            feat_cols[f"{col}_intra_60_mean"] = (
                pd.to_numeric(df[std_col], errors="coerce")
                .rolling("60min", min_periods=1)
                .mean()
                .fillna(0.0)
                .astype("float32")
            )

    # Sensor coverage ratio in last 60 minutes (mean across available core channels + count of active channels)
    if avail_cols:
        cov_series = [df[c].notna().astype("float32").rolling("60min", min_periods=1).sum() / 60.0 for c in avail_cols]
        cov_df = pd.concat(cov_series, axis=1)
        feat_cols["sensor_cov_60m"] = cov_df.max(axis=1).clip(0.0, 1.0).astype("float32")
        active_ch_count = (cov_df >= 0.30).sum(axis=1).astype("float32")
    else:
        coverage_col = "hole_depth"
        if coverage_col in df.columns:
            valid_flag = df[coverage_col].notna().astype("float32")
            feat_cols["sensor_cov_60m"] = (
                valid_flag.rolling("60min", min_periods=1).sum() / 60.0
            ).clip(0.0, 1.0).astype("float32")
        else:
            feat_cols["sensor_cov_60m"] = pd.Series(0.0, index=df.index, dtype="float32")
        active_ch_count = pd.Series(0.0, index=df.index, dtype="float32")

    # Rig state proportion (e.g., rotary/slide drilling vs static) in last 60m
    has_rig_state = "rig_state" in df.columns and df["rig_state"].notna().any()
    if "rig_state" in df.columns:
        rs = pd.to_numeric(df["rig_state"], errors="coerce")
        feat_cols["rig_drilling_frac_60m"] = (
            rs.isin([1, 2]).astype("float32").rolling("60min", min_periods=1).mean().fillna(0.0)
        )
        feat_cols["rig_static_frac_60m"] = (
            rs.isin([3, 8]).astype("float32").rolling("60min", min_periods=1).mean().fillna(0.0)
        )
    else:
        feat_cols["rig_drilling_frac_60m"] = pd.Series(0.0, index=df.index, dtype="float32")
        feat_cols["rig_static_frac_60m"] = pd.Series(0.0, index=df.index, dtype="float32")

    feat_df = pd.DataFrame(feat_cols, index=df.index)
    feat_df["_active_ch_60m"] = active_ch_count

    # Subsample at step_minutes decision points aligned to step boundaries
    step_mask = (feat_df.index.minute % step_minutes == 0)
    dp = feat_df.loc[step_mask].copy()
    if dp.empty:
        dp = feat_df.iloc[::max(1, step_minutes)].copy()
    dp = dp.reset_index().rename(columns={"timestamp": "timestamp"})
    dp.insert(0, "well", well_id)

    # Filter decision points: require sufficient sensor completeness (>=50% coverage, >=3 active channels when >=3 exist)
    # and normal drilling condition (rig_drilling_frac_60m > 0 when rig_state is populated)
    min_ch = min(3, len(avail_cols)) if avail_cols else 0
    keep_mask = (dp["sensor_cov_60m"] >= 0.50) & (dp["_active_ch_60m"] >= min_ch)
    if has_rig_state:
        keep_mask = keep_mask & (dp["rig_drilling_frac_60m"] > 0.0)
    dp = dp[keep_mask].drop(columns=["_active_ch_60m"]).reset_index(drop=True)
    if dp.empty:
        return dp

    # Attach strictly causal historical NPT & DDR text features (ONLY events/reports with end_dt <= t)
    t_vals = dp["timestamp"].values.astype("datetime64[ns]")
    n_dp = len(dp)

    npt_1d = np.zeros(n_dp, dtype=np.float32)
    npt_3d = np.zeros(n_dp, dtype=np.float32)
    npt_7d = np.zeros(n_dp, dtype=np.float32)
    hours_since_npt = np.full(n_dp, 168.0, dtype=np.float32)

    if not events_df.empty:
        wev = events_df[events_df["well"] == well_id].copy()
        if not wev.empty:
            end_dt = pd.to_datetime(wev["end"], utc=True, errors="coerce")
            if "report_end" in wev.columns:
                rep_dt = pd.to_datetime(wev["report_end"], utc=True, errors="coerce")
                avail_dt = rep_dt.where(rep_dt.notna() & (rep_dt >= end_dt), end_dt)
            else:
                avail_dt = end_dt
            wev_avail = avail_dt.dropna().sort_values()
            ev_ns = wev_avail.values.astype("datetime64[ns]")
            if len(ev_ns):
                # Vectorized searchsorted: index of last event whose DDR report ended <= t
                idx = np.searchsorted(ev_ns, t_vals, side="right")
                has_prev = idx > 0
                prev_ns = np.where(has_prev, ev_ns[np.maximum(0, idx - 1)], t_vals)
                diff_h = (t_vals - prev_ns).astype("timedelta64[m]").astype(np.float32) / 60.0
                hours_since_npt = np.where(has_prev, np.clip(diff_h, 0.0, 720.0), 720.0)

                for days, arr in ((1, npt_1d), (3, npt_3d), (7, npt_7d)):
                    cutoff = t_vals - np.timedelta64(days, "D")
                    idx_lo = np.searchsorted(ev_ns, cutoff, side="left")
                    arr[:] = (idx - idx_lo).astype(np.float32)

    dp["npt_history_1d"] = npt_1d
    dp["npt_history_3d"] = npt_3d
    dp["npt_history_7d"] = npt_7d
    dp["hours_since_last_npt"] = hours_since_npt

    # Causal DDR report age & text (only DDR activities whose daily report period has ended <= t)
    report_age_h = np.full(n_dp, 72.0, dtype=np.float32)
    recent_texts = [""] * n_dp
    if not ddr_df.empty:
        well_col = "phys_well" if "phys_well" in ddr_df.columns else "well"
        wddr = ddr_df[ddr_df[well_col] == well_id].copy()
        if not wddr.empty:
            wddr["end_dt"] = pd.to_datetime(wddr["end"], utc=True, errors="coerce")
            if "report_end" in wddr.columns:
                rep_dt = pd.to_datetime(wddr["report_end"], utc=True, errors="coerce")
                wddr["avail_dt"] = rep_dt.where(rep_dt.notna() & (rep_dt >= wddr["end_dt"]), wddr["end_dt"])
            elif "report_id" in wddr.columns:
                wddr["avail_dt"] = wddr.groupby("report_id")["end_dt"].transform("max")
            else:
                wddr["avail_dt"] = wddr["end_dt"]
            wddr = wddr.dropna(subset=["avail_dt"]).sort_values("avail_dt")
            if len(wddr):
                ddr_ns = wddr["avail_dt"].values.astype("datetime64[ns]")
                ddr_txt = wddr["activity"].fillna("").astype(str).tolist()
                idx = np.searchsorted(ddr_ns, t_vals, side="right")
                for i in range(n_dp):
                    k = int(idx[i])
                    if k > 0:
                        age = (t_vals[i] - ddr_ns[k - 1]).astype("timedelta64[m]") / np.timedelta64(1, "m")
                        report_age_h[i] = float(np.clip(float(age) / 60.0, 0.0, 720.0))
                        lo = max(0, k - 3)
                        recent_texts[i] = " ".join(ddr_txt[lo:k])[:600]

    dp["report_age_h"] = report_age_h
    dp["recent_ddr_text"] = recent_texts
    return dp
