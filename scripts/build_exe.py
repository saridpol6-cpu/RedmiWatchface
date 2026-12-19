"""Build the standalone Windows desktop executable via PyInstaller (Phase 5).

Produces `dist/RedmiWatchFaceStudio/RedmiWatchFaceStudio.exe` (onedir mode)
with bundled `templates/` and `device/device_profiles.json` assets.
Build outputs (`dist/`, `build/`, `*.spec`) are git-ignored.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
APP_NAME = "RedmiWatchFaceStudio"
ENTRY_SCRIPT = ROOT_DIR / "app" / "main.py"
DEFAULT_DIST_DIR = ROOT_DIR / "dist"
DEFAULT_WORK_DIR = ROOT_DIR / "pyinstaller_build"


def required_data_entries() -> list[tuple[Path, str]]:
    """Return `(source_path, bundle_dest)` pairs required by the desktop app."""
    entries: list[tuple[Path, str]] = [
        (ROOT_DIR / "templates", "templates"),
        (ROOT_DIR / "device" / "device_profiles.json", "device"),
    ]
    for ezip_candidate in (
        ROOT_DIR / "tools" / "ezip.exe",
        ROOT_DIR / "device_dumps" / "sifli_ezip" / "ezip.exe",
    ):
        if ezip_candidate.is_file():
            entries.append((ezip_candidate, "tools"))
            break
    return entries


def build_pyinstaller_args(
    *,
    dist_dir: Path = DEFAULT_DIST_DIR,
    work_dir: Path = DEFAULT_WORK_DIR,
    clean: bool = True,
) -> list[str]:
    """Build the PyInstaller CLI invocation list."""
    args = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--windowed",
        "--onedir",
        "--name",
        APP_NAME,
        "--distpath",
        str(dist_dir),
        "--workpath",
        str(work_dir),
        "--specpath",
        str(work_dir),
        "--paths",
        str(ROOT_DIR),
    ]
    if clean:
        args.append("--clean")
    for src, dest in required_data_entries():
        args.extend(["--add-data", f"{src}{os.pathsep}{dest}"])
    args.append(str(ENTRY_SCRIPT))
    return args


def _main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Build RedmiWatchFaceStudio.exe using PyInstaller (Phase 5)."
    )
    parser.add_argument("--dry-run", action="store_true", help="Print command without building.")
    parser.add_argument(
        "--no-clean",
        action="store_true",
        help="Reuse cached PyInstaller work dir.",
    )
    args = parser.parse_args(argv)

    missing = [str(src) for src, _ in required_data_entries() if not src.exists()]
    if missing:
        print(f"Missing required assets: {missing}", file=sys.stderr)
        return 1

    cmd = build_pyinstaller_args(clean=not args.no_clean)
    print("PyInstaller command:", " ".join(cmd))
    if args.dry_run:
        return 0

    proc = subprocess.run(cmd, cwd=str(ROOT_DIR), check=False)
    if proc.returncode != 0:
        return proc.returncode

    exe_path = DEFAULT_DIST_DIR / APP_NAME / f"{APP_NAME}.exe"
    if not exe_path.is_file():
        print(f"Build completed but expected executable not found: {exe_path}", file=sys.stderr)
        return 1

    size_mb = exe_path.stat().st_size / (1024 * 1024)
    print(f"Built executable: {exe_path} ({size_mb:.2f} MB)")
    return 0


if __name__ == "__main__":
    sys.exit(_main())
