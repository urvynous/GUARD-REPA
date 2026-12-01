from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd

from guardrepa.features.build import build_causal_well_features


def _label_decision_points_for_horizon(
    dp_times_ns: np.ndarray,
    ev_starts_ns: np.ndarray,
    ev_ends_ns: np.ndarray,
    horizon_minutes: int,
) -> tuple[np.ndarray, np.ndarray]:
    """
    For each decision point t:
    - y = 1 if an event starts in (t, t + horizon]
    - in_event = True if t is currently inside [ev_start, ev_end] (excluded from prediction points)
    Vectorized via NumPy searchsorted.
    """
    n = len(dp_times_ns)
    if len(ev_starts_ns) == 0:
        return np.zeros(n, dtype=np.int8), np.zeros(n, dtype=bool)

    horizon_ns = np.timedelta64(horizon_minutes, "m")
    # Check if t falls inside an active event: find last event starting <= t
    idx_le = np.searchsorted(ev_starts_ns, dp_times_ns, side="right") - 1
    in_event = np.zeros(n, dtype=bool)
    valid_le = idx_le >= 0
    in_event[valid_le] = dp_times_ns[valid_le] <= ev_ends_ns[idx_le[valid_le]]

    # Check if any event starts strictly after t and <= t + horizon
    next_idx = np.searchsorted(ev_starts_ns, dp_times_ns, side="right")
    has_next = next_idx < len(ev_starts_ns)
    y = np.zeros(n, dtype=np.int8)
    y[has_next] = (
        ev_starts_ns[next_idx[has_next]] <= (dp_times_ns[has_next] + horizon_ns)
    ).astype(np.int8)
    return y, in_event


def generate_decision_points(root: Path, step_minutes: int = 30) -> dict[str, object]:
    """Build causal feature matrix and multi-horizon NPT labels across all normalized sensor wells."""
    sensor_dir = root / "data" / "interim" / "sensor_1min"
    ddr_path = root / "data" / "interim" / "ddr_activities.parquet"
    events_path = root / "data" / "processed" / "events.parquet"
    out_dir = root / "data" / "processed" / "decision_points"
    out_dir.mkdir(parents=True, exist_ok=True)

    ddr_df = pd.read_parquet(ddr_path) if ddr_path.exists() else pd.DataFrame()
    events_df = pd.read_parquet(events_path) if events_path.exists() else pd.DataFrame()

    frames: list[pd.DataFrame] = []
    horizons = (5, 15, 30, 60, 180, 360)

    for pq_path in sorted(sensor_dir.glob("*.parquet")):
        well_id = pq_path.stem
        sensor_df = pd.read_parquet(pq_path)
        dp = build_causal_well_features(
            sensor_df=sensor_df,
            ddr_df=ddr_df,
            events_df=events_df,
            well_id=well_id,
            step_minutes=step_minutes,
        )
        if dp.empty:
            continue

        t_ns = dp["timestamp"].values.astype("datetime64[ns]")
        wev = events_df[events_df["well"] == well_id].copy() if not events_df.empty else pd.DataFrame()
        if not wev.empty:
            wev["start_dt"] = pd.to_datetime(wev["start"], utc=True, errors="coerce")
            wev["end_dt"] = pd.to_datetime(wev["end"], utc=True, errors="coerce")
            wev = wev.dropna(subset=["start_dt", "end_dt"]).sort_values("start_dt")

        for rule_col, prefix in (("rule_l1", "l1"), ("rule_l2", "l2")):
            if not wev.empty and rule_col in wev.columns:
                sub = wev[wev[rule_col].astype(bool)]
                s_ns = sub["start_dt"].values.astype("datetime64[ns]")
                e_ns = sub["end_dt"].values.astype("datetime64[ns]")
            else:
                s_ns = np.array([], dtype="datetime64[ns]")
                e_ns = np.array([], dtype="datetime64[ns]")

            for h in horizons:
                y, in_ev = _label_decision_points_for_horizon(t_ns, s_ns, e_ns, h)
                dp[f"y_{prefix}_{h}"] = y
                if h == 360 and prefix == "l2":
                    dp["in_active_event"] = in_ev

        # Keep evaluable mask (well has DDR activity overlap)
        dp["evaluable"] = bool(not wev.empty)
        frames.append(dp)

    if frames:
        all_dp = pd.concat(frames, ignore_index=True, sort=False)
        if "in_active_event" in all_dp.columns:
            all_dp = all_dp[~all_dp["in_active_event"]].drop(columns=["in_active_event"]).reset_index(drop=True)
    else:
        all_dp = pd.DataFrame()

    out_path = out_dir / f"decision_points_{step_minutes}m.parquet"
    all_dp.to_parquet(out_path, index=False)

    return {
        "n_decision_points": int(len(all_dp)),
        "n_wells": int(all_dp["well"].nunique()) if len(all_dp) else 0,
        "pos_l1_360": int(all_dp["y_l1_360"].sum()) if len(all_dp) and "y_l1_360" in all_dp.columns else 0,
        "pos_l2_360": int(all_dp["y_l2_360"].sum()) if len(all_dp) and "y_l2_360" in all_dp.columns else 0,
        "output": str(out_path),
    }
