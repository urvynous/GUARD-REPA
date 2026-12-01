from __future__ import annotations

import json
from pathlib import Path

from guardrepa.ddr.wells import display_well_name, normalize_physical_well


STORE_NAMES = ("slb-geoservices", "bakerhughes-1", "bakerhughes-2")


def profile(root: Path) -> dict[str, object]:
    """Build combined sensor & well catalog profile from SLB + Baker Hughes stores."""
    sensor_root = root / "data" / "raw" / "sensors"
    wells_by_phys: dict[str, dict[str, object]] = {}
    canonical_channels: list[str] = []
    total_catalog_points = 0
    total_wellbores = 0

    for store_name in STORE_NAMES:
        catalog_path = sensor_root / store_name / "catalog.json"
        if not catalog_path.exists():
            continue
        catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
        if not canonical_channels:
            canonical_channels = list(catalog.get("canonical", []))
        for well in catalog.get("wells", []):
            raw_id = str(well.get("id", ""))
            well_dir = sensor_root / store_name / raw_id
            if not well_dir.exists():
                continue
            phys_id = normalize_physical_well(well.get("info", {}).get("name") or raw_id)
            entry = wells_by_phys.setdefault(
                phys_id,
                {
                    "id": phys_id,
                    "name": display_well_name(phys_id),
                    "stores": [],
                    "raw_ids": [],
                    "folder": raw_id,
                    "wellbores": [],
                    "catalog_rows": 0,
                    "available_channels": [],
                },
            )
            if store_name not in entry["stores"]:
                entry["stores"].append(store_name)
            if raw_id not in entry["raw_ids"]:
                entry["raw_ids"].append(raw_id)
            for wb in well.get("wellbores", []):
                wb_id = f"{store_name}:{raw_id}:{wb.get('wb')}"
                if wb_id not in entry["wellbores"]:
                    entry["wellbores"].append(wb_id)
                    total_wellbores += 1
                drilling = wb.get("derived", {}).get("drilling", {})
                rows = int(drilling.get("rows", 0) or 0)
                total_catalog_points += rows
                entry["catalog_rows"] = int(entry["catalog_rows"]) + rows
                for ch in drilling.get("available", []):
                    if ch not in entry["available_channels"]:
                        entry["available_channels"].append(ch)

    physical_wells = sorted(wells_by_phys.values(), key=lambda w: str(w["id"]))
    profile_data: dict[str, object] = {
        "schema_version": "1.0",
        "source": "Equinor Volve / DrillDash WITSML (SLB + Baker Hughes 1 & 2) + HuggingFace DDR",
        "n_wells": len(physical_wells),
        "n_points": total_catalog_points,
        "n_events": 0,
        "n_wellbores": total_wellbores,
        "wells": physical_wells,
        "canonical_channels": canonical_channels,
        "stores_found": [s for s in STORE_NAMES if (sensor_root / s / "catalog.json").exists()],
    }

    artifacts = root / "artifacts"
    artifacts.mkdir(parents=True, exist_ok=True)
    (artifacts / "profile.json").write_text(
        json.dumps(profile_data, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    docs = root / "docs"
    docs.mkdir(parents=True, exist_ok=True)
    lines = [
        "# Data Dictionary",
        "",
        "Pemetaan di bawah berasal langsung dari `catalog.json` (SLB Geoservices + Baker Hughes 1 & 2).",
        "",
        "| Physical well | Display Name | Stores | Raw IDs | Catalog Rows |",
        "|---|---|---|---|---|",
    ]
    for well in physical_wells:
        lines.append(
            f"| {well['id']} | {well['name']} | {', '.join(well['stores'])} | {', '.join(well['raw_ids'])} | {well['catalog_rows']} |"
        )
    lines.extend(["", "## Canonical sensor channels", ""])
    lines.extend(f"- `{ch}`" for ch in canonical_channels)
    (docs / "data_dictionary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return profile_data
