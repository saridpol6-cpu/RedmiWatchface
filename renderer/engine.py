"""Pillow-based preview renderer for .rwfs watch face projects.

The renderer is independent of Qt so it can run headless in tests/CI. The
desktop editor displays the image produced here, so the canvas is WYSIWYG
with the preview engine.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

from PIL import Image, ImageDraw

from project.schema import LayerType, WatchFaceLayer, WatchFaceProject
from renderer.fonts import resolve_font
from renderer.images import load_asset_image
from renderer.preview import SimulatedData, resolve_binding, resolve_layer_text

PreviewMode = Literal["active", "aod"]

TEXT_LAYER_TYPES = frozenset(
    {
        LayerType.TEXT,
        LayerType.DIGITAL_CLOCK,
        LayerType.DATE,
        LayerType.BATTERY,
        LayerType.STEPS,
        LayerType.CALORIES,
        LayerType.HEART_RATE,
    }
)

RGBA = tuple[int, int, int, int]


def parse_color(value: str | None, default: RGBA = (255, 255, 255, 255)) -> RGBA:
    """Parse #RGB, #RRGGBB or #RRGGBBAA into an RGBA tuple."""
    if not value:
        return default
    text = value.strip().lstrip("#")
    try:
        if len(text) == 3:
            r, g, b = (int(ch * 2, 16) for ch in text)
            return (r, g, b, 255)
        if len(text) == 6:
            return (int(text[0:2], 16), int(text[2:4], 16), int(text[4:6], 16), 255)
        if len(text) == 8:
            return (
                int(text[0:2], 16),
                int(text[2:4], 16),
                int(text[4:6], 16),
                int(text[6:8], 16),
            )
    except ValueError:
        pass
    return default


@dataclass
class RenderContext:
    """Shared state for rendering one frame."""

    data: SimulatedData
    images: dict[str, str]
    fonts: dict[str, str]
    base_dir: Path | None = None
    image_cache: dict[str, Image.Image | None] = field(default_factory=dict)

    def get_image(self, asset_ref: str | None) -> Image.Image | None:
        if not asset_ref or asset_ref not in self.images:
            return None
        value = self.images[asset_ref]
        if value not in self.image_cache:
            self.image_cache[value] = load_asset_image(value, self.base_dir)
        return self.image_cache[value]


def layers_for_mode(project: WatchFaceProject, mode: PreviewMode) -> list[WatchFaceLayer]:
    return project.aod.layers if mode == "aod" else project.layers


def ordered_layers(layers: list[WatchFaceLayer]) -> list[WatchFaceLayer]:
    """Return layers in paint order (lowest z first, stable by list order)."""
    return [layer for _, layer in sorted(enumerate(layers), key=lambda p: (p[1].z_index, p[0]))]


def _draw_text(
    tile: Image.Image, text: str, layer: WatchFaceLayer, ctx: RenderContext, color: RGBA
) -> None:
    draw = ImageDraw.Draw(tile)
    props = layer.properties
    size = int(props.get("font_size") or max(8, int(layer.height * 0.7)))
    font = resolve_font(size, layer.font_ref, ctx.fonts, ctx.base_dir, bold=bool(props.get("bold")))
    w, h = tile.size
    align = props.get("alignment", "center")
    if align == "left":
        anchor, xy = "lm", (0.0, h / 2)
    elif align == "right":
        anchor, xy = "rm", (float(w), h / 2)
    else:
        anchor, xy = "mm", (w / 2, h / 2)
    try:
        draw.text(xy, text, font=font, fill=color, anchor=anchor)
    except (ValueError, TypeError):  # bitmap fallback fonts do not support anchors
        draw.text((0, 0), text, font=font, fill=color)


