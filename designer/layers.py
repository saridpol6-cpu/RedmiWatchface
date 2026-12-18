"""Layer manager panel."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QListWidget,
    QListWidgetItem,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from project.schema import WatchFaceLayer
from renderer.engine import ordered_layers

_ID_ROLE = Qt.ItemDataRole.UserRole


class LayersPanel(QWidget):
    """Shows layers top-most first with visibility checkboxes and order controls."""

    selectionChangedIds = Signal(list)
    visibilityToggled = Signal(str, bool)
    moveRequested = Signal(str, int)
    duplicateRequested = Signal(str)
    deleteRequested = Signal(list)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._updating = False
        self.list = QListWidget()
        self.list.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.list.itemSelectionChanged.connect(self._on_selection)
        self.list.itemChanged.connect(self._on_item_changed)

        buttons = QHBoxLayout()
        for text, tip, slot in (
            ("▲", "เลื่อนขึ้น (Bring forward)", lambda: self._emit_move(1)),
            ("▼", "เลื่อนลง (Send backward)", lambda: self._emit_move(-1)),
            ("⧉", "ทำสำเนา (Duplicate)", self._emit_duplicate),
            ("✕", "ลบ (Delete)", self._emit_delete),
        ):
            button = QToolButton()
            button.setText(text)
            button.setToolTip(tip)
            button.clicked.connect(slot)
            buttons.addWidget(button)
        buttons.addStretch(1)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.addWidget(self.list)
        layout.addLayout(buttons)

    def set_layers(self, layers: list[WatchFaceLayer], selected_ids: list[str]) -> None:
        self._updating = True
        try:
            self.list.clear()
            for layer in reversed(ordered_layers(layers)):
                label = f"{layer.name}  ·  {layer.type.value}"
                if layer.locked:
                    label += "  🔒"
                item = QListWidgetItem(label)
                item.setData(_ID_ROLE, layer.id)
                item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
                item.setCheckState(
                    Qt.CheckState.Checked if layer.visible else Qt.CheckState.Unchecked
                )
                self.list.addItem(item)
                item.setSelected(layer.id in selected_ids)
        finally:
            self._updating = False

    def select_ids(self, ids: list[str]) -> None:
        self._updating = True
        try:
            for row in range(self.list.count()):
                item = self.list.item(row)
                item.setSelected(item.data(_ID_ROLE) in ids)
        finally:
            self._updating = False

    def selected_ids(self) -> list[str]:
        return [item.data(_ID_ROLE) for item in self.list.selectedItems()]

    def _on_selection(self) -> None:
        if not self._updating:
            self.selectionChangedIds.emit(self.selected_ids())

    def _on_item_changed(self, item: QListWidgetItem) -> None:
        if not self._updating:
            self.visibilityToggled.emit(
                item.data(_ID_ROLE), item.checkState() == Qt.CheckState.Checked
            )

    def _emit_move(self, delta: int) -> None:
        ids = self.selected_ids()
        if len(ids) == 1:
            self.moveRequested.emit(ids[0], delta)

    def _emit_duplicate(self) -> None:
        ids = self.selected_ids()
        if len(ids) == 1:
            self.duplicateRequested.emit(ids[0])

    def _emit_delete(self) -> None:
        ids = self.selected_ids()
        if ids:
            self.deleteRequested.emit(ids)
