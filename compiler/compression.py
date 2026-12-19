"""Xiaomi 5A A5 34 12 image encoding/decoding (Palette, BGRA, RGB565, RLE v1 & v2).

Implements the open Xiaomi RTOS/Vela `5A A5 34 12` image block specification:
- 12-byte image header: `(sign, compressed_flag, 0, 0, width_u16, height_u16, payload_len_u32)`
- `sign = 0x10`: 256x4 BGRA palette (1024 bytes) + 8-bit pixel indices (RLE v2)
- `sign = 0x00`: 32-bit BGRA pixels (RLE v1)
- `sign = 0x03`: 16-bit RGB565 pixels (decode supported)
- `sign = 0x06`: 24-bit RGB565A8 pixels (decode supported)
- Compressed payload magic: `E0 21 A5 5A` + `(raw_len << 4) | bpp` + RLE v1/v2 stream.

Clean-room Python implementation following the MIT-licensed `band10-toolkit`
format specification. Physical watch flashing still requires hardware testing.
"""

from __future__ import annotations

import struct

from PIL import Image

COMPRESSED_IMAGE_MAGIC = b"\xe0\x21\xa5\x5a"
IMAGE_HEADER_SIZE = 12
PALETTE_BYTES = 256 * 4

SIGN_BGRA = 0x00
SIGN_RGB565 = 0x03
SIGN_RGB565A8 = 0x06
SIGN_PALETTE = 0x10

PREVIEW_WIDTH = 244
PREVIEW_HEIGHT = 298
_MAX_RUN = 0x7F


def encode_rle_v1(data: bytes, bytes_per_pixel: int) -> bytes:
    """Encode raw pixel bytes using Xiaomi RLE v1 (`count <= 0x7f` repeat packets)."""
    if bytes_per_pixel < 1 or len(data) % bytes_per_pixel != 0:
        raise ValueError(
            f"RLE v1 input length {len(data)} is not divisible by bpp {bytes_per_pixel}."
        )
    out = bytearray()
    offset = 0
    total = len(data)
    while offset < total:
        count = 1
        pixel = data[offset : offset + bytes_per_pixel]
        while (
            count < _MAX_RUN
            and offset + (count + 1) * bytes_per_pixel <= total
            and data[offset + count * bytes_per_pixel : offset + (count + 1) * bytes_per_pixel]
            == pixel
        ):
            count += 1
        out.append(count)
        out.extend(pixel)
        offset += count * bytes_per_pixel
    return bytes(out)


def decode_rle_v1(encoded: bytes, expected_length: int, bytes_per_pixel: int) -> bytes:
    """Decode Xiaomi RLE v1 stream back into raw pixel bytes."""
    out = bytearray()
    idx = 0
    n = len(encoded)
    while idx < n and len(out) < expected_length:
        ctrl = encoded[idx]
        idx += 1
        count = ctrl & _MAX_RUN
        if count == 0:
            raise ValueError("RLE v1 contains a zero-length packet.")
        if (ctrl & 0x80) == 0:
            if idx + bytes_per_pixel > n:
                raise ValueError("Truncated RLE v1 repeat packet.")
            pixel = encoded[idx : idx + bytes_per_pixel]
            idx += bytes_per_pixel
            out.extend(pixel * count)
        else:
            lit_len = count * bytes_per_pixel
            if idx + lit_len > n:
                raise ValueError("Truncated RLE v1 literal packet.")
            out.extend(encoded[idx : idx + lit_len])
            idx += lit_len
    if len(out) != expected_length:
        raise ValueError(f"RLE v1 produced {len(out)} bytes; expected {expected_length}.")
    return bytes(out)


