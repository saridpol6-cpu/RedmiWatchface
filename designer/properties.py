"""Property inspector for the selected layer, or project settings when none is selected."""

from __future__ import annotations

from typing import Any

from PySide6.QtCore import Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QCheckBox,
    QColorDialog,
    QComboBox,
    QDoubleSpinBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from designer.qt_utils import color_to_hex, hex_to_color
from project.schema import LayerType, WatchFaceLayer, WatchFaceProject
from renderer.preview import DEFAULT_BINDINGS, KNOWN_SOURCES

TEXT_STYLE_TYPES = {
    LayerType.TEXT,
    LayerType.DIGITAL_CLOCK,
    LayerType.DATE,
    LayerType.BATTERY,
    LayerType.STEPS,
    LayerType.CALORIES,
    LayerType.HEART_RATE,
}
STATUS_TEXT = {
    "verified": "verified — ยืนยันกับ firmware จริงแล้ว",
    "simulated": "simulated — จำลองเท่านั้น ยังไม่ยืนยันกับ firmware จริง",
    "experimental": "experimental — ทดลอง ยังไม่ยืนยัน",
}


class ColorButton(QPushButton):
    """Button that shows a colour swatch and opens QColorDialog."""

    colorPicked = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._value = "#FFFFFF"
        self.clicked.connect(self._pick)

    def set_value(self, value: str) -> None:
        self._value = value
        self.setText(value)
        color = hex_to_color(value)
        text_color = "#000000" if color.lightness() > 140 else "#FFFFFF"
        self.setStyleSheet(
            f"background-color: rgba({color.red()},{color.green()},{color.blue()},"
            f"{color.alpha()}); color: {text_color};"
        )

    def _pick(self) -> None:
        chosen: QColor = QColorDialog.getColor(
            hex_to_color(self._value),
            self,
            "เลือกสี (Choose colour)",
            QColorDialog.ColorDialogOption.ShowAlphaChannel,
        )
        if chosen.isValid():
            value = color_to_hex(chosen)
            self.set_value(value)
            self.colorPicked.emit(value)


def _spin(minimum: int, maximum: int) -> QSpinBox:
    box = QSpinBox()
    box.setRange(minimum, maximum)
    box.setKeyboardTracking(False)
    return box


