"""Load .rwfs watch face project files."""

from __future__ import annotations

import json
from pathlib import Path

from project.schema import WatchFaceProject


def load_project(path: str | Path) -> WatchFaceProject:
    """Read and validate a .rwfs JSON project file."""
    project_path = Path(path)
    raw_text = project_path.read_text(encoding="utf-8")
    data = json.loads(raw_text)
    return WatchFaceProject.model_validate(data)
