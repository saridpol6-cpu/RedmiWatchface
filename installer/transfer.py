"""Watch face transfer guardrails (Phase 4 — Research Mode only)."""

from __future__ import annotations

from pathlib import Path

from installer.bluetooth import get_installer_status


class TransferBlockedError(RuntimeError):
    """Raised whenever a transfer is attempted before protocol verification."""


def ensure_transfer_allowed(binary_path: str | Path) -> None:
    """Verify safety preconditions before any BLE transfer may occur.

    Currently always raises `TransferBlockedError` because `protocol_verified`
    and `can_transfer` are False.
    """
    status = get_installer_status()
    if not status.can_transfer or not status.protocol_verified:
        raise TransferBlockedError(
            f"Blocked transfer of '{Path(binary_path).name}': {status.summary}"
        )
