"""Device installer research module (Phase 4 — Research Mode only).

No unverified Bluetooth commands or authentication bypasses are implemented here.
"""

from installer.bluetooth import (
    XIAOMI_COMPANY_ID,
    DiscoveredWatchDevice,
    GattCharacteristicInfo,
    GattInspectionResult,
    GattServiceInfo,
    InstallerMode,
    InstallerStatus,
    classify_ble_device,
    decode_standard_characteristic,
    get_installer_status,
    inspect_ble_device_gatt,
    inspect_ble_device_gatt_sync,
    is_bleak_available,
    scan_any_bluetooth_devices_sync,
    scan_ble_devices,
    scan_ble_devices_sync,
    scan_classic_bluetooth_devices,
)
from installer.pairing import PairingReadiness, get_pairing_readiness
from installer.transfer import TransferBlockedError, ensure_transfer_allowed

__all__ = [
    "DiscoveredWatchDevice",
    "GattCharacteristicInfo",
    "GattInspectionResult",
    "GattServiceInfo",
    "InstallerMode",
    "InstallerStatus",
    "PairingReadiness",
    "TransferBlockedError",
    "XIAOMI_COMPANY_ID",
    "classify_ble_device",
    "decode_standard_characteristic",
    "ensure_transfer_allowed",
    "get_installer_status",
    "get_pairing_readiness",
    "inspect_ble_device_gatt",
    "inspect_ble_device_gatt_sync",
    "is_bleak_available",
    "scan_any_bluetooth_devices_sync",
    "scan_ble_devices",
    "scan_ble_devices_sync",
    "scan_classic_bluetooth_devices",
]
