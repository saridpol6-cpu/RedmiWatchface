"""Pairing readiness guardrails for Redmi Watch 5 Lite (Phase 4 — Research Mode only).

No authentication bypasses, hardcoded keys, or unverified pairing commands are implemented.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class PairingReadiness:
    """Explicit readiness status for BLE pairing with the target wearable."""

    pairing_supported: bool
    protocol_family: str
    requires_device_auth: bool
    blocking_reason: str


def get_pairing_readiness() -> PairingReadiness:
    """Return current safety-gated pairing readiness state."""
    return PairingReadiness(
        pairing_supported=False,
        protocol_family="xiaomi_protobuf_ble",
        requires_device_auth=True,
        blocking_reason=(
            "Xiaomi Protobuf BLE pairing and session authentication for Redmi Watch 5 Lite "
            "have not yet been verified on physical hardware. Do not bypass device "
            "authentication or hardcode pairing keys."
        ),
    )
