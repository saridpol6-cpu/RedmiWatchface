"""Qt Fusion palette and stylesheet for the Professional Dark UI."""

from __future__ import annotations

from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication

DARK_STYLESHEET = """
QMainWindow, QDialog {
    background-color: #18181B;
    color: #E4E4E7;
}
QMenuBar {
    background-color: #121215;
    color: #E4E4E7;
    border-bottom: 1px solid #27272A;
}
QMenuBar::item:selected, QMenu::item:selected {
    background-color: #27272A;
    color: #22D3EE;
}
QMenu {
    background-color: #18181B;
    color: #E4E4E7;
    border: 1px solid #3F3F46;
}
QToolBar {
    background-color: #18181B;
    border-bottom: 1px solid #27272A;
    spacing: 4px;
    padding: 3px;
}
QToolButton, QPushButton {
    background-color: #27272A;
    color: #E4E4E7;
    border: 1px solid #3F3F46;
    border-radius: 4px;
    padding: 4px 8px;
}
QToolButton:hover, QPushButton:hover {
    background-color: #3F3F46;
    border-color: #22D3EE;
}
QToolButton:checked, QPushButton:checked {
    background-color: #164E63;
    border-color: #22D3EE;
    color: #ECFEFF;
}
QGroupBox {
    border: 1px solid #27272A;
    border-radius: 6px;
    margin-top: 10px;
    padding-top: 8px;
    font-weight: bold;
    color: #A1A1AA;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 8px;
    padding: 0 4px;
}
QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox, QTimeEdit, QListWidget, QPlainTextEdit {
    background-color: #0F0F12;
    color: #F4F4F5;
    border: 1px solid #27272A;
    border-radius: 4px;
    padding: 3px 6px;
}
QListWidget::item:selected {
    background-color: #164E63;
    color: #ECFEFF;
}
QTabWidget::pane {
    border: 1px solid #27272A;
    background-color: #18181B;
}
QTabBar::tab {
    background-color: #121215;
    color: #A1A1AA;
    padding: 6px 12px;
    border: 1px solid #27272A;
    border-bottom: none;
}
QTabBar::tab:selected {
    background-color: #18181B;
    color: #22D3EE;
}
QStatusBar {
    background-color: #121215;
    color: #A1A1AA;
    border-top: 1px solid #27272A;
}
QSplitter::handle {
    background-color: #27272A;
}
"""


def apply_dark_theme(app: QApplication) -> None:
    """Apply the Fusion dark palette and studio stylesheet to `app`."""
    app.setStyle("Fusion")
    palette = QPalette()
    palette.setColor(QPalette.ColorRole.Window, QColor("#18181B"))
    palette.setColor(QPalette.ColorRole.WindowText, QColor("#E4E4E7"))
    palette.setColor(QPalette.ColorRole.Base, QColor("#0F0F12"))
    palette.setColor(QPalette.ColorRole.AlternateBase, QColor("#18181B"))
    palette.setColor(QPalette.ColorRole.ToolTipBase, QColor("#27272A"))
    palette.setColor(QPalette.ColorRole.ToolTipText, QColor("#F4F4F5"))
    palette.setColor(QPalette.ColorRole.Text, QColor("#F4F4F5"))
    palette.setColor(QPalette.ColorRole.Button, QColor("#27272A"))
    palette.setColor(QPalette.ColorRole.ButtonText, QColor("#E4E4E7"))
    palette.setColor(QPalette.ColorRole.Highlight, QColor("#0E7490"))
    palette.setColor(QPalette.ColorRole.HighlightedText, QColor("#ECFEFF"))
    app.setPalette(palette)
    app.setStyleSheet(DARK_STYLESHEET)
