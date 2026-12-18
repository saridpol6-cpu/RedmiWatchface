"""BLE Research Mode status and safety guardrails for Redmi Watch 5 Lite."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class InstallerMode(str, Enum):
    """Supported execution modes for the device installer module."""

    RESEARCH = "research"
    DISABLED = "disabled"


@dataclass(frozen=True)
class InstallerStatus:
    """Explicit readiness state of the independent BLE installer."""

    mode: InstallerMode
    protocol_verified: bool
    can_transfer: bool
    summary: str


def get_installer_status() -> InstallerStatus:
    """Return current safety-gated installer status."""
    return InstallerStatus(
        mode=InstallerMode.RESEARCH,
        protocol_verified=False,
        can_transfer=False,
        summary=(
            "Installer is locked to Research Mode: Xiaomi Protobuf BLE pairing and "
            "watch face transfer protocol for Redmi Watch 5 Lite are not yet verified."
        ),
    )
