"""BLE Research Mode status, read-only scanner, and safety guardrails for Redmi Watch 5 Lite."""

from __future__ import annotations

import asyncio
import importlib.util
from collections.abc import Coroutine
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from enum import Enum
from typing import Literal, TypeVar

_T = TypeVar("_T")

# Bluetooth SIG Company ID for Xiaomi Inc. (0x038F = 911)
XIAOMI_COMPANY_ID = 0x038F
XIAOMI_CANDIDATE_SERVICE_PREFIXES = ("0000fee0", "0000fee1", "0000fd70", "0000fdaa")
XIAOMI_NAME_HINTS = ("redmi watch", "xiaomi", "mi watch", "watch 5")

# Standard Bluetooth SIG Read-only Device Info & Battery Characteristics
STANDARD_READ_CHARACTERISTICS: dict[str, str] = {
    "00002a00-0000-1000-8000-00805f9b34fb": "device_name",
    "00002a29-0000-1000-8000-00805f9b34fb": "manufacturer_name",
    "00002a24-0000-1000-8000-00805f9b34fb": "model_number",
    "00002a26-0000-1000-8000-00805f9b34fb": "firmware_revision",
    "00002a27-0000-1000-8000-00805f9b34fb": "hardware_revision",
    "00002a28-0000-1000-8000-00805f9b34fb": "software_revision",
    "00002a19-0000-1000-8000-00805f9b34fb": "battery_level",
}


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


@dataclass(frozen=True)
class DiscoveredWatchDevice:
    """Read-only Bluetooth (BLE or Classic) discovery summary."""

    name: str
    address: str
    rssi: int | None = None
    is_xiaomi_candidate: bool = False
    match_reason: str = ""
    service_uuids: list[str] = field(default_factory=list)
    transport: Literal["ble", "classic"] = "ble"
    connected: bool = False
    paired: bool = False


@dataclass(frozen=True)
class GattCharacteristicInfo:
    """Single GATT characteristic metadata (read-only)."""

    uuid: str
    properties: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class GattServiceInfo:
    """Single GATT service with its characteristics."""

    uuid: str
    description: str
    characteristics: list[GattCharacteristicInfo] = field(default_factory=list)


@dataclass(frozen=True)
class GattInspectionResult:
    """Result of connecting to a BLE watch and reading standard/GATT metadata."""

    address: str
    connected: bool
    device_info: dict[str, str] = field(default_factory=dict)
    services: list[GattServiceInfo] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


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


def is_bleak_available() -> bool:
    """Return True if the optional `bleak` BLE library is installed."""
    return importlib.util.find_spec("bleak") is not None


def classify_ble_device(
    *,
    name: str | None,
    address: str,
    rssi: int | None = None,
    service_uuids: list[str] | None = None,
    manufacturer_ids: set[int] | None = None,
    transport: Literal["ble", "classic"] = "ble",
    connected: bool = False,
    paired: bool = False,
) -> DiscoveredWatchDevice:
    """Classify a Bluetooth device as a Xiaomi/Redmi wearable candidate (read-only)."""
    clean_name = (name or "").strip() or "(Unknown)"
    lowered = clean_name.lower()
    uuids = [u.lower() for u in (service_uuids or [])]
    mfr_ids = manufacturer_ids or set()

    reasons: list[str] = []
    if XIAOMI_COMPANY_ID in mfr_ids:
        reasons.append("Xiaomi SIG ID (0x038F)")
    if any(u.startswith(XIAOMI_CANDIDATE_SERVICE_PREFIXES) for u in uuids):
        reasons.append("Xiaomi Wearable UUID")
    if any(hint in lowered for hint in XIAOMI_NAME_HINTS):
        reasons.append("Device Name Match")

    return DiscoveredWatchDevice(
        name=clean_name,
        address=address,
        rssi=rssi,
        is_xiaomi_candidate=bool(reasons),
        match_reason=", ".join(reasons),
        service_uuids=uuids,
        transport=transport,
        connected=connected,
        paired=paired,
    )


async def scan_ble_devices(timeout_sec: float = 5.0) -> list[DiscoveredWatchDevice]:
    """Perform a read-only BLE scan using `bleak` (never connects or writes)."""
    if not is_bleak_available():
        raise RuntimeError(
            "Optional package 'bleak' is not installed. "
            "Install it with: pip install -e \".[ble]\""
        )

    from bleak import BleakScanner

    discovered = await BleakScanner.discover(timeout=max(1.0, float(timeout_sec)), return_adv=True)
    results: list[DiscoveredWatchDevice] = []
    for device, adv in discovered.values():
        mfr_ids = set(getattr(adv, "manufacturer_data", {}).keys())
        uuids = list(getattr(adv, "service_uuids", []) or [])
        rssi = getattr(adv, "rssi", None)
        results.append(
            classify_ble_device(
                name=device.name or getattr(adv, "local_name", None),
                address=device.address,
                rssi=rssi,
                service_uuids=uuids,
                manufacturer_ids=mfr_ids,
            )
        )
    results.sort(key=lambda d: (not d.is_xiaomi_candidate, -(d.rssi or -999)))
    return results


