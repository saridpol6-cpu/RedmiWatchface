"""SiFli SF32LB52x eZip (`43 08 20 00`) image block codec for Redmi Watch 5 Lite.

Xiaomi Redmi Watch 5 Lite (M2352W1) uses the SiFli SF32LB523 SoC whose native
watch face container (`5A A5 34 12`) stores `0x02` single images, `0x03` image
array frames, and the `244x298` preview in SiFli eZip (`43 08 20 00`) format
wrapped in a 20-byte Xiaomi RTOS image block header:

    +0x00 (4B): 28 0c 00 00  (0x00000C28 — Xiaomi eZip image marker)
    +0x04 (2B): width  (uint16 LE)
    +0x06 (2B): height (uint16 LE)
    +0x08 (4B): data_size (uint32 LE = 8 + len(ezip_payload_padded))
    +0x0C (4B): pixel_count (uint32 LE = width * height)
    +0x10 (4B): 0 (uint32 LE)
    +0x14 (..): ezip_payload (4-byte BE length + `43 08 20 00` ...), 4B-aligned

Encoding and decoding invoke the official SiFli `ezip.exe` host tool
(`OpenSiFli/SiFli-SDK`, Apache-2.0) located via `RWFS_EZIP_PATH` or standard
local tool paths (`tools/ezip.exe`, `device_dumps/sifli_ezip/ezip.exe`).
"""

from __future__ import annotations

import os
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

EZIP_IMAGE_MAGIC_FLAGS = 0x00000C28
EZIP_SF52_MAGIC = b"\x43\x08\x20\x00"
EZIP_WRAPPER_SIZE = 12
EZIP_INNER_PREFIX_SIZE = 8

_REPO_ROOT = Path(__file__).resolve().parents[1]


def find_ezip_binary(explicit_path: str | Path | None = None) -> Path | None:
    """Locate the SiFli `ezip.exe` (or `ezip`) host binary if available locally."""
    candidates: list[Path] = []
    if explicit_path is not None:
        candidates.append(Path(explicit_path))
    env_path = os.environ.get("RWFS_EZIP_PATH")
    if env_path:
        candidates.append(Path(env_path))
    candidates.extend(
        [
            _REPO_ROOT / "tools" / "ezip.exe",
            _REPO_ROOT / "device_dumps" / "sifli_ezip" / "ezip.exe",
            Path(sys.executable).resolve().parent / "tools" / "ezip.exe",
            Path(sys.executable).resolve().parent / "_internal" / "tools" / "ezip.exe",
            Path.cwd() / "tools" / "ezip.exe",
            Path.cwd() / "device_dumps" / "sifli_ezip" / "ezip.exe",
        ]
    )
    for path in candidates:
        if path.is_file():
            return path
    return None


def is_ezip_available(explicit_path: str | Path | None = None) -> bool:
    """Return True when the SiFli `ezip` host encoder/decoder is available."""
    return find_ezip_binary(explicit_path) is not None


def _pad4_bytes(raw: bytes) -> bytes:
    rem = len(raw) % 4
    return raw if rem == 0 else raw + (b"\x00" * (4 - rem))


