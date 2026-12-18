"""Interactive 410x502 watch face canvas (QGraphicsView).

The background pixmap is produced by the Pillow preview engine, so what the user
sees while editing is exactly what the preview renders. Transparent `LayerItem`s
on top provide selection, drag-to-move and corner-handle resizing.
"""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QBrush, QColor, QImage, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (
    QGraphicsItem,
    QGraphicsPixmapItem,
    QGraphicsRectItem,
    QGraphicsScene,
    QGraphicsView,
    QStyleOptionGraphicsItem,
    QWidget,
)

from project.schema import WatchFaceLayer

COMPONENT_MIME = "application/x-rwfs-component"
Geometry = tuple[int, int, int, int]

_ACCENT = QColor("#22D3EE")


class LayerItem(QGraphicsRectItem):
    """Transparent, selectable and movable proxy for one watch face layer."""

    HANDLE_SIZE = 10.0

    def __init__(self, layer: WatchFaceLayer, view: CanvasView) -> None:
        super().__init__(0.0, 0.0, float(layer.width), float(layer.height))
        self._ready = False
        self._view = view
        self.layer_id = layer.id
        self.locked = layer.locked
        self._hover = False
        self._resizing = False
        self._press_scene = QPointF()
        self._press_size = (float(layer.width), float(layer.height))

        flags = (
            QGraphicsItem.GraphicsItemFlag.ItemIsSelectable
            | QGraphicsItem.GraphicsItemFlag.ItemSendsGeometryChanges
        )
        if not layer.locked:
            flags |= QGraphicsItem.GraphicsItemFlag.ItemIsMovable
        self.setFlags(flags)
        self.setAcceptHoverEvents(True)
        self.setPen(QPen(Qt.PenStyle.NoPen))
        self.setBrush(QBrush(Qt.BrushStyle.NoBrush))
        self.setPos(layer.x, layer.y)
        self.setTransformOriginPoint(layer.width / 2, layer.height / 2)
        self.setRotation(layer.rotation_deg)
        self.setZValue(layer.z_index)
        self.setToolTip(f"{layer.name} ({layer.type.value})")
        self._ready = True

    def geometry(self) -> Geometry:
        rect = self.rect()
        return (
            round(self.pos().x()),
            round(self.pos().y()),
            max(1, round(rect.width())),
            max(1, round(rect.height())),
        )

    def _handle_rect(self) -> QRectF:
        rect = self.rect()
        size = self.HANDLE_SIZE
        return QRectF(rect.right() - size, rect.bottom() - size, size, size)

    def paint(
        self,
        painter: QPainter,
        option: QStyleOptionGraphicsItem,
        widget: QWidget | None = None,
    ) -> None:
        rect = self.rect()
        if self.isSelected():
            pen = QPen(_ACCENT)
            pen.setCosmetic(True)
            pen.setStyle(Qt.PenStyle.DashLine)
            painter.setPen(pen)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRect(rect)
            if not self.locked:
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(QBrush(_ACCENT))
                painter.drawRect(self._handle_rect())
        elif self._hover:
            pen = QPen(QColor(161, 161, 170, 180))
            pen.setCosmetic(True)
            pen.setStyle(Qt.PenStyle.DotLine)
            painter.setPen(pen)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRect(rect)

    def hoverEnterEvent(self, event) -> None:  # noqa: ANN001
        self._hover = True
        self.update()
        super().hoverEnterEvent(event)

    def hoverLeaveEvent(self, event) -> None:  # noqa: ANN001
        self._hover = False
        self.unsetCursor()
        self.update()
        super().hoverLeaveEvent(event)

    def hoverMoveEvent(self, event) -> None:  # noqa: ANN001
        if self.locked:
            self.unsetCursor()
        elif self.isSelected() and self._handle_rect().contains(event.pos()):
            self.setCursor(Qt.CursorShape.SizeFDiagCursor)
        else:
            self.setCursor(Qt.CursorShape.SizeAllCursor)
        super().hoverMoveEvent(event)

    def mousePressEvent(self, event) -> None:  # noqa: ANN001
        if (
            event.button() == Qt.MouseButton.LeftButton
            and self.isSelected()
            and not self.locked
            and self._handle_rect().contains(event.pos())
        ):
            self._resizing = True
            self._press_scene = event.scenePos()
            rect = self.rect()
            self._press_size = (rect.width(), rect.height())
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:  # noqa: ANN001
        if self._resizing:
            delta = event.scenePos() - self._press_scene
            width = max(4.0, self._view.snap_value(self._press_size[0] + delta.x()))
            height = max(4.0, self._view.snap_value(self._press_size[1] + delta.y()))
            self.prepareGeometryChange()
            self.setRect(0.0, 0.0, width, height)
            self.setTransformOriginPoint(width / 2, height / 2)
            self._view.emit_preview()
            event.accept()
            return
        super().mouseMoveEvent(event)
        self._view.emit_preview()

    def mouseReleaseEvent(self, event) -> None:  # noqa: ANN001
        if self._resizing:
            self._resizing = False
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def itemChange(self, change, value):  # noqa: ANN001, ANN201
        if (
            self._ready
            and change == QGraphicsItem.GraphicsItemChange.ItemPositionChange
            and self._view.snap_enabled
        ):
            point = QPointF(value)
            return QPointF(self._view.snap_value(point.x()), self._view.snap_value(point.y()))
        return super().itemChange(change, value)


