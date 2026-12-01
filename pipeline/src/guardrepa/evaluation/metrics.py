from __future__ import annotations

import numpy as np
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score


def safe_pr_auc(y_true: np.ndarray, y_score: np.ndarray) -> float:
    if len(y_true) == 0 or np.sum(y_true) == 0:
        return 0.0
    return float(average_precision_score(y_true, y_score))


def safe_roc_auc(y_true: np.ndarray, y_score: np.ndarray) -> float:
    if len(y_true) == 0 or len(np.unique(y_true)) < 2:
        return 0.5
    return float(roc_auc_score(y_true, y_score))


def bootstrap_pr_auc_ci(
    y_true: np.ndarray,
    y_score: np.ndarray,
    n_boot: int = 1000,
    seed: int = 2026,
) -> tuple[float, float]:
    """Fast vectorized/indexed bootstrap 95% CI for PR-AUC."""
    n = len(y_true)
    if n < 10 or np.sum(y_true) == 0:
        p = safe_pr_auc(y_true, y_score)
        return (max(0.0, p - 0.05), min(1.0, p + 0.05))

    rng = np.random.default_rng(seed)
    # Sort scores descending once for O(n) fast average precision per bootstrap sample
    order = np.argsort(-y_score, kind="mergesort")
    y_sorted = y_true[order].astype(np.float64)

    # Vectorized multinomial weights or batched index sampling
    # Batched sampling of n indices in chunks to stay fast and memory-light
    scores = np.empty(n_boot, dtype=np.float64)
    # Use stratified-like index sampling; faster exact AP via rank counts
    for b in range(n_boot):
        counts = rng.multinomial(n, np.full(n, 1.0 / n))
        mask = counts > 0
        w = counts[mask]
        y_b = y_sorted[mask]
        pos_w = y_b * w
        total_pos = pos_w.sum()
        if total_pos <= 0:
            scores[b] = 0.0
            continue
        cum_pos = np.cumsum(pos_w)
        cum_all = np.cumsum(w)
        precision = cum_pos / cum_all
        scores[b] = float((precision * pos_w).sum() / total_pos)

    lo, hi = np.percentile(scores, [2.5, 97.5])
    return (round(float(lo), 4), round(float(hi), 4))


def compute_ece(y_true: np.ndarray, y_prob: np.ndarray, n_bins: int = 10) -> tuple[float, list[dict[str, float]]]:
    """Expected Calibration Error & reliability bins."""
    if len(y_true) == 0:
        return 0.0, []
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    reliability_rows: list[dict[str, float]] = []
    n = len(y_true)
    for i in range(n_bins):
        lo, hi = bins[i], bins[i + 1]
        if i == n_bins - 1:
            mask = (y_prob >= lo) & (y_prob <= hi)
        else:
            mask = (y_prob >= lo) & (y_prob < hi)
        cnt = int(mask.sum())
        if cnt == 0:
            continue
        conf = float(y_prob[mask].mean())
        acc = float(y_true[mask].mean())
        ece += (cnt / n) * abs(acc - conf)
        reliability_rows.append(
            {
                "bin_mid": round((lo + hi) / 2.0, 3),
                "mean_pred": round(conf, 4),
                "frac_pos": round(acc, 4),
                "count": cnt,
            }
        )
    return round(float(ece), 4), reliability_rows


def compute_calibration_summary(
    y_true: np.ndarray,
    p_raw: np.ndarray,
    p_cal: np.ndarray,
) -> dict[str, object]:
    """Compute ECE (B=5/10/20), Brier score, BSS, and reliability curve pre/post isotonic."""
    if len(y_true) == 0:
        return {
            "status": "UNAVAILABLE",
            "ece": {"5": None, "10": None, "20": None},
            "brier": None,
            "brier_raw": None,
            "bss": None,
            "pre_curve": [],
            "post_curve": [],
        }
    prevalence = float(np.mean(y_true))
    brier_clim = prevalence * (1.0 - prevalence)
    brier_raw = float(brier_score_loss(y_true, np.clip(p_raw, 0.0, 1.0)))
    brier_cal = float(brier_score_loss(y_true, np.clip(p_cal, 0.0, 1.0)))
    bss = 1.0 - (brier_cal / brier_clim) if brier_clim > 1e-9 else 0.0

    ece5, _ = compute_ece(y_true, p_cal, 5)
    ece10, post_curve = compute_ece(y_true, p_cal, 10)
    ece20, _ = compute_ece(y_true, p_cal, 20)
    _, pre_curve = compute_ece(y_true, p_raw, 10)

    return {
        "status": "MODEL",
        "prevalence": round(prevalence, 4),
        "ece": {"5": ece5, "10": ece10, "20": ece20},
        "brier": round(brier_cal, 4),
        "brier_raw": round(brier_raw, 4),
        "brier_climatology": round(brier_clim, 4),
        "bss": round(float(bss), 4),
        "pre_curve": pre_curve,
        "post_curve": post_curve,
    }


def compute_alarm_analysis(
    y_true: np.ndarray,
    y_prob: np.ndarray,
    step_minutes: int = 30,
    budgets: tuple[float, ...] = (1.0, 2.0, 3.0, 5.0, 7.5, 10.0, 15.0, 20.0, 30.0),
    n_shifts: int = 200,
    seed: int = 2026,
) -> dict[str, object]:
    """
    Evaluate alarm budgets against 200 circular-shift null permutations.
    Vectorized circular shifts for fast Windows execution.
    """
    n = len(y_true)
    if n < 20 or np.sum(y_true) == 0:
        return {"budgets": list(budgets), "rows": [], "status": "UNAVAILABLE"}

    total_hours = max(1.0, (n * step_minutes) / 60.0)
    total_pos = float(np.sum(y_true))
    rng = np.random.default_rng(seed)

    # Pre-generate 200 random non-zero circular shifts
    shifts = rng.integers(1, n, size=n_shifts)
    rows: list[dict[str, object]] = []

    for b_pct in budgets:
        thresh = float(np.percentile(y_prob, 100.0 - b_pct))
        alarm = y_prob >= thresh
        n_alarms = int(alarm.sum())
        tp = int((alarm & (y_true == 1)).sum())
        fp = int((alarm & (y_true == 0)).sum())
        capture_rate = tp / total_pos if total_pos > 0 else 0.0
        fa_per_hr = fp / total_hours

        # Vectorized circular shift null capture rates
        null_captures = np.empty(n_shifts, dtype=np.float64)
        for s_idx, sh in enumerate(shifts):
            shifted_alarm = np.roll(alarm, int(sh))
            null_tp = int((shifted_alarm & (y_true == 1)).sum())
            null_captures[s_idx] = null_tp / total_pos

        p_value = float((np.sum(null_captures >= capture_rate) + 1.0) / (n_shifts + 1.0))
        rows.append(
            {
                "budget_pct": float(b_pct),
                "threshold": round(thresh, 4),
                "n_alarms": n_alarms,
                "tp": tp,
                "fp": fp,
                "capture_rate": round(float(capture_rate), 4),
                "fa_per_hr": round(float(fa_per_hr), 4),
                "null_mean_capture": round(float(null_captures.mean()), 4),
                "null_p95_capture": round(float(np.percentile(null_captures, 95)), 4),
                "null_distribution": [round(float(x), 4) for x in null_captures.tolist()],
                "p_value": round(p_value, 4),
            }
        )

    return {
        "budgets": list(budgets),
        "n_shifts": n_shifts,
        "total_hours": round(total_hours, 1),
        "rows": rows,
        "status": "MODEL",
    }
