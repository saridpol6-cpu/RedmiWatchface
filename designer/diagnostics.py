"""Project diagnostics: schema validation + preview-based AOD checks."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from device.redmi_watch_5_lite import DeviceProfile, get_default_device_profile
from project.schema import DataBindingStatus, WatchFaceProject
from project.validator import ValidationIssue, validate_project
from renderer.engine import compute_lit_pixel_ratio, render_project
from renderer.preview import SimulatedData

# Fixed reference time so AOD lit-pixel measurements are reproducible.
_REFERENCE_TIME = datetime(2026, 1, 1, 10, 8, 36)


@dataclass(frozen=True)
class DiagnosticsReport:
    issues: list[ValidationIssue] = field(default_factory=list)
    aod_lit_ratio: float | None = None

    @property
    def error_count(self) -> int:
        return sum(1 for issue in self.issues if issue.severity == "error")

    @property
    def warning_count(self) -> int:
        return sum(1 for issue in self.issues if issue.severity == "warning")


def collect_diagnostics(
    project: WatchFaceProject,
    profile: DeviceProfile | None = None,
    base_dir: Path | None = None,
) -> DiagnosticsReport:
    target = profile or get_default_device_profile()
    issues = list(validate_project(project, target))

    aod_ratio: float | None = None
    if project.aod.enabled:
        frame = render_project(
            project, SimulatedData(now=_REFERENCE_TIME), mode="aod", base_dir=base_dir
        )
        aod_ratio = compute_lit_pixel_ratio(frame)
        limit = target.constraints.aod_max_lit_pixel_ratio
        if aod_ratio > limit:
            issues.append(
                ValidationIssue(
                    severity="warning",
                    code="AOD_LIT_RATIO_HIGH",
                    message=(
                        f"AOD lights {aod_ratio:.1%} of pixels (guideline <= {limit:.0%}); "
                        "reduce bright areas to limit burn-in and power use."
                    ),
                )
            )

    unverified = [
        lyr.id
        for lyr in [*project.layers, *project.aod.layers]
        if lyr.binding is not None and lyr.binding.status != DataBindingStatus.VERIFIED
    ]
    if unverified:
        issues.append(
            ValidationIssue(
                severity="info",
                code="DATA_BINDING_SIMULATED",
                message=(
                    f"{len(unverified)} data binding(s) are simulated only; firmware support "
                    "on a real Redmi Watch 5 Lite is not verified yet."
                ),
            )
        )
    return DiagnosticsReport(issues=issues, aod_lit_ratio=aod_ratio)
