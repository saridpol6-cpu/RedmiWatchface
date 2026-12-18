"""Qt-free editor document model with snapshot-based undo/redo.

All mutations go through this class so that the GUI, tests and future tools
share one source of truth. Each mutation validates through the `.rwfs`
Pydantic schema before it is committed.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable
from datetime import datetime
from pathlib import Path
from typing import Literal

from components.registry import create_layer
from device.redmi_watch_5_lite import DeviceProfile, get_default_device_profile
from project.loader import load_project
from project.saver import save_project
from project.schema import (
    CanvasConfig,
    LayerType,
    ProjectMetadata,
    WatchFaceLayer,
    WatchFaceProject,
)
from project.validator import ValidationIssue, validate_project
from renderer.images import load_asset_image

Scope = Literal["active", "aod"]
GeometryChange = tuple[str, int, int, int, int]

DEFAULT_TEMPLATE_PATH = (
    Path(__file__).resolve().parents[1] / "templates" / "default_digital_410x502.rwfs"
)

_PROJECT_FIELDS_METADATA = ("name", "author", "version", "description")


def _now_iso() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


class EditorDocument:
    """An open watch face project plus undo/redo history and dirty state."""

    MAX_UNDO = 200

    def __init__(self, project: WatchFaceProject, path: str | Path | None = None) -> None:
        self.project = project
        self.path: Path | None = Path(path) if path else None
        self._dirty = False
        self._undo: list[WatchFaceProject] = []
        self._redo: list[WatchFaceProject] = []
        self._listeners: list[Callable[[], None]] = []

    # ------------------------------------------------------------------ factories
    @classmethod
    def new_blank(
        cls, name: str = "Untitled Watch Face", profile: DeviceProfile | None = None
    ) -> EditorDocument:
        target = profile or get_default_device_profile()
        project = WatchFaceProject(
            device_profile_id=target.id,
            metadata=ProjectMetadata(name=name, created_at=_now_iso()),
            canvas=CanvasConfig(width=target.display.width, height=target.display.height),
        )
        return cls(project)

    @classmethod
    def from_template(cls, template_path: str | Path = DEFAULT_TEMPLATE_PATH) -> EditorDocument:
        project = load_project(template_path)
        project.metadata.created_at = _now_iso()
        return cls(project)

    @classmethod
    def open(cls, path: str | Path) -> EditorDocument:
        return cls(load_project(path), path)

    # ------------------------------------------------------------------ state
    @property
    def dirty(self) -> bool:
        return self._dirty

    @property
    def can_undo(self) -> bool:
        return bool(self._undo)

    @property
    def can_redo(self) -> bool:
        return bool(self._redo)

    @property
    def base_dir(self) -> Path | None:
        return self.path.parent if self.path else None

    @property
    def display_name(self) -> str:
        return self.project.metadata.name

    def add_listener(self, callback: Callable[[], None]) -> None:
        self._listeners.append(callback)

    def _notify(self) -> None:
        for callback in list(self._listeners):
            callback()

    def _working_copy(self) -> WatchFaceProject:
        return self.project.model_copy(deep=True)

    def _commit(self, new_project: WatchFaceProject) -> None:
        self._undo.append(self.project)
        if len(self._undo) > self.MAX_UNDO:
            del self._undo[0]
        self._redo.clear()
        self.project = new_project
        self._dirty = True
        self._notify()

    # ------------------------------------------------------------------ queries
    def layers(self, scope: Scope, project: WatchFaceProject | None = None) -> list[WatchFaceLayer]:
        target = project or self.project
        return target.aod.layers if scope == "aod" else target.layers

    def find_layer(self, layer_id: str, scope: Scope) -> WatchFaceLayer | None:
        return next((lyr for lyr in self.layers(scope) if lyr.id == layer_id), None)

    def _all_ids(self, project: WatchFaceProject) -> set[str]:
        return {lyr.id for lyr in project.layers} | {lyr.id for lyr in project.aod.layers}

    def _unique_id(self, prefix: str, project: WatchFaceProject) -> str:
        existing = self._all_ids(project)
        n = 1
        while f"{prefix}_{n}" in existing:
            n += 1
        return f"{prefix}_{n}"

    @staticmethod
    def _next_z(layers: list[WatchFaceLayer]) -> int:
        return max((lyr.z_index for lyr in layers), default=0) + 10

    # ------------------------------------------------------------------ layer edits
    def add_layer(
        self,
        layer_type: LayerType,
        scope: Scope = "active",
        center: tuple[int, int] | None = None,
    ) -> WatchFaceLayer:
        copy = self._working_copy()
        layers = self.layers(scope, copy)
        layer = create_layer(
            layer_type,
            self._unique_id(layer_type.value, copy),
            center=center,
            canvas_size=(copy.canvas.width, copy.canvas.height),
        )
        layer.z_index = self._next_z(layers)
        layers.append(layer)
        self._commit(copy)
        return layer

    def add_image_layer(
        self, asset_key: str, scope: Scope = "active", center: tuple[int, int] | None = None
    ) -> WatchFaceLayer:
        if asset_key not in self.project.images:
            raise KeyError(f"Unknown image asset '{asset_key}'")
        copy = self._working_copy()
        img = load_asset_image(copy.images[asset_key], self.base_dir)
        size = (img.width, img.height) if img is not None else None
        layers = self.layers(scope, copy)
        layer = create_layer(
            LayerType.IMAGE,
            self._unique_id("image", copy),
            center=center,
            canvas_size=(copy.canvas.width, copy.canvas.height),
            size=size,
            name=asset_key,
        )
        layer.asset_ref = asset_key
        layer.z_index = self._next_z(layers)
        layers.append(layer)
        self._commit(copy)
        return layer

    def duplicate_layer(self, layer_id: str, scope: Scope) -> WatchFaceLayer | None:
        source = self.find_layer(layer_id, scope)
        if source is None:
            return None
        copy = self._working_copy()
        layers = self.layers(scope, copy)
        clone = source.model_copy(deep=True)
        clone.id = self._unique_id(source.type.value, copy)
        clone.name = f"{source.name} copy"
        clone.x += 10
        clone.y += 10
        clone.z_index = self._next_z(layers)
        layers.append(clone)
        self._commit(copy)
        return clone

    def remove_layers(self, scope: Scope, layer_ids: Iterable[str]) -> int:
        targets = set(layer_ids)
        copy = self._working_copy()
        layers = self.layers(scope, copy)
        kept = [lyr for lyr in layers if lyr.id not in targets]
        removed = len(layers) - len(kept)
        if removed:
            layers[:] = kept
            self._commit(copy)
        return removed

    def update_layer(self, layer_id: str, scope: Scope, **changes: object) -> WatchFaceLayer:
        """Apply validated field changes to a layer as one undo step.

        Raises KeyError for unknown layers and pydantic.ValidationError for bad values.
        """
        copy = self._working_copy()
        layers = self.layers(scope, copy)
        index = next((i for i, lyr in enumerate(layers) if lyr.id == layer_id), None)
        if index is None:
            raise KeyError(f"Unknown layer '{layer_id}' in {scope} scope")
        merged = layers[index].model_dump()
        merged.update(changes)
        merged["id"] = layer_id  # ids are immutable
        updated = WatchFaceLayer.model_validate(merged)
        if updated == layers[index]:
            return updated
        layers[index] = updated
        self._commit(copy)
        return updated

    def set_geometries(self, scope: Scope, changes: Iterable[GeometryChange]) -> bool:
        """Move/resize several layers as a single undo step."""
        copy = self._working_copy()
        layers = self.layers(scope, copy)
        by_id = {lyr.id: i for i, lyr in enumerate(layers)}
        changed = False
        for layer_id, x, y, w, h in changes:
            index = by_id.get(layer_id)
            if index is None:
                continue
            merged = layers[index].model_dump()
            merged.update({"x": int(x), "y": int(y), "width": int(w), "height": int(h)})
            updated = WatchFaceLayer.model_validate(merged)
            if updated != layers[index]:
                layers[index] = updated
                changed = True
        if changed:
            self._commit(copy)
        return changed

    def move_layer_z(self, layer_id: str, scope: Scope, delta: int) -> bool:
        """Move a layer up (+1) or down (-1) in paint order and renormalise z_index."""
        copy = self._working_copy()
        layers = self.layers(scope, copy)
        ordered = [lyr for _, lyr in sorted(enumerate(layers), key=lambda p: (p[1].z_index, p[0]))]
        pos = next((i for i, lyr in enumerate(ordered) if lyr.id == layer_id), None)
        if pos is None:
            return False
        new_pos = max(0, min(len(ordered) - 1, pos + delta))
        if new_pos == pos:
            return False
        ordered.insert(new_pos, ordered.pop(pos))
        for i, lyr in enumerate(ordered):
            lyr.z_index = (i + 1) * 10
        layers[:] = ordered
        self._commit(copy)
        return True

    # ------------------------------------------------------------------ project edits
    def update_project(self, **changes: object) -> None:
        """Update metadata / canvas background / AOD settings as one undo step.

        Supported keys: name, author, version, description, background_color,
        aod_enabled, aod_background_color, aod_burn_in_protection.
        """
        data = self.project.model_dump()
        for key, value in changes.items():
            if key in _PROJECT_FIELDS_METADATA:
                data["metadata"][key] = value
            elif key == "background_color":
                data["canvas"]["background_color"] = value
            elif key == "aod_enabled":
                data["aod"]["enabled"] = bool(value)
            elif key == "aod_background_color":
                data["aod"]["background_color"] = value
            elif key == "aod_burn_in_protection":
                data["aod"]["burn_in_protection"] = bool(value)
            else:
                raise KeyError(f"Unsupported project field '{key}'")
        updated = WatchFaceProject.model_validate(data)
        if updated != self.project:
            self._commit(updated)

    def add_image_asset(self, name: str, value: str) -> str:
        """Register an image asset (data URI or path) and return its unique key."""
        stem = re.sub(r"[^A-Za-z0-9_.-]+", "_", Path(name).stem).strip("_") or "image"
        key = stem
        n = 2
        while key in self.project.images:
            key = f"{stem}_{n}"
            n += 1
        copy = self._working_copy()
        copy.images[key] = value
        self._commit(copy)
        return key

    def remove_image_asset(self, key: str) -> None:
        users = [
            lyr.id for lyr in [*self.project.layers, *self.project.aod.layers]
            if lyr.asset_ref == key
        ]
        if users:
            raise ValueError(f"Image '{key}' is still used by layers: {', '.join(users)}")
        if key not in self.project.images:
            return
        copy = self._working_copy()
        del copy.images[key]
        self._commit(copy)

    def add_font_asset(self, name: str, value: str) -> str:
        """Register a font asset (data URI or path) and return its unique key."""
        stem = re.sub(r"[^A-Za-z0-9_.-]+", "_", Path(name).stem).strip("_") or "font"
        key = stem
        n = 2
        while key in self.project.fonts:
            key = f"{stem}_{n}"
            n += 1
        copy = self._working_copy()
        copy.fonts[key] = value
        self._commit(copy)
        return key

    def remove_font_asset(self, key: str) -> None:
        users = [
            lyr.id for lyr in [*self.project.layers, *self.project.aod.layers]
            if lyr.font_ref == key
        ]
        if users:
            raise ValueError(f"Font '{key}' is still used by layers: {', '.join(users)}")
        if key not in self.project.fonts:
            return
        copy = self._working_copy()
        del copy.fonts[key]
        self._commit(copy)

    # ------------------------------------------------------------------ history
    def undo(self) -> bool:
        if not self._undo:
            return False
        self._redo.append(self.project)
        self.project = self._undo.pop()
        self._dirty = True
        self._notify()
        return True

    def redo(self) -> bool:
        if not self._redo:
            return False
        self._undo.append(self.project)
        self.project = self._redo.pop()
        self._dirty = True
        self._notify()
        return True

    # ------------------------------------------------------------------ persistence
    def save(self, path: str | Path | None = None) -> Path:
        target = Path(path) if path else self.path
        if target is None:
            raise ValueError("No file path given for an unsaved project")
        self.project.metadata.updated_at = _now_iso()
        save_project(self.project, target)
        self.path = target
        self._dirty = False
        self._notify()
        return target

    def validate(self, profile: DeviceProfile | None = None) -> list[ValidationIssue]:
        return validate_project(self.project, profile)