def encode_rle_v2(data: bytes) -> bytes:
    """Encode palette/index bytes using Xiaomi RLE v2 (repeat >= 3 + literal runs)."""
    out = bytearray()
    offset = 0
    n = len(data)
    while offset < n:
        repeat = 1
        while repeat < _MAX_RUN and offset + repeat < n and data[offset + repeat] == data[offset]:
            repeat += 1
        if repeat >= 3:
            out.append(repeat)
            out.append(data[offset])
            offset += repeat
            continue

        lit_start = offset
        offset += repeat
        while offset < n and offset - lit_start < _MAX_RUN:
            next_rep = 1
            while (
                next_rep < 3
                and offset + next_rep < n
                and data[offset + next_rep] == data[offset]
            ):
                next_rep += 1
            if next_rep >= 3:
                break
            offset += min(next_rep, _MAX_RUN - (offset - lit_start))
        lit_len = offset - lit_start
        out.append(0x80 | lit_len)
        out.extend(data[lit_start:offset])
    return bytes(out)


def decode_rle_v2(encoded: bytes, expected_length: int) -> bytes:
    """Decode Xiaomi RLE v2 stream back into palette + index bytes."""
    out = bytearray()
    idx = 0
    n = len(encoded)
    while idx < n and len(out) < expected_length:
        ctrl = encoded[idx]
        idx += 1
        count = ctrl & _MAX_RUN
        if count == 0:
            raise ValueError("RLE v2 contains a zero-length packet.")
        if (ctrl & 0x80) != 0:
            if idx + count > n:
                raise ValueError("Truncated RLE v2 literal packet.")
            out.extend(encoded[idx : idx + count])
            idx += count
        else:
            if idx >= n:
                raise ValueError("Truncated RLE v2 repeat packet.")
            out.extend([encoded[idx]] * count)
            idx += 1
    if len(out) != expected_length:
        raise ValueError(f"RLE v2 produced {len(out)} bytes; expected {expected_length}.")
    return bytes(out)


def _rgba_to_bgra(rgba: bytes) -> bytes:
    out = bytearray(len(rgba))
    for i in range(0, len(rgba), 4):
        out[i] = rgba[i + 2]
        out[i + 1] = rgba[i + 1]
        out[i + 2] = rgba[i]
        out[i + 3] = rgba[i + 3]
    return bytes(out)