def _draw_analog(tile: Image.Image, layer: WatchFaceLayer, data: SimulatedData) -> None:
    draw = ImageDraw.Draw(tile)
    props = layer.properties
    w, h = tile.size
    cx, cy = w / 2, h / 2
    r = max(1.0, min(w, h) / 2 - 2)
    dial = parse_color(props.get("dial_color", "#3F3F46"))
    draw.ellipse((cx - r, cy - r, cx + r, cy + r), outline=dial, width=max(1, int(r * 0.03)))
    for i in range(12):
        angle = math.radians(i * 30)
        inner = r * (0.80 if i % 3 == 0 else 0.88)
        outer = r * 0.95
        draw.line(
            (
                cx + inner * math.sin(angle),
                cy - inner * math.cos(angle),
                cx + outer * math.sin(angle),
                cy - outer * math.cos(angle),
            ),
            fill=dial,
            width=max(1, int(r * (0.03 if i % 3 == 0 else 0.015))),
        )

    def hand(deg: float, length: float, width: int, color: RGBA) -> None:
        rad = math.radians(deg)
        draw.line(
            (cx, cy, cx + length * math.sin(rad), cy - length * math.cos(rad)),
            fill=color,
            width=width,
        )

    t = data.now
    base = layer.color
    hand(
        ((t.hour % 12) + t.minute / 60) * 30,
        r * 0.5,
        max(2, int(r * 0.06)),
        parse_color(props.get("hour_color", base)),
    )
    hand(
        (t.minute + t.second / 60) * 6,
        r * 0.75,
        max(2, int(r * 0.04)),
        parse_color(props.get("minute_color", base)),
    )
    if props.get("show_seconds", True):
        hand(
            t.second * 6,
            r * 0.85,
            max(1, int(r * 0.015)),
            parse_color(props.get("second_color", "#EF4444")),
        )
    dot = max(2.0, r * 0.05)
    draw.ellipse((cx - dot, cy - dot, cx + dot, cy + dot), fill=parse_color(base))


