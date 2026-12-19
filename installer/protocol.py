"""Offline Xiaomi Protobuf BLE protocol research models and transfer planner.

All framing helpers in this module are strictly **offline research artifacts**.
Live BLE writes and watch face transfers remain locked behind `ensure_transfer_allowed`
(`protocol_verified=False`, `pairing_supported=False`, `can_transfer=False`).
No authentication keys, tokens, or pairing bypasses are included.
"""

from __future__ import annotations

import hashlib
import struct
import zlib
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path

from installer.bluetooth import get_installer_status

# Observed Xiaomi HyperOS BLE GATT UUIDs from read-only inspection (2026-12-19)
XIAOMI_SERVICE_PROTOBUF = "0000fdaa-0000-1000-8000-00805f9b34fb"
XIAOMI_SERVICE_TRANSFER = "0000fcc0-0000-1000-8000-00805f9b34fb"
XIAOMI_CHAR_BASE_SUFFIX = "09da-4bed-9652-f507366fcfc5"

OBSERVED_CHARACTERISTICS: dict[str, str] = {
    "00000001-09da-4bed-9652-f507366fcfc5": "fcc0_write (write, write-without-response)",
    "00000002-09da-4bed-9652-f507366fcfc5": "fcc0_notify (notify)",
    "00000007-09da-4bed-9652-f507366fcfc5": "fdaa_rx_tx_a (notify, write, write-without-response)",
    "00000009-09da-4bed-9652-f507366fcfc5": "fdaa_rx_tx_b (notify, write, write-without-response)",
}

# Offline research frame envelope (NOT live Xiaomi hardware wire-verified)
RESEARCH_FRAME_MAGIC = b"XM"
RESEARCH_FRAME_HEADER = struct.Struct("<2sHHII")  # magic, flags, seq, payload_len, crc32
DEFAULT_BLE_MTU_PAYLOAD = 244


class WatchFaceTransferState(str, Enum):
    """Explicit lifecycle state machine for watch face transfer research."""

    IDLE = "idle"
    BLOCKED = "blocked"
    AUTHENTICATED = "authenticated"
    READY_TO_TRANSFER = "ready_to_transfer"
    TRANSFERRING = "transferring"
    VERIFYING = "verifying"
    INSTALLED = "installed"
    FAILED = "failed"


ALLOWED_TRANSITIONS: dict[WatchFaceTransferState, set[WatchFaceTransferState]] = {
    WatchFaceTransferState.IDLE: {
        WatchFaceTransferState.BLOCKED,
        WatchFaceTransferState.AUTHENTICATED,
    },
    WatchFaceTransferState.BLOCKED: {WatchFaceTransferState.IDLE},
    WatchFaceTransferState.AUTHENTICATED: {
        WatchFaceTransferState.READY_TO_TRANSFER,
        WatchFaceTransferState.FAILED,
        WatchFaceTransferState.BLOCKED,
    },
    WatchFaceTransferState.READY_TO_TRANSFER: {
        WatchFaceTransferState.TRANSFERRING,
        WatchFaceTransferState.FAILED,
        WatchFaceTransferState.BLOCKED,
    },
    WatchFaceTransferState.TRANSFERRING: {
        WatchFaceTransferState.VERIFYING,
        WatchFaceTransferState.FAILED,
    },
    WatchFaceTransferState.VERIFYING: {
        WatchFaceTransferState.INSTALLED,
        WatchFaceTransferState.FAILED,
    },
    WatchFaceTransferState.INSTALLED: {WatchFaceTransferState.IDLE},
    WatchFaceTransferState.FAILED: {WatchFaceTransferState.IDLE},
}


def can_transition(current: WatchFaceTransferState, target: WatchFaceTransferState) -> bool:
    """Return True if transitioning from `current` to `target` is valid."""
    return target in ALLOWED_TRANSITIONS.get(current, set())


@dataclass(frozen=True)
class ResearchFrame:
    """Single framed packet used for offline protocol simulation and testing."""

    sequence: int
    flags: int
    payload: bytes


def encode_research_frame(frame: ResearchFrame) -> bytes:
    """Encode an offline research frame with magic, sequence, length, and CRC32."""
    if not 0 <= frame.sequence <= 0xFFFF:
        raise ValueError("Frame sequence must fit in uint16.")
    if not 0 <= frame.flags <= 0xFFFF:
        raise ValueError("Frame flags must fit in uint16.")
    crc = zlib.crc32(frame.payload) & 0xFFFFFFFF
    header = RESEARCH_FRAME_HEADER.pack(
        RESEARCH_FRAME_MAGIC,
        frame.flags,
        frame.sequence,
        len(frame.payload),
        crc,
    )
    return header + frame.payload


def decode_research_frame(raw: bytes) -> ResearchFrame:
    """Decode and CRC32-verify an offline research frame."""
    if len(raw) < RESEARCH_FRAME_HEADER.size:
        raise ValueError("Frame shorter than header size.")
    magic, flags, seq, payload_len, expected_crc = RESEARCH_FRAME_HEADER.unpack_from(raw, 0)
    if magic != RESEARCH_FRAME_MAGIC:
        raise ValueError("Invalid research frame magic.")
    end = RESEARCH_FRAME_HEADER.size + payload_len
    if len(raw) != end:
        raise ValueError(f"Frame length mismatch: expected {end} bytes, got {len(raw)}.")
    payload = raw[RESEARCH_FRAME_HEADER.size : end]
    actual_crc = zlib.crc32(payload) & 0xFFFFFFFF
    if actual_crc != expected_crc:
        raise ValueError(
            f"Frame CRC32 mismatch: expected {expected_crc:#010x}, got {actual_crc:#010x}."
        )
    return ResearchFrame(sequence=seq, flags=flags, payload=payload)


def chunk_payload(data: bytes, chunk_size: int = DEFAULT_BLE_MTU_PAYLOAD) -> list[bytes]:
    """Split binary payload into sequential MTU-sized chunks."""
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive.")
    if not data:
        return []
    return [data[i : i + chunk_size] for i in range(0, len(data), chunk_size)]


@dataclass(frozen=True)
class DryRunTransferPlan:
    """Read-only summary of how a binary would be chunked for BLE research."""

    file_name: str
    byte_size: int
    sha256: str
    chunk_size: int
    chunk_count: int
    state: WatchFaceTransferState
    live_send_allowed: bool
    notes: list[str] = field(default_factory=list)


def build_transfer_plan(
    binary_path: str | Path,
    *,
    chunk_size: int = DEFAULT_BLE_MTU_PAYLOAD,
) -> DryRunTransferPlan:
    """Inspect a local binary and compute a read-only BLE chunking plan.

    Never transmits bytes over Bluetooth; always respects `get_installer_status()`.
    """
    path = Path(binary_path)
    raw = path.read_bytes()
    chunks = chunk_payload(raw, chunk_size=chunk_size)
    status = get_installer_status()
    live_allowed = bool(status.can_transfer and status.protocol_verified)
    state = (
        WatchFaceTransferState.READY_TO_TRANSFER
        if live_allowed
        else WatchFaceTransferState.BLOCKED
    )
    return DryRunTransferPlan(
        file_name=path.name,
        byte_size=len(raw),
        sha256=hashlib.sha256(raw).hexdigest(),
        chunk_size=chunk_size,
        chunk_count=len(chunks),
        state=state,
        live_send_allowed=live_allowed,
        notes=[
            "Dry-run offline plan only; no BLE packets were transmitted.",
            status.summary,
        ],
    )
