from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd

from guardrepa.ddr.wells import normalize_physical_well


DDR_ACTIVITY_COLUMNS = [
    "well",
    "phys_well",
    "wellbore",
    "report_id",
    "report_end",
    "source_activity_id",
    "start",
    "end",
    "duration_h",
    "activity",
    "activity_type",
    "state",
    "state_detail",
    "measured_depth",
]


def _text(value: object) -> str:
    if value is None:
        return ""
    if isinstance(value, float) and np.isnan(value):
        return ""
    try:
        if pd.isna(value):
            return ""
    except (TypeError, ValueError):
        pass
    return str(value).strip()


def _nested_records(value: object) -> list[dict[str, object]]:
    if isinstance(value, dict):
        return [value]
    if isinstance(value, (list, tuple, np.ndarray)):
        return [item for item in value if isinstance(item, dict)]
    return []


def flatten_ddr_frame(frame: pd.DataFrame) -> pd.DataFrame:
    """Flatten nested DDR report rows into individual activity rows with physical well mapping."""
    if "nameWell" not in frame.columns or "activity" not in frame.columns:
        return frame
    has_nested = any(
        isinstance(value, (list, tuple, np.ndarray, dict))
        for value in frame["activity"]
    )
    if not has_nested:
        return frame

    rows: list[dict[str, object]] = []
    for report in frame.to_dict(orient="records"):
        report_id = _text(report.get("docName"))
        report_start = _text(report.get("dTimStart"))
        report_end = _text(report.get("dTimEnd"))
        raw_well = _text(report.get("nameWell")) or _text(report.get("nameWellbore")) or "unknown"
        wellbore = _text(report.get("nameWellbore")) or raw_well
        phys_well = normalize_physical_well(raw_well)

        for index, activity in enumerate(_nested_records(report.get("activity"))):
            comment = _text(activity.get("comments"))
            if not comment:
                continue
            s_str = _text(activity.get("dTimStart")) or report_start
            e_str = _text(activity.get("dTimEnd")) or report_end
            rows.append(
                {
                    "well": raw_well,
                    "phys_well": phys_well,
                    "wellbore": wellbore,
                    "report_id": report_id,
                    "report_end": report_end or e_str,
                    "source_activity_id": f"{report_id}:{index}",
                    "start": s_str,
                    "end": e_str,
                    "duration_h": 0.0,
                    "activity": comment,
                    "activity_type": _text(activity.get("proprietaryCode")),
                    "state": _text(activity.get("state")).lower(),
                    "state_detail": _text(activity.get("stateDetailActivity")).lower(),
                    "measured_depth": _text(activity.get("md")),
                }
            )

    df = pd.DataFrame(rows, columns=DDR_ACTIVITY_COLUMNS)
    if len(df):
        st = pd.to_datetime(df["start"], errors="coerce", utc=True)
        en = pd.to_datetime(df["end"], errors="coerce", utc=True)
        dur = ((en - st).dt.total_seconds() / 3600.0).clip(lower=0.0, upper=240.0).fillna(0.0)
        df["duration_h"] = dur
    return df


def normalize_ddr(root: Path) -> dict[str, object]:
    """Read raw DDR files, flatten activities, map wellbore -> physical well, save ddr_activities.parquet."""
    ddr_raw = root / "data" / "raw" / "ddr"
    interim = root / "data" / "interim"
    interim.mkdir(parents=True, exist_ok=True)

    ddr_files = sorted(ddr_raw.rglob("*")) if ddr_raw.exists() else []
    ddr_frames: list[pd.DataFrame] = []
    report_ids: set[str] = set()
    raw_wells: set[str] = set()
    rows_dropped = 0

    for path in ddr_files:
        if not path.is_file():
            continue
        suffix = path.suffix.lower()
        if suffix not in {".parquet", ".pq", ".csv"}:
            continue
        try:
            frame = pd.read_parquet(path) if suffix in {".parquet", ".pq"} else pd.read_csv(path)
            if "docName" in frame.columns:
                report_ids.update(v for v in frame["docName"].map(_text) if v)
            if "nameWell" in frame.columns:
                raw_wells.update(v for v in frame["nameWell"].map(_text) if v)
            ddr_frames.append(flatten_ddr_frame(frame))
        except Exception:
            rows_dropped += 1

    if ddr_frames:
        ddr = pd.concat(ddr_frames, ignore_index=True, sort=False)
        if "phys_well" not in ddr.columns and "well" in ddr.columns:
            ddr["phys_well"] = ddr["well"].map(normalize_physical_well)
    else:
        ddr = pd.DataFrame(columns=DDR_ACTIVITY_COLUMNS)

    out_path = interim / "ddr_activities.parquet"
    ddr.to_parquet(out_path, index=False)

    return {
        "ddr_activity_rows": int(len(ddr)),
        "n_ddr_reports": len(report_ids),
        "n_ddr_wells": len(raw_wells),
        "n_ddr_phys_wells": int(ddr["phys_well"].nunique()) if len(ddr) and "phys_well" in ddr.columns else 0,
        "rows_dropped": rows_dropped,
        "output": str(out_path),
    }
