"""Tests for Phase 4 BLE Research Mode scanner, classifier, and transfer guardrails."""

import pytest

from installer import (
    XIAOMI_COMPANY_ID,
    GattInspectionResult,
    InstallerMode,
    TransferBlockedError,
    classify_ble_device,
    decode_standard_characteristic,
    ensure_transfer_allowed,
    get_installer_status,
    get_pairing_readiness,
    is_bleak_available,
)
from installer.bluetooth import _run_in_worker_thread


def test_classify_ble_device_identifies_xiaomi_candidates() -> None:
    by_name = classify_ble_device(name="Redmi Watch 5 Lite", address="AA:BB:CC:DD:EE:FF", rssi=-52)
    assert by_name.is_xiaomi_candidate is True
    assert "Device Name Match" in by_name.match_reason

    by_company = classify_ble_device(
        name=None,
        address="11:22:33:44:55:66",
        manufacturer_ids={XIAOMI_COMPANY_ID},
    )
    assert by_company.is_xiaomi_candidate is True
    assert "0x038F" in by_company.match_reason

    by_uuid = classify_ble_device(
        name="Wearable",
        address="11:22:33:44:55:77",
        service_uuids=["0000FEE0-0000-1000-8000-00805F9B34FB"],
    )
    assert by_uuid.is_xiaomi_candidate is True
    assert "UUID" in by_uuid.match_reason

    other = classify_ble_device(name="Random Speaker", address="99:88:77:66:55:44")
    assert other.is_xiaomi_candidate is False


def test_pairing_and_transfer_blocked_in_research_mode() -> None:
    status = get_installer_status()
    assert status.mode == InstallerMode.RESEARCH
    assert status.can_transfer is False

    pairing = get_pairing_readiness()
    assert pairing.pairing_supported is False
    assert pairing.protocol_family == "xiaomi_protobuf_ble"

    with pytest.raises(TransferBlockedError, match="Research Mode"):
        ensure_transfer_allowed("test.bin")


def test_decode_standard_gatt_characteristics() -> None:
    assert decode_standard_characteristic(
        "00002A24-0000-1000-8000-00805F9B34FB", b"M2352W1\x00"
    ) == ("model_number", "M2352W1")
    assert decode_standard_characteristic(
        "00002a26-0000-1000-8000-00805f9b34fb", b"1.2.34"
    ) == ("firmware_revision", "1.2.34")
    assert decode_standard_characteristic(
        "00002a19-0000-1000-8000-00805f9b34fb", bytes([87])
    ) == ("battery_level", "87%")
    assert decode_standard_characteristic("0000ffff-0000-1000-8000-00805f9b34fb", b"x") is None

    res = GattInspectionResult(address="AA:BB:CC:DD:EE:FF", connected=True)
    assert res.connected is True
    assert isinstance(is_bleak_available(), bool)


def test_run_in_worker_thread_executes_off_main_thread() -> None:
    import threading

    main_ident = threading.get_ident()

    async def _probe() -> int:
        return threading.get_ident()

    worker_ident = _run_in_worker_thread(_probe())
    assert worker_ident != main_ident
