"""Headless offscreen tests for the PySide6 Desktop Editor UI."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6")

from PySide6.QtWidgets import QApplication  # noqa: E402

from app.settings import AppSettings  # noqa: E402
from app.theme import apply_dark_theme  # noqa: E402
from app.window import MainWindow  # noqa: E402
from designer.document import EditorDocument  # noqa: E402


@pytest.fixture(scope="module")
def qapp() -> QApplication:
    app = QApplication.instance() or QApplication(["rwfs-test"])
    apply_dark_theme(app)
    return app


def test_main_window_lifecycle_edit_undo_and_save(qapp: QApplication, tmp_path: Path) -> None:
    settings = AppSettings(autosave_dir=tmp_path / "autosave", autosave_interval_sec=120)
    win = MainWindow(settings=settings)
    try:
        # Starter template starts with 3 active layers and 1 AOD layer
        assert win.canvas.canvas_w == 410
        assert win.canvas.canvas_h == 502
        assert len(win.canvas.items_by_id) == 3

        # Add a steps component via palette activation
        win._on_palette_activated("steps")
        assert len(win.canvas.items_by_id) == 4
        assert len(win.selected_ids) == 1
        added_id = win.selected_ids[0]

        # Nudge, align to canvas center, duplicate, and undo
        win._on_nudge(5, -5)
        win.align_selected("canvas_center")
        win.duplicate_selected()
        assert len(win.canvas.items_by_id) == 5

        win.action_undo()
        assert len(win.canvas.items_by_id) == 4

        # Update layer via property signal
        win._select_single(added_id)
        win._on_property_layer_changes(added_id, {"name": "Steps Counter", "color": "#22D3EE"})
        updated_layer = win.document.find_layer(added_id, "active")
        assert updated_layer is not None
        assert updated_layer.name == "Steps Counter"

        # Switch to AOD mode and verify separate canvas layers
        win.set_scope("aod")
        assert len(win.canvas.items_by_id) == 1
        win._on_component_dropped("battery", 205, 420)
        assert len(win.canvas.items_by_id) == 2

        # Save to disk and reopen in a fresh MainWindow
        out_path = tmp_path / "saved_from_ui.rwfs"
        win.document.save(out_path)
        assert win.document.dirty is False
    finally:
        win.document._dirty = False
        win.close()

    win2 = MainWindow(document=EditorDocument.open(out_path), settings=settings)
    try:
        assert len(win2.document.layers("active")) == 4
        assert len(win2.document.layers("aod")) == 2
    finally:
        win2.close()


def test_watch_preview_dialog_renders_active_and_aod(qapp: QApplication) -> None:
    from designer.preview_dialog import WatchPreviewDialog

    doc = EditorDocument.from_template()
    dlg = WatchPreviewDialog(doc.project, base_dir=doc.base_dir, initial_mode="active")
    try:
        assert dlg.mode == "active"
        assert not dlg.preview_label.pixmap().isNull()
        assert "410 × 502" in dlg.info_label.text()

        dlg.sld_batt.setValue(42)
        dlg.sld_hr.setValue(96)
        dlg.set_mode("aod")
        assert dlg.mode == "aod"
        assert "AOD Lit Pixels" in dlg.info_label.text()
        assert not dlg.preview_label.pixmap().isNull()
    finally:
        dlg.close()
