"""Device profile model and loader for Xiaomi Redmi Watch 5 Lite.

All unverified hardware/firmware parameters are explicitly flagged so that
downstream tools never treat community-reported defaults as physical-device proof.
"""

from __future__ import annotations

import json
from pathlib import Path

from pydantic import BaseModel, Field

DEFAULT_PROFILES_PATH = Path(__file__).with_name("device_profiles.json")


class DisplaySpec(BaseModel):
    """Display geometry and panel characteristics."""

    width: int = Field(gt=0, description="Display width in pixels")
    height: int = Field(gt=0, description="Display height in pixels")
    panel_type: str = Field(default="AMOLED")
    resolution_verified: bool = Field(
        default=False,
        description="True only after confirming on physical hardware",
    )
    supports_aod: bool = Field(default=True)
    aod_verified: bool = Field(default=False)


class ConnectivitySpec(BaseModel):
    """Connectivity and protocol metadata."""

    protocol_family: str = Field(default="xiaomi_protobuf_ble")
    protocol_verified: bool = Field(default=False)
    reference_companion_app: str = Field(default="Mi Fitness (Android)")


class DeviceConstraints(BaseModel):
    """Resource and burn-in safety limits."""

    max_flash_bytes: int | None = Field(
        default=None,
        description="Maximum watch face binary size in bytes once verified",
    )
    safe_area_margin_px: int = Field(default=16, ge=0)
    aod_max_lit_pixel_ratio: float = Field(default=0.15, gt=0.0, le=1.0)


class DeviceProfile(BaseModel):
    """Complete hardware profile for a target watch model."""

    id: str
    name: str
    os: str
    device_type_id: int | None = None
    device_type_verified: bool = False
    firmware_version: str | None = Field(
        default=None,
        description="Never hardcoded; must be read from a real device",
    )
    display: DisplaySpec
    connectivity: ConnectivitySpec = Field(default_factory=ConnectivitySpec)
    constraints: DeviceConstraints = Field(default_factory=DeviceConstraints)
    notes: str = ""

    @property
    def is_fully_verified(self) -> bool:
        """Return True only when hardware, firmware, and protocol are verified."""
        return (
            self.display.resolution_verified
            and self.device_type_verified
            and self.firmware_version is not None
            and self.connectivity.protocol_verified
        )


def load_device_profiles(path: Path | None = None) -> dict[str, DeviceProfile]:
    """Load device profiles from JSON into a dictionary keyed by profile id."""
    source = path or DEFAULT_PROFILES_PATH
    raw = json.loads(source.read_text(encoding="utf-8"))
    profiles: dict[str, DeviceProfile] = {}
    for item in raw.get("profiles", []):
        profile = DeviceProfile.model_validate(item)
        profiles[profile.id] = profile
    return profiles


def get_default_device_profile() -> DeviceProfile:
    """Return the default Redmi Watch 5 Lite profile."""
    profiles = load_device_profiles()
    return profiles["redmi_watch_5_lite"]
