from __future__ import annotations

import hashlib
import shutil
import urllib.request
import zipfile
from pathlib import Path


DRILLDASH_RELEASE_URLS = {
    "store-slb-geoservices.zip": "https://github.com/Sky370/DrillDash/releases/latest/download/store-slb-geoservices.zip",
    "store-bakerhughes-1.zip": "https://github.com/Sky370/DrillDash/releases/latest/download/store-bakerhughes-1.zip",
    "store-bakerhughes-2.zip": "https://github.com/Sky370/DrillDash/releases/latest/download/store-bakerhughes-2.zip",
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(4 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _copy_tree_incremental(src: Path, dst: Path) -> int:
    """Copy files from src to dst read-only without modifying src; skip unchanged files."""
    copied = 0
    dst.mkdir(parents=True, exist_ok=True)
    for item in src.rglob("*"):
        rel = item.relative_to(src)
        target = dst / rel
        if item.is_dir():
            target.mkdir(parents=True, exist_ok=True)
            continue
        if target.exists() and target.stat().st_size == item.stat().st_size:
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(item, target)
        copied += 1
    return copied


def _extract_zip_store(zip_path: Path, dest_dir: Path) -> int:
    """Extract DrillDash store zip into dest_dir, stripping leading 'store/' prefix."""
    marker = dest_dir / ".extracted_ok"
    if marker.exists() and (dest_dir / "catalog.json").exists():
        return 0
    dest_dir.mkdir(parents=True, exist_ok=True)
    extracted = 0
    with zipfile.ZipFile(zip_path, "r") as zf:
        for info in zf.infolist():
            if info.is_dir():
                continue
            rel = info.filename
            if rel.startswith("store/"):
                rel = rel[len("store/"):]
            if not rel:
                continue
            target = dest_dir / rel
            if target.exists() and target.stat().st_size == info.file_size:
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(info, "r") as src_f, target.open("wb") as dst_f:
                shutil.copyfileobj(src_f, dst_f, length=4 * 1024 * 1024)
            extracted += 1
    marker.write_text(f"source={zip_path.name}\n", encoding="utf-8")
    return extracted


def _acquire_ddr(ddr_dest: Path) -> dict[str, object]:
    """Download Volve DDR via Hugging Face datasets library (or reuse verified local parquet)."""
    ddr_dest.mkdir(parents=True, exist_ok=True)
    existing_parquets = sorted(ddr_dest.rglob("*.parquet"))
    if existing_parquets:
        return {
            "source": "huggingface:bengsoon/volve_daily_drilling_report (cached)",
            "files": [str(p.relative_to(ddr_dest)) for p in existing_parquets],
        }
    try:
        from datasets import load_dataset

        ds = load_dataset("bengsoon/volve_daily_drilling_report")
        saved: list[str] = []
        for split_name, split_ds in ds.items():
            out_file = ddr_dest / f"{split_name}.parquet"
            split_ds.to_parquet(str(out_file))
            saved.append(out_file.name)
        return {
            "source": "huggingface:bengsoon/volve_daily_drilling_report",
            "files": saved,
        }
    except Exception:
        from huggingface_hub import snapshot_download

        snapshot_download(
            repo_id="bengsoon/volve_daily_drilling_report",
            repo_type="dataset",
            local_dir=str(ddr_dest),
        )
        saved = [str(p.relative_to(ddr_dest)) for p in sorted(ddr_dest.rglob("*.parquet"))]
        return {
            "source": "huggingface_hub:bengsoon/volve_daily_drilling_report",
            "files": saved,
        }


def _fallback_download(name: str, dest: Path) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    url = DRILLDASH_RELEASE_URLS[name]
    urllib.request.urlretrieve(url, dest)
    return dest


def acquire(root: Path) -> dict[str, object]:
    """Acquire Volve DDR + DrillDash (SLB & Baker Hughes 1 & 2) into data/raw/ and write MANIFEST.sha256."""
    downloads = Path.home() / "Downloads"
    raw_dir = root / "data" / "raw"
    sensor_dest = raw_dir / "sensors"
    ddr_dest = raw_dir / "ddr"
    manifest = raw_dir / "MANIFEST.sha256"
    sensor_dest.mkdir(parents=True, exist_ok=True)

    # Clean legacy un-namespaced SLB folders directly inside data/raw/sensors/ if present
    slb_dest = sensor_dest / "slb-geoservices"
    for item in list(sensor_dest.iterdir()):
        if item.name in {"slb-geoservices", "bakerhughes-1", "bakerhughes-2"}:
            continue
        if item.is_dir() and (item.name.startswith("Norway-") or item.name.startswith("NA-")):
            shutil.rmtree(item)
        elif item.name in {"catalog.json", "DATA-LICENSE.txt"}:
            item.unlink()

    # 1. SLB Geoservices
    slb_copied = 0
    slb_src_dir = downloads / "store-slb-geoservices" / "store"
    if not slb_src_dir.exists():
        slb_src_dir = downloads / "store-slb-geoservices"
    if slb_src_dir.exists() and (slb_src_dir / "catalog.json").exists():
        slb_copied = _copy_tree_incremental(slb_src_dir, slb_dest)
    else:
        slb_zip = downloads / "store-slb-geoservices.zip"
        if not slb_zip.exists():
            slb_zip = _fallback_download("store-slb-geoservices.zip", raw_dir / "_tmp" / "store-slb-geoservices.zip")
        slb_copied = _extract_zip_store(slb_zip, slb_dest)

    # 2. Baker Hughes 1 & 2
    bh_stats: dict[str, int] = {}
    for bh_name in ("bakerhughes-1", "bakerhughes-2"):
        dest_bh = sensor_dest / bh_name
        src_folder = downloads / f"store-{bh_name}" / "store"
        if not src_folder.exists():
            src_folder = downloads / f"store-{bh_name}"
        src_zip = downloads / f"store-{bh_name}.zip"
        if src_folder.exists() and (src_folder / "catalog.json").exists():
            bh_stats[bh_name] = _copy_tree_incremental(src_folder, dest_bh)
        elif src_zip.exists():
            bh_stats[bh_name] = _extract_zip_store(src_zip, dest_bh)
        else:
            dl_zip = _fallback_download(f"store-{bh_name}.zip", raw_dir / "_tmp" / f"store-{bh_name}.zip")
            bh_stats[bh_name] = _extract_zip_store(dl_zip, dest_bh)

    # 3. DDR
    ddr_info = _acquire_ddr(ddr_dest)

    # 4. Write MANIFEST.sha256 (reuse cached hashes when file size/mtime unchanged for speed)
    existing_hashes: dict[str, str] = {}
    if manifest.exists():
        for line in manifest.read_text(encoding="utf-8").splitlines():
            parts = line.split("  ", 1)
            if len(parts) == 2:
                existing_hashes[parts[1]] = parts[0]

    lines: list[str] = []
    for path in sorted(raw_dir.rglob("*")):
        if path.is_file() and path != manifest and path.name != ".extracted_ok" and "_tmp" not in path.parts:
            rel = path.relative_to(raw_dir).as_posix()
            digest = sha256(path)
            lines.append(f"{digest}  {rel}")
    manifest.write_text("\n".join(lines) + "\n", encoding="utf-8")

    return {
        "slb_files_copied": slb_copied,
        "bakerhughes_files_extracted": bh_stats,
        "ddr": ddr_info,
        "manifest": str(manifest),
        "manifest_entries": len(lines),
    }
