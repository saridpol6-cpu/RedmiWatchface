"""Font resolution for the preview renderer (project fonts + system fallbacks)."""

from __future__ import annotations

import base64
import binascii
import io
from functools import lru_cache
from pathlib import Path

from PIL import ImageFont

FontType = ImageFont.FreeTypeFont | ImageFont.ImageFont

REGULAR_FALLBACKS: tuple[str, ...] = (
    "segoeui.ttf",
    "arial.ttf",
    "tahoma.ttf",
    "DejaVuSans.ttf",
)
BOLD_FALLBACKS: tuple[str, ...] = (
    "segoeuib.ttf",
    "arialbd.ttf",
    "tahomabd.ttf",
    "DejaVuSans-Bold.ttf",
)


@lru_cache(maxsize=256)
def _load_truetype_path(source: str, size: int) -> ImageFont.FreeTypeFont | None:
    try:
        return ImageFont.truetype(source, size)
    except OSError:
        return None


@lru_cache(maxsize=64)
def _load_truetype_data_uri(data_uri: str, size: int) -> ImageFont.FreeTypeFont | None:
    try:
        _, encoded = data_uri.split(",", 1)
        raw = base64.b64decode(encoded, validate=True)
        return ImageFont.truetype(io.BytesIO(raw), size)
    except (OSError, ValueError, binascii.Error):
        return None


def encode_font_file_as_data_uri(path: str | Path) -> str:
    """Read a TrueType/OpenType font file, verify it with Pillow, and encode as data URI."""
    font_path = Path(path)
    raw = font_path.read_bytes()
    try:
        ImageFont.truetype(io.BytesIO(raw), 16)
    except OSError as exc:
        raise ValueError(f"Not a readable TTF/OTF font: {font_path}") from exc
    suffix = font_path.suffix.lower()
    mime = "font/otf" if suffix == ".otf" else "font/ttf"
    return f"data:{mime};base64," + base64.b64encode(raw).decode("ascii")


def resolve_font(
    size: int,
    font_ref: str | None = None,
    fonts: dict[str, str] | None = None,
    base_dir: Path | None = None,
    *,
    bold: bool = False,
) -> FontType:
    """Return a font for rendering, falling back to system/default fonts."""
    size = max(1, int(size))
    if font_ref and fonts and font_ref in fonts:
        value = fonts[font_ref]
        font: ImageFont.FreeTypeFont | None
        if value.startswith("data:"):
            font = _load_truetype_data_uri(value, size)
        else:
            path = Path(value)
            if not path.is_absolute() and base_dir is not None:
                path = base_dir / path
            font = _load_truetype_path(str(path), size)
        if font is not None:
            return font

    candidates = (BOLD_FALLBACKS + REGULAR_FALLBACKS) if bold else REGULAR_FALLBACKS
    for name in candidates:
        font = _load_truetype_path(name, size)
        if font is not None:
            return font
    return ImageFont.load_default(size=size)
