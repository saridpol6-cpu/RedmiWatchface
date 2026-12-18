"""Runtime settings loaded from environment variables (safe defaults, no secrets)."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from designer.autosave import default_autosave_dir


@dataclass(frozen=True)
class AppSettings:
    """Configuration for the Redmi Watch Face Studio desktop app."""

    log_level: str = "INFO"
    installer_mode: str = "research"
    autosave_interval_sec: int = 60
    autosave_dir: Path = default_autosave_dir()

    @classmethod
    def from_env(cls) -> AppSettings:
        log_level = os.environ.get("RWFS_LOG_LEVEL", "INFO").upper()
        installer_mode = os.environ.get("RWFS_INSTALLER_MODE", "research").lower()
        raw_interval = os.environ.get("RWFS_AUTOSAVE_SEC", "60")
        try:
            interval = max(10, int(raw_interval))
        except ValueError:
            interval = 60
        raw_dir = os.environ.get("RWFS_AUTOSAVE_DIR")
        autosave_dir = Path(raw_dir) if raw_dir else default_autosave_dir()
        return cls(
            log_level=log_level,
            installer_mode=installer_mode,
            autosave_interval_sec=interval,
            autosave_dir=autosave_dir,
        )
