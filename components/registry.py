"""Default watch face component definitions (layer factories + palette catalog).

Every data binding created here is marked `simulated` because firmware support
on a real Redmi Watch 5 Lite has not been verified yet.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from project.schema import DataBinding, DataBindingStatus, LayerType, WatchFaceLayer
from renderer.preview import DEFAULT_BINDINGS


@dataclass(frozen=True)
class ComponentSpec:
    """Palette entry describing a component the user can add."""

    layer_type: LayerType
    label_th: str
    label_en: str
    width: int
    height: int
    color: str
    properties: dict[str, Any]

    @property
    def label(self) -> str:
        return f"{self.label_th} ({self.label_en})"


COMPONENT_CATALOG: tuple[ComponentSpec, ...] = (
    ComponentSpec(
        LayerType.DIGITAL_CLOCK, "นาฬิกาดิจิทัล", "Digital Clock", 300, 110, "#FFFFFF",
        {"font_size": 84, "alignment": "center", "bold": True},
    ),
    ComponentSpec(
        LayerType.ANALOG_CLOCK, "นาฬิกาเข็ม", "Analog Clock", 300, 300, "#FFFFFF",
        {"show_seconds": True, "dial_color": "#3F3F46", "second_color": "#EF4444"},
    ),
    ComponentSpec(
        LayerType.DATE, "วันที่", "Date", 240, 36, "#A0B4C8",
        {"font_size": 24, "alignment": "center"},
    ),
    ComponentSpec(
        LayerType.BATTERY, "แบตเตอรี่", "Battery", 120, 32, "#4ADE80",
        {"font_size": 22, "alignment": "center"},
    ),
    ComponentSpec(
        LayerType.STEPS, "จำนวนก้าว", "Steps", 160, 32, "#60A5FA",
        {"font_size": 22, "alignment": "center"},
    ),
    ComponentSpec(
        LayerType.CALORIES, "แคลอรี่", "Calories", 160, 32, "#F97316",
        {"font_size": 22, "alignment": "center"},
    ),
    ComponentSpec(
        LayerType.HEART_RATE, "อัตราการเต้นหัวใจ", "Heart Rate", 160, 32, "#F43F5E",
        {"font_size": 22, "alignment": "center"},
    ),
    ComponentSpec(
        LayerType.PROGRESS, "แถบความคืบหน้า", "Progress", 120, 120, "#22D3EE",
        {"style": "arc", "stroke_width": 10, "track_color": "#27272A"},
    ),
    ComponentSpec(
        LayerType.TEXT, "ข้อความ", "Text", 200, 40, "#FFFFFF",
        {"text": "Text", "font_size": 28, "alignment": "center"},
    ),
    ComponentSpec(
        LayerType.SHAPE, "รูปทรง", "Shape", 120, 120, "#3B82F6",
        {"shape": "rounded_rectangle", "fill": True, "corner_radius": 16, "stroke_width": 2},
    ),
    ComponentSpec(
        LayerType.IMAGE, "รูปภาพ", "Image", 120, 120, "#FFFFFF",
        {"fit": "stretch"},
    ),
)

_SPEC_BY_TYPE: dict[LayerType, ComponentSpec] = {
    spec.layer_type: spec for spec in COMPONENT_CATALOG
}


def get_component_spec(layer_type: LayerType) -> ComponentSpec:
    return _SPEC_BY_TYPE[layer_type]


def create_layer(
    layer_type: LayerType,
    layer_id: str,
    *,
    center: tuple[int, int] | None = None,
    canvas_size: tuple[int, int] = (410, 502),
    size: tuple[int, int] | None = None,
    name: str | None = None,
) -> WatchFaceLayer:
    """Create a new layer with sensible defaults, centred and clamped to the canvas."""
    spec = get_component_spec(layer_type)
    canvas_w, canvas_h = canvas_size
    width, height = size or (spec.width, spec.height)
    width = max(1, min(width, canvas_w))
    height = max(1, min(height, canvas_h))
    cx, cy = center if center is not None else (canvas_w // 2, canvas_h // 2)
    x = max(0, min(int(cx - width / 2), canvas_w - width))
    y = max(0, min(int(cy - height / 2), canvas_h - height))

    binding = None
    default = DEFAULT_BINDINGS.get(layer_type)
    if default is not None:
        binding = DataBinding(
            source=default[0], format_pattern=default[1], status=DataBindingStatus.SIMULATED
        )

    return WatchFaceLayer(
        id=layer_id,
        name=name or spec.label_en,
        type=layer_type,
        x=x,
        y=y,
        width=width,
        height=height,
        color=spec.color,
        binding=binding,
        properties=dict(spec.properties),
    )
