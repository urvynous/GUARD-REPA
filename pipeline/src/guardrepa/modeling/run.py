from __future__ import annotations

from pathlib import Path

from guardrepa.modeling.train import run_experiments


def run_models(root: Path) -> dict[str, object]:
    """Run real supervised CV experiments (LR & HistGradientBoosting across 4 split strategies)."""
    return run_experiments(root)
