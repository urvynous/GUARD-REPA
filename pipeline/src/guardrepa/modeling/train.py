from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.decomposition import TruncatedSVD
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.impute import SimpleImputer
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from guardrepa.evaluation.metrics import (
    bootstrap_pr_auc_ci,
    compute_alarm_analysis,
    compute_calibration_summary,
    safe_pr_auc,
    safe_roc_auc,
)


MODEL_CONFIGS = [
    "LR_sensor",
    "HGB_sensor",
    "HGB_sensor_hist",
    "HGB_sensor_hist_text",
]
SPLIT_TYPES = ["random10", "lowo", "purged_block", "forward_time"]

HIST_COLS = ["npt_history_1d", "npt_history_3d", "npt_history_7d", "hours_since_last_npt", "report_age_h"]


def _select_feature_columns(df: pd.DataFrame, config: str) -> list[str]:
    exclude = {"well", "timestamp", "recent_ddr_text", "evaluable"}
    numeric_cols = [
        c for c in df.columns
        if c not in exclude and not c.startswith("y_") and pd.api.types.is_numeric_dtype(df[c])
    ]
    if "hist" not in config:
        return [c for c in numeric_cols if c not in HIST_COLS]
    return numeric_cols


def _generate_folds(
    df: pd.DataFrame,
    y: np.ndarray,
    split: str,
    horizon_minutes: int = 360,
    seed: int = 2026,
) -> list[tuple[str, np.ndarray, np.ndarray]]:
    """Return list of (fold_label, train_idx, test_idx) per CV strategy."""
    n = len(df)
    idx_all = np.arange(n)
    folds: list[tuple[str, np.ndarray, np.ndarray]] = []

    if split == "random10":
        n_pos = int(y.sum())
        n_neg = int(n - n_pos)
        n_splits = min(10, n_pos, n_neg)
        if n_splits >= 2:
            skf = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=seed)
            for k, (tr, te) in enumerate(skf.split(idx_all, y)):
                folds.append((f"fold-{k}", tr, te))
    elif split == "lowo":
        wells = df["well"].astype(str).values
        for w in sorted(np.unique(wells)):
            te = np.where(wells == w)[0]
            tr = np.where(wells != w)[0]
            if len(te) >= 10 and len(tr) >= 20 and y[te].sum() > 0 and y[tr].sum() > 0:
                folds.append((w, tr, te))
    elif split == "purged_block":
        # Sort by timestamp, split into 5 contiguous time blocks with purge gap >= horizon
        order = np.argsort(df["timestamp"].values)
        n_blocks = 5
        block_size = max(1, n // n_blocks)
        purge_steps = max(2, horizon_minutes // 30)
        for b in range(n_blocks):
            lo = b * block_size
            hi = n if b == n_blocks - 1 else (b + 1) * block_size
            te = order[lo:hi]
            tr_left = order[: max(0, lo - purge_steps)]
            tr_right = order[min(n, hi + purge_steps) :]
            tr = np.concatenate([tr_left, tr_right])
            if len(te) >= 10 and len(tr) >= 20 and y[te].sum() > 0 and y[tr].sum() > 0:
                folds.append((f"block-{b}", tr, te))
    elif split == "forward_time":
        order = np.argsort(df["timestamp"].values)
        n_slices = 4
        step = max(1, n // (n_slices + 1))
        purge_steps = max(2, horizon_minutes // 30)
        for s in range(1, n_slices + 1):
            split_at = s * step
            tr = order[: max(0, split_at - purge_steps)]
            hi = n if s == n_slices else min(n, (s + 1) * step)
            te = order[split_at:hi]
            if len(te) >= 10 and len(tr) >= 20 and y[te].sum() > 0 and y[tr].sum() > 0:
                folds.append((f"forward-{s}", tr, te))

    return folds


def _fit_predict_fold(
    df: pd.DataFrame,
    y: np.ndarray,
    tr_idx: np.ndarray,
    te_idx: np.ndarray,
    num_cols: list[str],
    config: str,
    seed: int = 2026,
) -> tuple[np.ndarray, np.ndarray]:
    """
    Strictly fit Imputer, Scaler, TF-IDF+SVD, Classifier, and IsotonicCalibrator ONLY on train fold!
    Uses inner train/cal split (80/20 temporal/stratified within tr_idx) for isotonic calibration.
    """
    X_tr_num = df.iloc[tr_idx][num_cols].to_numpy(dtype=np.float32)
    X_te_num = df.iloc[te_idx][num_cols].to_numpy(dtype=np.float32)
    y_tr = y[tr_idx]

    imputer = SimpleImputer(strategy="median")
    X_tr_imp = imputer.fit_transform(X_tr_num)
    X_te_imp = imputer.transform(X_te_num)

    if "text" in config and "recent_ddr_text" in df.columns:
        tr_texts = df.iloc[tr_idx]["recent_ddr_text"].fillna("").astype(str).tolist()
        te_texts = df.iloc[te_idx]["recent_ddr_text"].fillna("").astype(str).tolist()
        non_empty = sum(1 for t in tr_texts if t.strip())
        if non_empty >= 10:
            tfidf = TfidfVectorizer(max_features=200, min_df=2, stop_words="english")
            try:
                M_tr = tfidf.fit_transform(tr_texts)
                M_te = tfidf.transform(te_texts)
                n_comp = min(8, max(1, M_tr.shape[1] - 1))
                if n_comp >= 1:
                    svd = TruncatedSVD(n_components=n_comp, random_state=seed)
                    T_tr = svd.fit_transform(M_tr)
                    T_te = svd.transform(M_te)
                    X_tr_imp = np.hstack([X_tr_imp, T_tr])
                    X_te_imp = np.hstack([X_te_imp, T_te])
            except ValueError:
                pass

    def _make_clf():
        if config.startswith("LR"):
            return Pipeline(
                [
                    ("scaler", StandardScaler()),
                    ("clf", LogisticRegression(max_iter=400, class_weight="balanced", C=0.5, random_state=seed)),
                ]
            )
        return HistGradientBoostingClassifier(
            max_iter=80,
            max_depth=4,
            learning_rate=0.06,
            min_samples_leaf=20,
            random_state=seed,
        )

    # Inner calibration split strictly within tr_idx (never touching te_idx!)
    n_tr = len(tr_idx)
    if n_tr >= 50 and y_tr.sum() >= 5:
        rng = np.random.default_rng(seed)
        perm = rng.permutation(n_tr)
        cut = int(0.8 * n_tr)
        fit_sub, cal_sub = perm[:cut], perm[cut:]
        if y_tr[fit_sub].sum() >= 2 and y_tr[cal_sub].sum() >= 1 and len(np.unique(y_tr[cal_sub])) >= 2:
            clf_inner = _make_clf()
            clf_inner.fit(X_tr_imp[fit_sub], y_tr[fit_sub])
            p_cal_fit = clf_inner.predict_proba(X_tr_imp[cal_sub])[:, 1]
            iso = IsotonicRegression(out_of_bounds="clip")
            iso.fit(p_cal_fit, y_tr[cal_sub])
        else:
            iso = None
    else:
        iso = None

    clf_full = _make_clf()
    clf_full.fit(X_tr_imp, y_tr)
    p_raw = clf_full.predict_proba(X_te_imp)[:, 1]
    p_cal = iso.transform(p_raw) if iso is not None else p_raw.copy()
    return p_raw.astype(np.float64), np.clip(p_cal, 0.0, 1.0).astype(np.float64)


def run_experiments(root: Path, step_minutes: int = 30) -> dict[str, object]:
    """Run all model x split experiments on actual Volve decision points with strict fold hygiene."""
    dp_path = root / "data" / "processed" / "decision_points" / f"decision_points_{step_minutes}m.parquet"
    if not dp_path.exists():
        raise FileNotFoundError(f"Decision points not found: {dp_path}")

    df_all = pd.read_parquet(dp_path)
    events_path = root / "data" / "processed" / "events.parquet"
    events_df = pd.read_parquet(events_path) if events_path.exists() else pd.DataFrame()

    # Use evaluable points for supervised evaluation
    eval_df = df_all[df_all["evaluable"]].copy().reset_index(drop=True) if "evaluable" in df_all.columns else df_all.copy()
    n_points = len(eval_df)
    n_wells = int(eval_df["well"].nunique()) if n_points else 0
    n_events = int(events_df["evaluable"].sum()) if len(events_df) and "evaluable" in events_df.columns else len(events_df)

    seed = 2026
    base_hash = hashlib.sha256(f"{n_points}-{n_wells}-{n_events}-{seed}".encode()).hexdigest()[:12]
    runs_dir = root / "runs"
    runs_dir.mkdir(parents=True, exist_ok=True)
    for old in runs_dir.glob("*.json"):
        old.unlink()

    # Primary horizons: 360m (Preset P1) + sensitivity horizons (30, 60, 180)
    horizons = [360, 60, 30]
    run_records: list[dict[str, object]] = []
    oof_lowo_by_well: dict[str, pd.DataFrame] = {}

    for horizon in horizons:
        target_col = f"y_l2_{horizon}"
        if target_col not in eval_df.columns:
            continue
        y_all = eval_df[target_col].to_numpy(dtype=np.int32)
        prevalence = float(y_all.mean()) if len(y_all) else 0.0

        for config in MODEL_CONFIGS:
            # Run all 4 splits on horizon=360; on secondary horizons run random10 + lowo for speed
            splits_to_run = SPLIT_TYPES if horizon == 360 else ["random10", "lowo"]
            num_cols = _select_feature_columns(eval_df, config)

            for split in splits_to_run:
                folds = _generate_folds(eval_df, y_all, split, horizon_minutes=horizon, seed=seed)
                oof_raw = np.full(len(eval_df), np.nan, dtype=np.float64)
                oof_cal = np.full(len(eval_df), np.nan, dtype=np.float64)
                per_well_rows: list[dict[str, object]] = []

                for fold_name, tr_idx, te_idx in folds:
                    p_raw, p_cal = _fit_predict_fold(eval_df, y_all, tr_idx, te_idx, num_cols, config, seed=seed)
                    oof_raw[te_idx] = p_raw
                    oof_cal[te_idx] = p_cal

                    if split == "lowo":
                        y_te = y_all[te_idx]
                        pr_w = safe_pr_auc(y_te, p_cal)
                        roc_w = safe_roc_auc(y_te, p_cal)
                        ci_w = bootstrap_pr_auc_ci(y_te, p_cal, n_boot=400, seed=seed)
                        per_well_rows.append(
                            {
                                "well": fold_name,
                                "n_points": int(len(te_idx)),
                                "n_pos": int(y_te.sum()),
                                "prevalence": round(float(y_te.mean()), 4),
                                "pr_auc": round(pr_w, 4),
                                "roc_auc": round(roc_w, 4),
                                "ci95": [ci_w[0], ci_w[1]],
                            }
                        )

                valid_mask = ~np.isnan(oof_cal)
                y_eval = y_all[valid_mask]
                p_raw_eval = oof_raw[valid_mask]
                p_cal_eval = oof_cal[valid_mask]

                pr_auc = safe_pr_auc(y_eval, p_cal_eval)
                roc_auc = safe_roc_auc(y_eval, p_cal_eval)
                ci95 = bootstrap_pr_auc_ci(y_eval, p_cal_eval, n_boot=1000, seed=seed)
                eval_prev = float(y_eval.mean()) if len(y_eval) else prevalence
                lift = (pr_auc / eval_prev) if eval_prev > 1e-9 else 0.0

                cal_summary = compute_calibration_summary(y_eval, p_raw_eval, p_cal_eval)
                alarm_summary = compute_alarm_analysis(
                    y_eval, p_cal_eval, step_minutes=step_minutes, n_shifts=200, seed=seed
                )

                # Combined PR curve points (subsampled to ~50 points for clean ECharts rendering)
                pr_curve: list[dict[str, float]] = []
                if len(y_eval) and y_eval.sum() > 0:
                    from sklearn.metrics import precision_recall_curve

                    prec, rec, _ = precision_recall_curve(y_eval, p_cal_eval)
                    step_idx = np.linspace(0, len(prec) - 1, min(60, len(prec)), dtype=int)
                    pr_curve = [
                        {"recall": round(float(rec[i]), 4), "precision": round(float(prec[i]), 4)}
                        for i in step_idx
                    ]

                run_id = f"{base_hash}-{config}-{split}-h{horizon}"
                payload = {
                    "schema_version": "1.0",
                    "run_id": run_id,
                    "config": config,
                    "split": split,
                    "horizon": horizon,
                    "label_rule": "L2_paper_plus_text",
                    "seed": seed,
                    "metrics": {
                        "evidence": "MODEL",
                        "n_wells": int(eval_df.iloc[valid_mask]["well"].nunique()) if valid_mask.any() else n_wells,
                        "n_events": n_events,
                        "n_points": int(valid_mask.sum()),
                        "n_positive": int(y_eval.sum()),
                        "prevalence": round(eval_prev, 4),
                        "pr_auc": round(pr_auc, 4),
                        "roc_auc": round(roc_auc, 4),
                        "ci95": [ci95[0], ci95[1]],
                        "lift": round(lift, 3),
                        "pr_curve": pr_curve,
                    },
                    "per_well": per_well_rows,
                    "calibration": cal_summary,
                    "alarms": alarm_summary,
                }
                (runs_dir / f"{run_id}.json").write_text(
                    json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8"
                )
                run_records.append(payload)

                if horizon == 360 and config == "HGB_sensor_hist" and split == "lowo":
                    # Save OOF calibrated risk per point for replay console
                    oof_df = eval_df[["well", "timestamp"]].copy()
                    oof_df["risk_score"] = np.where(valid_mask, oof_cal, np.nan)
                    oof_df["y_target"] = y_all
                    for w_name, grp in oof_df.groupby("well"):
                        oof_lowo_by_well[str(w_name)] = grp.copy()

    # Sensitivity matrix: (L1_paper vs L2_paper_plus_text) x (horizons: 30, 60, 180, 360) x (windows: 30, 60, 180)
    sensitivity_rows: list[dict[str, object]] = []
    for rule_name, rule_prefix in (("L1_paper", "l1"), ("L2_paper_plus_text", "l2")):
        for h in (30, 60, 180, 360):
            col = f"y_{rule_prefix}_{h}"
            if col not in eval_df.columns:
                continue
            y_s = eval_df[col].to_numpy(dtype=np.int32)
            folds = _generate_folds(eval_df, y_s, "lowo", horizon_minutes=h, seed=seed)
            for w_min in (30, 60, 180):
                # Filter sensor columns belonging to window w_min
                all_num = _select_feature_columns(eval_df, "HGB_sensor_hist")
                w_cols = [
                    c for c in all_num
                    if (f"_{w_min}_" in c) or c in HIST_COLS or c in {"sensor_cov_60m", "rig_drilling_frac_60m", "rig_static_frac_60m"}
                ]
                if not w_cols:
                    w_cols = all_num
                oof = np.full(len(eval_df), np.nan, dtype=np.float64)
                for _, tr_idx, te_idx in folds:
                    _, p_cal = _fit_predict_fold(eval_df, y_s, tr_idx, te_idx, w_cols, "HGB_sensor_hist", seed=seed)
                    oof[te_idx] = p_cal
                mask = ~np.isnan(oof)
                pr = safe_pr_auc(y_s[mask], oof[mask]) if mask.any() else 0.0
                prev = float(y_s[mask].mean()) if mask.any() else 0.0
                sensitivity_rows.append(
                    {
                        "label_rule": rule_name,
                        "horizon_min": h,
                        "window_min": w_min,
                        "n_events": int(events_df[f"rule_{rule_prefix}"].sum()) if len(events_df) and f"rule_{rule_prefix}" in events_df.columns else n_events,
                        "n_positive_points": int(y_s[mask].sum()) if mask.any() else 0,
                        "prevalence": round(prev, 4),
                        "pr_auc_lowo": round(pr, 4),
                        "delta_over_prev": round(pr - prev, 4),
                    }
                )

    (runs_dir / "sensitivity_matrix.json").write_text(
        json.dumps({"schema_version": "1.0", "rows": sensitivity_rows}, indent=2), encoding="utf-8"
    )

    # Save OOF replay risk scores
    if oof_lowo_by_well:
        oof_combined = pd.concat(oof_lowo_by_well.values(), ignore_index=True)
        oof_combined.to_parquet(root / "data" / "processed" / "replay_risk_oof.parquet", index=False)

    return {
        "base_run_id": base_hash,
        "n_runs": len(run_records),
        "n_wells": n_wells,
        "n_points": n_points,
        "n_events": n_events,
        "sensitivity_cells": len(sensitivity_rows),
    }
