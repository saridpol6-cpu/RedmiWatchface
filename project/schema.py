"""Independent .rwfs Watch Face Project Schema (v1.0.0)."""

from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class LayerType(str, Enum):
    """Supported watch face layer types."""

    IMAGE = "image"
    TEXT = "text"
    SHAPE = "shape"
    DIGITAL_CLOCK = "digital_clock"
    ANALOG_CLOCK = "analog_clock"
    DATE = "date"
    BATTERY = "battery"
    STEPS = "steps"
    CALORIES = "calories"
    HEART_RATE = "heart_rate"
    PROGRESS = "progress"


class DataBindingStatus(str, Enum):
    """Verification level for a firmware data binding."""

    VERIFIED = "verified"
    SIMULATED = "simulated"
    EXPERIMENTAL = "experimental"


class DataBinding(BaseModel):
    """Data source binding attached to a watch face layer."""

    source: str = Field(min_length=1, description="Logical data source key, e.g. time.hour")
    format_pattern: str | None = Field(default=None, description="Optional formatting pattern")
    status: DataBindingStatus = Field(
        default=DataBindingStatus.SIMULATED,
        description="Must remain simulated/experimental until confirmed on real firmware",
    )


class WatchFaceLayer(BaseModel):
    """Single drawable element on the watch face or AOD canvas."""

    id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    type: LayerType
    x: int = 0
    y: int = 0
    width: int = Field(gt=0)
    height: int = Field(gt=0)
    rotation_deg: float = 0.0
    opacity: float = Field(default=1.0, ge=0.0, le=1.0)
    visible: bool = True
    locked: bool = False
    z_index: int = 0
    color: str = Field(default="#FFFFFF", description="Hex RGBA or RGB color string")
    asset_ref: str | None = None
    font_ref: str | None = None
    binding: DataBinding | None = None
    properties: dict[str, Any] = Field(default_factory=dict)


class CanvasConfig(BaseModel):
    """Canvas dimensions and editor grid configuration."""

    width: int = Field(default=410, gt=0)
    height: int = Field(default=502, gt=0)
    background_color: str = Field(default="#000000")
    grid_size: int = Field(default=10, gt=0)
    show_safe_area: bool = True


class AODConfig(BaseModel):
    """Separate Always-On Display (AOD) canvas configuration."""

    enabled: bool = False
    background_color: str = Field(default="#000000")
    burn_in_protection: bool = True
    layers: list[WatchFaceLayer] = Field(default_factory=list)


class ProjectMetadata(BaseModel):
    """Human-readable metadata for a watch face project."""

    name: str = Field(min_length=1)
    author: str = Field(default="Unknown")
    version: str = Field(default="0.1.0")
    description: str = Field(default="")
    created_at: str | None = None
    updated_at: str | None = None


class WatchFaceProject(BaseModel):
    """Root schema for an independent .rwfs watch face project."""

    schema_version: str = Field(default="1.0.0")
    device_profile_id: str = Field(default="redmi_watch_5_lite")
    metadata: ProjectMetadata
    canvas: CanvasConfig = Field(default_factory=CanvasConfig)
    layers: list[WatchFaceLayer] = Field(default_factory=list)
    aod: AODConfig = Field(default_factory=AODConfig)
    images: dict[str, str] = Field(default_factory=dict)
    fonts: dict[str, str] = Field(default_factory=dict)
    preview_image: str | None = None
