"""Tests for Phase 5 PyInstaller packaging script configuration."""

from pathlib import Path

from scripts.build_exe import (
    APP_NAME,
    ENTRY_SCRIPT,
    build_pyinstaller_args,
    required_data_entries,
)


def test_packaging_entry_and_assets_exist() -> None:
    assert APP_NAME == "RedmiWatchFaceStudio"
    assert ENTRY_SCRIPT.is_file()
    entries = required_data_entries()
    assert len(entries) >= 2
    for src, dest in entries:
        assert src.exists(), f"Missing asset for packaging: {src}"
        assert dest


def test_build_pyinstaller_args_contains_required_flags(tmp_path: Path) -> None:
    cmd = build_pyinstaller_args(
        dist_dir=tmp_path / "dist",
        work_dir=tmp_path / "work",
        clean=False,
    )
    assert "PyInstaller" in cmd
    assert "--windowed" in cmd
    assert "--onedir" in cmd
    assert "--name" in cmd
    assert "--add-data" in cmd
    assert str(ENTRY_SCRIPT) == cmd[-1]
