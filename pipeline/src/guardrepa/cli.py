from __future__ import annotations

from pathlib import Path
import typer
from rich.console import Console

from guardrepa.io.acquire import acquire as run_acquire
from guardrepa.io.profile import profile as run_profile
from guardrepa.io.normalize import normalize as run_normalize
from guardrepa.labeling.events import build_events_ledger
from guardrepa.features.catalog import build_catalog
from guardrepa.features.decision_points import generate_decision_points
from guardrepa.modeling.train import run_experiments
from guardrepa.export.to_dashboard import export_dashboard


app = typer.Typer(add_completion=False, help="GUARD-REPA ML Pipeline CLI")
console = Console()


def root() -> Path:
    return Path(__file__).resolve().parents[3]


@app.command("acquire")
def acquire_cmd() -> None:
    """Akuisisi DDR Hugging Face + sensor DrillDash (SLB & Baker Hughes 1-2)."""
    res = run_acquire(root())
    console.print("[bold cyan]acquire[/bold cyan]:", res)


@app.command("profile")
def profile_cmd() -> None:
    """Profil katalog sumur fisik dan saluran sensor."""
    res = run_profile(root())
    console.print("[bold cyan]profile[/bold cyan]:", {"n_wells": res["n_wells"], "n_points": res["n_points"]})


@app.command("normalize")
def normalize_cmd() -> None:
    """Normalisasi DDR & agregasi sensor 1-menit per sumur fisik."""
    res = run_normalize(root())
    console.print("[bold cyan]normalize[/bold cyan]:", {"wells_written": res["wells_written"], "ddr_activity_rows": res["ddr_activity_rows"]})


@app.command("label")
def label_cmd() -> None:
    """Bangun buku besar kejadian NPT (L1_paper & L2_paper_plus_text) + sampel 150 kejadian."""
    res = build_events_ledger(root())
    console.print("[bold cyan]label[/bold cyan]:", res)


@app.command("decide")
def decide_cmd() -> None:
    """Bangun katalog fitur & titik keputusan kausal (no-lookahead)."""
    cat = build_catalog(root())
    dp = generate_decision_points(root(), step_minutes=30)
    console.print("[bold cyan]decide[/bold cyan]:", {**cat, **dp})


@app.command("run")
def run_cmd() -> None:
    """Latih & evaluasi LR & HistGradientBoosting pada 4 strategi split."""
    res = run_experiments(root(), step_minutes=30)
    console.print("[bold cyan]run[/bold cyan]:", res)


@app.command("reliability")
def reliability_cmd() -> None:
    """Ringkasan reliabilitas (kalibrasi isotonik & analisis alarm circular-shift)."""
    console.print("[bold cyan]reliability[/bold cyan]: calibration & 200-shift alarm evaluation computed inside `run` and exported via `export`.")


@app.command("export")
def export_cmd() -> None:
    """Ekspor seluruh artefak JSON tervalidasi skema ke dashboard/public/data/."""
    res = export_dashboard(root())
    console.print("[bold cyan]export[/bold cyan]:", res)


@app.command("all")
def all_cmd() -> None:
    """Jalankan seluruh pipeline end-to-end: acquire -> profile -> normalize -> label -> decide -> run -> export."""
    project = root()
    console.rule("[bold blue]GUARD-REPA Pipeline End-to-End")
    console.print("1/7 acquire...", run_acquire(project))
    p = run_profile(project)
    console.print("2/7 profile...", {"n_wells": p["n_wells"], "n_points": p["n_points"]})
    n = run_normalize(project)
    console.print("3/7 normalize...", {"wells_written": n["wells_written"], "ddr_activity_rows": n["ddr_activity_rows"]})
    l = build_events_ledger(project)
    console.print("4/7 label...", l)
    cat = build_catalog(project)
    dp = generate_decision_points(project, step_minutes=30)
    console.print("5/7 decide...", {**cat, **dp})
    r = run_experiments(project, step_minutes=30)
    console.print("6/7 run...", r)
    ex = export_dashboard(project)
    console.print("7/7 export...", ex)
    console.rule("[bold green]Pipeline selesai sukses!")


if __name__ == "__main__":
    app()
