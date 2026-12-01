from __future__ import annotations

import numpy as np
import pandas as pd

from guardrepa.ddr.wells import normalize_physical_well
from guardrepa.evaluation.metrics import bootstrap_pr_auc_ci, compute_alarm_analysis
from guardrepa.features.build import build_causal_well_features
from guardrepa.labeling.events import _merge_adjacent_events
from guardrepa.modeling.train import _fit_predict_fold


def test_physical_well_normalization():
    assert normalize_physical_well("NO 15/9-F-1 C") == "15-9-F-1C"
    assert normalize_physical_well("Norway-Statoil-NO-15-9-F-1-C") == "15-9-F-1C"
    assert normalize_physical_well("Norway-StatoilHydro-15-9-F-15A") == "15-9-F-15A"
    assert normalize_physical_well("NO 15/9-F-15 A") == "15-9-F-15A"
    assert normalize_physical_well("NA-NA-15-9-F-5") == "15-9-F-5"


def test_no_lookahead_features():
    """Altering sensor readings or DDR events strictly in the future (> t) must not change features at <= t."""
    idx = pd.date_range("2020-01-01T00:00:00Z", periods=240, freq="1min")
    base_sensor = pd.DataFrame({
        "well": "15-9-F-5",
        "timestamp": idx,
        "hookload": np.linspace(100000, 120000, len(idx)),
        "wob": np.full(len(idx), 50000.0),
        "rpm": np.full(len(idx), 2.0),
        "torque": np.full(len(idx), 12000.0),
        "spp": np.full(len(idx), 2.0e7),
        "flow_in": np.full(len(idx), 0.04),
        "rop": np.full(len(idx), 0.01),
        "pit_vol": np.full(len(idx), 80.0),
        "gas": np.full(len(idx), 0.5),
    })

    # Perturb strictly after 02:00 (index >= 120)
    fut_sensor = base_sensor.copy()
    fut_sensor.loc[121:, "hookload"] = 9999999.0
    fut_sensor.loc[121:, "spp"] = 99999999.0

    ddr_base = pd.DataFrame([{
        "phys_well": "15-9-F-5",
        "end": "2020-01-01T01:00:00Z",
        "activity": "Drilling ahead normally",
    }])
    ddr_future = pd.concat([
        ddr_base,
        pd.DataFrame([{
            "phys_well": "15-9-F-5",
            "end": "2020-01-01T03:00:00Z",
            "activity": "Severe stuck pipe future event",
        }]),
    ], ignore_index=True)

    events_empty = pd.DataFrame(columns=["well", "start", "end"])

    f1 = build_causal_well_features(base_sensor, ddr_base, events_empty, "15-9-F-5", step_minutes=30)
    f2 = build_causal_well_features(fut_sensor, ddr_future, events_empty, "15-9-F-5", step_minutes=30)

    cutoff = pd.Timestamp("2020-01-01T02:00:00Z")
    f1_pre = f1[f1["timestamp"] <= cutoff].reset_index(drop=True)
    f2_pre = f2[f2["timestamp"] <= cutoff].reset_index(drop=True)

    num_cols = [c for c in f1_pre.columns if c not in {"well", "timestamp", "recent_ddr_text"}]
    np.testing.assert_allclose(f1_pre[num_cols].to_numpy(), f2_pre[num_cols].to_numpy(), rtol=1e-6, atol=1e-6)
    assert f1_pre["recent_ddr_text"].tolist() == f2_pre["recent_ddr_text"].tolist()


def test_fit_only_on_train_hygiene():
    """Modifying test-fold feature scale must not alter predictions on an identical held-out sample when train is fixed."""
    rng = np.random.default_rng(42)
    n = 120
    df = pd.DataFrame({
        "well": ["W1"] * 80 + ["W2"] * 40,
        "timestamp": pd.date_range("2020-01-01", periods=n, freq="30min", tz="UTC"),
        "hookload_30_mean": rng.normal(500000, 20000, n),
        "spp_30_mean": rng.normal(2e7, 1e6, n),
        "recent_ddr_text": ["drilling"] * n,
    })
    y = rng.integers(0, 2, size=n)
    y[:5] = 1
    y[80:85] = 1

    tr_idx = np.arange(80)
    te_idx = np.arange(80, 120)

    # Corrupt one row in test fold (index 119); prediction on index 80 must be invariant!
    df_corrupt = df.copy()
    df_corrupt.loc[119, "hookload_30_mean"] = 1e9

    _, cal_a = _fit_predict_fold(df, y, tr_idx, te_idx, ["hookload_30_mean", "spp_30_mean"], "LR_sensor", seed=2026)
    _, cal_b = _fit_predict_fold(df_corrupt, y, tr_idx, te_idx, ["hookload_30_mean", "spp_30_mean"], "LR_sensor", seed=2026)

    assert np.isclose(cal_a[0], cal_b[0], atol=1e-9)


def test_merge_adjacent_events_gap_1h():
    df = pd.DataFrame([
        {
            "well": "15-9-F-5",
            "raw_well": "NO 15/9-F-5",
            "start": "2020-01-01T00:00:00Z",
            "end": "2020-01-01T01:00:00Z",
            "start_dt": pd.Timestamp("2020-01-01T00:00:00Z"),
            "end_dt": pd.Timestamp("2020-01-01T01:00:00Z"),
            "source_activity_id": "r1:0",
            "evidence_text": "Repair pump",
            "category": "interruption -- repair",
            "is_l1": True,
            "is_l2": True,
        },
        {
            "well": "15-9-F-5",
            "raw_well": "NO 15/9-F-5",
            "start": "2020-01-01T01:45:00Z",
            "end": "2020-01-01T02:30:00Z",
            "start_dt": pd.Timestamp("2020-01-01T01:45:00Z"),
            "end_dt": pd.Timestamp("2020-01-01T02:30:00Z"),
            "source_activity_id": "r1:1",
            "evidence_text": "Continue repair",
            "category": "interruption -- repair",
            "is_l1": True,
            "is_l2": True,
        },
        {
            "well": "15-9-F-5",
            "raw_well": "NO 15/9-F-5",
            "start": "2020-01-01T05:00:00Z",
            "end": "2020-01-01T06:00:00Z",
            "start_dt": pd.Timestamp("2020-01-01T05:00:00Z"),
            "end_dt": pd.Timestamp("2020-01-01T06:00:00Z"),
            "source_activity_id": "r1:2",
            "evidence_text": "Wait tools",
            "category": "interruption -- wait",
            "is_l1": True,
            "is_l2": True,
        },
    ])
    merged = _merge_adjacent_events(df, merge_gap_hours=1.0)
    assert len(merged) == 2
    assert merged.iloc[0]["duration_h"] == 2.5


def test_bootstrap_and_circular_shift():
    rng = np.random.default_rng(7)
    y = (rng.random(200) < 0.2).astype(int)
    p = np.clip(y * 0.6 + rng.random(200) * 0.4, 0.0, 1.0)
    lo, hi = bootstrap_pr_auc_ci(y, p, n_boot=100, seed=2026)
    assert 0.0 <= lo <= hi <= 1.0
    alarm_res = compute_alarm_analysis(y, p, step_minutes=30, n_shifts=50, seed=2026)
    assert alarm_res["status"] == "MODEL"
    assert len(alarm_res["rows"]) == 9
