"""Image asset loading/encoding for .rwfs projects.

Images imported through the editor are embedded as base64 data URIs inside the
`.rwfs` file so that projects are self-contained and portable between computers.
Plain file paths (absolute or relative to the project file) are also supported.
"""

from __future__ import annotations

import base64
import binascii
import io
from pathlib import Path

from PIL import Image, UnidentifiedImageError

SUPPORTED_IMPORT_FORMATS = {"PNG": "image/png", "JPEG": "image/jpeg", "BMP": "image/bmp"}


def encode_image_file_as_data_uri(path: str | Path) -> str:
    """Read an image file, verify it, and return it as a base64 data URI.

    The source file is opened read-only and never modified.
    """
    raw = Path(path).read_bytes()
    try:
        with Image.open(io.BytesIO(raw)) as probe:
            image_format = probe.format or ""
            probe.verify()
    except (UnidentifiedImageError, OSError) as exc:
        raise ValueError(f"Not a readable image: {path}") from exc
    mime = SUPPORTED_IMPORT_FORMATS.get(image_format)
    if mime is None:
        raise ValueError(f"Unsupported image format '{image_format}' for {path}")
    return f"data:{mime};base64," + base64.b64encode(raw).decode("ascii")


def load_asset_image(value: str | None, base_dir: Path | None = None) -> Image.Image | None:
    """Decode an asset value (data URI or file path) into an RGBA image."""
    if not value:
        return None
    try:
        if value.startswith("data:"):
            _, encoded = value.split(",", 1)
            raw = base64.b64decode(encoded, validate=True)
            with Image.open(io.BytesIO(raw)) as img:
                return img.convert("RGBA")
        path = Path(value)
        if not path.is_absolute() and base_dir is not None:
            path = base_dir / path
        if not path.is_file():
            return None
        with Image.open(path) as img:
            return img.convert("RGBA")
    except (OSError, ValueError, binascii.Error, UnidentifiedImageError):
        return None
