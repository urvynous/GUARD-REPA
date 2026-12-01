from __future__ import annotations

import json
import shutil
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from jsonschema import Draft202012Validator

from guardrepa.ddr.wells import normalize_physical_well


REPLAY_CHANNELS_PREFERRED = [
    ("hookload", "Beban Kait (Hookload)", "N"),
    ("wob", "Beban Pahat (WOB)", "N"),
    ("rpm", "Putaran Pipa (RPM)", "c/s"),
    ("torque", "Torsi Putar (Torque)", "N·m"),
    ("spp", "Tekanan Pompa (SPP)", "Pa"),
    ("rop", "Laju Penetrasi (ROP)", "m/s"),
]

FALLBACK_CHANNELS = [
    ("hole_depth", "Kedalaman Lubang (Hole Depth)", "m"),
    ("bit_depth", "Kedalaman Pahat (Bit Depth)", "m"),
    ("flow_in", "Aliran Masuk (Flow In)", "m³/s"),
    ("pit_vol", "Volume Tangki (Pit Vol)", "m³"),
    ("gas", "Total Gas", "%"),
    ("block_pos", "Posisi Blok (Block Pos)", "m"),
]


def write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False), encoding="utf-8")


def _clean_record(record: dict[str, object]) -> dict[str, object]:
    clean: dict[str, object] = {}
    for key, value in record.items():
        if isinstance(value, np.ndarray):
            clean[key] = value.tolist()
        elif hasattr(value, "isoformat"):
            clean[key] = value.isoformat()
        elif isinstance(value, (np.integer, np.floating)):
            v = value.item()
            clean[key] = None if (isinstance(v, float) and np.isnan(v)) else v
        elif isinstance(value, float) and np.isnan(value):
            clean[key] = None
        else:
            clean[key] = value
    return clean


