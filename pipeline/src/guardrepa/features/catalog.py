from __future__ import annotations

import json
from pathlib import Path


def build_catalog(root: Path) -> dict[str, object]:
    features = [
        {"id": "hookload_30_mean", "group": "sensor", "availability": "realtime", "leakage_risk": "low", "desc": "Rata-rata Hookload 30 menit terakhir"},
        {"id": "hookload_60_mean", "group": "sensor", "availability": "realtime", "leakage_risk": "low", "desc": "Rata-rata Hookload 60 menit terakhir"},
        {"id": "hookload_180_mean", "group": "sensor", "availability": "realtime", "leakage_risk": "low", "desc": "Rata-rata Hookload 180 menit terakhir"},
        {"id": "wob_30_mean", "group": "sensor", "availability": "realtime", "leakage_risk": "low", "desc": "Rata-rata Weight-on-Bit 30 menit terakhir"},
        {"id": "rpm_30_mean", "group": "sensor", "availability": "realtime", "leakage_risk": "low", "desc": "Rata-rata RPM putaran pipa 30 menit terakhir"},
        {"id": "torque_30_mean", "group": "sensor", "availability": "realtime", "leakage_risk": "low", "desc": "Rata-rata Torsi putar 30 menit terakhir"},
        {"id": "spp_30_mean", "group": "sensor", "availability": "realtime", "leakage_risk": "low", "desc": "Rata-rata Standpipe Pressure 30 menit terakhir"},
        {"id": "rop_30_mean", "group": "sensor", "availability": "realtime", "leakage_risk": "low", "desc": "Rata-rata Rate of Penetration 30 menit terakhir"},
        {"id": "sensor_trend_30_180", "group": "sensor", "availability": "realtime", "leakage_risk": "low", "desc": "Selisih tren pendek (30m) vs panjang (180m)"},
        {"id": "sensor_intra_60_mean", "group": "sensor", "availability": "realtime", "leakage_risk": "low", "desc": "Variasi intra-menit (std sub-menit dirata 60m)"},
        {"id": "rig_drilling_frac_60m", "group": "sensor", "availability": "realtime", "leakage_risk": "low", "desc": "Proporsi status rig drilling 60 menit terakhir"},
        {"id": "npt_history_1d", "group": "history", "availability": "delayed", "leakage_risk": "medium", "desc": "Jumlah kejadian NPT selesai dalam 24 jam sebelumnya"},
        {"id": "npt_history_3d", "group": "history", "availability": "delayed", "leakage_risk": "medium", "desc": "Jumlah kejadian NPT selesai dalam 3 hari sebelumnya"},
        {"id": "npt_history_7d", "group": "history", "availability": "delayed", "leakage_risk": "medium", "desc": "Jumlah kejadian NPT selesai dalam 7 hari sebelumnya"},
        {"id": "hours_since_last_npt", "group": "history", "availability": "delayed", "leakage_risk": "medium", "desc": "Jam sejak kejadian NPT terakhir yang sudah selesai"},
        {"id": "report_age_h", "group": "history", "availability": "delayed", "leakage_risk": "medium", "desc": "Umur laporan DDR terakhir (jam)"},
        {"id": "recent_ddr_text_svd", "group": "text", "availability": "delayed", "leakage_risk": "high", "desc": "TF-IDF + SVD teks komentar DDR historis (fit-only-on-train)"},
    ]
    catalog_dir = root / "catalog"
    catalog_dir.mkdir(parents=True, exist_ok=True)
    (catalog_dir / "features.json").write_text(
        json.dumps(features, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return {"n_features": len(features)}
