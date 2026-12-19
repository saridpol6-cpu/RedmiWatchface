"""Tests for Phase 4 offline Xiaomi Protobuf wire codec and research framing."""

from pathlib import Path

import pytest

from installer import (
    DEFAULT_BLE_MTU_PAYLOAD,
    OBSERVED_CHARACTERISTICS,
    XIAOMI_SERVICE_PROTOBUF,
    XIAOMI_SERVICE_TRANSFER,
    ResearchFrame,
    WatchFaceTransferState,
    build_transfer_plan,
    can_transition,
    chunk_payload,
    decode_message,
    decode_research_frame,
    decode_varint,
    encode_field,
    encode_research_frame,
    encode_varint,
)
from installer.protobuf_wire import WIRE_FIXED32, WIRE_LENGTH_DELIMITED, WIRE_VARINT


def test_varint_round_trip_and_truncation() -> None:
    for value in (0, 1, 127, 128, 300, 16384, 0xFFFFFFFF, 0x123456789ABCDEF0):
        encoded = encode_varint(value)
        decoded, next_offset = decode_varint(encoded)
        assert decoded == value
        assert next_offset == len(encoded)

    with pytest.raises(ValueError, match="non-negative"):
        encode_varint(-1)

    with pytest.raises(ValueError, match="Truncated"):
        decode_varint(b"\x80")


def test_protobuf_wire_message_round_trip() -> None:
    nested = encode_field(1, "M2352W1") + encode_field(2, 3652)
    message = (
        encode_field(1, 7)
        + encode_field(2, "watchface")
        + encode_field(3, b"\x5a\xa5\x34\x12")
        + encode_field(4, 0xDEADBEEF, wire_type=WIRE_FIXED32)
        + encode_field(5, nested)
    )

    fields = decode_message(message)
    assert len(fields) == 5
    assert (fields[0].field_number, fields[0].wire_type, fields[0].value) == (1, WIRE_VARINT, 7)
    assert (fields[1].field_number, fields[1].wire_type, fields[1].value) == (
        2,
        WIRE_LENGTH_DELIMITED,
        b"watchface",
    )
    assert fields[2].value == b"\x5a\xa5\x34\x12"
    assert (fields[3].field_number, fields[3].wire_type, fields[3].value) == (
        4,
        WIRE_FIXED32,
        0xDEADBEEF,
    )
    sub = decode_message(fields[4].value)  # type: ignore[arg-type]
    assert sub[0].value == b"M2352W1"
    assert sub[1].value == 3652


def test_protobuf_wire_rejects_corrupted_length() -> None:
    truncated = encode_field(1, b"abcdef")[:-2]
    with pytest.raises(ValueError, match="Truncated length-delimited"):
        decode_message(truncated)


def test_research_frame_round_trip_and_crc_check() -> None:
    payload = encode_field(1, 1) + encode_field(2, b"ping")
    frame = ResearchFrame(sequence=42, flags=0x0001, payload=payload)
    raw = encode_research_frame(frame)
    decoded = decode_research_frame(raw)
    assert decoded == frame

    corrupted = raw[:-1] + bytes([raw[-1] ^ 0xFF])
    with pytest.raises(ValueError, match="CRC32 mismatch"):
        decode_research_frame(corrupted)

    with pytest.raises(ValueError, match="magic"):
        decode_research_frame(b"XX" + raw[2:])


def test_transfer_state_machine_and_dry_run_plan(tmp_path: Path) -> None:
    assert can_transition(WatchFaceTransferState.IDLE, WatchFaceTransferState.BLOCKED) is True
    assert can_transition(WatchFaceTransferState.IDLE, WatchFaceTransferState.TRANSFERRING) is False
    assert (
        can_transition(WatchFaceTransferState.TRANSFERRING, WatchFaceTransferState.VERIFYING)
        is True
    )
    assert (
        can_transition(WatchFaceTransferState.VERIFYING, WatchFaceTransferState.INSTALLED) is True
    )

    sample_bin = tmp_path / "sample.bin"
    sample_data = b"\x5a\xa5\x34\x12" + (b"\xaa" * 600)
    sample_bin.write_bytes(sample_data)

    chunks = chunk_payload(sample_data, chunk_size=DEFAULT_BLE_MTU_PAYLOAD)
    assert len(chunks) == 3
    assert b"".join(chunks) == sample_data

    plan = build_transfer_plan(sample_bin)
    assert plan.file_name == "sample.bin"
    assert plan.byte_size == len(sample_data)
    assert plan.chunk_count == 3
    assert plan.state == WatchFaceTransferState.BLOCKED
    assert plan.live_send_allowed is False
    assert XIAOMI_SERVICE_PROTOBUF.startswith("0000fdaa")
    assert XIAOMI_SERVICE_TRANSFER.startswith("0000fcc0")
    assert len(OBSERVED_CHARACTERISTICS) == 4