def _run_in_worker_thread(coro: Coroutine[object, object, _T]) -> _T:
    """Run an asyncio coroutine on a clean worker thread.

    PySide6 initializes the Windows main GUI thread as COM STA, which breaks
    bleak's WinRT callbacks ('Thread is configured for Windows GUI but
    callbacks are not working'). Running on a fresh worker thread avoids STA.
    """
    with ThreadPoolExecutor(max_workers=1, thread_name_prefix="rwfs-ble") as pool:
        return pool.submit(asyncio.run, coro).result()


def scan_ble_devices_sync(timeout_sec: float = 5.0) -> list[DiscoveredWatchDevice]:
    """Synchronous wrapper around `scan_ble_devices` safe from a Qt GUI thread."""
    return _run_in_worker_thread(scan_ble_devices(timeout_sec=timeout_sec))


def scan_classic_bluetooth_devices(
    *,
    issue_inquiry: bool = True,
    timeout_multiplier: int = 2,
) -> list[DiscoveredWatchDevice]:
    """Discover paired/nearby Bluetooth Classic (BR/EDR) devices on Windows.

    Uses `bthprops.cpl` (`BluetoothFindFirstDevice`) so older `Generic Bluetooth Radio`
    adapters without BLE Central Role can still list Bluetooth devices.
    """
    import sys

    if sys.platform != "win32":
        return []

    import ctypes
    from ctypes import wintypes

    class _BluetoothSearchParams(ctypes.Structure):
        _fields_ = [
            ("dwSize", wintypes.DWORD),
            ("fReturnAuthenticated", wintypes.BOOL),
            ("fReturnRemembered", wintypes.BOOL),
            ("fReturnUnknown", wintypes.BOOL),
            ("fReturnConnected", wintypes.BOOL),
            ("fIssueInquiry", wintypes.BOOL),
            ("cTimeoutMultiplier", ctypes.c_ubyte),
            ("hRadio", wintypes.HANDLE),
        ]

    class _BluetoothAddress(ctypes.Union):
        _fields_ = [("ullLong", ctypes.c_uint64), ("rgBytes", ctypes.c_ubyte * 6)]

    class _SystemTime(ctypes.Structure):
        _fields_ = [
            ("wYear", wintypes.WORD),
            ("wMonth", wintypes.WORD),
            ("wDayOfWeek", wintypes.WORD),
            ("wDay", wintypes.WORD),
            ("wHour", wintypes.WORD),
            ("wMinute", wintypes.WORD),
            ("wSecond", wintypes.WORD),
            ("wMilliseconds", wintypes.WORD),
        ]

    class _BluetoothDeviceInfo(ctypes.Structure):
        _fields_ = [
            ("dwSize", wintypes.DWORD),
            ("Address", _BluetoothAddress),
            ("ulClassofDevice", wintypes.ULONG),
            ("fConnected", wintypes.BOOL),
            ("fRemembered", wintypes.BOOL),
            ("fAuthenticated", wintypes.BOOL),
            ("stLastSeen", _SystemTime),
            ("stLastUsed", _SystemTime),
            ("szName", wintypes.WCHAR * 248),
        ]

    try:
        bth = ctypes.WinDLL("bthprops.cpl")
    except OSError:
        return []

    bth.BluetoothFindFirstDevice.argtypes = [
        ctypes.POINTER(_BluetoothSearchParams),
        ctypes.POINTER(_BluetoothDeviceInfo),
    ]
    bth.BluetoothFindFirstDevice.restype = wintypes.HANDLE
    bth.BluetoothFindNextDevice.argtypes = [
        wintypes.HANDLE,
        ctypes.POINTER(_BluetoothDeviceInfo),
    ]
    bth.BluetoothFindNextDevice.restype = wintypes.BOOL
    bth.BluetoothFindDeviceClose.argtypes = [wintypes.HANDLE]
    bth.BluetoothFindDeviceClose.restype = wintypes.BOOL

    params = _BluetoothSearchParams(
        dwSize=ctypes.sizeof(_BluetoothSearchParams),
        fReturnAuthenticated=True,
        fReturnRemembered=True,
        fReturnUnknown=True,
        fReturnConnected=True,
        fIssueInquiry=issue_inquiry,
        cTimeoutMultiplier=max(1, min(10, int(timeout_multiplier))),
        hRadio=None,
    )
    info = _BluetoothDeviceInfo(dwSize=ctypes.sizeof(_BluetoothDeviceInfo))
    handle = bth.BluetoothFindFirstDevice(ctypes.byref(params), ctypes.byref(info))
    if not handle:
        return []

    results: list[DiscoveredWatchDevice] = []
    try:
        while True:
            addr = ":".join(f"{b:02X}" for b in reversed(info.Address.rgBytes))
            results.append(
                classify_ble_device(
                    name=info.szName,
                    address=addr,
                    transport="classic",
                    connected=bool(info.fConnected),
                    paired=bool(info.fRemembered or info.fAuthenticated),
                )
            )
            if not bth.BluetoothFindNextDevice(handle, ctypes.byref(info)):
                break
    finally:
        bth.BluetoothFindDeviceClose(handle)

    results.sort(key=lambda d: (not d.is_xiaomi_candidate, not d.connected, d.name))
    return results


