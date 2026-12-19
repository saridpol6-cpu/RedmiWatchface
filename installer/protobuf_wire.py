"""Minimal pure-Python Protobuf wire-format codec for offline BLE research.

Supports only wire types needed for inspecting and constructing test payloads
without adding a heavy external protobuf runtime dependency:
- Wire type 0: varint (unsigned 64-bit)
- Wire type 2: length-delimited (bytes / UTF-8 strings / nested messages)
- Wire type 5: 32-bit little-endian fixed integer
"""

from __future__ import annotations

import struct
from dataclasses import dataclass
from typing import Literal

WIRE_VARINT = 0
WIRE_LENGTH_DELIMITED = 2
WIRE_FIXED32 = 5

WireType = Literal[0, 2, 5]


@dataclass(frozen=True)
class ProtobufField:
    """Single decoded Protobuf wire field."""

    field_number: int
    wire_type: WireType
    value: int | bytes


def encode_varint(value: int) -> bytes:
    """Encode a non-negative integer as a Protobuf base-128 varint."""
    if value < 0:
        raise ValueError("Varint encoding requires a non-negative integer.")
    out = bytearray()
    remaining = value
    while True:
        byte = remaining & 0x7F
        remaining >>= 7
        if remaining:
            out.append(byte | 0x80)
        else:
            out.append(byte)
            return bytes(out)


def decode_varint(data: bytes, offset: int = 0) -> tuple[int, int]:
    """Decode a Protobuf base-128 varint starting at `offset`.

    Returns `(value, next_offset)`.
    """
    value = 0
    shift = 0
    pos = offset
    length = len(data)
    while pos < length:
        byte = data[pos]
        pos += 1
        value |= (byte & 0x7F) << shift
        if (byte & 0x80) == 0:
            return value, pos
        shift += 7
        if shift >= 70:
            raise ValueError("Protobuf varint exceeds 64-bit limit.")
    raise ValueError("Truncated Protobuf varint.")


def encode_field(
    field_number: int,
    value: int | bytes | str,
    *,
    wire_type: int | None = None,
) -> bytes:
    """Encode a single Protobuf field into wire bytes."""
    if field_number <= 0:
        raise ValueError("Protobuf field number must be >= 1.")

    if isinstance(value, str):
        payload = value.encode("utf-8")
        tag = encode_varint((field_number << 3) | WIRE_LENGTH_DELIMITED)
        return tag + encode_varint(len(payload)) + payload

    if isinstance(value, bytes):
        tag = encode_varint((field_number << 3) | WIRE_LENGTH_DELIMITED)
        return tag + encode_varint(len(value)) + value

    if wire_type == WIRE_FIXED32:
        if not 0 <= value <= 0xFFFFFFFF:
            raise ValueError("fixed32 value out of unsigned 32-bit range.")
        return encode_varint((field_number << 3) | WIRE_FIXED32) + struct.pack("<I", value)

    return encode_varint((field_number << 3) | WIRE_VARINT) + encode_varint(value)


def decode_message(data: bytes) -> list[ProtobufField]:
    """Decode raw Protobuf wire bytes into a list of `ProtobufField` entries."""
    fields: list[ProtobufField] = []
    pos = 0
    total = len(data)
    while pos < total:
        tag, pos = decode_varint(data, pos)
        field_number = tag >> 3
        wire_type = tag & 0x07
        if field_number == 0:
            raise ValueError("Invalid Protobuf field number 0.")
        if wire_type == WIRE_VARINT:
            val, pos = decode_varint(data, pos)
            fields.append(
                ProtobufField(field_number=field_number, wire_type=WIRE_VARINT, value=val)
            )
        elif wire_type == WIRE_LENGTH_DELIMITED:
            size, pos = decode_varint(data, pos)
            if pos + size > total:
                raise ValueError(
                    f"Truncated length-delimited field {field_number}: "
                    f"need {size} bytes, have {total - pos}."
                )
            fields.append(
                ProtobufField(
                    field_number=field_number,
                    wire_type=WIRE_LENGTH_DELIMITED,
                    value=data[pos : pos + size],
                )
            )
            pos += size
        elif wire_type == WIRE_FIXED32:
            if pos + 4 > total:
                raise ValueError(f"Truncated fixed32 field {field_number}.")
            (val,) = struct.unpack_from("<I", data, pos)
            pos += 4
            fields.append(
                ProtobufField(field_number=field_number, wire_type=WIRE_FIXED32, value=val)
            )
        else:
            raise ValueError(f"Unsupported Protobuf wire type {wire_type} on field {field_number}.")
    return fields
