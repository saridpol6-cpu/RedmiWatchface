"""Simulated sensor data and text formatting for watch face preview.

All data here is SIMULATED. Firmware support for each data source on a real
Redmi Watch 5 Lite has not been verified yet.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime

from project.schema import LayerType, WatchFaceLayer

WEEKDAYS_SHORT = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
WEEKDAYS_LONG = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
MONTHS_SHORT = (
    "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
)
MONTHS_LONG = (
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
)

# Longest tokens first so that e.g. "MMM" wins over "MM".
_TOKEN_RE = re.compile(r"yyyy|MMMM|MMM|MM|EEEE|EEE|dd|d|HH|H|hh|h|mm|ss|a")

# Default (source, format_pattern) per data-bound layer type.
DEFAULT_BINDINGS: dict[LayerType, tuple[str, str]] = {
    LayerType.DIGITAL_CLOCK: ("time.hhmm", "HH:mm"),
    LayerType.DATE: ("date.short", "EEE dd MMM"),
    LayerType.BATTERY: ("battery.percent", "{}%"),
    LayerType.STEPS: ("steps.count", "{}"),
    LayerType.CALORIES: ("calories.kcal", "{} kcal"),
    LayerType.HEART_RATE: ("heart_rate.bpm", "{} bpm"),
    LayerType.PROGRESS: ("steps.progress", "{}%"),
}

KNOWN_SOURCES: tuple[str, ...] = (
    "time.hhmm",
    "time.hour",
    "time.minute",
    "time.second",
    "date.short",
    "battery.percent",
    "steps.count",
    "steps.goal",
    "steps.progress",
    "calories.kcal",
    "heart_rate.bpm",
)

DATETIME_LAYER_TYPES = frozenset({LayerType.DIGITAL_CLOCK, LayerType.DATE})


def _clamp01(value: float) -> float:
    return max(0.0, min(1.0, value))


@dataclass
class SimulatedData:
    """Simulated watch sensor values used by the preview engine."""

    now: datetime = field(default_factory=datetime.now)
    battery_percent: int = 78
    steps: int = 6543
    steps_goal: int = 10000
    calories: int = 320
    heart_rate: int = 72

    def fraction(self, source: str) -> float:
        """Return a 0..1 progress fraction for progress-style indicators."""
        if source == "steps.progress":
            return _clamp01(self.steps / self.steps_goal) if self.steps_goal > 0 else 0.0
        if source == "battery.percent":
            return _clamp01(self.battery_percent / 100)
        if source == "heart_rate.bpm":
            return _clamp01((self.heart_rate - 40) / 160)
        return 0.0

    def value(self, source: str) -> int | None:
        """Return the simulated numeric value for a data source key."""
        mapping: dict[str, int] = {
            "battery.percent": self.battery_percent,
            "steps.count": self.steps,
            "steps.goal": self.steps_goal,
            "steps.progress": round(self.fraction("steps.progress") * 100),
            "calories.kcal": self.calories,
            "heart_rate.bpm": self.heart_rate,
            "time.hour": self.now.hour,
            "time.minute": self.now.minute,
            "time.second": self.now.second,
        }
        return mapping.get(source)


def _format_token(token: str, dt: datetime) -> str:
    match token:
        case "yyyy":
            return f"{dt.year:04d}"
        case "MMMM":
            return MONTHS_LONG[dt.month - 1]
        case "MMM":
            return MONTHS_SHORT[dt.month - 1]
        case "MM":
            return f"{dt.month:02d}"
        case "EEEE":
            return WEEKDAYS_LONG[dt.weekday()]
        case "EEE":
            return WEEKDAYS_SHORT[dt.weekday()]
        case "dd":
            return f"{dt.day:02d}"
        case "d":
            return str(dt.day)
        case "HH":
            return f"{dt.hour:02d}"
        case "H":
            return str(dt.hour)
        case "hh":
            return f"{(dt.hour % 12) or 12:02d}"
        case "h":
            return str((dt.hour % 12) or 12)
        case "mm":
            return f"{dt.minute:02d}"
        case "ss":
            return f"{dt.second:02d}"
        case "a":
            return "AM" if dt.hour < 12 else "PM"
    return token


def format_datetime(pattern: str, dt: datetime) -> str:
    """Format a datetime using a small, locale-independent token syntax.

    Supported tokens: yyyy MMMM MMM MM EEEE EEE dd d HH H hh h mm ss a.
    Text inside single quotes is emitted literally, e.g. "'Day' d".
    """
    parts = pattern.split("'")
    out: list[str] = []
    for index, part in enumerate(parts):
        if index % 2 == 1:
            out.append(part)
        else:
            out.append(_TOKEN_RE.sub(lambda m: _format_token(m.group(0), dt), part))
    return "".join(out)


def resolve_binding(layer: WatchFaceLayer) -> tuple[str, str] | None:
    """Return the effective (source, pattern) of a layer, applying defaults."""
    default = DEFAULT_BINDINGS.get(layer.type)
    if default is None:
        return None
    source = layer.binding.source if layer.binding else default[0]
    pattern = (
        layer.binding.format_pattern
        if layer.binding and layer.binding.format_pattern
        else default[1]
    )
    return source, pattern


def resolve_layer_text(layer: WatchFaceLayer, data: SimulatedData) -> str:
    """Return the text a text-like layer should display for the simulated data."""
    if layer.type == LayerType.TEXT:
        return str(layer.properties.get("text", layer.name))
    binding = resolve_binding(layer)
    if binding is None:
        return ""
    source, pattern = binding
    if layer.type in DATETIME_LAYER_TYPES:
        return format_datetime(pattern, data.now)
    value = data.value(source)
    shown = "--" if value is None else str(value)
    return pattern.replace("{}", shown) if "{}" in pattern else shown