def _draw_shape(tile: Image.Image, layer: WatchFaceLayer, color: RGBA) -> None:
    draw = ImageDraw.Draw(tile)
    props = layer.properties
    w, h = tile.size
    shape = props.get("shape", "rectangle")
    stroke = max(1, int(props.get("stroke_width", 2)))
    box = (0, 0, w - 1, h - 1)
    if shape == "line":
        draw.line((0, h / 2, w, h / 2), fill=color, width=stroke)
        return
    kwargs: dict[str, object] = (
        {"fill": color} if props.get("fill", True) else {"outline": color, "width": stroke}
    )
    if shape == "ellipse":
        draw.ellipse(box, **kwargs)
    elif shape == "rounded_rectangle":
        radius = max(0, min(int(props.get("corner_radius", 16)), min(w, h) // 2))
        draw.rounded_rectangle(box, radius=radius, **kwargs)
    else:
        draw.rectangle(box, **kwargs)


def _draw_progress(
    tile: Image.Image, layer: WatchFaceLayer, data: SimulatedData, color: RGBA
) -> None:
    draw = ImageDraw.Draw(tile)
    props = layer.properties
    w, h = tile.size
    binding = resolve_binding(layer)
    frac = data.fraction(binding[0]) if binding else 0.0
    track = parse_color(props.get("track_color", "#27272A"))
    stroke = max(1, int(props.get("stroke_width", 10)))
    if props.get("style", "arc") == "bar":
        radius = h // 2
        draw.rounded_rectangle((0, 0, w - 1, h - 1), radius=radius, fill=track)
        fill_w = int((w - 1) * frac)
        if fill_w > 0:
            draw.rounded_rectangle(
                (0, 0, fill_w, h - 1), radius=min(radius, fill_w // 2), fill=color
            )
        return
    half = stroke / 2
    box = (half, half, w - 1 - half, h - 1 - half)
    if box[2] <= box[0] or box[3] <= box[1]:
        return
    draw.arc(box, 0, 360, fill=track, width=stroke)
    if frac > 0:
        draw.arc(box, -90, -90 + 360 * frac, fill=color, width=stroke)


def _select_image_asset_ref(layer: WatchFaceLayer, data: SimulatedData) -> str | None:
    """Pick the active frame asset key for multi-frame bound image layers."""
    frames = layer.properties.get("frames")
    if isinstance(frames, list) and frames:
        source = layer.binding.source if layer.binding else None
        if source is None:
            binding = resolve_binding(layer)
            source = binding[0] if binding else None
        frac = data.fraction(source) if source else 0.0
        idx = max(0, min(len(frames) - 1, int(round(frac * (len(frames) - 1)))))
        return str(frames[idx])
    return layer.asset_ref


def _draw_image(tile: Image.Image, layer: WatchFaceLayer, ctx: RenderContext) -> None:
    w, h = tile.size
    src = ctx.get_image(_select_image_asset_ref(layer, ctx.data))
    if src is None:
        draw = ImageDraw.Draw(tile)
        magenta = (236, 72, 153, 255)
        draw.rectangle((0, 0, w - 1, h - 1), outline=magenta, width=2)
        draw.line((0, 0, w - 1, h - 1), fill=magenta, width=1)
        draw.line((0, h - 1, w - 1, 0), fill=magenta, width=1)
        return
    if layer.properties.get("fit", "stretch") == "contain":
        scale = min(w / src.width, h / src.height)
        size = (max(1, int(src.width * scale)), max(1, int(src.height * scale)))
        resized = src.resize(size, Image.Resampling.LANCZOS)
        tile.alpha_composite(resized, dest=((w - size[0]) // 2, (h - size[1]) // 2))
    else:
        tile.alpha_composite(src.resize((w, h), Image.Resampling.LANCZOS))


def render_layer_tile(layer: WatchFaceLayer, ctx: RenderContext) -> Image.Image:
    """Render a single layer into an RGBA tile of the layer's size (no rotation)."""
    tile = Image.new("RGBA", (layer.width, layer.height), (0, 0, 0, 0))
    color = parse_color(layer.color)
    if layer.type in TEXT_LAYER_TYPES:
        _draw_text(tile, resolve_layer_text(layer, ctx.data), layer, ctx, color)
    elif layer.type == LayerType.ANALOG_CLOCK:
        _draw_analog(tile, layer, ctx.data)
    elif layer.type == LayerType.SHAPE:
        _draw_shape(tile, layer, color)
    elif layer.type == LayerType.PROGRESS:
        _draw_progress(tile, layer, ctx.data, color)
    elif layer.type == LayerType.IMAGE:
        _draw_image(tile, layer, ctx)
    return tile


def _apply_opacity(tile: Image.Image, opacity: float) -> Image.Image:
    if opacity >= 1.0:
        return tile
    alpha = tile.getchannel("A").point(lambda a: int(a * opacity))
    tile.putalpha(alpha)
    return tile


def render_project(
    project: WatchFaceProject,
    data: SimulatedData | None = None,
    *,
    mode: PreviewMode = "active",
    base_dir: Path | None = None,
    image_cache: dict[str, Image.Image | None] | None = None,
) -> Image.Image:
    """Render the project at native canvas resolution and return an RGBA image."""
    ctx = RenderContext(
        data=data or SimulatedData(),
        images=project.images,
        fonts=project.fonts,
        base_dir=base_dir,
        image_cache=image_cache if image_cache is not None else {},
    )
    width, height = project.canvas.width, project.canvas.height
    bg_value = project.aod.background_color if mode == "aod" else project.canvas.background_color
    frame = Image.new("RGBA", (width, height), parse_color(bg_value, (0, 0, 0, 255)))

    for layer in ordered_layers(layers_for_mode(project, mode)):
        if not layer.visible or layer.opacity <= 0:
            continue
        tile = _apply_opacity(render_layer_tile(layer, ctx), layer.opacity)
        if layer.rotation_deg % 360:
            # Positive rotation is clockwise, matching the Qt canvas.
            tile = tile.rotate(-layer.rotation_deg, resample=Image.Resampling.BICUBIC, expand=True)
        cx = layer.x + layer.width / 2
        cy = layer.y + layer.height / 2
        overlay = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        overlay.paste(tile, (round(cx - tile.width / 2), round(cy - tile.height / 2)))
        frame = Image.alpha_composite(frame, overlay)
    return frame


def compute_lit_pixel_ratio(image: Image.Image, threshold: int = 16) -> float:
    """Return the fraction of pixels brighter than `threshold` (0..255 luminance)."""
    gray = image.convert("L")
    histogram = gray.histogram()
    total = sum(histogram)
    if total == 0:
        return 0.0
    lit = sum(histogram[threshold + 1 :])
    return lit / total
