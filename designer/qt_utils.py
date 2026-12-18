"""Small helpers bridging Pillow images and Qt."""

from __future__ import annotations

from PIL import Image
from PySide6.QtGui import QColor, QImage, QPixmap


def pil_to_qimage(image: Image.Image) -> QImage:
    """Convert a Pillow image to a detached QImage (RGBA8888)."""
    rgba = image.convert("RGBA")
    data = rgba.tobytes("raw", "RGBA")
    qimage = QImage(data, rgba.width, rgba.height, rgba.width * 4, QImage.Format.Format_RGBA8888)
    return qimage.copy()  # detach from the Python buffer


def pil_to_qpixmap(image: Image.Image) -> QPixmap:
    return QPixmap.fromImage(pil_to_qimage(image))


def color_to_hex(color: QColor) -> str:
    """Return #RRGGBB, or #RRGGBBAA when the colour is not fully opaque."""
    base = f"#{color.red():02X}{color.green():02X}{color.blue():02X}"
    return base if color.alpha() == 255 else f"{base}{color.alpha():02X}"


def hex_to_color(value: str) -> QColor:
    text = value.strip().lstrip("#")
    if len(text) == 8:
        return QColor(
            int(text[0:2], 16),
            int(text[2:4], 16),
            int(text[4:6], 16),
            int(text[6:8], 16),
        )
    color = QColor(f"#{text}")
    return color if color.isValid() else QColor("#FFFFFF")
