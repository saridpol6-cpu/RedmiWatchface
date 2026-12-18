"""Tests for EditorDocument undo/redo, alignment tools, autosave, and diagnostics."""

from pathlib import Path

import pytest

from designer.autosave import AutosaveManager
from designer.diagnostics import collect_diagnostics
from designer.document import EditorDocument
from designer.tools import align_layers, distribute_layers
from project.schema import LayerType


def test_document_undo_redo_and_persistence(tmp_path: Path) -> None:
    doc = EditorDocument.new_blank("Studio Test")
    assert doc.dirty is False
    assert doc.can_undo is False

    clock = doc.add_layer(LayerType.DIGITAL_CLOCK)
    assert doc.dirty is True
    assert doc.can_undo is True
    assert len(doc.project.layers) == 1

    doc.update_layer(clock.id, "active", x=20, y=40, color="#22D3EE")
    assert doc.find_layer(clock.id, "active").x == 20  # type: ignore[union-attr]

    clone = doc.duplicate_layer(clock.id, "active")
    assert clone is not None
    assert len(doc.project.layers) == 2

    assert doc.undo() is True
    assert len(doc.project.layers) == 1
    assert doc.redo() is True
    assert len(doc.project.layers) == 2

    target = tmp_path / "studio_test.rwfs"
    doc.save(target)
    assert doc.dirty is False

    reopened = EditorDocument.open(target)
    assert reopened.display_name == "Studio Test"
    assert len(reopened.project.layers) == 2


def test_z_order_and_asset_removal_guard() -> None:
    doc = EditorDocument.new_blank()
    a = doc.add_layer(LayerType.SHAPE)
    b = doc.add_layer(LayerType.TEXT)
    assert doc.find_layer(a.id, "active").z_index < doc.find_layer(b.id, "active").z_index  # type: ignore[union-attr]

    assert doc.move_layer_z(a.id, "active", 1) is True
    assert doc.find_layer(a.id, "active").z_index > doc.find_layer(b.id, "active").z_index  # type: ignore[union-attr]

    key = doc.add_image_asset("bg.png", "data:image/png;base64,AAAA")
    img_layer = doc.add_image_layer(key)
    with pytest.raises(ValueError, match="still used by layers"):
        doc.remove_image_asset(key)

    doc.remove_layers("active", [img_layer.id])
    doc.remove_image_asset(key)
    assert key not in doc.project.images


def test_align_and_distribute_tools() -> None:
    doc = EditorDocument.new_blank()
    l1 = doc.add_layer(LayerType.SHAPE, center=(60, 100))
    l2 = doc.add_layer(LayerType.SHAPE, center=(150, 220))
    l3 = doc.add_layer(LayerType.SHAPE, center=(340, 380))

    ids = [l1.id, l2.id, l3.id]
    assert align_layers(doc, "active", ids, "left") is True
    xs = {doc.find_layer(lid, "active").x for lid in ids}  # type: ignore[union-attr]
    assert len(xs) == 1

    assert distribute_layers(doc, "active", ids, "vertical") is True
    ys = sorted(doc.find_layer(lid, "active").y for lid in ids)  # type: ignore[union-attr]
    assert abs((ys[1] - ys[0]) - (ys[2] - ys[1])) <= 1


def test_autosave_writes_separate_file_without_clearing_dirty(tmp_path: Path) -> None:
    doc = EditorDocument.new_blank("My Face")
    doc.add_layer(LayerType.DATE)
    assert doc.dirty is True

    mgr = AutosaveManager(tmp_path / "autosave")
    saved = mgr.autosave(doc)
    assert saved.is_file()
    assert saved.name == "My_Face.autosave.rwfs"
    # Autosave must not clear dirty flag or overwrite document.path
    assert doc.dirty is True
    assert doc.path is None


def test_diagnostics_flags_bright_aod_canvas() -> None:
    doc = EditorDocument.new_blank("Bright AOD")
    doc.update_project(aod_enabled=True)
    big = doc.add_layer(LayerType.SHAPE, scope="aod")
    doc.update_layer(big.id, "aod", x=0, y=0, width=410, height=502, color="#FFFFFF")

    report = collect_diagnostics(doc.project)
    codes = {issue.code for issue in report.issues}
    assert "AOD_LIT_RATIO_HIGH" in codes
    assert report.aod_lit_ratio is not None and report.aod_lit_ratio > 0.5
