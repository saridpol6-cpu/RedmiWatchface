"""Tests for .rwfs project schema, loader, saver, and validator."""

from pathlib import Path

from project import (
    AODConfig,
    CanvasConfig,
    LayerType,
    ProjectMetadata,
    WatchFaceLayer,
    WatchFaceProject,
    load_project,
    save_project,
    validate_project,
)

TEMPLATE_PATH = Path(__file__).resolve().parents[1] / "templates" / "default_digital_410x502.rwfs"
ANALOG_TEMPLATE_PATH = (
    Path(__file__).resolve().parents[1] / "templates" / "analog_sport_410x502.rwfs"
)
BENTO_TEMPLATE_PATH = (
    Path(__file__).resolve().parents[1] / "templates" / "bento_health_410x502.rwfs"
)
ACTIVITY_TRACK_TEMPLATE_PATH = (
    Path(__file__).resolve().parents[1] / "templates" / "activity_track_410x502.rwfs"
)


def test_activity_track_template_loads_and_validates_cleanly() -> None:
    project = load_project(ACTIVITY_TRACK_TEMPLATE_PATH)
    assert project.canvas.width == 410
    assert project.canvas.height == 502
    assert len(project.layers) == 15
    assert project.aod.enabled is True
    assert validate_project(project) == []


def test_starter_template_loads_and_validates_cleanly() -> None:
    project = load_project(TEMPLATE_PATH)
    assert project.schema_version == "1.0.0"
    assert project.canvas.width == 410
    assert project.canvas.height == 502
    assert len(project.layers) == 3
    assert project.aod.enabled is True

    issues = validate_project(project)
    assert issues == []


def test_analog_template_loads_and_validates_cleanly() -> None:
    project = load_project(ANALOG_TEMPLATE_PATH)
    assert project.canvas.width == 410
    assert project.canvas.height == 502
    assert len(project.layers) == 4
    assert project.aod.enabled is True
    assert validate_project(project) == []


def test_bento_template_loads_and_validates_cleanly() -> None:
    project = load_project(BENTO_TEMPLATE_PATH)
    assert project.canvas.width == 410
    assert project.canvas.height == 502
    assert len(project.layers) == 14
    assert project.aod.enabled is True
    assert validate_project(project) == []


def test_project_save_and_load_round_trip(tmp_path: Path) -> None:
    original = WatchFaceProject(
        metadata=ProjectMetadata(name="Round Trip Test", author="QA"),
        canvas=CanvasConfig(width=410, height=502),
        layers=[
            WatchFaceLayer(
                id="clock_1",
                name="Main Clock",
                type=LayerType.DIGITAL_CLOCK,
                x=40,
                y=100,
                width=330,
                height=100,
            )
        ],
    )
    target = tmp_path / "sample.rwfs"
    save_project(original, target)
    loaded = load_project(target)
    assert loaded == original


def test_validator_catches_errors_and_warnings() -> None:
    bad_project = WatchFaceProject(
        metadata=ProjectMetadata(name="Invalid Face"),
        canvas=CanvasConfig(width=400, height=400),
        layers=[
            WatchFaceLayer(
                id="dup",
                name="Clipped Layer",
                type=LayerType.IMAGE,
                x=-10,
                y=50,
                width=100,
                height=100,
                asset_ref="missing.png",
            ),
            WatchFaceLayer(
                id="dup",
                name="Duplicate Layer",
                type=LayerType.TEXT,
                x=50,
                y=50,
                width=100,
                height=40,
                font_ref="missing_font",
            ),
        ],
        aod=AODConfig(enabled=True, background_color="#111111", layers=[]),
    )
    issues = validate_project(bad_project)
    codes = {issue.code for issue in issues}
    assert "CANVAS_RESOLUTION_MISMATCH" in codes
    assert "DUPLICATE_LAYER_ID" in codes
    assert "LAYER_CLIPPED" in codes
    assert "MISSING_ASSET_REF" in codes
    assert "MISSING_FONT_REF" in codes
    assert "AOD_NON_BLACK_BACKGROUND" in codes
