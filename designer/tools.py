"""Alignment and distribution tools for watch face layers (Qt-free)."""

from __future__ import annotations

from typing import Literal

from designer.document import EditorDocument, GeometryChange, Scope

AlignMode = Literal[
    "left",
    "hcenter",
    "right",
    "top",
    "vcenter",
    "bottom",
    "canvas_center",
]
DistributeAxis = Literal["horizontal", "vertical"]


def align_layers(
    document: EditorDocument,
    scope: Scope,
    layer_ids: list[str],
    mode: AlignMode,
) -> bool:
    """Align selected layers.

    When a single layer is selected, it is aligned against the canvas bounds.
    When multiple layers are selected, they are aligned to their shared bounding box
    (except `canvas_center`, which centres each layer on the canvas).
    """
    selected = [
        lyr
        for lyr in document.layers(scope)
        if lyr.id in set(layer_ids) and not lyr.locked
    ]
    if not selected:
        return False

    canvas_w = document.project.canvas.width
    canvas_h = document.project.canvas.height

    if len(selected) == 1 or mode == "canvas_center":
        min_x, max_x = 0, canvas_w
        min_y, max_y = 0, canvas_h
    else:
        min_x = min(lyr.x for lyr in selected)
        max_x = max(lyr.x + lyr.width for lyr in selected)
        min_y = min(lyr.y for lyr in selected)
        max_y = max(lyr.y + lyr.height for lyr in selected)

    mid_x = (min_x + max_x) / 2
    mid_y = (min_y + max_y) / 2

    changes: list[GeometryChange] = []
    for lyr in selected:
        x, y = lyr.x, lyr.y
        if mode == "left":
            x = min_x
        elif mode == "hcenter":
            x = round(mid_x - lyr.width / 2)
        elif mode == "right":
            x = max_x - lyr.width
        elif mode == "top":
            y = min_y
        elif mode == "vcenter":
            y = round(mid_y - lyr.height / 2)
        elif mode == "bottom":
            y = max_y - lyr.height
        elif mode == "canvas_center":
            x = round(canvas_w / 2 - lyr.width / 2)
            y = round(canvas_h / 2 - lyr.height / 2)
        changes.append((lyr.id, x, y, lyr.width, lyr.height))

    return document.set_geometries(scope, changes)


def distribute_layers(
    document: EditorDocument,
    scope: Scope,
    layer_ids: list[str],
    axis: DistributeAxis,
) -> bool:
    """Evenly distribute 3 or more unlocked layers along an axis by centre."""
    selected = [
        lyr
        for lyr in document.layers(scope)
        if lyr.id in set(layer_ids) and not lyr.locked
    ]
    if len(selected) < 3:
        return False

    changes: list[GeometryChange] = []
    if axis == "horizontal":
        ordered = sorted(selected, key=lambda lyr: lyr.x + lyr.width / 2)
        first_c = ordered[0].x + ordered[0].width / 2
        last_c = ordered[-1].x + ordered[-1].width / 2
        step = (last_c - first_c) / (len(ordered) - 1)
        for index, lyr in enumerate(ordered):
            target_c = first_c + index * step
            new_x = round(target_c - lyr.width / 2)
            changes.append((lyr.id, new_x, lyr.y, lyr.width, lyr.height))
    else:
        ordered = sorted(selected, key=lambda lyr: lyr.y + lyr.height / 2)
        first_c = ordered[0].y + ordered[0].height / 2
        last_c = ordered[-1].y + ordered[-1].height / 2
        step = (last_c - first_c) / (len(ordered) - 1)
        for index, lyr in enumerate(ordered):
            target_c = first_c + index * step
            new_y = round(target_c - lyr.height / 2)
            changes.append((lyr.id, lyr.x, new_y, lyr.width, lyr.height))

    return document.set_geometries(scope, changes)
