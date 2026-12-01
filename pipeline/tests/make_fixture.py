from __future__ import annotations

import json
from pathlib import Path


def main() -> None:
    root = Path(__file__).resolve().parents[2]
    fixture = root / "dashboard" / "public" / "data" / "_fixture"
    fixture.mkdir(parents=True, exist_ok=True)
    (fixture / "manifest.json").write_text(json.dumps({
        "schema_version": "1.0",
        "fixture": True,
        "n_wells": 3,
        "n_events": 12,
    }, indent=2), encoding="utf-8")
    (fixture / "profile.json").write_text(json.dumps({
        "schema_version": "1.0",
        "n_wells": 3,
        "n_events": 12,
        "n_points": 4320,
        "wells": [],
    }, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
