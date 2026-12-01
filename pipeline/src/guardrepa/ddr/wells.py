from __future__ import annotations

import re


def normalize_physical_well(raw_name: object) -> str:
    """Map heterogeneous Volve well/wellbore names (including sidetracks like F-1A/B/C) to canonical parent physical well ID."""
    raw = str(raw_name or "").strip()
    if not raw:
        return "unknown"
    text = raw.upper()
    # Match Volve block patterns like 15/9-F-15 A, 15-9-F-1-C, 15/9-19 BT2, etc.
    # Strip sidetrack suffixes (A, B, C, S, BT2, etc.) so all sidetracks share the parent physical well ID.
    match = re.search(r"15[-/]9[-/](?:(F)[-/])?(\d+)", text)
    if match:
        is_f = bool(match.group(1))
        num = match.group(2)
        return f"15-9-F-{num}" if is_f else f"15-9-{num}"
    return raw


def display_well_name(phys_well: str) -> str:
    """Human-readable Volve well name such as '15/9-F-15A'."""
    return phys_well.replace("15-9-", "15/9-")