def encode_sifli_ezip_payload(
    image: Image.Image,
    *,
    chip: str = "sf52x",
    ezip_path: str | Path | None = None,
    max_palette_colors: int | None = 254,
) -> bytes:
    """Encode an RGBA Pillow image into raw SiFli eZip payload (`u32 BE len + 43 08 20 00 ...`).

    When `max_palette_colors` is set (default 254), images with >254 unique RGBA
    colors are quantized via FASTOCTREE so SiFli `sf52x` emits `43 08 20 00`
    indexed palette blocks matching stock Redmi Watch 5 Lite `.face` files.
    """
    exe = find_ezip_binary(ezip_path)
    if exe is None:
        raise FileNotFoundError(
            "SiFli ezip binary not found. Set RWFS_EZIP_PATH or place ezip.exe in "
            "tools/ezip.exe (from OpenSiFli/SiFli-SDK)."
        )

    rgba = image.convert("RGBA")
    if max_palette_colors is not None:
        unique_colors = rgba.getcolors(maxcolors=max_palette_colors)
        if unique_colors is None:
            rgba = rgba.quantize(
                colors=max_palette_colors,
                method=Image.Quantize.FASTOCTREE,
            ).convert("RGBA")
    with tempfile.TemporaryDirectory(prefix="rwfs_ezip_enc_") as tmp:
        tmp_dir = Path(tmp)
        in_png = tmp_dir / "input.png"
        out_dir = tmp_dir / "out"
        out_dir.mkdir(parents=True, exist_ok=True)
        rgba.save(in_png, format="PNG")

        cmd = [
            str(exe),
            "-convert",
            str(in_png),
            "-rgb888",
            "-binfile",
            "2",
            "-binext",
            ".ezip",
            "-chip",
            chip,
            "-outdir",
            str(out_dir),
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
        out_file = out_dir / "input.ezip"
        if proc.returncode != 0 or not out_file.is_file():
            raise RuntimeError(
                f"SiFli ezip encode failed (rc={proc.returncode}): "
                f"{(proc.stderr or proc.stdout).strip()}"
            )

        raw = out_file.read_bytes()
        if len(raw) < 12:
            raise ValueError(f"Unexpected short ezip output ({len(raw)} bytes).")
        # Strip the 4-byte LVGL header; keep the 4-byte BE length + SiFli eZip body
        # (0x43 = indexed 1/2/4/8-bit palette eZip, 0x46 = true-color eZip).
        payload = raw[4:]
        if payload[4] not in (0x43, 0x46):
            raise ValueError(
                f"Expected SiFli eZip marker 0x43 or 0x46, got {payload[4:8].hex(' ')}."
            )
        return _pad4_bytes(payload)


def encode_xiaomi_ezip_block(
    image: Image.Image,
    *,
    chip: str = "sf52x",
    ezip_path: str | Path | None = None,
) -> bytes:
    """Wrap an image in the exact Xiaomi `0x00000C28` + `43 08 20 00` block format."""
    rgba = image.convert("RGBA")
    w, h = rgba.size
    ezip_payload = encode_sifli_ezip_payload(rgba, chip=chip, ezip_path=ezip_path)
    inner = struct.pack("<II", w * h, 0) + ezip_payload
    wrapper = struct.pack("<IHHI", EZIP_IMAGE_MAGIC_FLAGS, w, h, len(inner))
    return wrapper + inner


def decode_xiaomi_ezip_block(
    data: bytes,
    offset: int = 0,
    *,
    ezip_path: str | Path | None = None,
) -> tuple[Image.Image, int]:
    """Decode a Xiaomi `0x00000C28` + `43 08 20 00` image block back into an RGBA Image."""
    exe = find_ezip_binary(ezip_path)
    if exe is None:
        raise FileNotFoundError(
            "SiFli ezip binary not found. Set RWFS_EZIP_PATH or place ezip.exe in tools/ezip.exe."
        )
    if offset + EZIP_WRAPPER_SIZE + EZIP_INNER_PREFIX_SIZE > len(data):
        raise ValueError("Truncated Xiaomi eZip image block header.")

    magic_flags, w, h, data_size = struct.unpack_from("<IHHI", data, offset)
    if magic_flags != EZIP_IMAGE_MAGIC_FLAGS:
        raise ValueError(f"Unexpected eZip block magic_flags: {magic_flags:#010x}.")
    block_end = offset + EZIP_WRAPPER_SIZE + data_size
    if block_end > len(data):
        raise ValueError("Truncated Xiaomi eZip image block payload.")

    ezip_payload = data[offset + EZIP_WRAPPER_SIZE + EZIP_INNER_PREFIX_SIZE : block_end]
    with tempfile.TemporaryDirectory(prefix="rwfs_ezip_dec_") as tmp:
        tmp_dir = Path(tmp)
        in_bin = tmp_dir / "frame.bin"
        out_dir = tmp_dir / "out"
        out_dir.mkdir(parents=True, exist_ok=True)
        in_bin.write_bytes(ezip_payload)

        cmd = [
            str(exe),
            "-convert",
            str(in_bin),
            "-spt",
            "1",
            "-dpt",
            "0",
            "-outdir",
            str(out_dir),
            "-dec_off_no_header",
            "0",
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
        out_png = out_dir / "frame.png"
        if proc.returncode != 0 or not out_png.is_file():
            raise RuntimeError(
                f"SiFli ezip decode failed (rc={proc.returncode}): "
                f"{(proc.stderr or proc.stdout).strip()}"
            )
        with Image.open(out_png) as img:
            decoded = img.convert("RGBA")
        if decoded.size != (w, h):
            raise ValueError(f"Decoded eZip dimensions {decoded.size} != header {(w, h)}.")
        return decoded, EZIP_WRAPPER_SIZE + data_size
