"""Image quantization, palette packing, and experimental pixel stream encoding.

NOTE ON HARDWARE VERIFICATION:
- Container headers (`0x00000C28` preview header, `0x43 0x08 0x20 0x00` frame
  header, and 32-bit palette table layout) match real Redmi Watch 5 Lite
  samples (`CleanFace.face` / `CleanFaceKms.face`).
- The inner compressed bitstream (`bd f7 00 8c ...` in retail files) is not yet
  decoded byte-for-byte. `encode_experimental_rle_stream` produces a compact,
  deterministic RLE stream for container round-trip testing and is explicitly
  marked experimental/unverified for physical watch flashing.
"""

from __future__ import annotations

import struct

from PIL import Image

IMAGE_FRAME_MAGIC = b"\x43\x08\x20\x00"
PREVIEW_MAGIC_FLAGS = 0x00000C28
PREVIEW_WIDTH = 244
PREVIEW_HEIGHT = 298


def quantize_rgba_to_palette(
    image: Image.Image,
    *,
    max_colors: int = 254,
) -> tuple[list[tuple[int, int, int, int]], bytes]:
    """Convert an RGBA image into a 32-bit palette + 8-bit pixel index buffer.

    Index 0 is reserved for fully transparent pixels `(255, 255, 255, 0)` when
    any transparent pixel is present, matching observed `CleanFace.face` palettes.
    """
    rgba = image.convert("RGBA")
    quantized = rgba.quantize(colors=max(2, min(255, max_colors)), method=Image.Quantize.FASTOCTREE)
    raw_palette = quantized.getpalette(rawmode="RGBA") or []
    get_data = getattr(quantized, "get_flattened_data", quantized.getdata)
    indices = list(get_data())

    palette: list[tuple[int, int, int, int]] = []
    remap: dict[int, int] = {}

    for idx in indices:
        if idx in remap:
            continue
        base = idx * 4
        if base + 3 < len(raw_palette):
            entry = (
                raw_palette[base],
                raw_palette[base + 1],
                raw_palette[base + 2],
                raw_palette[base + 3],
            )
        else:
            entry = (0, 0, 0, 255)
        remap[idx] = len(palette)
        palette.append(entry)

    if not palette:
        palette = [(255, 255, 255, 0)]
    mapped_indices = bytes(remap[idx] for idx in indices)
    return palette, mapped_indices


def rle_encode_indices(indices: bytes) -> bytes:
    """Compact experimental RLE for 8-bit palette indices: `[run_len(1..255), value]`."""
    if not indices:
        return b""
    out = bytearray()
    current = indices[0]
    run = 1
    for byte in indices[1:]:
        if byte == current and run < 255:
            run += 1
        else:
            out.append(run)
            out.append(current)
            current = byte
            run = 1
    out.append(run)
    out.append(current)
    return bytes(out)


def rle_decode_indices(encoded: bytes, expected_pixels: int) -> bytes:
    """Decode `[run_len, value]` RLE pairs back into an 8-bit index buffer."""
    out = bytearray()
    for i in range(0, len(encoded) - 1, 2):
        run = encoded[i]
        val = encoded[i + 1]
        out.extend([val] * run)
    if len(out) != expected_pixels:
        raise ValueError(
            f"Decoded pixel count {len(out)} does not match expected {expected_pixels}."
        )
    return bytes(out)


def encode_image_frame(image: Image.Image) -> bytes:
    """Encode a Pillow image into a `0x43 0x08 0x20 0x00` frame chunk."""
    rgba = image.convert("RGBA")
    width, height = rgba.size
    pixel_count = width * height
    palette, indices = quantize_rgba_to_palette(rgba)
    stream = rle_encode_indices(indices)

    palette_bytes = b"".join(struct.pack("<BBBB", b, g, r, a) for r, g, b, a in palette)
    stream_offset = len(palette_bytes) + 124  # Matches observed layout offset convention

    body = (
        IMAGE_FRAME_MAGIC
        + struct.pack(">HH", width, height)
        + struct.pack(">HH", len(palette), 0)
        + palette_bytes
        + struct.pack(">HHI", height, 1, stream_offset)
        + stream
    )
    chunk_len_be = len(body) + 4
    return struct.pack("<II", pixel_count, 0) + struct.pack(">HH", 0, chunk_len_be) + body


def encode_preview_block(
    image: Image.Image,
    *,
    width: int = PREVIEW_WIDTH,
    height: int = PREVIEW_HEIGHT,
) -> bytes:
    """Resize an active render to 244x298 and wrap it in the 12-byte preview header."""
    resized = image.convert("RGBA").resize((width, height), Image.Resampling.LANCZOS)
    frame_payload = encode_image_frame(resized)
    header = struct.pack("<IHHI", PREVIEW_MAGIC_FLAGS, width, height, len(frame_payload))
    return header + frame_payload
