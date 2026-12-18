"""Bottom panels: image assets and diagnostics."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QColor, QIcon
from PySide6.QtWidgets import (
    QHBoxLayout,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from designer.diagnostics import DiagnosticsReport
from designer.qt_utils import pil_to_qpixmap
from renderer.images import load_asset_image

_KEY_ROLE = Qt.ItemDataRole.UserRole
_SEVERITY_COLORS = {"error": "#F87171", "warning": "#FBBF24", "info": "#93C5FD"}
_SEVERITY_LABELS = {"error": "ข้อผิดพลาด", "warning": "คำเตือน", "info": "ข้อมูล"}


class AssetsPanel(QWidget):
    importRequested = Signal()
    addLayerRequested = Signal(str)
    removeRequested = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.list = QListWidget()
        self.list.setViewMode(QListWidget.ViewMode.IconMode)
        self.list.setIconSize(QSize(56, 56))
        self.list.setResizeMode(QListWidget.ResizeMode.Adjust)
        self.list.itemDoubleClicked.connect(
            lambda it: self.addLayerRequested.emit(it.data(_KEY_ROLE))
        )

        import_btn = QPushButton("นำเข้า PNG… (Import)")
        add_btn = QPushButton("เพิ่มเป็นเลเยอร์")
        remove_btn = QPushButton("ลบรูป")
        import_btn.clicked.connect(self.importRequested.emit)
        add_btn.clicked.connect(self._emit_add)
        remove_btn.clicked.connect(self._emit_remove)

        buttons = QVBoxLayout()
        for button in (import_btn, add_btn, remove_btn):
            buttons.addWidget(button)
        buttons.addStretch(1)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.addWidget(self.list, 1)
        layout.addLayout(buttons)

    def _current_key(self) -> str | None:
        item = self.list.currentItem()
        return item.data(_KEY_ROLE) if item else None

    def _emit_add(self) -> None:
        key = self._current_key()
        if key:
            self.addLayerRequested.emit(key)

    def _emit_remove(self) -> None:
        key = self._current_key()
        if key:
            self.removeRequested.emit(key)

    def set_assets(self, images: dict[str, str], base_dir: Path | None) -> None:
        self.list.clear()
        for key, value in images.items():
            item = QListWidgetItem(key)
            item.setData(_KEY_ROLE, key)
            img = load_asset_image(value, base_dir)
            if img is not None:
                thumb = img.copy()
                thumb.thumbnail((56, 56))
                item.setIcon(QIcon(pil_to_qpixmap(thumb)))
                item.setToolTip(f"{key} — {img.width}×{img.height}")
            else:
                item.setToolTip(f"{key} — ไม่พบไฟล์/อ่านไม่ได้")
            self.list.addItem(item)


class DiagnosticsPanel(QListWidget):
    layerActivated = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.itemDoubleClicked.connect(self._on_double_click)

    def _on_double_click(self, item: QListWidgetItem) -> None:
        layer_id = item.data(_KEY_ROLE)
        if layer_id:
            self.layerActivated.emit(layer_id)

    def set_report(self, report: DiagnosticsReport, extra_lines: list[str] | None = None) -> None:
        self.clear()
        if not report.issues:
            ok = QListWidgetItem("✔ ไม่พบปัญหา (No issues)")
            ok.setForeground(QColor("#4ADE80"))
            self.addItem(ok)
        for issue in report.issues:
            label = _SEVERITY_LABELS.get(issue.severity, issue.severity)
            suffix = f"  [{issue.layer_id}]" if issue.layer_id else ""
            item = QListWidgetItem(f"{label} · {issue.code}: {issue.message}{suffix}")
            item.setForeground(QColor(_SEVERITY_COLORS.get(issue.severity, "#E4E4E7")))
            item.setData(_KEY_ROLE, issue.layer_id)
            self.addItem(item)
        if report.aod_lit_ratio is not None:
            self.addItem(QListWidgetItem(f"AOD lit-pixel ratio: {report.aod_lit_ratio:.1%}"))
        for line in extra_lines or []:
            self.addItem(QListWidgetItem(line))
