from __future__ import annotations

from pathlib import Path

from guardrepa.labeling.events import build_events_ledger


def label(root: Path) -> dict[str, object]:
    """Build NPT event ledger and 150-event validation sample."""
    return build_events_ledger(root)