def scan_any_bluetooth_devices_sync(
    timeout_sec: float = 4.0,
) -> tuple[Literal["ble", "classic_fallback"], list[DiscoveredWatchDevice], list[str]]:
    """Scan BLE first; automatically fall back to Bluetooth Classic on older adapters."""
    notes: list[str] = []
    if is_bleak_available():
        try:
            devices = scan_ble_devices_sync(timeout_sec=timeout_sec)
            return "ble", devices, notes
        except Exception as exc:  # noqa: BLE001
            notes.append(f"BLE scan unavailable ({exc}); falling back to Bluetooth Classic.")
    else:
        notes.append("bleak is not installed; using Bluetooth Classic discovery.")

    classic_devices = scan_classic_bluetooth_devices(issue_inquiry=True, timeout_multiplier=2)
    notes.append(
        "Classic fallback active (Generic Bluetooth Radio / BR/EDR). "
        "Note: Redmi Watch 5 Lite GATT/Protobuf requires a BLE 4.0+ adapter."
    )
    return "classic_fallback", classic_devices, notes


def decode_standard_characteristic(uuid: str, raw: bytes) -> tuple[str, str] | None:
    """Decode a standard Bluetooth SIG read-only characteristic payload."""
    key = STANDARD_READ_CHARACTERISTICS.get(uuid.lower())
    if key is None:
        return None
    if key == "battery_level" and raw:
        return key, f"{raw[0]}%"
    text = raw.split(b"\x00", 1)[0].decode("utf-8", errors="replace").strip()
    return (key, text) if text else None


async def inspect_ble_device_gatt(
    address: str,
    *,
    timeout_sec: float = 10.0,
) -> GattInspectionResult:
    """Connect to a BLE device read-only, enumerate GATT services, and read Device Info.

    Never writes to any characteristic and never sends proprietary commands.
    """
    if not is_bleak_available():
        raise RuntimeError(
            "Optional package 'bleak' is not installed. "
            "Install it with: pip install -e \".[ble]\""
        )

    from bleak import BleakClient

    device_info: dict[str, str] = {}
    services_out: list[GattServiceInfo] = []
    notes: list[str] = []

    async with BleakClient(address, timeout=max(2.0, float(timeout_sec))) as client:
        connected = bool(client.is_connected)
        for service in client.services:
            chars_out: list[GattCharacteristicInfo] = []
            for char in service.characteristics:
                props = list(getattr(char, "properties", []) or [])
                uuid_str = str(char.uuid).lower()
                chars_out.append(GattCharacteristicInfo(uuid=uuid_str, properties=props))

                if uuid_str in STANDARD_READ_CHARACTERISTICS and "read" in props:
                    try:
                        raw = await client.read_gatt_char(char.uuid)
                        decoded = decode_standard_characteristic(uuid_str, bytes(raw))
                        if decoded is not None:
                            device_info[decoded[0]] = decoded[1]
                    except Exception as exc:  # noqa: BLE001
                        notes.append(f"Could not read {uuid_str}: {exc}")

            services_out.append(
                GattServiceInfo(
                    uuid=str(service.uuid).lower(),
                    description=str(getattr(service, "description", "") or ""),
                    characteristics=chars_out,
                )
            )

    notes.append(
        "Read-only GATT inspection complete. No write commands were sent; "
        "watch face transfer remains locked in Research Mode."
    )
    return GattInspectionResult(
        address=address,
        connected=connected,
        device_info=device_info,
        services=services_out,
        notes=notes,
    )


def inspect_ble_device_gatt_sync(
    address: str,
    *,
    timeout_sec: float = 10.0,
) -> GattInspectionResult:
    """Synchronous wrapper around `inspect_ble_device_gatt` safe from a Qt GUI thread."""
    return _run_in_worker_thread(inspect_ble_device_gatt(address, timeout_sec=timeout_sec))
