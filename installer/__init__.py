"""Device installer research module (Phase 4 — Research Mode only).

No unverified Bluetooth commands or authentication bypasses are implemented here.
"""

from installer.bluetooth import (
    XIAOMI_COMPANY_ID,
    DiscoveredWatchDevice,
    InstallerMode,
    InstallerStatus,
    classify_ble_device,
    get_installer_status,
    is_bleak_available,
    scan_ble_devices,
    scan_ble_devices_sync,
)
from installer.pairing import PairingReadiness, get_pairing_readiness
from installer.transfer import TransferBlockedError, ensure_transfer_allowed

__all__ = [
    "DiscoveredWatchDevice",
    "InstallerMode",
    "InstallerStatus",
    "PairingReadiness",
    "TransferBlockedError",
    "XIAOMI_COMPANY_ID",
    "classify_ble_device",
    "ensure_transfer_allowed",
    "get_installer_status",
    "get_pairing_readiness",
    "is_bleak_available",
    "scan_ble_devices",
    "scan_ble_devices_sync",
]
