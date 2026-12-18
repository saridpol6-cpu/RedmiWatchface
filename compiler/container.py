"""Xiaomi RTOS (`5A A5 34 12`) watch face container parser and builder.

Layout verified against real Redmi Watch 5 Lite `.face` samples
(`CleanFace.face` and `CleanFaceKms.face`):
- 172-byte File Header (`0x0000..0x00AC`)
- 84-byte Screen Header (`0x00AC..0x0100`)
- Widget Layout Table at `0x0100` (`widget_count * 16` bytes)
- Element & Descriptor tables + Image Array payloads
- 12-byte Preview Header (`0x00000C28`, `244x298`, `data_size`) at `preview_offset`
"""

from __future__ import annotations

import struct
from dataclasses import dataclass, field

from compiler.compression import PREVIEW_HEIGHT, PREVIEW_MAGIC_FLAGS, PREVIEW_WIDTH

XIAOMI_RTOS_MAGIC = b"\x5a\xa5\x34\x12"
FILE_HEADER_SIZE = 172  # 0x00AC
SCREEN_HEADER_SIZE = 84  # 0x00AC..0x0100
WIDGET_TABLE_OFFSET = 0x0100
EXPECTED_FORMAT_VERSION = 0x00010000
EXPECTED_BLOCK_ALIGN_HINT = 0x00000800


@dataclass(frozen=True)
class XiaomiWidgetPlacement:
    """Single widget placement parsed from the 0x0100 table and descriptor."""

    index: int
    descriptor_offset: int
    element_id: int
    x: int
    y: int


@dataclass(frozen=True)
class XiaomiPreviewHeader:
    """12-byte preview block header at `preview_offset`."""

    offset: int
    magic_flags: int
    width: int
    height: int
    data_size: int


@dataclass(frozen=True)
class XiaomiContainerSummary:
    """Parsed structural summary of a `5A A5 34 12` Xiaomi RTOS container."""

    format_version: int
    block_align_hint: int
    header_flags: int
    screen_count: int
    preview_offset: int
    watchface_id: str
    watchface_name: str
    screen_size: int
    widget_count: int
    widget_table_offset: int
    digit_table_offset: int
    digit_table_count: int
    value_table_offset: int
    value_table_count: int
    widgets: list[XiaomiWidgetPlacement] = field(default_factory=list)
    preview: XiaomiPreviewHeader | None = None
    warnings: list[str] = field(default_factory=list)


def _decode_cstr(raw: bytes) -> str:
    return raw.split(b"\x00", 1)[0].decode("ascii", errors="replace").strip()


def parse_xiaomi_container(data: bytes) -> XiaomiContainerSummary:
    """Parse a `5A A5 34 12` Xiaomi RTOS watch face container (read-only)."""
    warnings: list[str] = []
    if len(data) < FILE_HEADER_SIZE + SCREEN_HEADER_SIZE:
        raise ValueError(
            f"Container too short ({len(data)} < {FILE_HEADER_SIZE + SCREEN_HEADER_SIZE} bytes)."
        )
    if data[:4] != XIAOMI_RTOS_MAGIC:
        raise ValueError("Invalid magic bytes; expected 5A A5 34 12.")

    (
        _magic,
        format_version,
        _res0_a,
        _res0_b,
        block_align_hint,
        header_flags,
        _res1,
        screen_count,
        preview_offset,
        _res2,
    ) = struct.unpack_from("<10I", data, 0x00)

    watchface_id = _decode_cstr(data[0x28:0x68])
    watchface_name = _decode_cstr(data[0x68:0xA8])

    (
        screen_size,
        widget_count,
        widget_table_offset,
        _scr_res,
        digit_table_offset,
        digit_table_count,
        _img_elem_offset,
        _img_elem_count,
    ) = struct.unpack_from("<8I", data, 0xAC)

    value_table_offset, value_table_count = struct.unpack_from("<2I", data, 0xE4)

    widgets: list[XiaomiWidgetPlacement] = []
    table_end = widget_table_offset + widget_count * 16
    if table_end > len(data):
        warnings.append(
            f"Widget table extends past EOF ({table_end} > {len(data)})."
        )
    else:
        for i in range(widget_count):
            idx, _zero, desc_off, desc_size = struct.unpack_from(
                "<4I", data, widget_table_offset + i * 16
            )
            if desc_off + max(8, desc_size) > len(data):
                warnings.append(
                    f"Widget {i} descriptor at 0x{desc_off:X} extends past EOF."
                )
                continue
            elem_id, x, y = struct.unpack_from("<IHH", data, desc_off)
            widgets.append(
                XiaomiWidgetPlacement(
                    index=idx,
                    descriptor_offset=desc_off,
                    element_id=elem_id,
                    x=x,
                    y=y,
                )
            )

    preview: XiaomiPreviewHeader | None = None
    if preview_offset + 12 > len(data):
        warnings.append(
            f"Preview header at 0x{preview_offset:X} extends past EOF ({len(data)} bytes)."
        )
    else:
        p_flags, p_w, p_h, p_size = struct.unpack_from("<IHHI", data, preview_offset)
        preview = XiaomiPreviewHeader(
            offset=preview_offset,
            magic_flags=p_flags,
            width=p_w,
            height=p_h,
            data_size=p_size,
        )
        if preview_offset + 12 + p_size != len(data):
            warnings.append(
                f"Preview end ({preview_offset + 12 + p_size}) != file size ({len(data)})."
            )

    return XiaomiContainerSummary(
        format_version=format_version,
        block_align_hint=block_align_hint,
        header_flags=header_flags,
        screen_count=screen_count,
        preview_offset=preview_offset,
        watchface_id=watchface_id,
        watchface_name=watchface_name,
        screen_size=screen_size,
        widget_count=widget_count,
        widget_table_offset=widget_table_offset,
        digit_table_offset=digit_table_offset,
        digit_table_count=digit_table_count,
        value_table_offset=value_table_offset,
        value_table_count=value_table_count,
        widgets=widgets,
        preview=preview,
        warnings=warnings,
    )


