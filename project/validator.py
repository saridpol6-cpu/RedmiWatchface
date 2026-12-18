"""Validation rules for .rwfs watch face projects against a DeviceProfile."""

from __future__ import annotations

from dataclasses import dataclass

from device.redmi_watch_5_lite import DeviceProfile, get_default_device_profile
from project.schema import WatchFaceLayer, WatchFaceProject


@dataclass(frozen=True)
class ValidationIssue:
    """A single validation error or warning for a watch face project."""

    severity: str  # "error" or "warning"
    code: str
    message: str
    layer_id: str | None = None


def _check_layers(
    layers: list[WatchFaceLayer],
    canvas_w: int,
    canvas_h: int,
    safe_margin: int,
    scope: str,
) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    seen_ids: set[str] = set()
    for layer in layers:
        if layer.id in seen_ids:
            issues.append(
                ValidationIssue(
                    severity="error",
                    code="DUPLICATE_LAYER_ID",
                    message=f"Duplicate layer id '{layer.id}' in {scope} canvas.",
                    layer_id=layer.id,
                )
            )
        seen_ids.add(layer.id)

        if (
            layer.x < 0
            or layer.y < 0
            or layer.x + layer.width > canvas_w
            or layer.y + layer.height > canvas_h
        ):
            issues.append(
                ValidationIssue(
                    severity="warning",
                    code="LAYER_CLIPPED",
                    message=(
                        f"Layer '{layer.id}' extends outside the {canvas_w}x{canvas_h} "
                        f"{scope} canvas."
                    ),
                    layer_id=layer.id,
                )
            )
        elif safe_margin > 0 and (
            layer.x < safe_margin
            or layer.y < safe_margin
            or layer.x + layer.width > canvas_w - safe_margin
            or layer.y + layer.height > canvas_h - safe_margin
        ):
            issues.append(
                ValidationIssue(
                    severity="warning",
                    code="SAFE_AREA_MARGIN",
                    message=(
                        f"Layer '{layer.id}' enters the {safe_margin}px safe-area margin "
                        f"on {scope} canvas."
                    ),
                    layer_id=layer.id,
                )
            )
    return issues


def validate_project(
    project: WatchFaceProject,
    profile: DeviceProfile | None = None,
) -> list[ValidationIssue]:
    """Validate canvas geometry, layers, AOD rules, and asset references."""
    target_profile = profile or get_default_device_profile()
    issues: list[ValidationIssue] = []

    if (
        project.canvas.width != target_profile.display.width
        or project.canvas.height != target_profile.display.height
    ):
        issues.append(
            ValidationIssue(
                severity="error",
                code="CANVAS_RESOLUTION_MISMATCH",
                message=(
                    f"Project canvas is {project.canvas.width}x{project.canvas.height}, "
                    f"expected {target_profile.display.width}x{target_profile.display.height} "
                    f"for '{target_profile.id}'."
                ),
            )
        )

    issues.extend(
        _check_layers(
            project.layers,
            project.canvas.width,
            project.canvas.height,
            target_profile.constraints.safe_area_margin_px,
            scope="active",
        )
    )

    if project.aod.enabled:
        if project.aod.background_color.upper() != "#000000":
            issues.append(
                ValidationIssue(
                    severity="warning",
                    code="AOD_NON_BLACK_BACKGROUND",
                    message=(
                        "AOD background should be pure black (#000000) "
                        "for AMOLED power/burn-in."
                    ),
                )
            )
        issues.extend(
            _check_layers(
                project.aod.layers,
                project.canvas.width,
                project.canvas.height,
                target_profile.constraints.safe_area_margin_px,
                scope="aod",
            )
        )

    for layer in [*project.layers, *project.aod.layers]:
        if layer.asset_ref and layer.asset_ref not in project.images:
            issues.append(
                ValidationIssue(
                    severity="error",
                    code="MISSING_ASSET_REF",
                    message=(
                        f"Layer '{layer.id}' references missing image asset "
                        f"'{layer.asset_ref}'."
                    ),
                    layer_id=layer.id,
                )
            )
        if layer.font_ref and layer.font_ref not in project.fonts:
            issues.append(
                ValidationIssue(
                    severity="error",
                    code="MISSING_FONT_REF",
                    message=f"Layer '{layer.id}' references missing font '{layer.font_ref}'.",
                    layer_id=layer.id,
                )
            )

    return issues
