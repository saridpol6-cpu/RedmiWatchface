"""Headless preview engine (Pillow) for .rwfs watch face projects."""

from renderer.engine import (
    PreviewMode,
    compute_lit_pixel_ratio,
    layers_for_mode,
    ordered_layers,
    parse_color,
    render_layer_tile,
    render_project,
)
from renderer.fonts import encode_font_file_as_data_uri, resolve_font
from renderer.images import encode_image_file_as_data_uri, load_asset_image
from renderer.preview import (
    DEFAULT_BINDINGS,
    KNOWN_SOURCES,
    SimulatedData,
    format_datetime,
    resolve_binding,
    resolve_layer_text,
)

__all__ = [
    "DEFAULT_BINDINGS",
    "KNOWN_SOURCES",
    "PreviewMode",
    "SimulatedData",
    "compute_lit_pixel_ratio",
    "encode_font_file_as_data_uri",
    "encode_image_file_as_data_uri",
    "format_datetime",
    "layers_for_mode",
    "load_asset_image",
    "ordered_layers",
    "parse_color",
    "render_layer_tile",
    "render_project",
    "resolve_binding",
    "resolve_font",
    "resolve_layer_text",
]