def build_xiaomi_container(
    *,
    watchface_id: str,
    watchface_name: str,
    widgets: list[tuple[int, int, int, bytes]],
    preview_block: bytes,
    screen_count: int = 1,
) -> bytes:
    """Assemble a `5A A5 34 12` container matching the observed Redmi Watch 5 Lite layout.

    Each item in `widgets` is `(element_id, x, y, extra_payload_bytes)`.
    """
    widget_count = len(widgets)
    widget_table_bytes = widget_count * 16
    elem_table_offset = WIDGET_TABLE_OFFSET + widget_table_bytes
    elem_table_bytes = widget_count * 16
    descriptors_offset = elem_table_offset + elem_table_bytes
    descriptors_bytes = widget_count * 16
    payload_cursor = descriptors_offset + descriptors_bytes

    widget_table = bytearray()
    elem_table = bytearray()
    descriptors = bytearray()
    payloads = bytearray()

    for idx, (elem_id, x, y, extra_payload) in enumerate(widgets):
        desc_off = descriptors_offset + idx * 16
        widget_table.extend(struct.pack("<4I", idx, 0, desc_off, 16))
        descriptors.extend(struct.pack("<IHHII", elem_id, x & 0xFFFF, y & 0xFFFF, 0, 0))
        elem_table.extend(struct.pack("<4I", elem_id, 0, payload_cursor, len(extra_payload)))
        payloads.extend(extra_payload)
        payload_cursor += len(extra_payload)

    preview_offset = payload_cursor
    if not preview_block:
        preview_block = struct.pack(
            "<IHHI", PREVIEW_MAGIC_FLAGS, PREVIEW_WIDTH, PREVIEW_HEIGHT, 0
        )

    id_bytes = watchface_id.encode("ascii", errors="replace")[:63].ljust(64, b"\x00")
    name_bytes = watchface_name.encode("ascii", errors="replace")[:63].ljust(64, b"\x00")

    file_header = (
        struct.pack(
            "<10I",
            0x1234A55A,
            EXPECTED_FORMAT_VERSION,
            0,
            0,
            EXPECTED_BLOCK_ALIGN_HINT,
            EXPECTED_FORMAT_VERSION,
            0,
            screen_count,
            preview_offset,
            0,
        )
        + id_bytes
        + name_bytes
        + struct.pack("<I", 0)
    )
    assert len(file_header) == FILE_HEADER_SIZE

    screen_header = struct.pack(
        "<21I",
        preview_offset,  # 0xAC: screen_size
        widget_count,  # 0xB0: widget_count
        WIDGET_TABLE_OFFSET,  # 0xB4: widget_table_offset
        0,  # 0xB8
        elem_table_offset,  # 0xBC: digit/element table offset
        widget_count,  # 0xC0: element count
        elem_table_offset,  # 0xC4
        widget_count,  # 0xC8
        descriptors_offset,  # 0xCC
        0,  # 0xD0
        descriptors_offset,  # 0xD4
        0,  # 0xD8
        descriptors_offset,  # 0xDC
        0,  # 0xE0
        descriptors_offset,  # 0xE4: value table offset
        0,  # 0xE8: value table count
        descriptors_offset,  # 0xEC
        0,  # 0xF0
        descriptors_offset,  # 0xF4
        0,  # 0xF8
        descriptors_offset,  # 0xFC
    )
    assert len(screen_header) == SCREEN_HEADER_SIZE

    return (
        file_header
        + screen_header
        + bytes(widget_table)
        + bytes(elem_table)
        + bytes(descriptors)
        + bytes(payloads)
        + preview_block
    )
