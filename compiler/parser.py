"""Binary Parser Prototype for Xiaomi Redmi Watch 5 Lite watch face research.

IMPORTANT:
- This module is a Phase 1 Research Prototype.
- It inspects arbitrary `.bin` files read-only (magic detection, checksums,
  embedded signatures) and parses the synthetic `RWFS` research container
  used by the automated test harness.
- It does NOT claim to compile or validate native Redmi Watch 5 Lite firmware
  binaries until real `.bin` samples are verified per `docs/BINARY_RESEARCH_CHECKLIST.md`.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import struct
import sys
import zlib
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Literal

from construct import Bytes, Int16ul, Int32ul, Struct

from compiler.container import XiaomiContainerSummary, parse_xiaomi_container

XIAOMI_RTOS_CANDIDATE_MAGIC = b"\x5a\xa5\x34\x12"
RWFS_RESEARCH_MAGIC = b"RWFS"
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"

RESEARCH_HEADER_STRUCT = Struct(
    "magic" / Bytes(4),
    "format_version" / Int16ul,
    "device_type" / Int16ul,
    "screen_width" / Int16ul,
    "screen_height" / Int16ul,
    "resource_count" / Int32ul,
    "payload_adler32" / Int32ul,
    "flags" / Int32ul,
)

RESOURCE_ENTRY_STRUCT = Struct(
    "resource_id" / Int32ul,
    "resource_type" / Int16ul,
    "compression" / Int16ul,
    "offset" / Int32ul,
    "length" / Int32ul,
)

RESEARCH_HEADER_SIZE = RESEARCH_HEADER_STRUCT.sizeof()  # 24 bytes
RESOURCE_ENTRY_SIZE = RESOURCE_ENTRY_STRUCT.sizeof()  # 16 bytes

FormatFamily = Literal["rwfs_research_fixture", "xiaomi_rtos_candidate", "unknown"]


@dataclass(frozen=True)
class ResearchContainerHeader:
    """Parsed header for the synthetic RWFS research container."""

    magic_hex: str
    format_version: int
    device_type: int
    screen_width: int
    screen_height: int
    resource_count: int
    payload_adler32: int
    flags: int

    @property
    def has_aod_flag(self) -> bool:
        return bool(self.flags & 0x01)


@dataclass(frozen=True)
class ResourceEntry:
    """Single resource table entry in the research container."""

    resource_id: int
    resource_type: int
    compression: int
    offset: int
    length: int


@dataclass(frozen=True)
class BinaryInspectionReport:
    """Read-only inspection summary for any binary watch face candidate."""

    source_name: str
    file_size: int
    header_hex_preview: str
    detected_format: FormatFamily
    native_verified: bool
    adler32_full: int
    crc32_full: int
    sha256_full: str
    embedded_png_offsets: list[int] = field(default_factory=list)
    research_header: ResearchContainerHeader | None = None
    xiaomi_container: XiaomiContainerSummary | None = None
    resources: list[ResourceEntry] = field(default_factory=list)
    payload_adler32_computed: int | None = None
    warnings: list[str] = field(default_factory=list)


def _find_all_offsets(data: bytes, needle: bytes) -> list[int]:
    offsets: list[int] = []
    start = 0
    while True:
        idx = data.find(needle, start)
        if idx == -1:
            break
        offsets.append(idx)
        start = idx + 1
    return offsets


def inspect_binary_bytes(data: bytes, source_name: str = "<memory>") -> BinaryInspectionReport:
    """Inspect raw bytes and extract format signatures, checksums, and tables."""
    file_size = len(data)
    preview = data[:16].hex(" ")
    adler32_full = zlib.adler32(data) & 0xFFFFFFFF
    crc32_full = zlib.crc32(data) & 0xFFFFFFFF
    sha256_full = hashlib.sha256(data).hexdigest()
    png_offsets = _find_all_offsets(data, PNG_MAGIC)
    warnings: list[str] = []

    if file_size < 4:
        warnings.append("Binary is shorter than 4 bytes; cannot identify magic header.")
        return BinaryInspectionReport(
            source_name=source_name,
            file_size=file_size,
            header_hex_preview=preview,
            detected_format="unknown",
            native_verified=False,
            adler32_full=adler32_full,
            crc32_full=crc32_full,
            sha256_full=sha256_full,
            embedded_png_offsets=png_offsets,
            warnings=warnings,
        )

    magic = data[:4]
    if magic == RWFS_RESEARCH_MAGIC:
        if file_size < RESEARCH_HEADER_SIZE:
            warnings.append(
                f"RWFS research header truncated ({file_size} < {RESEARCH_HEADER_SIZE} bytes)."
            )
            return BinaryInspectionReport(
                source_name=source_name,
                file_size=file_size,
                header_hex_preview=preview,
                detected_format="rwfs_research_fixture",
                native_verified=False,
                adler32_full=adler32_full,
                crc32_full=crc32_full,
                sha256_full=sha256_full,
                embedded_png_offsets=png_offsets,
                warnings=warnings,
            )

        parsed_hdr = RESEARCH_HEADER_STRUCT.parse(data[:RESEARCH_HEADER_SIZE])
        header = ResearchContainerHeader(
            magic_hex=parsed_hdr.magic.hex(" "),
            format_version=parsed_hdr.format_version,
            device_type=parsed_hdr.device_type,
            screen_width=parsed_hdr.screen_width,
            screen_height=parsed_hdr.screen_height,
            resource_count=parsed_hdr.resource_count,
            payload_adler32=parsed_hdr.payload_adler32,
            flags=parsed_hdr.flags,
        )
        payload_adler32_computed = zlib.adler32(data[RESEARCH_HEADER_SIZE:]) & 0xFFFFFFFF

        table_end = RESEARCH_HEADER_SIZE + header.resource_count * RESOURCE_ENTRY_SIZE
        resources: list[ResourceEntry] = []
        if table_end > file_size:
            warnings.append(
                f"Resource table extends past EOF (need {table_end} bytes, file is {file_size})."
            )
        else:
            cursor = RESEARCH_HEADER_SIZE
            for _ in range(header.resource_count):
                entry_raw = RESOURCE_ENTRY_STRUCT.parse(
                    data[cursor : cursor + RESOURCE_ENTRY_SIZE]
                )
                resources.append(
                    ResourceEntry(
                        resource_id=entry_raw.resource_id,
                        resource_type=entry_raw.resource_type,
                        compression=entry_raw.compression,
                        offset=entry_raw.offset,
                        length=entry_raw.length,
                    )
                )
                cursor += RESOURCE_ENTRY_SIZE

        warnings.append(
            "RWFS research fixture format is for parser/verifier testing only, not watch flashing."
        )
        return BinaryInspectionReport(
            source_name=source_name,
            file_size=file_size,
            header_hex_preview=preview,
            detected_format="rwfs_research_fixture",
            native_verified=False,
            adler32_full=adler32_full,
            crc32_full=crc32_full,
            sha256_full=sha256_full,
            embedded_png_offsets=png_offsets,
            research_header=header,
            resources=resources,
            payload_adler32_computed=payload_adler32_computed,
            warnings=warnings,
        )

    if magic == XIAOMI_RTOS_CANDIDATE_MAGIC:
        xiaomi_summary: XiaomiContainerSummary | None = None
        try:
            xiaomi_summary = parse_xiaomi_container(data)
            warnings.extend(xiaomi_summary.warnings)
        except ValueError as exc:
            warnings.append(f"Failed to parse 5A A5 34 12 container: {exc}")
        warnings.append(
            "Xiaomi RTOS container (5A A5 34 12) parsed. Inner 0x43 0x08 pixel bitstream "
            "and physical watch flashing remain unverified until tested on Redmi Watch 5 Lite."
        )
        return BinaryInspectionReport(
            source_name=source_name,
            file_size=file_size,
            header_hex_preview=preview,
            detected_format="xiaomi_rtos_candidate",
            native_verified=False,
            adler32_full=adler32_full,
            crc32_full=crc32_full,
            sha256_full=sha256_full,
            embedded_png_offsets=png_offsets,
            xiaomi_container=xiaomi_summary,
            warnings=warnings,
        )

    warnings.append(
        f"Unrecognized magic bytes ({magic.hex(' ')}). Capture sample notes in "
        "docs/BINARY_RESEARCH_CHECKLIST.md."
    )
    return BinaryInspectionReport(
        source_name=source_name,
        file_size=file_size,
        header_hex_preview=preview,
        detected_format="unknown",
        native_verified=False,
        adler32_full=adler32_full,
        crc32_full=crc32_full,
        sha256_full=sha256_full,
        embedded_png_offsets=png_offsets,
        warnings=warnings,
    )


def inspect_binary_file(path: str | Path) -> BinaryInspectionReport:
    """Read a binary file without modifying it and return an inspection report."""
    file_path = Path(path)
    data = file_path.read_bytes()
    return inspect_binary_bytes(data, source_name=file_path.name)


def build_research_container(
    resources: list[tuple[int, int, int, bytes]],
    *,
    device_type: int = 3652,
    screen_width: int = 410,
    screen_height: int = 502,
    flags: int = 0,
    format_version: int = 1,
) -> bytes:
    """Build a synthetic `RWFS` research container for automated parser tests.

    Each item in `resources` is `(resource_id, resource_type, compression, payload_bytes)`.
    This helper is strictly for Phase 1 test fixtures, NOT a native watch face compiler.
    """
    table_size = len(resources) * RESOURCE_ENTRY_SIZE
    payload_offset = RESEARCH_HEADER_SIZE + table_size

    table_chunks: list[bytes] = []
    payload_chunks: list[bytes] = []
    current_offset = payload_offset

    for resource_id, resource_type, compression, payload in resources:
        table_chunks.append(
            struct.pack(
                "<IHHII",
                resource_id,
                resource_type,
                compression,
                current_offset,
                len(payload),
            )
        )
        payload_chunks.append(payload)
        current_offset += len(payload)

    body = b"".join(table_chunks) + b"".join(payload_chunks)
    payload_adler32 = zlib.adler32(body) & 0xFFFFFFFF

    header = struct.pack(
        "<4sHHHHIII",
        RWFS_RESEARCH_MAGIC,
        format_version,
        device_type,
        screen_width,
        screen_height,
        len(resources),
        payload_adler32,
        flags,
    )
    return header + body


def _main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Read-only watch face binary inspector (Phase 1 Research Prototype)."
    )
    parser.add_argument("binary_path", type=Path, help="Path to a .bin file to inspect")
    args = parser.parse_args(argv)
    report = inspect_binary_file(args.binary_path)
    print(json.dumps(asdict(report), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(_main())
