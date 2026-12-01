from __future__ import annotations

import re


def normalize_physical_well(raw_name: object) -> str:
    """Map heterogeneous Volve well/wellbore names (DDR, SLB, Baker Hughes) to canonical physical well ID."""
    raw = str(raw_name or "").strip()
    if not raw:
        return "unknown"
    text = raw.upper()
    # Match Volve block patterns like 15/9-F-15 A, 15-9-F-1-C, 15/9-19 BT2, etc.
    match = re.search(r"15[-/]9[-/](?:F[-/])?([A-Z0-9]+(?:\s*[-]?\s*[A-Z]{1,2}\d*)?)", text)
    if match:
        suffix = re.sub(r"[\s\-]+", "", match.group(1))
        if "F-" in text or "F/" in text:
            return f"15-9-F-{suffix}"
        return f"15-9-{suffix}"
    return raw


def display_well_name(phys_well: str) -> str:
    """Human-readable Volve well name such as '15/9-F-15A'."""
    return phys_well.replace("15-9-", "15/9-")
