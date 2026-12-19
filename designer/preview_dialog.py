"""Interactive Watch Preview Mode dialog for REDMI WATCH FACE STUDIO.

Renders the current `.rwfs` project at native 410x502 resolution inside a clean
Redmi Watch 5 Lite bezel frame with Active/AOD switching, live 1-second clock
tick, interactive simulated sensor controls, and direct PNG export.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from PIL import Image, ImageDraw
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from project.schema import WatchFaceProject
from renderer.engine import compute_lit_pixel_ratio, render_project
from renderer.preview import SimulatedData


def _pil_to_pixmap(img: Image.Image) -> QPixmap:
    rgba = img.convert("RGBA")
    raw = rgba.tobytes("raw", "RGBA")
    qimg = QImage(raw, rgba.width, rgba.height, rgba.width * 4, QImage.Format.Format_RGBA8888)
    return QPixmap.fromImage(qimg.copy())


def _compose_bezel_frame(screen: Image.Image) -> Image.Image:
    """Place a 410x502 watch screen inside a clean dark rounded watch bezel."""
    w, h = screen.size
    pad_x, pad_y = 26, 28
    crown_w = 10
    canvas = Image.new("RGBA", (w + pad_x * 2 + crown_w, h + pad_y * 2), (18, 20, 24, 255))
    draw = ImageDraw.Draw(canvas)

    # Outer metallic bezel
    draw.rounded_rectangle(
        (6, 6, w + pad_x * 2 - 6, h + pad_y * 2 - 6),
        radius=64,
        fill=(38, 42, 48, 255),
        outline=(92, 98, 110, 255),
        width=3,
    )
    # Inner black glass border
    draw.rounded_rectangle(
        (pad_x - 8, pad_y - 8, pad_x + w + 8, pad_y + h + 8),
        radius=48,
        fill=(0, 0, 0, 255),
    )
    # Right-side physical button / crown
    cy = pad_y + h // 2
    draw.rounded_rectangle(
        (w + pad_x * 2 - 4, cy - 34, w + pad_x * 2 + crown_w - 2, cy + 34),
        radius=4,
        fill=(110, 116, 128, 255),
    )

    # Mask the 410x502 screen with rounded AMOLED corners
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, w - 1, h - 1), radius=42, fill=255)
    canvas.paste(screen.convert("RGBA"), (pad_x, pad_y), mask)
    return canvas


class WatchPreviewDialog(QDialog):
    """Standalone live Watch Preview window (Active/AOD, 1s clock, sensor sliders)."""

    def __init__(
        self,
        project: WatchFaceProject,
        *,
        base_dir: Path | None = None,
        initial_mode: str = "active",
        initial_sim: SimulatedData | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.project = project
        self.base_dir = base_dir
        self.mode = "aod" if initial_mode == "aod" else "active"
        sim = initial_sim or SimulatedData()
        self._battery = sim.battery_percent
        self._steps = sim.steps
        self._steps_goal = sim.steps_goal
        self._calories = sim.calories
        self._heart_rate = sim.heart_rate
        self._last_screen: Image.Image | None = None

        self.setWindowTitle(f"Watch Preview (410×502) — {project.metadata.name}")
        self.setMinimumSize(780, 610)
        self._build_ui()

        self._timer = QTimer(self)
        self._timer.setInterval(1000)
        self._timer.timeout.connect(self.render_now)
        self._timer.start()

        self.render_now()

    def _build_ui(self) -> None:
        root = QHBoxLayout(self)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(18)

        # Left: watch screen inside bezel
        self.preview_label = QLabel()
        self.preview_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        root.addWidget(self.preview_label, stretch=1)

        # Right: preview controls
        side = QVBoxLayout()
        side.setSpacing(12)

        mode_box = QGroupBox("โหมดการแสดงผล")
        mode_layout = QHBoxLayout(mode_box)
        self.btn_active = QPushButton("Active Mode")
        self.btn_active.setCheckable(True)
        self.btn_aod = QPushButton("AOD Mode")
        self.btn_aod.setCheckable(True)
        self.btn_active.clicked.connect(lambda: self.set_mode("active"))
        self.btn_aod.clicked.connect(lambda: self.set_mode("aod"))
        mode_layout.addWidget(self.btn_active)
        mode_layout.addWidget(self.btn_aod)
        side.addWidget(mode_box)

        self.chk_live_clock = QCheckBox("เดินเวลาจริงทุก 1 วินาที (Live Clock)")
        self.chk_live_clock.setChecked(True)
        self.chk_live_clock.toggled.connect(self._on_live_toggled)
        side.addWidget(self.chk_live_clock)

        sim_box = QGroupBox("จำลองข้อมูลเซนเซอร์ (Simulated)")
        form = QFormLayout(sim_box)
        self.lbl_batt, self.sld_batt = self._make_slider(0, 100, self._battery, "%")
        self.lbl_hr, self.sld_hr = self._make_slider(40, 200, self._heart_rate, " bpm")
        self.lbl_steps, self.sld_steps = self._make_slider(0, 20000, self._steps, "")
        self.lbl_cal, self.sld_cal = self._make_slider(0, 2000, self._calories, " kcal")

        form.addRow("แบตเตอรี่:", self._pair(self.sld_batt, self.lbl_batt))
        form.addRow("ชีพจร:", self._pair(self.sld_hr, self.lbl_hr))
        form.addRow("ก้าวเดิน:", self._pair(self.sld_steps, self.lbl_steps))
        form.addRow("แคลอรี่:", self._pair(self.sld_cal, self.lbl_cal))
        side.addWidget(sim_box)

        self.info_label = QLabel()
        self.info_label.setWordWrap(True)
        side.addWidget(self.info_label)

        side.addStretch(1)

        btn_export = QPushButton("ส่งออกภาพ PNG (410×502)…")
        btn_export.clicked.connect(self.export_png)
        btn_close = QPushButton("ปิดหน้าต่าง Preview")
        btn_close.clicked.connect(self.accept)
        side.addWidget(btn_export)
        side.addWidget(btn_close)

        root.addLayout(side)
        self._sync_mode_buttons()

    def _make_slider(
        self, low: int, high: int, initial: int, suffix: str
    ) -> tuple[QLabel, QSlider]:
        slider = QSlider(Qt.Orientation.Horizontal)
        slider.setRange(low, high)
        slider.setValue(initial)
        lbl = QLabel(f"{initial}{suffix}")
        lbl.setMinimumWidth(68)
        lbl.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

        def _changed(val: int) -> None:
            lbl.setText(f"{val}{suffix}")
            self.render_now()

        slider.valueChanged.connect(_changed)
        return lbl, slider

    @staticmethod
    def _pair(slider: QSlider, label: QLabel) -> QWidget:
        box = QWidget()
        lay = QHBoxLayout(box)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.addWidget(slider, stretch=1)
        lay.addWidget(label)
        return box

    def _sync_mode_buttons(self) -> None:
        self.btn_active.setChecked(self.mode == "active")
        self.btn_aod.setChecked(self.mode == "aod")

    def set_mode(self, mode: str) -> None:
        self.mode = "aod" if mode == "aod" else "active"
        self._sync_mode_buttons()
        self.render_now()

    def _on_live_toggled(self, enabled: bool) -> None:
        if enabled:
            self._timer.start()
            self.render_now()
        else:
            self._timer.stop()

    def current_sim_data(self) -> SimulatedData:
        return SimulatedData(
            now=datetime.now(),
            battery_percent=self.sld_batt.value(),
            steps=self.sld_steps.value(),
            steps_goal=self._steps_goal,
            calories=self.sld_cal.value(),
            heart_rate=self.sld_hr.value(),
        )

    def render_now(self) -> None:
        screen = render_project(
            self.project,
            self.current_sim_data(),
            mode=self.mode,
            base_dir=self.base_dir,
        )
        self._last_screen = screen
        framed = _compose_bezel_frame(screen)
        self.preview_label.setPixmap(_pil_to_pixmap(framed))

        lit_pct = compute_lit_pixel_ratio(screen) * 100.0
        aod_note = (
            f"AOD Lit Pixels: {lit_pct:.2f}% (เกณฑ์ปลอดภัย ≤ 15%)"
            if self.mode == "aod"
            else f"Active Screen Lit Pixels: {lit_pct:.2f}%"
        )
        self.info_label.setText(
            f"ความละเอียดจริง: {screen.width} × {screen.height} px\n"
            f"{aod_note}\n"
            "หมายเหตุ: ข้อมูลเซนเซอร์ทั้งหมดอยู่ในโหมดจำลอง (Simulated)"
        )

    def export_png(self) -> None:
        if self._last_screen is None:
            self.render_now()
        assert self._last_screen is not None
        default_name = f"{self.project.metadata.name}_{self.mode}_410x502.png"
        path, _ = QFileDialog.getSaveFileName(
            self,
            "ส่งออกภาพตัวอย่าง PNG (410×502)",
            default_name,
            "PNG Image (*.png)",
        )
        if not path:
            return
        target = Path(path)
        if target.suffix.lower() != ".png":
            target = target.with_suffix(".png")
        self._last_screen.save(target, format="PNG")
        QMessageBox.information(self, "ส่งออกสำเร็จ", f"บันทึกภาพตัวอย่างแล้ว:\n{target}")

    def closeEvent(self, event) -> None:  # noqa: ANN001
        self._timer.stop()
        super().closeEvent(event)
