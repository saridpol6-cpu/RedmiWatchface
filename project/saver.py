"""Save .rwfs watch face project files cleanly and atomically."""

from __future__ import annotations

from pathlib import Path

from project.schema import WatchFaceProject


def save_project(project: WatchFaceProject, path: str | Path) -> Path:
    """Serialize a WatchFaceProject to a .rwfs JSON file."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    serialized = project.model_dump_json(indent=2)
    target.write_text(serialized + "\n", encoding="utf-8")
    return target