def _build_replay_for_well(
    well_id: str,
    sensor_path: Path,
    events_df: pd.DataFrame,
    oof_well_df: pd.DataFrame,
    alarm_threshold: float,
) -> dict[str, object]:
    df = pd.read_parquet(sensor_path)
    if df.empty:
        return {
            "schema_version": "1.0",
            "well": well_id,
            "evidence": "UNAVAILABLE",
            "alarm_threshold": alarm_threshold,
            "channels": [],
            "points": [],
            "events": [],
        }

    df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True)
    df = df.sort_values("timestamp").reset_index(drop=True)

    # Pick a rich window of up to 480 points preferring active multi-channel variance + overlapping event
    wev = events_df[events_df["well"] == well_id].copy() if len(events_df) else pd.DataFrame()
    selected_df = df
    if len(df) > 480:
        candidates: list[int] = [len(df) // 2]
        if not wev.empty:
            wev["start_dt"] = pd.to_datetime(wev["start"], utc=True, errors="coerce")
            t_min, t_max = df["timestamp"].min(), df["timestamp"].max()
            overlapping = wev[(wev["start_dt"] >= t_min) & (wev["start_dt"] <= t_max)]
            for _, ev_row in overlapping.head(12).iterrows():
                target_t = ev_row["start_dt"]
                candidates.append(int((df["timestamp"] - target_t).abs().idxmin()))
        # Add evenly spaced drilling candidates
        for frac in (0.15, 0.35, 0.55, 0.75):
            candidates.append(int(len(df) * frac))

        core_cols = [c for c, _, _ in REPLAY_CHANNELS_PREFERRED if c in df.columns]
        best_score = -1.0
        best_slice = (0, 480)
        for anchor_idx in candidates:
            lo = max(0, anchor_idx - 240)
            hi = min(len(df), lo + 480)
            lo = max(0, hi - 480)
            win = df.iloc[lo:hi]
            active_channels = sum(1 for c in core_cols if win[c].std(skipna=True) > 1e-6)
            has_ev = 0.0
            if not wev.empty and "start_dt" in wev.columns:
                w0, w1 = win["timestamp"].min(), win["timestamp"].max()
                has_ev = 2.0 if ((wev["start_dt"] >= w0) & (wev["start_dt"] <= w1)).any() else 0.0
            score = active_channels + has_ev
            if score > best_score:
                best_score = score
                best_slice = (lo, hi)
        selected_df = df.iloc[best_slice[0] : best_slice[1]].reset_index(drop=True)

    # Select 6 available channels
    chosen_channels: list[tuple[str, str, str]] = []
    for ch, label, unit in REPLAY_CHANNELS_PREFERRED + FALLBACK_CHANNELS:
        if ch in selected_df.columns and selected_df[ch].notna().sum() >= 5:
            chosen_channels.append((ch, label, unit))
        if len(chosen_channels) == 6:
            break
    while len(chosen_channels) < 6:
        idx = len(chosen_channels)
        ch, label, unit = (REPLAY_CHANNELS_PREFERRED + FALLBACK_CHANNELS)[idx]
        chosen_channels.append((ch, label, unit))

    # Align OOF calibrated risk scores onto replay timestamps
    risk_series = np.full(len(selected_df), np.nan, dtype=np.float64)
    if not oof_well_df.empty:
        oof = oof_well_df.copy()
        oof["timestamp"] = pd.to_datetime(oof["timestamp"], utc=True)
        oof = oof.sort_values("timestamp").dropna(subset=["risk_score"])
        if not oof.empty:
            t_sel = selected_df["timestamp"].values.astype("datetime64[ns]").astype(np.int64)
            t_oof = oof["timestamp"].values.astype("datetime64[ns]").astype(np.int64)
            r_oof = oof["risk_score"].to_numpy(dtype=np.float64)
            risk_series = np.interp(t_sel, t_oof, r_oof, left=r_oof[0], right=r_oof[-1])

    # Fallback only if well was not in evaluable OOF: mark unavailable risk as null
    has_risk = bool(not np.isnan(risk_series).all())

    points: list[dict[str, object]] = []
    for i, row in selected_df.iterrows():
        pt: dict[str, object] = {
            "t": row["timestamp"].strftime("%Y-%m-%dT%H:%M:%SZ"),
            "risk": round(float(risk_series[i]), 4) if has_risk and not np.isnan(risk_series[i]) else None,
        }
        for ch, _, _ in chosen_channels:
            val = row.get(ch)
            if val is None or (isinstance(val, float) and np.isnan(val)) or pd.isna(val):
                pt[ch] = None
            else:
                pt[ch] = round(float(val), 4)
        points.append(pt)

    # Overlapping actual events for the "Ungkap kejadian nyata" toggle
    t_start = selected_df["timestamp"].min()
    t_end = selected_df["timestamp"].max()
    window_events: list[dict[str, object]] = []
    if not wev.empty:
        wev["start_dt"] = pd.to_datetime(wev["start"], utc=True, errors="coerce")
        wev["end_dt"] = pd.to_datetime(wev["end"], utc=True, errors="coerce")
        ov = wev[(wev["end_dt"] >= t_start) & (wev["start_dt"] <= t_end)]
        for r in ov.to_dict(orient="records"):
            window_events.append(
                {
                    "event_id": str(r.get("event_id", "")),
                    "start": str(r.get("start", "")),
                    "end": str(r.get("end", "")),
                    "category": str(r.get("category", "")),
                    "duration_h": float(r.get("duration_h", 0.0)),
                    "evidence_text": str(r.get("evidence_text", ""))[:300],
                }
            )

    return {
        "schema_version": "1.0",
        "well": well_id,
        "evidence": "DERIVED" if not has_risk else "MODEL",
        "n_points": len(points),
        "n_events": len(window_events),
        "alarm_threshold": round(float(alarm_threshold), 4),
        "channels": [{"id": c, "label": lbl, "unit": u} for c, lbl, u in chosen_channels],
        "points": points,
        "events": window_events,
    }


def export_dashboard(root: Path) -> dict[str, object]:
    """Export all validated pipeline JSON artifacts to dashboard/public/data/."""
    public = root / "dashboard" / "public" / "data"
    if public.exists():
        for path in public.iterdir():
            if path.name == "_fixture":
                continue
            if path.is_dir():
                shutil.rmtree(path)
            else:
                path.unlink()
    public.mkdir(parents=True, exist_ok=True)

    profile_path = root / "artifacts" / "profile.json"
    profile = json.loads(profile_path.read_text(encoding="utf-8"))
    quality_path = root / "data" / "interim" / "normalization_quality.json"
    quality = json.loads(quality_path.read_text(encoding="utf-8")) if quality_path.exists() else {}

    events_path = root / "data" / "processed" / "events.parquet"
    events = pd.read_parquet(events_path) if events_path.exists() else pd.DataFrame()
    ddr_path = root / "data" / "interim" / "ddr_activities.parquet"
    ddr = pd.read_parquet(ddr_path) if ddr_path.exists() else pd.DataFrame()

    profile["n_events"] = int(len(events))
    profile["schema_version"] = "1.0"

    write_json(
        public / "manifest.json",
        {
            "schema_version": "1.0",
            "fixture": False,
            "generated_by": "guardrepa",
            "pipeline_version": "V01-V10",
            "n_wells": int(profile.get("n_wells", 0)),
            "n_normalized_wells": int(profile.get("n_normalized_sensor_wells", 0)),
            "n_points": int(profile.get("n_normalized_sensor_points", profile.get("n_points", 0))),
            "n_events": int(len(events)),
            "n_evaluable_events": int(events["evaluable"].sum()) if len(events) and "evaluable" in events.columns else 0,
            "n_ddr_wells": int(profile.get("n_ddr_wells", 0)),
            "n_ddr_reports": int(profile.get("n_ddr_reports", 0)),
            "n_ddr_reports_with_activities": int(profile.get("n_ddr_reports_with_activities", 0)),
            "evidence_badge": "ACTUAL",
        },
    )
    write_json(public / "profile.json", {**profile, "quality": quality})
    write_json(public / "wells.json", {"schema_version": "1.0", "wells": profile.get("wells", [])})

    # Catalog files
    features_path = root / "catalog" / "features.json"
    features_data = json.loads(features_path.read_text(encoding="utf-8")) if features_path.exists() else []
    write_json(public / "catalog" / "features.json", {"schema_version": "1.0", "features": features_data})
    write_json(
        public / "catalog" / "channels.json",
        {
            "schema_version": "1.0",
            "canonical": profile.get("canonical_channels", []),
            "replay_preferred": [{"id": c, "label": l, "unit": u} for c, l, u in REPLAY_CHANNELS_PREFERRED],
        },
    )

    assumptions_yaml = yaml.safe_load((root / "configs" / "assumptions.yaml").read_text(encoding="utf-8")) or {}
    em = assumptions_yaml.get("emissions", {})
    cm = assumptions_yaml.get("commercial", {})
    write_json(
        public / "catalog" / "assumptions.json",
        {
            "schema_version": "1.0",
            "source": str(em.get("source", "IPIECA 2023 / IPCC 2006")),
            "access_date": str(em.get("access_date", "2026-11-30")),
            "verification_status": str(em.get("verification_status", "draft_requires_source_verification")),
            "kg_co2_per_l": float(em.get("kg_co2_per_l", 2.676)),
            "diesel_idle_lph": float(em.get("diesel_idle_lph", 833)),
            "diesel_work_lph": float(em.get("diesel_work_lph", 417)),
            "rig_usd_per_day": float(cm.get("rig_usd_per_day", 94000)),
            "exchange_rp_per_usd": float(cm.get("exchange_rp_per_usd", 18375)),
            "industrial_solar_rp_per_l": float(cm.get("industrial_solar_rp_per_l", 23332)),
        },
    )
    write_json(
        public / "catalog" / "action_matrix.json",
        {
            "schema_version": "1.0",
            "status": "Draf — belum divalidasi ahli",
            "actions": [
                {
                    "risk_band": "Rendah (< 0.25)",
                    "operational_posture": "Pemantauan normal",
                    "draft_action": "Lanjutkan pengeboran standar; catat tren parameter setiap 30 menit.",
                    "validation": "Draf — belum divalidasi ahli",
                },
                {
                    "risk_band": "Menengah (0.25 – 0.55)",
                    "operational_posture": "Waspada parameter",
                    "draft_action": "Periksa tren torsi, SPP, dan drag saat koneksi; verifikasi kondisi lubang.",
                    "validation": "Draf — belum divalidasi ahli",
                },
                {
                    "risk_band": "Tinggi (>= 0.55)",
                    "operational_posture": "Tinjauan tim pengeboran",
                    "draft_action": "Tinjau catatan DDR terbaru dan diskusikan sirkulasi/reaming pencegahan bersama driller.",
                    "validation": "Draf — belum divalidasi ahli",
                },
            ],
        },
    )
    write_json(
        public / "catalog" / "unresolved.json",
        {
            "schema_version": "1.0",
            "items": [
                "Seluruh label NPT otomatis (L1/L2) berasal dari DDR Volve dan menunggu tinjauan ahli pengeboran.",
                "Perbedaan distribusi lintas sumur (LOWO) harus diuji lebih lanjut sebelum penerapan lapangan.",
            ],
        },
    )

    # Export actual DDR activities per physical well
    ddr_well_col = "phys_well" if "phys_well" in ddr.columns else "well"
    for well in profile.get("wells", []):
        well_id = str(well["id"])
        sub_ddr = ddr[ddr[ddr_well_col] == well_id] if len(ddr) and ddr_well_col in ddr.columns else pd.DataFrame()
        acts = [_clean_record(r) for r in sub_ddr.head(400).to_dict(orient="records")] if len(sub_ddr) else []
        write_json(
            public / "ddr" / f"{well_id}.json",
            {
                "schema_version": "1.0",
                "well": well_id,
                "n_activities": int(len(sub_ddr)),
                "activities": acts,
                "evidence": "ACTUAL",
            },
        )

    # Events ledger & validation sample
    event_records = [_clean_record(r) for r in events.to_dict(orient="records")] if len(events) else []
    write_json(
        public / "events" / "events.json",
        {
            "schema_version": "1.0",
            "events": event_records,
            "n_events": len(event_records),
            "n_l1_events": int(events["rule_l1"].sum()) if len(events) and "rule_l1" in events.columns else 0,
            "n_l2_events": int(events["rule_l2"].sum()) if len(events) and "rule_l2" in events.columns else 0,
            "n_evaluable": int(events["evaluable"].sum()) if len(events) and "evaluable" in events.columns else 0,
            "n_wells": int(events["well"].nunique()) if len(events) and "well" in events.columns else 0,
            "n_reports": int(profile.get("n_ddr_reports", 0)),
            "n_reports_with_activities": int(profile.get("n_ddr_reports_with_activities", 0)),
            "evidence": "ACTUAL",
        },
    )
    val_path = root / "data" / "processed" / "validation_sample.json"
    val_records = json.loads(val_path.read_text(encoding="utf-8")) if val_path.exists() else event_records[:150]
    write_json(
        public / "events" / "validation_sample.json",
        {
            "schema_version": "1.0",
            "events": val_records,
            "n_events": len(val_records),
            "seed": 2026,
            "evidence": "ACTUAL",
        },
    )

    # Runs & Sensitivity
    runs_dir = root / "runs"
    run_files = sorted(p for p in runs_dir.glob("*.json") if p.name != "sensitivity_matrix.json") if runs_dir.exists() else []
    index_rows: list[dict[str, object]] = []
    default_alarm_threshold = 0.25

    for run_file in run_files:
        payload = json.loads(run_file.read_text(encoding="utf-8"))
        run_id = str(payload.get("run_id", run_file.stem))
        m = payload.get("metrics", {})
        index_rows.append(
            {
                "run_id": run_id,
                "config": payload["config"],
                "split": payload["split"],
                "horizon": payload["horizon"],
                "seed": payload["seed"],
                "pr_auc": m.get("pr_auc", 0.0),
                "roc_auc": m.get("roc_auc", 0.5),
                "ci95": m.get("ci95", [0.0, 0.0]),
                "prevalence": m.get("prevalence", 0.0),
                "n_wells": m.get("n_wells", 0),
                "n_events": m.get("n_events", 0),
                "n_points": m.get("n_points", 0),
                "bss": payload.get("calibration", {}).get("bss"),
                "ece_10": payload.get("calibration", {}).get("ece", {}).get("10"),
            }
        )
        # Export full run artifact at runs/{run_id}.json AND runs/{run_id}/metrics.json etc.
        write_json(public / "runs" / f"{run_id}.json", payload)
        if payload.get("config") == "HGB_sensor_hist" and payload.get("split") == "lowo" and payload.get("horizon") == 360:
            alarm_rows = payload.get("alarms", {}).get("rows", [])
            row_10 = next((r for r in alarm_rows if abs(float(r.get("budget_pct", 0)) - 10.0) < 0.1), None)
            if row_10:
                default_alarm_threshold = float(row_10.get("threshold", 0.25))

    write_json(
        public / "runs" / "index.json",
        {
            "schema_version": "1.0",
            "runs": index_rows,
            "n_runs": len(index_rows),
        },
    )

    sens_path = runs_dir / "sensitivity_matrix.json"
    sens_payload = json.loads(sens_path.read_text(encoding="utf-8")) if sens_path.exists() else {"schema_version": "1.0", "rows": []}
    write_json(public / "runs" / "sensitivity.json", sens_payload)

    # Replay files for every physical well with 1-min sensor data
    oof_path = root / "data" / "processed" / "replay_risk_oof.parquet"
    oof_df = pd.read_parquet(oof_path) if oof_path.exists() else pd.DataFrame()
    sensor_dir = root / "data" / "interim" / "sensor_1min"
    replay_wells_written = 0

    for well in profile.get("wells", []):
        well_id = str(well["id"])
        s_path = sensor_dir / f"{well_id}.parquet"
        if not s_path.exists():
            # Try matching normalized well id
            norm_id = normalize_physical_well(well_id)
            s_path = sensor_dir / f"{norm_id}.parquet"
        if s_path.exists():
            oof_w = oof_df[oof_df["well"] == well_id] if len(oof_df) else pd.DataFrame()
            replay_payload = _build_replay_for_well(well_id, s_path, events, oof_w, default_alarm_threshold)
            write_json(public / "replay" / f"{well_id}.json", replay_payload)
            replay_wells_written += 1
        else:
            write_json(
                public / "replay" / f"{well_id}.json",
                {
                    "schema_version": "1.0",
                    "well": well_id,
                    "evidence": "UNAVAILABLE",
                    "n_points": 0,
                    "n_events": 0,
                    "alarm_threshold": default_alarm_threshold,
                    "channels": [],
                    "points": [],
                    "events": [],
                },
            )

    # JSON Schema validation
    schemas_dir = root / "pipeline" / "schemas"
    schemas_dir.mkdir(parents=True, exist_ok=True)
    schema = {
        "type": "object",
        "required": ["schema_version"],
        "properties": {"schema_version": {"type": "string"}},
    }
    write_json(schemas_dir / "artifact.schema.json", schema)
    validator = Draft202012Validator(schema)
    for path in public.rglob("*.json"):
        payload = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(payload, dict):
            continue
        errors = sorted(validator.iter_errors(payload), key=lambda e: list(e.path))
        if errors:
            raise RuntimeError(f"Schema validation failed: {path}: {errors}")

    return {
        "json_files": len(list(public.rglob("*.json"))),
        "n_wells": int(profile.get("n_wells", 0)),
        "n_events": len(event_records),
        "n_runs": len(index_rows),
        "replay_wells_written": replay_wells_written,
        "fixture": False,
    }
