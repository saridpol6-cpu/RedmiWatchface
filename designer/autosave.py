"""Autosave of open projects to a per-user directory (never overwrites user files)."""

from __future__ import annotations

import os
import re
from pathlib import Path

from designer.document import EditorDocument
from project.saver import save_project


def default_autosave_dir() -> Path:
    base = os.environ.get("LOCALAPPDATA")
    root = Path(base) if base else Path.home() / ".local" / "share"
    return root / "RedmiWatchFaceStudio" / "autosave"


class AutosaveManager:
    """Writes `<name>.autosave.rwfs` copies without touching the document state."""

    def __init__(self, directory: Path) -> None:
        self.directory = Path(directory)

    def target_for(self, document: EditorDocument) -> Path:
        stem = document.path.stem if document.path else document.display_name
        safe = re.sub(r"[^A-Za-z0-9_.-]+", "_", stem).strip("_") or "untitled"
        return self.directory / f"{safe}.autosave.rwfs"

    def autosave(self, document: EditorDocument) -> Path:
        target = self.target_for(document)
        save_project(document.project, target)
        return target
