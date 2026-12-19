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

from compiler.compression import PREVIEW_HEIGHT, PREVIEW_WIDTH

PREVIEW_MAGIC_FLAGS = 0x00000C28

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
class XiaomiValueDescriptor:
    """Data-bound widget descriptor parsed from the 0x07 table."""

    element_id: int
    binding_code: int
    image_array_id: int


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
    image_array_table_offset: int = 0
    image_array_table_count: int = 0
    widgets: list[XiaomiWidgetPlacement] = field(default_factory=list)
    value_descriptors: list[XiaomiValueDescriptor] = field(default_factory=list)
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
        image_array_table_count,
        image_array_table_offset,
    ) = struct.unpack_from("<9I", data, 0xAC)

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

    value_descriptors: list[XiaomiValueDescriptor] = []
    val_table_end = value_table_offset + value_table_count * 16
    if value_table_count > 0 and val_table_end <= len(data):
        for i in range(value_table_count):
            eid, _zero, voff, vlen = struct.unpack_from(
                "<4I", data, value_table_offset + i * 16
            )
            if voff + 12 <= len(data) and vlen >= 12:
                b_code, _scale, arr_id = struct.unpack_from("<3I", data, voff)
                value_descriptors.append(
                    XiaomiValueDescriptor(
                        element_id=eid,
                        binding_code=b_code,
                        image_array_id=arr_id,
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
        image_array_table_offset=image_array_table_offset,
        image_array_table_count=image_array_table_count,
        widgets=widgets,
        value_descriptors=value_descriptors,
        preview=preview,
        warnings=warnings,
    )


def _pad4(buf: bytearray) -> None:
    rem = len(buf) % 4
    if rem:
        buf.extend(b"\x00" * (4 - rem))


def build_xiaomi_container(
    *,
    watchface_id: str,
    watchface_name: str,
    widgets: list[tuple[int, int, int, bytes]],
    preview_block: bytes,
    value_bindings: list[tuple[int, int, int]] | None = None,
    value_descriptors_raw: list[tuple[int, bytes]] | None = None,
    image_arrays: list[tuple[int, bytes]] | None = None,
    placements: list[tuple[int, int, int]] | None = None,
    screen_count: int = 1,
) -> bytes:
    """Assemble a `5A A5 34 12` container matching the observed Redmi Watch 5 Lite layout.

    Each item in `widgets` is `(element_id, x, y, extra_payload_bytes)` for `0x02` static images.
    Optional `value_bindings` is `[(element_id, binding_code, image_array_id), ...]` (20-byte
    numeric descriptors). Optional `value_descriptors_raw` is `[(element_id, raw_bytes), ...]`
    for variable-length `0x07` descriptors (e.g. 20B numeric, 44B weekday, 104B battery switch).
    Optional `image_arrays` is `[(image_array_id, raw_array_payload), ...]` for `0x03` arrays.
    Optional `placements` is `[(element_id, x, y), ...]` in z-order covering BOTH `0x02` and
    `0x07` widgets (`widget_count == count_0x02 + count_0x07`), matching `CleanFace.face`.
    All payload blocks are 4-byte aligned.
    """
    raw_val_descs: list[tuple[int, bytes]] = list(value_descriptors_raw or [])
    for val_elem_id, binding_code, image_array_id in value_bindings or []:
        raw_val_descs.append(
            (
                val_elem_id,
                struct.pack("<5I", binding_code, 0x03E80000, image_array_id, 0, 0),
            )
        )
    arrays = image_arrays or []
    resolved_placements: list[tuple[int, int, int]] = (
        list(placements)
        if placements is not None
        else [(elem_id, x, y) for elem_id, x, y, _ in widgets]
    )

    widget_count = len(resolved_placements)
    static_count = len(widgets)
    array_count = len(arrays)
    value_count = len(raw_val_descs)

    widget_table_bytes = widget_count * 16
    elem_table_offset = WIDGET_TABLE_OFFSET + widget_table_bytes
    elem_table_bytes = static_count * 16
    array_table_offset = elem_table_offset + elem_table_bytes
    array_table_bytes = array_count * 16
    value_table_offset = array_table_offset + array_table_bytes
    value_table_bytes = value_count * 16
    descriptors_offset = value_table_offset + value_table_bytes
    descriptors_bytes = widget_count * 16
    value_desc_offset = descriptors_offset + descriptors_bytes

    value_table = bytearray()
    value_descriptors = bytearray()
    for val_elem_id, desc_bytes in raw_val_descs:
        _pad4(value_descriptors)
        vdesc_off = value_desc_offset + len(value_descriptors)
        value_table.extend(struct.pack("<4I", val_elem_id, 0, vdesc_off, len(desc_bytes)))
        value_descriptors.extend(desc_bytes)
    _pad4(value_descriptors)
    payload_base = value_desc_offset + len(value_descriptors)

    widget_table = bytearray()
    descriptors = bytearray()
    for idx, (elem_id, x, y) in enumerate(resolved_placements):
        desc_off = descriptors_offset + idx * 16
        widget_table.extend(struct.pack("<4I", idx, 0, desc_off, 16))
        descriptors.extend(struct.pack("<IHHII", elem_id, x & 0xFFFF, y & 0xFFFF, 0, 0))

    elem_table = bytearray()
    array_table = bytearray()
    payloads = bytearray()

    for elem_id, _x, _y, extra_payload in widgets:
        _pad4(payloads)
        payload_off = payload_base + len(payloads)
        elem_table.extend(struct.pack("<4I", elem_id, 0, payload_off, len(extra_payload)))
        payloads.extend(extra_payload)

    for arr_id, arr_payload in arrays:
        _pad4(payloads)
        arr_off = payload_base + len(payloads)
        array_table.extend(struct.pack("<4I", arr_id, 0, arr_off, len(arr_payload)))
        payloads.extend(arr_payload)

    _pad4(payloads)
    preview_offset = payload_base + len(payloads)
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
        widget_count,  # 0xB0: widget_count (0x02 + 0x07)
        WIDGET_TABLE_OFFSET,  # 0xB4: widget_table_offset
        0,  # 0xB8
        elem_table_offset,  # 0xBC: image_table_0x02 offset
        static_count,  # 0xC0: count_0x02
        elem_table_offset,  # 0xC4: image_table_0x02 offset
        array_count,  # 0xC8: count_0x03
        array_table_offset,  # 0xCC: image_array_table_0x03 offset
        0,  # 0xD0
        value_table_offset,  # 0xD4
        0,  # 0xD8
        value_table_offset,  # 0xDC
        0,  # 0xE0
        value_table_offset,  # 0xE4: value_table_0x07 offset
        value_count,  # 0xE8: count_0x07
        value_table_offset,  # 0xEC
        0,  # 0xF0
        descriptors_offset,  # 0xF4: widget_placements offset
        0,  # 0xF8
        descriptors_offset,  # 0xFC: widget_placements offset
    )
    assert len(screen_header) == SCREEN_HEADER_SIZE

    return (
        file_header
        + screen_header
        + bytes(widget_table)
        + bytes(elem_table)
        + bytes(array_table)
        + bytes(value_table)
        + bytes(descriptors)
        + bytes(value_descriptors)
        + bytes(payloads)
        + preview_block
    )