class PropertiesPanel(QWidget):
    layerChangesRequested = Signal(str, dict)
    projectChangesRequested = Signal(dict)
    importImageRequested = Signal()
    importFontRequested = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._layer: WatchFaceLayer | None = None
        self._updating = False

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        container = QWidget()
        scroll.setWidget(container)
        root = QVBoxLayout(container)
        root.setContentsMargins(6, 6, 6, 6)

        self.summary = QLabel()
        self.summary.setWordWrap(True)
        root.addWidget(self.summary)

        self.project_box = self._build_project_box()
        self.layer_box = self._build_layer_box()
        root.addWidget(self.project_box)
        root.addWidget(self.layer_box)
        root.addStretch(1)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scroll)
        self.show_project(None)

    # ------------------------------------------------------------------ project box
    def _build_project_box(self) -> QGroupBox:
        box = QGroupBox("โปรเจกต์ (Project)")
        form = QFormLayout(box)
        self.p_name = QLineEdit()
        self.p_author = QLineEdit()
        self.p_version = QLineEdit()
        self.p_description = QLineEdit()
        self.p_canvas = QLabel()
        self.p_bg = ColorButton()
        self.p_aod_enabled = QCheckBox("เปิดใช้ AOD (Always-On Display)")
        self.p_aod_bg = ColorButton()
        self.p_burn_in = QCheckBox("Burn-in protection")
        form.addRow("ชื่อ", self.p_name)
        form.addRow("ผู้สร้าง", self.p_author)
        form.addRow("เวอร์ชัน", self.p_version)
        form.addRow("คำอธิบาย", self.p_description)
        form.addRow("Canvas", self.p_canvas)
        form.addRow("สีพื้นหลัง", self.p_bg)
        form.addRow(self.p_aod_enabled)
        form.addRow("พื้นหลัง AOD", self.p_aod_bg)
        form.addRow(self.p_burn_in)

        for key, edit in (
            ("name", self.p_name),
            ("author", self.p_author),
            ("version", self.p_version),
            ("description", self.p_description),
        ):
            edit.editingFinished.connect(
                lambda k=key, e=edit: self._emit_project({k: e.text().strip()})
            )
        self.p_bg.colorPicked.connect(lambda v: self._emit_project({"background_color": v}))
        self.p_aod_bg.colorPicked.connect(
            lambda v: self._emit_project({"aod_background_color": v})
        )
        self.p_aod_enabled.toggled.connect(lambda v: self._emit_project({"aod_enabled": v}))
        self.p_burn_in.toggled.connect(
            lambda v: self._emit_project({"aod_burn_in_protection": v})
        )
        return box

    def _emit_project(self, changes: dict[str, Any]) -> None:
        if self._updating:
            return
        if "name" in changes and not changes["name"]:
            return
        self.projectChangesRequested.emit(changes)

    def set_project(self, project: WatchFaceProject) -> None:
        self._updating = True
        try:
            meta = project.metadata
            self.p_name.setText(meta.name)
            self.p_author.setText(meta.author)
            self.p_version.setText(meta.version)
            self.p_description.setText(meta.description)
            self.p_canvas.setText(
                f"{project.canvas.width} × {project.canvas.height}  ({project.device_profile_id})"
            )
            self.p_bg.set_value(project.canvas.background_color)
            self.p_aod_enabled.setChecked(project.aod.enabled)
            self.p_aod_bg.set_value(project.aod.background_color)
            self.p_burn_in.setChecked(project.aod.burn_in_protection)
        finally:
            self._updating = False

    # ------------------------------------------------------------------ layer box
    def _build_layer_box(self) -> QGroupBox:
        box = QGroupBox("องค์ประกอบ (Layer)")
        self.form = form = QFormLayout(box)

        self.l_name = QLineEdit()
        self.l_type = QLabel()
        self.l_x, self.l_y = _spin(-2000, 2000), _spin(-2000, 2000)
        self.l_w, self.l_h = _spin(1, 2000), _spin(1, 2000)
        self.l_rotation = QDoubleSpinBox()
        self.l_rotation.setRange(-360.0, 360.0)
        self.l_rotation.setKeyboardTracking(False)
        self.l_opacity = QDoubleSpinBox()
        self.l_opacity.setRange(0.0, 1.0)
        self.l_opacity.setSingleStep(0.05)
        self.l_opacity.setKeyboardTracking(False)
        self.l_color = ColorButton()
        self.l_visible = QCheckBox("แสดง (Visible)")
        self.l_locked = QCheckBox("ล็อก (Locked)")

        self.l_text = QLineEdit()
        self.l_font_size = _spin(6, 400)
        self.l_alignment = QComboBox()
        self.l_alignment.addItems(["left", "center", "right"])
        self.l_bold = QCheckBox("ตัวหนา (Bold)")

        font_row = QWidget()
        font_layout = QHBoxLayout(font_row)
        font_layout.setContentsMargins(0, 0, 0, 0)
        self.l_font = QComboBox()
        self.l_import_font = QPushButton("นำเข้า TTF…")
        font_layout.addWidget(self.l_font, 1)
        font_layout.addWidget(self.l_import_font)
        self._font_row = font_row

        self.l_source = QComboBox()
        self.l_source.addItems(list(KNOWN_SOURCES))
        self.l_format = QLineEdit()
        self.l_format.setToolTip(
            "เวลา/วันที่: yyyy MMMM MMM MM EEEE EEE dd d HH H hh h mm ss a\n"
            "ตัวเลข: ใช้ {} แทนค่า เช่น {}% หรือ {} bpm"
        )
        self.l_status = QLabel()
        self.l_status.setWordWrap(True)

        asset_row = QWidget()
        asset_layout = QHBoxLayout(asset_row)
        asset_layout.setContentsMargins(0, 0, 0, 0)
        self.l_asset = QComboBox()
        self.l_import = QPushButton("นำเข้า PNG…")
        asset_layout.addWidget(self.l_asset, 1)
        asset_layout.addWidget(self.l_import)
        self._asset_row = asset_row
        self.l_fit = QComboBox()
        self.l_fit.addItems(["stretch", "contain"])

        self.l_shape = QComboBox()
        self.l_shape.addItems(["rectangle", "rounded_rectangle", "ellipse", "line"])
        self.l_fill = QCheckBox("เติมสี (Fill)")
        self.l_corner = _spin(0, 500)
        self.l_stroke = _spin(1, 100)
        self.l_style = QComboBox()
        self.l_style.addItems(["arc", "bar"])
        self.l_seconds = QCheckBox("แสดงเข็มวินาที")

        form.addRow("ชื่อ", self.l_name)
        form.addRow("ประเภท", self.l_type)
        form.addRow("X", self.l_x)
        form.addRow("Y", self.l_y)
        form.addRow("กว้าง (W)", self.l_w)
        form.addRow("สูง (H)", self.l_h)
        form.addRow("หมุน (°)", self.l_rotation)
        form.addRow("ความทึบ", self.l_opacity)
        form.addRow("สี", self.l_color)
        form.addRow(self.l_visible)
        form.addRow(self.l_locked)
        form.addRow("ข้อความ", self.l_text)
        form.addRow("ฟอนต์", self._font_row)
        form.addRow("ขนาดฟอนต์", self.l_font_size)
        form.addRow("จัดแนว", self.l_alignment)
        form.addRow(self.l_bold)
        form.addRow("แหล่งข้อมูล", self.l_source)
        form.addRow("รูปแบบ", self.l_format)
        form.addRow("สถานะข้อมูล", self.l_status)
        form.addRow("รูปภาพ", self._asset_row)
        form.addRow("การปรับขนาด", self.l_fit)
        form.addRow("รูปทรง", self.l_shape)
        form.addRow(self.l_fill)
        form.addRow("มุมโค้ง", self.l_corner)
        form.addRow("ความหนาเส้น", self.l_stroke)
        form.addRow("รูปแบบแถบ", self.l_style)
        form.addRow(self.l_seconds)

        self.l_name.editingFinished.connect(self._on_name)
        geom_boxes = (
            ("x", self.l_x),
            ("y", self.l_y),
            ("width", self.l_w),
            ("height", self.l_h),
        )
        for key, box_ in geom_boxes:
            box_.valueChanged.connect(lambda v, k=key: self._emit_layer({k: int(v)}))
        self.l_rotation.valueChanged.connect(lambda v: self._emit_layer({"rotation_deg": float(v)}))
        self.l_opacity.valueChanged.connect(lambda v: self._emit_layer({"opacity": float(v)}))
        self.l_color.colorPicked.connect(lambda v: self._emit_layer({"color": v}))
        self.l_visible.toggled.connect(lambda v: self._emit_layer({"visible": v}))
        self.l_locked.toggled.connect(lambda v: self._emit_layer({"locked": v}))

        self.l_text.editingFinished.connect(lambda: self._emit_prop("text", self.l_text.text()))
        self.l_font_size.valueChanged.connect(lambda v: self._emit_prop("font_size", int(v)))
        self.l_alignment.currentTextChanged.connect(lambda v: self._emit_prop("alignment", v))
        self.l_bold.toggled.connect(lambda v: self._emit_prop("bold", v))
        self.l_fit.currentTextChanged.connect(lambda v: self._emit_prop("fit", v))
        self.l_shape.currentTextChanged.connect(lambda v: self._emit_prop("shape", v))
        self.l_fill.toggled.connect(lambda v: self._emit_prop("fill", v))
        self.l_corner.valueChanged.connect(lambda v: self._emit_prop("corner_radius", int(v)))
        self.l_stroke.valueChanged.connect(lambda v: self._emit_prop("stroke_width", int(v)))
        self.l_style.currentTextChanged.connect(lambda v: self._emit_prop("style", v))
        self.l_seconds.toggled.connect(lambda v: self._emit_prop("show_seconds", v))

        self.l_source.currentTextChanged.connect(lambda v: self._emit_binding(source=v))
        self.l_format.editingFinished.connect(
            lambda: self._emit_binding(format_pattern=self.l_format.text() or None)
        )
        self.l_asset.currentIndexChanged.connect(self._on_asset)
        self.l_import.clicked.connect(self.importImageRequested.emit)
        self.l_font.currentIndexChanged.connect(self._on_font)
        self.l_import_font.clicked.connect(self.importFontRequested.emit)
        return box

    def _on_name(self) -> None:
        name = self.l_name.text().strip()
        if name:
            self._emit_layer({"name": name})

    def _on_asset(self, index: int) -> None:
        if index < 0:
            return
        self._emit_layer({"asset_ref": self.l_asset.itemData(index)})

    def _on_font(self, index: int) -> None:
        if index < 0:
            return
        self._emit_layer({"font_ref": self.l_font.itemData(index)})

    def _emit_layer(self, changes: dict[str, Any]) -> None:
        if self._updating or self._layer is None:
            return
        self.layerChangesRequested.emit(self._layer.id, changes)

    def _emit_prop(self, key: str, value: Any) -> None:
        if self._updating or self._layer is None:
            return
        merged = dict(self._layer.properties)
        merged[key] = value
        self._emit_layer({"properties": merged})

    def _emit_binding(self, **changes: Any) -> None:
        if self._updating or self._layer is None:
            return
        default = DEFAULT_BINDINGS.get(self._layer.type)
        if default is None:
            return
        if self._layer.binding is not None:
            base = self._layer.binding.model_dump(mode="json")
        else:
            base = {"source": default[0], "format_pattern": default[1], "status": "simulated"}
        base.update(changes)
        self._emit_layer({"binding": base})

    # ------------------------------------------------------------------ public API
    def show_project(self, project: WatchFaceProject | None, selection_count: int = 0) -> None:
        """Show project settings (no selection or multi-selection)."""
        self._layer = None
        if project is not None:
            self.set_project(project)
        self.layer_box.setVisible(False)
        self.project_box.setVisible(True)
        if selection_count > 1:
            self.summary.setText(f"เลือก {selection_count} องค์ประกอบ — ลากบน Canvas เพื่อย้ายพร้อมกัน")
        else:
            self.summary.setText("ไม่ได้เลือกองค์ประกอบ — แสดงการตั้งค่าโปรเจกต์")

    def show_layer(
        self,
        layer: WatchFaceLayer,
        image_keys: list[str],
        font_keys: list[str] | None = None,
    ) -> None:
        self._updating = True
        try:
            self._layer = layer
            self.project_box.setVisible(False)
            self.layer_box.setVisible(True)
            self.summary.setText(f"กำลังแก้ไข: {layer.name}")
            props = layer.properties

            self.l_name.setText(layer.name)
            self.l_type.setText(layer.type.value)
            self.l_x.setValue(layer.x)
            self.l_y.setValue(layer.y)
            self.l_w.setValue(layer.width)
            self.l_h.setValue(layer.height)
            self.l_rotation.setValue(layer.rotation_deg)
            self.l_opacity.setValue(layer.opacity)
            self.l_color.set_value(layer.color)
            self.l_visible.setChecked(layer.visible)
            self.l_locked.setChecked(layer.locked)

            self.l_text.setText(str(props.get("text", "")))
            default_fsize = int(props.get("font_size") or max(8, int(layer.height * 0.7)))
            self.l_font_size.setValue(default_fsize)
            self.l_alignment.setCurrentText(str(props.get("alignment", "center")))
            self.l_bold.setChecked(bool(props.get("bold", False)))
            self.l_fit.setCurrentText(str(props.get("fit", "stretch")))
            self.l_shape.setCurrentText(str(props.get("shape", "rectangle")))
            self.l_fill.setChecked(bool(props.get("fill", True)))
            self.l_corner.setValue(int(props.get("corner_radius", 16)))
            self.l_stroke.setValue(int(props.get("stroke_width", 2)))
            self.l_style.setCurrentText(str(props.get("style", "arc")))
            self.l_seconds.setChecked(bool(props.get("show_seconds", True)))

            default = DEFAULT_BINDINGS.get(layer.type)
            if default is not None:
                source = layer.binding.source if layer.binding else default[0]
                if self.l_source.findText(source) < 0:
                    self.l_source.addItem(source)
                self.l_source.setCurrentText(source)
                pattern = (
                    layer.binding.format_pattern
                    if layer.binding and layer.binding.format_pattern
                    else default[1]
                )
                self.l_format.setText(pattern)
                status = layer.binding.status.value if layer.binding else "simulated"
                self.l_status.setText(STATUS_TEXT.get(status, status))

            self.l_asset.clear()
            self.l_asset.addItem("(ไม่มี)", None)
            for key in image_keys:
                self.l_asset.addItem(key, key)
            index = self.l_asset.findData(layer.asset_ref) if layer.asset_ref else 0
            self.l_asset.setCurrentIndex(max(0, index))

            self.l_font.clear()
            self.l_font.addItem("(ฟอนต์ระบบเริ่มต้น)", None)
            for key in font_keys or []:
                self.l_font.addItem(key, key)
            f_idx = self.l_font.findData(layer.font_ref) if layer.font_ref else 0
            self.l_font.setCurrentIndex(max(0, f_idx))

            t = layer.type
            visibility = {
                self.l_text: t == LayerType.TEXT,
                self._font_row: t in TEXT_STYLE_TYPES,
                self.l_font_size: t in TEXT_STYLE_TYPES,
                self.l_alignment: t in TEXT_STYLE_TYPES,
                self.l_bold: t in TEXT_STYLE_TYPES,
                self.l_source: default is not None,
                self.l_format: default is not None,
                self.l_status: default is not None,
                self._asset_row: t == LayerType.IMAGE,
                self.l_fit: t == LayerType.IMAGE,
                self.l_shape: t == LayerType.SHAPE,
                self.l_fill: t == LayerType.SHAPE,
                self.l_corner: t == LayerType.SHAPE,
                self.l_stroke: t in (LayerType.SHAPE, LayerType.PROGRESS),
                self.l_style: t == LayerType.PROGRESS,
                self.l_seconds: t == LayerType.ANALOG_CLOCK,
            }
            for widget, visible in visibility.items():
                self.form.setRowVisible(widget, visible)
        finally:
            self._updating = False
