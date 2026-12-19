"""Main window for REDMI WATCH FACE STUDIO (Phase 2 Desktop Editor MVP)."""

from __future__ import annotations

import json
import logging
from dataclasses import asdict
from pathlib import Path
from typing import Any

from PIL import Image
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QAction, QCloseEvent, QKeySequence
from PySide6.QtWidgets import (
    QButtonGroup,
    QCheckBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QGroupBox,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QSplitter,
    QTabWidget,
    QToolBar,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from app import APP_NAME, APP_VERSION
from app.settings import AppSettings
from compiler.encoder import compile_project_to_bin
from compiler.parser import inspect_binary_file
from compiler.verifier import verify_binary_report
from designer.autosave import AutosaveManager
from designer.canvas import CanvasView
from designer.diagnostics import collect_diagnostics
from designer.document import EditorDocument, GeometryChange, Scope
from designer.layers import LayersPanel
from designer.palette import ComponentPalette, SimulationPanel
from designer.panels import AssetsPanel, DiagnosticsPanel
from designer.properties import PropertiesPanel
from designer.qt_utils import pil_to_qimage
from designer.tools import AlignMode, DistributeAxis, align_layers, distribute_layers
from device.redmi_watch_5_lite import get_default_device_profile
from installer.bluetooth import (
    get_installer_status,
    inspect_ble_device_gatt_sync,
    is_bleak_available,
    scan_any_bluetooth_devices_sync,
)
from installer.pairing import get_pairing_readiness
from project.schema import LayerType
from renderer.engine import render_project
from renderer.fonts import encode_font_file_as_data_uri
from renderer.images import encode_image_file_as_data_uri
from renderer.preview import SimulatedData

logger = logging.getLogger(__name__)


class MainWindow(QMainWindow):
    """Studio workspace: Components | 410x502 Canvas | Properties & Layers | Assets/Diagnostics."""

    def __init__(
        self,
        document: EditorDocument | None = None,
        settings: AppSettings | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.settings = settings or AppSettings.from_env()
        self.device_profile = get_default_device_profile()
        self.installer_status = get_installer_status()
        self.autosave_manager = AutosaveManager(self.settings.autosave_dir)

        self.scope: Scope = "active"
        self.selected_ids: list[str] = []
        self.sim_data = SimulatedData()
        self._image_cache: dict[str, Image.Image | None] = {}
        self.document: EditorDocument = document or EditorDocument.from_template()

        self.resize(1380, 880)
        self._build_ui()
        self._build_menus_and_toolbar()
        self._setup_timers()
        self.set_document(self.document)

    # ------------------------------------------------------------------ UI setup
    def _build_ui(self) -> None:
        # Left sidebar: component palette, alignment bar, simulation controls
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(6, 6, 6, 6)

        palette_box = QGroupBox("องค์ประกอบ (Components)")
        palette_layout = QVBoxLayout(palette_box)
        self.palette_list = ComponentPalette()
        palette_layout.addWidget(self.palette_list)
        left_layout.addWidget(palette_box, 1)

        left_layout.addWidget(self._build_align_box())

        self.simulation_panel = SimulationPanel()
        left_layout.addWidget(self.simulation_panel)

        # Center workspace: Active/AOD switcher + view toggles + 410x502 Canvas
        center_widget = QWidget()
        center_layout = QVBoxLayout(center_widget)
        center_layout.setContentsMargins(6, 6, 6, 6)

        header = QHBoxLayout()
        self.btn_active_mode = QPushButton("หน้าปัดหลัก (Active)")
        self.btn_active_mode.setCheckable(True)
        self.btn_active_mode.setChecked(True)
        self.btn_aod_mode = QPushButton("AOD (Always-On)")
        self.btn_aod_mode.setCheckable(True)

        mode_group = QButtonGroup(self)
        mode_group.setExclusive(True)
        mode_group.addButton(self.btn_active_mode)
        mode_group.addButton(self.btn_aod_mode)

        self.chk_grid = QCheckBox("Grid")
        self.chk_snap = QCheckBox("Snap")
        self.chk_safe = QCheckBox("Safe Area")
        self.chk_safe.setChecked(True)
        self.lbl_zoom = QLabel("100%")

        header.addWidget(self.btn_active_mode)
        header.addWidget(self.btn_aod_mode)
        header.addSpacing(12)
        header.addWidget(self.chk_grid)
        header.addWidget(self.chk_snap)
        header.addWidget(self.chk_safe)
        header.addStretch(1)
        header.addWidget(QLabel("Zoom:"))
        header.addWidget(self.lbl_zoom)
        center_layout.addLayout(header)

        self.canvas = CanvasView(
            self.device_profile.display.width,
            self.device_profile.display.height,
        )
        center_layout.addWidget(self.canvas, 1)

        # Right sidebar: Properties (top) + Layers (bottom)
        right_splitter = QSplitter(Qt.Orientation.Vertical)
        self.properties_panel = PropertiesPanel()
        layers_box = QGroupBox("ลำดับชั้น (Layers)")
        layers_layout = QVBoxLayout(layers_box)
        layers_layout.setContentsMargins(2, 6, 2, 2)
        self.layers_panel = LayersPanel()
        layers_layout.addWidget(self.layers_panel)
        right_splitter.addWidget(self.properties_panel)
        right_splitter.addWidget(layers_box)
        right_splitter.setStretchFactor(0, 3)
        right_splitter.setStretchFactor(1, 2)

        # Top horizontal splitter
        top_splitter = QSplitter(Qt.Orientation.Horizontal)
        top_splitter.addWidget(left_widget)
        top_splitter.addWidget(center_widget)
        top_splitter.addWidget(right_splitter)
        top_splitter.setSizes([260, 740, 360])
        top_splitter.setStretchFactor(1, 1)

        # Bottom tabs: Assets & Diagnostics
        self.bottom_tabs = QTabWidget()
        self.assets_panel = AssetsPanel()
        self.diagnostics_panel = DiagnosticsPanel()
        self.bottom_tabs.addTab(self.assets_panel, "รูปภาพ (Assets)")
        self.bottom_tabs.addTab(self.diagnostics_panel, "ตรวจสอบความถูกต้อง (Diagnostics)")

        main_splitter = QSplitter(Qt.Orientation.Vertical)
        main_splitter.addWidget(top_splitter)
        main_splitter.addWidget(self.bottom_tabs)
        main_splitter.setSizes([660, 180])
        main_splitter.setStretchFactor(0, 1)
        self.setCentralWidget(main_splitter)

        # Status bar
        self.lbl_cursor = QLabel("X: 0, Y: 0")
        self.lbl_device_badge = QLabel(
            f"{self.device_profile.name} · "
            f"{self.device_profile.display.width}×{self.device_profile.display.height} "
            "[Unverified Hardware] · BLE: Research Mode"
        )
        self.statusBar().addWidget(self.lbl_cursor)
        self.statusBar().addPermanentWidget(self.lbl_device_badge)

        self._wire_signals()

    def _build_align_box(self) -> QGroupBox:
        box = QGroupBox("จัดแนว / กระจาย (Align)")
        row1 = QHBoxLayout()
        row2 = QHBoxLayout()
        specs_row1: tuple[tuple[str, str, AlignMode], ...] = (
            ("⫷", "ชิดซ้าย (Align Left)", "left"),
            ("⫿", "กึ่งกลางแนวนอน (Center H)", "hcenter"),
            ("⫸", "ชิดขวา (Align Right)", "right"),
            ("⊤", "ชิดบน (Align Top)", "top"),
            ("⊶", "กึ่งกลางแนวตั้ง (Center V)", "vcenter"),
            ("⊥", "ชิดล่าง (Align Bottom)", "bottom"),
        )
        for text, tip, mode in specs_row1:
            btn = QToolButton()
            btn.setText(text)
            btn.setToolTip(tip)
            btn.clicked.connect(lambda _c=False, m=mode: self.align_selected(m))
            row1.addWidget(btn)

        btn_center = QToolButton()
        btn_center.setText("⊕ กลางจอ")
        btn_center.setToolTip("จัดกึ่งกลาง Canvas (Center on Canvas)")
        btn_center.clicked.connect(lambda: self.align_selected("canvas_center"))
        row2.addWidget(btn_center)

        for text, tip, axis in (
            ("⇔ กระจาย H", "กระจายแนวนอน (ต้องเลือก >= 3 ชิ้น)", "horizontal"),
            ("⇕ กระจาย V", "กระจายแนวตั้ง (ต้องเลือก >= 3 ชิ้น)", "vertical"),
        ):
            btn = QToolButton()
            btn.setText(text)
            btn.setToolTip(tip)
            btn.clicked.connect(lambda _c=False, a=axis: self.distribute_selected(a))
            row2.addWidget(btn)

        outer = QVBoxLayout(box)
        outer.addLayout(row1)
        outer.addLayout(row2)
        return box

    def _wire_signals(self) -> None:
        self.palette_list.componentActivated.connect(self._on_palette_activated)
        self.simulation_panel.changed.connect(self._refresh_preview_only)

        self.btn_active_mode.toggled.connect(
            lambda checked: self.set_scope("active" if checked else "aod")
        )
        self.chk_grid.toggled.connect(self._on_grid_toggled)
        self.chk_snap.toggled.connect(self._on_snap_toggled)
        self.chk_safe.toggled.connect(self._on_safe_toggled)

        self.canvas.componentDropped.connect(self._on_component_dropped)
        self.canvas.selectionChangedIds.connect(self._on_canvas_selection)
        self.canvas.geometriesPreview.connect(self._on_geometries_preview)
        self.canvas.geometriesCommitted.connect(self._on_geometries_committed)
        self.canvas.cursorMoved.connect(lambda x, y: self.lbl_cursor.setText(f"X: {x}, Y: {y}"))
        self.canvas.zoomChanged.connect(lambda z: self.lbl_zoom.setText(f"{round(z * 100)}%"))
        self.canvas.nudgeRequested.connect(self._on_nudge)
        self.canvas.deleteRequested.connect(self.delete_selected)

        self.layers_panel.selectionChangedIds.connect(self._on_layers_selection)
        self.layers_panel.visibilityToggled.connect(self._on_layer_visibility)
        self.layers_panel.moveRequested.connect(
            lambda layer_id, delta: self.document.move_layer_z(layer_id, self.scope, delta)
        )
        self.layers_panel.duplicateRequested.connect(self._duplicate_one)
        self.layers_panel.deleteRequested.connect(
            lambda ids: self._remove_ids(ids)
        )

        self.properties_panel.layerChangesRequested.connect(self._on_property_layer_changes)
        self.properties_panel.projectChangesRequested.connect(self._on_property_project_changes)
        self.properties_panel.importImageRequested.connect(self.action_import_image)
        self.properties_panel.importFontRequested.connect(self.action_import_font)

        self.assets_panel.importRequested.connect(self.action_import_image)
        self.assets_panel.addLayerRequested.connect(self._on_add_image_layer)
        self.assets_panel.removeRequested.connect(self._on_remove_image_asset)

        self.diagnostics_panel.layerActivated.connect(self._focus_layer)

    def _build_menus_and_toolbar(self) -> None:
        menubar = self.menuBar()
        toolbar = QToolBar("Main Toolbar")
        toolbar.setMovable(False)
        self.addToolBar(toolbar)

        # --- File ---
        file_menu = menubar.addMenu("&File")
        act_new_tpl = self._add_action(
            file_menu, "สร้างใหม่จากเทมเพลต (New Starter)", self.action_new_template, "Ctrl+N"
        )
        self._add_action(
            file_menu, "สร้างหน้าปัดว่าง (New Blank)", self.action_new_blank, "Ctrl+Shift+N"
        )
        act_open = self._add_action(
            file_menu, "เปิดโปรเจกต์ .rwfs… (Open)", self.action_open, "Ctrl+O"
        )
        act_save = self._add_action(
            file_menu, "บันทึก (Save)", self.action_save, "Ctrl+S"
        )
        self._add_action(
            file_menu, "บันทึกเป็น… (Save As)", self.action_save_as, "Ctrl+Shift+S"
        )
        file_menu.addSeparator()
        self._add_action(file_menu, "นำเข้ารูปภาพ PNG…", self.action_import_image)
        self._add_action(file_menu, "นำเข้าฟอนต์ TTF/OTF…", self.action_import_font)
        file_menu.addSeparator()
        self._add_action(file_menu, "ส่งออกภาพตัวอย่าง PNG…", self.action_export_preview)
        file_menu.addSeparator()
        self._add_action(file_menu, "ออกจากโปรแกรม (Exit)", self.close, "Ctrl+Q")

        # --- Edit ---
        edit_menu = menubar.addMenu("&Edit")
        self.act_undo = self._add_action(
            edit_menu, "เลิกทำ (Undo)", self.action_undo, QKeySequence.StandardKey.Undo
        )
        self.act_redo = self._add_action(
            edit_menu, "ทำซ้ำ (Redo)", self.action_redo, QKeySequence.StandardKey.Redo
        )
        edit_menu.addSeparator()
        self._add_action(edit_menu, "ทำสำเนาเลเยอร์ (Duplicate)", self.duplicate_selected, "Ctrl+D")
        self._add_action(edit_menu, "ลบเลเยอร์ที่เลือก (Delete)", self.delete_selected, "Del")

        # --- View ---
        view_menu = menubar.addMenu("&View")
        self._add_action(view_menu, "ซูมเข้า (Zoom In)", self.canvas.zoom_in, "Ctrl++")
        self._add_action(view_menu, "ซูมออก (Zoom Out)", self.canvas.zoom_out, "Ctrl+-")
        self._add_action(
            view_menu, "ซูม 100% (Actual Size)", lambda: self.canvas.set_zoom(1.0), "Ctrl+0"
        )
        self._add_action(view_menu, "พอดีหน้าต่าง (Fit)", self.canvas.fit_to_window)

        # --- Preview ---
        preview_menu = menubar.addMenu("&Preview")
        act_watch_preview = self._add_action(
            preview_menu,
            "เปิดโหมด Preview นาฬิกา (410×502)…",
            self.action_watch_preview,
            "F6",
        )
        act_export_png = self._add_action(
            preview_menu, "ส่งออก PNG ความละเอียด 410×502…", self.action_export_preview
        )
        self._add_action(
            preview_menu, "ตรวจสอบ Diagnostics ใหม่", self._refresh_diagnostics, "F5"
        )

        # --- Compile ---
        compile_menu = menubar.addMenu("&Compile")
        act_inspect_bin = self._add_action(
            compile_menu,
            "ตรวจสอบไฟล์ .bin / .face แบบ Read-only…",
            self.action_inspect_binary,
        )
        act_compile = self._add_action(
            compile_menu,
            "ส่งออก Container 5A A5 34 12 (.bin/.face) [Experimental]…",
            self.action_compile_export,
        )

        # --- Install ---
        install_menu = menubar.addMenu("&Install")
        act_install = self._add_action(
            install_menu,
            "สถานะระบบติดตั้ง Bluetooth (Research Mode)…",
            self.action_installer_status,
        )
        self._add_action(
            install_menu,
            "เชื่อมต่อ / ตรวจสอบนาฬิกา BLE (Research Mode — Read-only)…",
            self.action_scan_ble,
        )

        # Populate toolbar
        for action in (act_new_tpl, act_open, act_save):
            toolbar.addAction(action)
        toolbar.addSeparator()
        toolbar.addAction(self.act_undo)
        toolbar.addAction(self.act_redo)
        toolbar.addSeparator()
        toolbar.addAction(act_watch_preview)
        toolbar.addAction(act_export_png)
        toolbar.addAction(act_inspect_bin)
        toolbar.addAction(act_compile)
        toolbar.addAction(act_install)

    def _add_action(
        self,
        menu,  # noqa: ANN001
        text: str,
        slot,  # noqa: ANN001
        shortcut: str | QKeySequence.StandardKey | None = None,
    ) -> QAction:
        action = QAction(text, self)
        if shortcut is not None:
            action.setShortcut(QKeySequence(shortcut))
        action.triggered.connect(slot)
        menu.addAction(action)
        return action

    def _setup_timers(self) -> None:
        self._clock_timer = QTimer(self)
        self._clock_timer.setInterval(1000)
        self._clock_timer.timeout.connect(self._on_clock_tick)
        self._clock_timer.start()

        self._autosave_timer = QTimer(self)
        self._autosave_timer.setInterval(self.settings.autosave_interval_sec * 1000)
        self._autosave_timer.timeout.connect(self._on_autosave_tick)
        self._autosave_timer.start()

    # ------------------------------------------------------------------ document binding
    def set_document(self, document: EditorDocument) -> None:
        self.document = document
        self.selected_ids = []
        self._image_cache.clear()
        self.document.add_listener(self._on_document_changed)
        self.canvas.set_canvas_size(
            self.document.project.canvas.width,
            self.document.project.canvas.height,
            self.device_profile.constraints.safe_area_margin_px,
        )
        self.canvas.grid_size = self.document.project.canvas.grid_size
        self._on_document_changed()

    def set_scope(self, scope: Scope) -> None:
        if scope == self.scope:
            return
        self.scope = scope
        self.selected_ids = []
        self.btn_active_mode.setChecked(scope == "active")
        self.btn_aod_mode.setChecked(scope == "aod")
        self._on_document_changed()

    def _on_document_changed(self) -> None:
        layers = self.document.layers(self.scope)
        valid_ids = {lyr.id for lyr in layers}
        self.selected_ids = [lid for lid in self.selected_ids if lid in valid_ids]

        self.act_undo.setEnabled(self.document.can_undo)
        self.act_redo.setEnabled(self.document.can_redo)
        self._update_window_title()

        self.canvas.set_layers(layers, self.selected_ids)
        self.layers_panel.set_layers(layers, self.selected_ids)
        self.assets_panel.set_assets(self.document.project.images, self.document.base_dir)
        self._sync_properties_panel()
        self._refresh_preview_only()
        self._refresh_diagnostics()

    def _update_window_title(self) -> None:
        dirty_mark = " *" if self.document.dirty else ""
        file_label = str(self.document.path) if self.document.path else "ยังไม่บันทึก"
        self.setWindowTitle(
            f"{self.document.display_name}{dirty_mark} — {file_label} — {APP_NAME} {APP_VERSION}"
        )

    def _sync_properties_panel(self) -> None:
        if len(self.selected_ids) == 1:
            layer = self.document.find_layer(self.selected_ids[0], self.scope)
            if layer is not None:
                self.properties_panel.show_layer(
                    layer,
                    list(self.document.project.images.keys()),
                    list(self.document.project.fonts.keys()),
                )
                return
        self.properties_panel.show_project(self.document.project, len(self.selected_ids))

    def _refresh_preview_only(self) -> None:
        self.simulation_panel.apply_to(self.sim_data)
        frame = render_project(
            self.document.project,
            self.sim_data,
            mode=self.scope,
            base_dir=self.document.base_dir,
            image_cache=self._image_cache,
        )
        self.canvas.set_preview_image(pil_to_qimage(frame))

    def _refresh_diagnostics(self) -> None:
        report = collect_diagnostics(
            self.document.project,
            self.device_profile,
            base_dir=self.document.base_dir,
        )
        self.diagnostics_panel.set_report(
            report,
            extra_lines=[f"Installer: {self.installer_status.summary}"],
        )

    # ------------------------------------------------------------------ selection & edits
    def _on_canvas_selection(self, ids: list[str]) -> None:
        self.selected_ids = list(ids)
        self.layers_panel.select_ids(self.selected_ids)
        self._sync_properties_panel()

    def _on_layers_selection(self, ids: list[str]) -> None:
        self.selected_ids = list(ids)
        self.canvas.select_ids(self.selected_ids)
        self._sync_properties_panel()

    def _focus_layer(self, layer_id: str) -> None:
        if self.document.find_layer(layer_id, "active") is not None:
            self.set_scope("active")
        elif self.document.find_layer(layer_id, "aod") is not None:
            self.set_scope("aod")
        else:
            return
        self.selected_ids = [layer_id]
        self.canvas.select_ids(self.selected_ids)
        self.layers_panel.select_ids(self.selected_ids)
        self._sync_properties_panel()

    def _ensure_aod_enabled_if_needed(self) -> None:
        if self.scope == "aod" and not self.document.project.aod.enabled:
            self.document.update_project(aod_enabled=True)

    def _on_palette_activated(self, layer_type_value: str) -> None:
        self._ensure_aod_enabled_if_needed()
        layer = self.document.add_layer(LayerType(layer_type_value), scope=self.scope)
        self._select_single(layer.id)

    def _on_component_dropped(self, layer_type_value: str, x: int, y: int) -> None:
        self._ensure_aod_enabled_if_needed()
        layer = self.document.add_layer(
            LayerType(layer_type_value), scope=self.scope, center=(x, y)
        )
        self._select_single(layer.id)

    def _select_single(self, layer_id: str) -> None:
        self.selected_ids = [layer_id]
        self.canvas.select_ids(self.selected_ids)
        self.layers_panel.select_ids(self.selected_ids)
        self._sync_properties_panel()

    def _on_geometries_preview(self, changes: list[GeometryChange]) -> None:
        preview_copy = self.document.project.model_copy(deep=True)
        target_layers = preview_copy.aod.layers if self.scope == "aod" else preview_copy.layers
        by_id = {lyr.id: lyr for lyr in target_layers}
        for layer_id, x, y, w, h in changes:
            lyr = by_id.get(layer_id)
            if lyr is not None:
                lyr.x, lyr.y, lyr.width, lyr.height = x, y, max(1, w), max(1, h)
        self.simulation_panel.apply_to(self.sim_data)
        frame = render_project(
            preview_copy,
            self.sim_data,
            mode=self.scope,
            base_dir=self.document.base_dir,
            image_cache=self._image_cache,
        )
        self.canvas.set_preview_image(pil_to_qimage(frame))

    def _on_geometries_committed(self, changes: list[GeometryChange]) -> None:
        self.document.set_geometries(self.scope, changes)

    def _on_nudge(self, dx: int, dy: int) -> None:
        changes: list[GeometryChange] = []
        for layer_id in self.selected_ids:
            lyr = self.document.find_layer(layer_id, self.scope)
            if lyr is not None and not lyr.locked:
                changes.append((lyr.id, lyr.x + dx, lyr.y + dy, lyr.width, lyr.height))
        if changes:
            self.document.set_geometries(self.scope, changes)

    def _on_layer_visibility(self, layer_id: str, visible: bool) -> None:
        self.document.update_layer(layer_id, self.scope, visible=visible)

    def _on_property_layer_changes(self, layer_id: str, changes: dict[str, Any]) -> None:
        try:
            self.document.update_layer(layer_id, self.scope, **changes)
        except Exception as exc:  # noqa: BLE001
            QMessageBox.warning(self, "ค่าไม่ถูกต้อง", str(exc))
            self._sync_properties_panel()

    def _on_property_project_changes(self, changes: dict[str, Any]) -> None:
        try:
            self.document.update_project(**changes)
        except Exception as exc:  # noqa: BLE001
            QMessageBox.warning(self, "ค่าโปรเจกต์ไม่ถูกต้อง", str(exc))
            self._sync_properties_panel()

    def _duplicate_one(self, layer_id: str) -> None:
        clone = self.document.duplicate_layer(layer_id, self.scope)
        if clone is not None:
            self._select_single(clone.id)

    def duplicate_selected(self) -> None:
        if len(self.selected_ids) == 1:
            self._duplicate_one(self.selected_ids[0])

    def _remove_ids(self, ids: list[str]) -> None:
        self.document.remove_layers(self.scope, ids)

    def delete_selected(self) -> None:
        if self.selected_ids:
            self._remove_ids(list(self.selected_ids))

    def align_selected(self, mode: AlignMode) -> None:
        if self.selected_ids:
            align_layers(self.document, self.scope, self.selected_ids, mode)

    def distribute_selected(self, axis: DistributeAxis) -> None:
        if len(self.selected_ids) < 3:
            self.statusBar().showMessage("ต้องเลือกอย่างน้อย 3 เลเยอร์เพื่อกระจายระยะห่าง", 3000)
            return
        distribute_layers(self.document, self.scope, self.selected_ids, axis)

    # ------------------------------------------------------------------ view toggles
    def _on_grid_toggled(self, checked: bool) -> None:
        self.canvas.show_grid = checked
        self.canvas.viewport().update()

    def _on_snap_toggled(self, checked: bool) -> None:
        self.canvas.snap_enabled = checked

    def _on_safe_toggled(self, checked: bool) -> None:
        self.canvas.show_safe_area = checked
        self.canvas.viewport().update()

    # ------------------------------------------------------------------ actions
    def _confirm_discard_if_dirty(self) -> bool:
        if not self.document.dirty:
            return True
        answer = QMessageBox.question(
            self,
            "มีการแก้ไขที่ยังไม่ได้บันทึก",
            f"ต้องการบันทึกการเปลี่ยนแปลงของ '{self.document.display_name}' ก่อนหรือไม่?",
            QMessageBox.StandardButton.Save
            | QMessageBox.StandardButton.Discard
            | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Save,
        )
        if answer == QMessageBox.StandardButton.Save:
            return self.action_save()
        return answer == QMessageBox.StandardButton.Discard

    def action_new_template(self) -> None:
        if not self._confirm_discard_if_dirty():
            return
        self.set_document(EditorDocument.from_template())

    def action_new_blank(self) -> None:
        if not self._confirm_discard_if_dirty():
            return
        self.set_document(EditorDocument.new_blank(profile=self.device_profile))

    def action_open(self) -> None:
        if not self._confirm_discard_if_dirty():
            return
        file_path, _ = QFileDialog.getOpenFileName(
            self, "เปิดโปรเจกต์ .rwfs", "", "Redmi Watch Face Project (*.rwfs);;All Files (*)"
        )
        if not file_path:
            return
        try:
            doc = EditorDocument.open(file_path)
        except Exception as exc:  # noqa: BLE001
            QMessageBox.critical(self, "เปิดไฟล์ไม่สำเร็จ", str(exc))
            return
        self.set_document(doc)

    def action_save(self) -> bool:
        if self.document.path is None:
            return self.action_save_as()
        try:
            saved = self.document.save()
        except Exception as exc:  # noqa: BLE001
            QMessageBox.critical(self, "บันทึกไม่สำเร็จ", str(exc))
            return False
        self.statusBar().showMessage(f"บันทึกแล้ว: {saved}", 4000)
        return True

    def action_save_as(self) -> bool:
        default_name = (
            str(self.document.path)
            if self.document.path
            else f"{self.document.display_name}.rwfs"
        )
        file_path, _ = QFileDialog.getSaveFileName(
            self, "บันทึกโปรเจกต์ .rwfs", default_name, "Redmi Watch Face Project (*.rwfs)"
        )
        if not file_path:
            return False
        target = Path(file_path)
        if target.suffix.lower() != ".rwfs":
            target = target.with_suffix(".rwfs")
        try:
            saved = self.document.save(target)
        except Exception as exc:  # noqa: BLE001
            QMessageBox.critical(self, "บันทึกไม่สำเร็จ", str(exc))
            return False
        self.statusBar().showMessage(f"บันทึกแล้ว: {saved}", 4000)
        return True

    def action_undo(self) -> None:
        self.document.undo()

    def action_redo(self) -> None:
        self.document.redo()

    def action_import_image(self) -> None:
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "นำเข้ารูปภาพ (PNG/JPEG/BMP)",
            "",
            "Images (*.png *.jpg *.jpeg *.bmp)",
        )
        if not file_path:
            return
        try:
            uri = encode_image_file_as_data_uri(file_path)
            key = self.document.add_image_asset(Path(file_path).name, uri)
        except Exception as exc:  # noqa: BLE001
            QMessageBox.critical(self, "นำเข้ารูปภาพไม่สำเร็จ", str(exc))
            return
        self._image_cache.clear()
        if len(self.selected_ids) == 1:
            lyr = self.document.find_layer(self.selected_ids[0], self.scope)
            if lyr is not None and lyr.type == LayerType.IMAGE:
                self.document.update_layer(lyr.id, self.scope, asset_ref=key)
                return
        self._ensure_aod_enabled_if_needed()
        layer = self.document.add_image_layer(key, scope=self.scope)
        self._select_single(layer.id)

    def action_import_font(self) -> None:
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "นำเข้าฟอนต์ (TTF/OTF)",
            "",
            "Fonts (*.ttf *.otf)",
        )
        if not file_path:
            return
        try:
            uri = encode_font_file_as_data_uri(file_path)
            key = self.document.add_font_asset(Path(file_path).name, uri)
        except Exception as exc:  # noqa: BLE001
            QMessageBox.critical(self, "นำเข้าฟอนต์ไม่สำเร็จ", str(exc))
            return
        if len(self.selected_ids) == 1:
            lyr = self.document.find_layer(self.selected_ids[0], self.scope)
            if lyr is not None:
                self.document.update_layer(lyr.id, self.scope, font_ref=key)
        self.statusBar().showMessage(f"นำเข้าฟอนต์แล้ว: {key}", 4000)

    def _on_add_image_layer(self, key: str) -> None:
        self._ensure_aod_enabled_if_needed()
        layer = self.document.add_image_layer(key, scope=self.scope)
        self._select_single(layer.id)

    def _on_remove_image_asset(self, key: str) -> None:
        try:
            self.document.remove_image_asset(key)
        except ValueError as exc:
            QMessageBox.warning(self, "ไม่สามารถลบรูปภาพ", str(exc))

    def action_watch_preview(self) -> None:
        from designer.preview_dialog import WatchPreviewDialog

        self.simulation_panel.apply_to(self.sim_data)
        dlg = WatchPreviewDialog(
            self.document.project,
            base_dir=self.document.base_dir,
            initial_mode=self.scope,
            initial_sim=self.sim_data,
            parent=self,
        )
        dlg.exec()

    def action_export_preview(self) -> None:
        suffix = "aod" if self.scope == "aod" else "active"
        default_name = f"{self.document.display_name}_{suffix}_410x502.png"
        file_path, _ = QFileDialog.getSaveFileName(
            self, "ส่งออกภาพตัวอย่าง PNG", default_name, "PNG Image (*.png)"
        )
        if not file_path:
            return
        self.simulation_panel.apply_to(self.sim_data)
        frame = render_project(
            self.document.project,
            self.sim_data,
            mode=self.scope,
            base_dir=self.document.base_dir,
        )
        target = Path(file_path)
        if target.suffix.lower() != ".png":
            target = target.with_suffix(".png")
        frame.save(target, format="PNG")
        self.statusBar().showMessage(f"ส่งออก PNG แล้ว: {target}", 4000)

    def action_inspect_binary(self) -> None:
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "เลือกไฟล์ .bin เพื่อตรวจสอบแบบ Read-only",
            "",
            "Watch Face Binary (*.bin);;All Files (*)",
        )
        if not file_path:
            return
        try:
            report = inspect_binary_file(file_path)
            verification = verify_binary_report(
                report,
                expected_width=self.device_profile.display.width,
                expected_height=self.device_profile.display.height,
                max_flash_bytes=self.device_profile.constraints.max_flash_bytes,
            )
        except Exception as exc:  # noqa: BLE001
            QMessageBox.critical(self, "ตรวจสอบไฟล์ .bin ไม่สำเร็จ", str(exc))
            return

        payload = {
            "inspection": asdict(report),
            "verification": asdict(verification),
        }
        dlg = QDialog(self)
        dlg.setWindowTitle(f"ผลการตรวจสอบ Binary (Read-only) — {Path(file_path).name}")
        dlg.resize(680, 520)
        layout = QVBoxLayout(dlg)
        viewer = QPlainTextEdit()
        viewer.setReadOnly(True)
        viewer.setPlainText(json.dumps(payload, indent=2, ensure_ascii=False))
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(dlg.reject)
        buttons.accepted.connect(dlg.accept)
        layout.addWidget(viewer)
        layout.addWidget(buttons)
        dlg.exec()

    def action_compile_export(self) -> None:
        from compiler.encoder import DEFAULT_WATCHFACE_ID, RECOMMENDED_MAX_BIN_BYTES
        from compiler.ezip_codec import is_ezip_available

        codec_label = (
            "SiFli SF52x eZip (43 08 20 00)"
            if is_ezip_available()
            else "RLE Fallback (e0 21 a5 5a — ไม่พบ ezip.exe)"
        )

        wf_id, ok = QInputDialog.getText(
            self,
            "Watchface Slot ID (Redmi Watch 5 Lite)",
            "ใช้ Slot ID ที่ยืนยันแล้วบน M2352W1 (แนะนำ 167210065 เพื่อไม่ค้างตอนอัปโหลด):",
            text=DEFAULT_WATCHFACE_ID,
        )
        if not ok or not wf_id.strip():
            return

        default_name = f"{self.document.display_name}.bin"
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "ส่งออกไฟล์ Container 5A A5 34 12 [Experimental]",
            default_name,
            "Watch Face Binary (*.bin *.face);;All Files (*)",
        )
        if not file_path:
            return
        target = Path(file_path)
        if target.suffix.lower() not in (".bin", ".face"):
            target = target.with_suffix(".bin")
        try:
            result = compile_project_to_bin(
                self.document.project,
                target,
                profile=self.device_profile,
                base_dir=self.document.base_dir,
                watchface_id=wf_id.strip(),
                include_bindings=False,
            )
        except Exception as exc:  # noqa: BLE001
            QMessageBox.critical(self, "Compile ไม่สำเร็จ", str(exc))
            return

        size_note = (
            f"\n• คำเตือนขนาดไฟล์: {result.byte_size:,} ไบต์ เกินค่าแนะนำ "
            f"{RECOMMENDED_MAX_BIN_BYTES:,} ไบต์ (ไฟล์ 724 KB เคยค้างตอนอัปโหลดบน M2352W1)"
            if result.byte_size > RECOMMENDED_MAX_BIN_BYTES
            else f"\n• ขนาดไฟล์อยู่ในช่วงปลอดภัย (≤ {RECOMMENDED_MAX_BIN_BYTES:,} ไบต์)"
        )

        self.statusBar().showMessage(
            f"ส่งออก Container แล้ว: {result.output_path} ({result.byte_size} bytes)", 5000
        )
        QMessageBox.information(
            self,
            "ผลการ Compile (Phase 3 Experimental)",
            f"ไฟล์: {result.output_path}\n"
            f"ขนาด: {result.byte_size:,} ไบต์\n"
            f"Image Codec: {codec_label}\n"
            f"Container Mode: Static Safe (0x02-only, 0x07=0)\n"
            f"Watchface ID: {result.watchface_id}\n"
            f"จำนวน Widget: {result.widget_count}\n"
            f"Round-trip Structural Valid: {result.verification.structural_valid}\n"
            f"Flash Ready (ทดสอบบนนาฬิกาจริง): {result.verification.flash_ready}\n\n"
            "คำเตือนสำคัญ:\n"
            "• โครงสร้าง Container (5A A5 34 12) + ตาราง 0x03 + screen_count=1 + 4-byte align แล้ว"
            f"{size_note}\n"
            "• แต่สตรีมบีบอัดพิกเซล (0x43 0x08 0x20 0x00) ยังอยู่ในสถานะ Experimental — "
            "ยังห้ามตั้ง flash_ready=True จนกว่าจะถอดรหัสและเปิดติดจริงบน M2352W1",
        )

    def action_installer_status(self) -> None:
        pairing = get_pairing_readiness()
        QMessageBox.information(
            self,
            "Bluetooth Installer (Phase 4 — Research Mode)",
            f"สถานะปัจจุบัน: {self.installer_status.mode.value.upper()}\n"
            f"ยืนยันโปรโตคอลแล้ว: {self.installer_status.protocol_verified}\n"
            f"พร้อมส่งไฟล์ไปยังนาฬิกา: {self.installer_status.can_transfer}\n"
            f"Pairing รองรับแล้ว: {pairing.pairing_supported}\n\n"
            f"{self.installer_status.summary}\n\n"
            f"ข้อกำหนดการ Pairing: {pairing.blocking_reason}\n\n"
            "หมายเหตุ: Desktop Editor สามารถใช้งานออกแบบ บันทึก .rwfs และจำลองหน้าจอได้เต็มรูปแบบ "
            "โดยไม่จำเป็นต้องเชื่อมต่อ Bluetooth",
        )

    def action_scan_ble(self) -> None:
        dlg = QDialog(self)
        dlg.setWindowTitle("เชื่อมต่อและตรวจสอบนาฬิกา Bluetooth (BLE / Classic Research Mode)")
        dlg.resize(740, 540)
        layout = QVBoxLayout(dlg)

        top_bar = QHBoxLayout()
        btn_scan = QPushButton("สแกนหาอุปกรณ์ Bluetooth (BLE / Classic)")
        btn_connect = QPushButton("เชื่อมต่อและอ่านข้อมูล (Read-only)")
        btn_connect.setEnabled(False)
        top_bar.addWidget(btn_scan)
        top_bar.addWidget(btn_connect)
        top_bar.addStretch(1)
        layout.addLayout(top_bar)

        device_list = QListWidget()
        output = QPlainTextEdit()
        output.setReadOnly(True)
        output.setPlainText(
            "กด 'สแกนหาอุปกรณ์ Bluetooth (BLE / Classic)' เพื่อค้นหานาฬิการอบตัวเครื่อง\n"
            "• หากตัวรับรองรับ BLE 4.0+ จะสแกน BLE และอ่าน GATT Services\n"
            "• หากเป็น Bluetooth รุ่นเก่า (Generic Bluetooth Radio) จะสลับเป็น Classic Discovery ให้อัตโนมัติ"
        )
        layout.addWidget(device_list, 1)
        layout.addWidget(output, 2)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(dlg.reject)
        buttons.accepted.connect(dlg.accept)
        layout.addWidget(buttons)

        def _do_scan() -> None:
            device_list.clear()
            btn_connect.setEnabled(False)
            output.setPlainText("กำลังสแกนอุปกรณ์ Bluetooth (BLE + Classic fallback)…")
            dlg.repaint()
            mode_used, devices, notes = scan_any_bluetooth_devices_sync(timeout_sec=4.0)
            note_block = ("\n".join(notes) + "\n\n") if notes else ""
            if not devices:
                output.setPlainText(
                    note_block
                    + "ไม่พบอุปกรณ์ Bluetooth ในบริเวณใกล้เคียง\n"
                    "(ตรวจสอบว่าเปิด Bluetooth บน PC และจับคู่/เปิดการค้นพบบนนาฬิกาแล้ว)"
                )
                return
            for dev in devices:
                tag = "[Xiaomi Candidate] " if dev.is_xiaomi_candidate else ""
                tr = f"[{dev.transport.upper()}] "
                extra = (
                    f"RSSI={dev.rssi}"
                    if dev.transport == "ble"
                    else f"paired={dev.paired}, connected={dev.connected}"
                )
                item = QListWidgetItem(
                    f"{tr}{tag}{dev.name} | {dev.address} | {extra} | {dev.match_reason or '-'}"
                )
                item.setData(Qt.ItemDataRole.UserRole, dev)
                device_list.addItem(item)
            output.setPlainText(
                note_block
                + f"โหมดที่ใช้: {mode_used} · พบ {len(devices)} อุปกรณ์ — "
                "เลือกอุปกรณ์แล้วกด 'เชื่อมต่อและอ่านข้อมูล'"
            )

        def _do_connect() -> None:
            item = device_list.currentItem()
            if item is None:
                return
            dev = item.data(Qt.ItemDataRole.UserRole)
            if dev.transport == "classic":
                output.setPlainText(
                    json.dumps(
                        {
                            "device": asdict(dev),
                            "note": (
                                "อุปกรณ์นี้พบผ่าน Bluetooth Classic (Generic Bluetooth Radio). "
                                "การอ่าน GATT / Firmware ของ Redmi Watch 5 Lite ต้องใช้ "
                                "BLE 4.0+ (Microsoft Bluetooth LE Enumerator)."
                            ),
                        },
                        indent=2,
                        ensure_ascii=False,
                    )
                )
                return
            if not is_bleak_available():
                output.setPlainText("ยังไม่ได้ติดตั้ง 'bleak' สำหรับอ่าน GATT")
                return
            output.setPlainText(f"กำลังเชื่อมต่อ {dev.address} แบบ Read-only GATT…")
            dlg.repaint()
            try:
                res = inspect_ble_device_gatt_sync(dev.address, timeout_sec=10.0)
            except Exception as exc:  # noqa: BLE001
                output.setPlainText(f"เชื่อมต่อ {dev.address} ไม่สำเร็จ: {exc}")
                return
            if res.device_info.get("model_number") or res.device_info.get("firmware_revision"):
                model = res.device_info.get("model_number", "-")
                fw = res.device_info.get("firmware_revision", "-")
                self.lbl_device_badge.setText(
                    f"{self.device_profile.name} · Model={model} · FW={fw} · "
                    "BLE Connected (Read-only)"
                )
            output.setPlainText(json.dumps(asdict(res), indent=2, ensure_ascii=False))

        device_list.currentItemChanged.connect(
            lambda curr, _prev: btn_connect.setEnabled(curr is not None)
        )
        btn_scan.clicked.connect(_do_scan)
        btn_connect.clicked.connect(_do_connect)
        dlg.exec()

    # ------------------------------------------------------------------ timers & lifecycle
    def _on_clock_tick(self) -> None:
        if self.simulation_panel.is_live:
            self._refresh_preview_only()

    def _on_autosave_tick(self) -> None:
        if not self.document.dirty:
            return
        try:
            saved = self.autosave_manager.autosave(self.document)
            self.statusBar().showMessage(f"Autosaved: {saved.name}", 2500)
        except OSError as exc:
            logger.warning("Autosave failed: %s", exc)

    def closeEvent(self, event: QCloseEvent) -> None:
        if self._confirm_discard_if_dirty():
            self._clock_timer.stop()
            self._autosave_timer.stop()
            event.accept()
        else:
            event.ignore()
