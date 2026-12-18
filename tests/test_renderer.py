"""Tests for the headless Pillow preview engine, data formatting, and image assets."""

from datetime import datetime
from pathlib import Path

from PIL import Image

from designer.document import EditorDocument
from project.schema import LayerType
from renderer import (
    SimulatedData,
    compute_lit_pixel_ratio,
    encode_image_file_as_data_uri,
    format_datetime,
    load_asset_image,
    parse_color,
    render_project,
    resolve_layer_text,
)


def test_format_datetime_tokens_and_literals() -> None:
    dt = datetime(2026, 12, 18, 14, 5, 9)  # Friday
    assert format_datetime("HH:mm:ss", dt) == "14:05:09"
    assert format_datetime("hh:mm a", dt) == "02:05 PM"
    assert format_datetime("EEE dd MMM yyyy", dt) == "Fri 18 Dec 2026"
    assert format_datetime("'Day' d", dt) == "Day 18"


def test_parse_color_variants() -> None:
    assert parse_color("#FFF") == (255, 255, 255, 255)
    assert parse_color("#22D3EE") == (34, 211, 238, 255)
    assert parse_color("#22D3EE80") == (34, 211, 238, 128)
    assert parse_color("invalid", (1, 2, 3, 4)) == (1, 2, 3, 4)


def test_render_all_component_types_at_native_410x502() -> None:
    doc = EditorDocument.new_blank("All Components")
    for layer_type in LayerType:
        doc.add_layer(layer_type, scope="active")

    sim = SimulatedData(
        now=datetime(2026, 12, 18, 9, 30, 15),
        battery_percent=85,
        steps=7500,
        steps_goal=10000,
        calories=410,
        heart_rate=68,
    )
    frame = render_project(doc.project, sim, mode="active")
    assert frame.size == (410, 502)
    assert frame.mode == "RGBA"
    assert compute_lit_pixel_ratio(frame) > 0.01


def test_image_asset_data_uri_round_trip_and_render(tmp_path: Path) -> None:
    png_path = tmp_path / "icon.png"
    sample = Image.new("RGBA", (48, 48), (34, 211, 238, 255))
    sample.save(png_path, format="PNG")

    uri = encode_image_file_as_data_uri(png_path)
    assert uri.startswith("data:image/png;base64,")
    decoded = load_asset_image(uri)
    assert decoded is not None
    assert decoded.size == (48, 48)

    doc = EditorDocument.new_blank("Image Test")
    key = doc.add_image_asset("icon.png", uri)
    layer = doc.add_image_layer(key, center=(205, 251))
    doc.update_layer(layer.id, "active", rotation_deg=15.0, opacity=0.8)

    frame = render_project(doc.project, mode="active")
    assert frame.size == (410, 502)
    # Centre pixel should have cyan contribution on black background
    r, g, b, _ = frame.getpixel((205, 251))
    assert b > 100 and g > 80 and r < 80


def test_resolve_layer_text_for_simulated_sensors() -> None:
    doc = EditorDocument.new_blank()
    batt = doc.add_layer(LayerType.BATTERY)
    hr = doc.add_layer(LayerType.HEART_RATE)
    txt = doc.add_layer(LayerType.TEXT)
    doc.update_layer(txt.id, "active", properties={"text": "REDMI 5 LITE", "font_size": 24})

    sim = SimulatedData(battery_percent=64, heart_rate=77)
    assert resolve_layer_text(doc.find_layer(batt.id, "active"), sim) == "64%"  # type: ignore[arg-type]
    assert resolve_layer_text(doc.find_layer(hr.id, "active"), sim) == "77 bpm"  # type: ignore[arg-type]
    assert resolve_layer_text(doc.find_layer(txt.id, "active"), sim) == "REDMI 5 LITE"  # type: ignore[arg-type]
