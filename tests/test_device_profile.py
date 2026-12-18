"""Tests for Xiaomi Redmi Watch 5 Lite device profile and installer guardrails."""

from device import get_default_device_profile, load_device_profiles
from installer import InstallerMode, get_installer_status


def test_default_redmi_watch_5_lite_profile_baseline() -> None:
    profile = get_default_device_profile()
    assert profile.id == "redmi_watch_5_lite"
    assert profile.display.width == 410
    assert profile.display.height == 502
    assert profile.device_type_id == 3652
    # Must never hardcode firmware version or falsely claim verification
    assert profile.firmware_version is None
    assert profile.is_fully_verified is False


def test_load_device_profiles_contains_default() -> None:
    profiles = load_device_profiles()
    assert "redmi_watch_5_lite" in profiles


def test_installer_locked_to_research_mode() -> None:
    status = get_installer_status()
    assert status.mode == InstallerMode.RESEARCH
    assert status.protocol_verified is False
    assert status.can_transfer is False
