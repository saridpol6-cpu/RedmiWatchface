"""Left sidebar: component palette (drag & drop) and data simulation controls."""

from __future__ import annotations

from datetime import date, datetime

from PySide6.QtCore import QByteArray, QMimeData, Qt, QTime, Signal
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QFormLayout,
    QGroupBox,
    QListWidget,
    QListWidgetItem,
    QSpinBox,
    QTimeEdit,
    QWidget,
)

from components.registry import COMPONENT_CATALOG
from designer.canvas import COMPONENT_MIME
from renderer.preview import SimulatedData

_TYPE_ROLE = Qt.ItemDataRole.UserRole


class ComponentPalette(QListWidget):
    """List of components: drag onto the canvas or double-click to add at centre."""

    componentActivated = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setDragEnabled(True)
        self.setDragDropMode(QAbstractItemView.DragDropMode.DragOnly)
        self.setDefaultDropAction(Qt.DropAction.CopyAction)
        self.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        for spec in COMPONENT_CATALOG:
            item = QListWidgetItem(spec.label)
            item.setData(_TYPE_ROLE, spec.layer_type.value)
            item.setToolTip("ลากไปวางบน Canvas หรือดับเบิลคลิกเพื่อเพิ่มกลางหน้าจอ")
            self.addItem(item)
        self.itemDoubleClicked.connect(lambda it: self.componentActivated.emit(it.data(_TYPE_ROLE)))

    def mimeTypes(self) -> list[str]:
        return [COMPONENT_MIME]

    def mimeData(self, items) -> QMimeData:  # noqa: ANN001
        mime = QMimeData()
        if items:
            mime.setData(COMPONENT_MIME, QByteArray(str(items[0].data(_TYPE_ROLE)).encode("utf-8")))
        return mime

    def supportedDropActions(self) -> Qt.DropAction:
        return Qt.DropAction.CopyAction


class SimulationPanel(QGroupBox):
    """Controls for simulated time/battery/steps/etc. (preview only)."""

    changed = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__("จำลองข้อมูล (Simulation)", parent)
        form = QFormLayout(self)
        self.live = QCheckBox("ใช้เวลาจริง (Live)")
        self.live.setChecked(True)
        self.time = QTimeEdit(QTime(10, 8, 36))
        self.time.setDisplayFormat("HH:mm:ss")
        self.time.setEnabled(False)
        self.battery = self._spin(0, 100, 78)
        self.steps = self._spin(0, 999_999, 6543)
        self.goal = self._spin(1, 999_999, 10_000)
        self.calories = self._spin(0, 99_999, 320)
        self.heart_rate = self._spin(30, 230, 72)
        form.addRow(self.live)
        form.addRow("เวลา", self.time)
        form.addRow("แบตเตอรี่ %", self.battery)
        form.addRow("ก้าว", self.steps)
        form.addRow("เป้าหมายก้าว", self.goal)
        form.addRow("แคลอรี่", self.calories)
        form.addRow("ชีพจร", self.heart_rate)

        self.live.toggled.connect(self._on_live)
        self.time.timeChanged.connect(lambda _t: self.changed.emit())

    def _spin(self, minimum: int, maximum: int, value: int) -> QSpinBox:
        box = QSpinBox()
        box.setRange(minimum, maximum)
        box.setValue(value)
        box.valueChanged.connect(lambda _v: self.changed.emit())
        return box

    def _on_live(self, live: bool) -> None:
        self.time.setEnabled(not live)
        self.changed.emit()

    @property
    def is_live(self) -> bool:
        return self.live.isChecked()

    def apply_to(self, data: SimulatedData) -> None:
        data.battery_percent = self.battery.value()
        data.steps = self.steps.value()
        data.steps_goal = self.goal.value()
        data.calories = self.calories.value()
        data.heart_rate = self.heart_rate.value()
        if self.is_live:
            data.now = datetime.now()
        else:
            data.now = datetime.combine(date.today(), self.time.time().toPython())