def _try_index_rgba(rgba: bytes) -> bytes | None:
    """Return 1024-byte BGRA palette + 8-bit indices if unique colors <= 256, else None."""
    palette_map: dict[tuple[int, int, int, int], int] = {}
    indices = bytearray(len(rgba) // 4)
    for px_idx, i in enumerate(range(0, len(rgba), 4)):
        key = (rgba[i + 2], rgba[i + 1], rgba[i], rgba[i + 3])  # BGRA
        p_idx = palette_map.get(key)
        if p_idx is None:
            if len(palette_map) == 256:
                return None
            p_idx = len(palette_map)
            palette_map[key] = p_idx
        indices[px_idx] = p_idx

    palette_buf = bytearray(PALETTE_BYTES)
    for (b, g, r, a), p_idx in palette_map.items():
        base = p_idx * 4
        palette_buf[base] = b
        palette_buf[base + 1] = g
        palette_buf[base + 2] = r
        palette_buf[base + 3] = a
    return bytes(palette_buf) + bytes(indices)


def encode_image_block(image: Image.Image, *, compress: bool = True) -> bytes:
    """Encode a Pillow image into a standard 5A A5 34 12 12-byte-header image block."""
    rgba_img = image.convert("RGBA")
    width, height = rgba_img.size
    rgba = rgba_img.tobytes("raw", "RGBA")

    indexed = _try_index_rgba(rgba)
    if indexed is not None:
        sign = SIGN_PALETTE
        bpp = 1
        raw = indexed
    else:
        sign = SIGN_BGRA
        bpp = 4
        raw = _rgba_to_bgra(rgba)

    if compress:
        encoded = encode_rle_v2(raw) if sign == SIGN_PALETTE else encode_rle_v1(raw, bpp)
        payload = COMPRESSED_IMAGE_MAGIC + struct.pack("<I", (len(raw) << 4) | bpp) + encoded
        comp_flag = 4
    else:
        payload = raw
        comp_flag = 0

    header = struct.pack("<BBBBHHI", sign, comp_flag, 0, 0, width, height, len(payload))
    return header + payload


def decode_image_block(buffer: bytes, offset: int = 0) -> tuple[Image.Image, int]:
    """Decode a 5A A5 34 12 image block back into a Pillow RGBA image + byte length."""
    if offset + IMAGE_HEADER_SIZE > len(buffer):
        raise ValueError("Image header extends past buffer.")
    sign, _comp_flag, _b2, _b3, width, height, payload_len = struct.unpack_from(
        "<BBBBHHI", buffer, offset
    )
    if width == 0 or height == 0:
        raise ValueError(f"Invalid image dimensions {width}x{height}.")
    if sign == 0x28 and _comp_flag == 0x0C:
        from compiler.ezip_codec import decode_xiaomi_ezip_block

        return decode_xiaomi_ezip_block(buffer, offset)
    payload_start = offset + IMAGE_HEADER_SIZE
    payload_end = payload_start + payload_len
    if payload_end > len(buffer):
        raise ValueError("Image payload extends past buffer.")

    payload = buffer[payload_start:payload_end]
    if len(payload) >= 8 and payload[:4] == COMPRESSED_IMAGE_MAGIC:
        (info,) = struct.unpack_from("<I", payload, 4)
        bpp = info & 0x0F
        expected_len = info >> 4
        encoded = payload[8:]
        raw = (
            decode_rle_v2(encoded, expected_len)
            if (sign == SIGN_PALETTE or bpp == 1)
            else decode_rle_v1(encoded, expected_len, bpp)
        )
    else:
        raw = payload
        bpp_by_sign = {SIGN_RGB565A8: 3, SIGN_RGB565: 2, SIGN_PALETTE: 1}
        bpp = bpp_by_sign.get(sign, 4)

    pixel_count = width * height
    rgba = bytearray(pixel_count * 4)
    if sign == SIGN_PALETTE or bpp == 1:
        if len(raw) < PALETTE_BYTES + pixel_count:
            raise ValueError("Indexed image payload is truncated.")
        for px in range(pixel_count):
            p_off = raw[PALETTE_BYTES + px] * 4
            out_off = px * 4
            rgba[out_off] = raw[p_off + 2]
            rgba[out_off + 1] = raw[p_off + 1]
            rgba[out_off + 2] = raw[p_off]
            rgba[out_off + 3] = raw[p_off + 3]
    elif bpp == 4:
        if len(raw) < pixel_count * 4:
            raise ValueError("BGRA image payload is truncated.")
        for px in range(pixel_count):
            i = px * 4
            rgba[i] = raw[i + 2]
            rgba[i + 1] = raw[i + 1]
            rgba[i + 2] = raw[i]
            rgba[i + 3] = raw[i + 3]
    elif bpp in (2, 3):
        for px in range(pixel_count):
            i = px * bpp
            lo = raw[i]
            hi = raw[i + 1]
            o = px * 4
            rgba[o] = hi & 0xF8
            rgba[o + 1] = (((hi & 0x07) << 5) | ((lo & 0xE0) >> 3)) & 0xFC
            rgba[o + 2] = (lo & 0x1F) << 3
            rgba[o + 3] = raw[i + 2] if bpp == 3 else 255
    else:
        raise ValueError(f"Unsupported bytes-per-pixel value: {bpp}")

    img = Image.frombytes("RGBA", (width, height), bytes(rgba))
    return img, IMAGE_HEADER_SIZE + payload_len


def encode_preview_block(
    image: Image.Image,
    *,
    width: int = PREVIEW_WIDTH,
    height: int = PREVIEW_HEIGHT,
    compress: bool = True,
) -> bytes:
    """Resize an active render to 244x298 and encode it as a 5A A5 34 12 image block."""
    resized = image.convert("RGBA").resize((width, height), Image.Resampling.LANCZOS)
    return encode_image_block(resized, compress=compress)