class CanvasView(QGraphicsView):
    """Zoomable canvas with grid, safe-area overlay, drag & drop and selection."""

    selectionChangedIds = Signal(list)
    geometriesCommitted = Signal(list)
    geometriesPreview = Signal(list)
    componentDropped = Signal(str, int, int)
    cursorMoved = Signal(int, int)
    zoomChanged = Signal(float)
    nudgeRequested = Signal(int, int)
    deleteRequested = Signal()

    MIN_ZOOM = 0.25
    MAX_ZOOM = 8.0

    def __init__(self, canvas_w: int = 410, canvas_h: int = 502, parent: QWidget | None = None):
        super().__init__(parent)
        self._scene = QGraphicsScene(self)
        self.setScene(self._scene)
        self.canvas_w = canvas_w
        self.canvas_h = canvas_h
        self.show_grid = False
        self.grid_size = 10
        self.show_safe_area = True
        self.safe_margin = 16
        self.snap_enabled = False
        self._zoom = 1.0
        self._items: dict[str, LayerItem] = {}
        self._model_geom: dict[str, Geometry] = {}
        self._syncing = False

        self._bg = QGraphicsPixmapItem()
        self._bg.setZValue(-1_000_000)
        self._scene.addItem(self._bg)

        self.setAcceptDrops(True)
        self.viewport().setAcceptDrops(True)
        self.setRenderHints(
            QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform
        )
        self.setDragMode(QGraphicsView.DragMode.RubberBandDrag)
        self.setMouseTracking(True)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.setBackgroundBrush(QColor("#141417"))
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self._scene.selectionChanged.connect(self._on_scene_selection)
        self._update_scene_rect()

    # ------------------------------------------------------------------ setup
    def _update_scene_rect(self) -> None:
        margin = 60
        self._scene.setSceneRect(
            QRectF(-margin, -margin, self.canvas_w + 2 * margin, self.canvas_h + 2 * margin)
        )

    def set_canvas_size(self, width: int, height: int, safe_margin: int) -> None:
        self.canvas_w, self.canvas_h, self.safe_margin = width, height, safe_margin
        self._update_scene_rect()
        self.viewport().update()

    def set_preview_image(self, image: QImage) -> None:
        self._bg.setPixmap(QPixmap.fromImage(image))

    def snap_value(self, value: float) -> float:
        if not self.snap_enabled or self.grid_size <= 0:
            return value
        return round(value / self.grid_size) * self.grid_size

    # ------------------------------------------------------------------ layers
    @property
    def items_by_id(self) -> dict[str, LayerItem]:
        return dict(self._items)

    def set_layers(self, layers: list[WatchFaceLayer], selected_ids: list[str]) -> None:
        self._syncing = True
        try:
            for item in self._items.values():
                self._scene.removeItem(item)
            self._items.clear()
            self._model_geom.clear()
            for layer in layers:
                item = LayerItem(layer, self)
                item.setVisible(layer.visible)
                self._scene.addItem(item)
                self._items[layer.id] = item
                self._model_geom[layer.id] = (layer.x, layer.y, layer.width, layer.height)
                if layer.id in selected_ids:
                    item.setSelected(True)
        finally:
            self._syncing = False

    def select_ids(self, ids: list[str]) -> None:
        self._syncing = True
        try:
            self._scene.clearSelection()
            for layer_id in ids:
                item = self._items.get(layer_id)
                if item is not None:
                    item.setSelected(True)
        finally:
            self._syncing = False

    def selected_ids(self) -> list[str]:
        return [
            item.layer_id
            for item in self._scene.selectedItems()
            if isinstance(item, LayerItem)
        ]

    def _on_scene_selection(self) -> None:
        if not self._syncing:
            self.selectionChangedIds.emit(self.selected_ids())

    def _pending_changes(self) -> list[tuple[str, int, int, int, int]]:
        changes: list[tuple[str, int, int, int, int]] = []
        for layer_id, item in self._items.items():
            geom = item.geometry()
            if geom != self._model_geom.get(layer_id):
                changes.append((layer_id, *geom))
        return changes

    def emit_preview(self) -> None:
        changes = self._pending_changes()
        if changes:
            self.geometriesPreview.emit(changes)

    def commit_changes(self) -> None:
        changes = self._pending_changes()
        if changes:
            self.geometriesCommitted.emit(changes)

    # ------------------------------------------------------------------ zoom
    @property
    def zoom(self) -> float:
        return self._zoom

    def set_zoom(self, zoom: float) -> None:
        zoom = max(self.MIN_ZOOM, min(self.MAX_ZOOM, zoom))
        self.resetTransform()
        self.scale(zoom, zoom)
        self._zoom = zoom
        self.zoomChanged.emit(zoom)

    def zoom_in(self) -> None:
        self.set_zoom(self._zoom * 1.25)

    def zoom_out(self) -> None:
        self.set_zoom(self._zoom / 1.25)

    def fit_to_window(self) -> None:
        self.fitInView(
            QRectF(-20, -20, self.canvas_w + 40, self.canvas_h + 40),
            Qt.AspectRatioMode.KeepAspectRatio,
        )
        self._zoom = self.transform().m11()
        self.zoomChanged.emit(self._zoom)

    # ------------------------------------------------------------------ events
    def wheelEvent(self, event) -> None:  # noqa: ANN001
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            factor = 1.15 if event.angleDelta().y() > 0 else 1 / 1.15
            self.set_zoom(self._zoom * factor)
            event.accept()
            return
        super().wheelEvent(event)

    def mouseMoveEvent(self, event) -> None:  # noqa: ANN001
        point = self.mapToScene(event.position().toPoint())
        self.cursorMoved.emit(int(point.x()), int(point.y()))
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:  # noqa: ANN001
        super().mouseReleaseEvent(event)
        self.commit_changes()

    def keyPressEvent(self, event) -> None:  # noqa: ANN001
        step = 10 if event.modifiers() & Qt.KeyboardModifier.ShiftModifier else 1
        moves = {
            Qt.Key.Key_Left: (-step, 0),
            Qt.Key.Key_Right: (step, 0),
            Qt.Key.Key_Up: (0, -step),
            Qt.Key.Key_Down: (0, step),
        }
        key = Qt.Key(event.key())
        if key in moves and self.selected_ids():
            self.nudgeRequested.emit(*moves[key])
            event.accept()
            return
        if key in (Qt.Key.Key_Delete, Qt.Key.Key_Backspace) and self.selected_ids():
            self.deleteRequested.emit()
            event.accept()
            return
        super().keyPressEvent(event)

    def dragEnterEvent(self, event) -> None:  # noqa: ANN001
        if event.mimeData().hasFormat(COMPONENT_MIME):
            event.acceptProposedAction()
            return
        super().dragEnterEvent(event)

    def dragMoveEvent(self, event) -> None:  # noqa: ANN001
        if event.mimeData().hasFormat(COMPONENT_MIME):
            event.acceptProposedAction()
            return
        super().dragMoveEvent(event)

    def dropEvent(self, event) -> None:  # noqa: ANN001
        if event.mimeData().hasFormat(COMPONENT_MIME):
            layer_type = bytes(event.mimeData().data(COMPONENT_MIME)).decode("utf-8")
            point = self.mapToScene(event.position().toPoint())
            self.componentDropped.emit(layer_type, int(point.x()), int(point.y()))
            event.acceptProposedAction()
            return
        super().dropEvent(event)

    def drawForeground(self, painter: QPainter, rect: QRectF) -> None:
        w, h = self.canvas_w, self.canvas_h
        if self.show_grid and self.grid_size > 0:
            pen = QPen(QColor(255, 255, 255, 26))
            pen.setCosmetic(True)
            painter.setPen(pen)
            for x in range(0, w + 1, self.grid_size):
                painter.drawLine(QPointF(x, 0), QPointF(x, h))
            for y in range(0, h + 1, self.grid_size):
                painter.drawLine(QPointF(0, y), QPointF(w, y))
        if self.show_safe_area and self.safe_margin > 0:
            pen = QPen(QColor(250, 204, 21, 150))
            pen.setCosmetic(True)
            pen.setStyle(Qt.PenStyle.DashLine)
            painter.setPen(pen)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            m = self.safe_margin
            painter.drawRect(QRectF(m, m, w - 2 * m, h - 2 * m))
        border = QPen(QColor("#52525B"))
        border.setCosmetic(True)
        painter.setPen(border)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRect(QRectF(0, 0, w, h))
