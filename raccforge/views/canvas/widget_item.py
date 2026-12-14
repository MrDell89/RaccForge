"""
QGraphicsItem representing a single widget on the canvas.
"""
from __future__ import annotations
from PySide6.QtWidgets import (
    QGraphicsItem, QGraphicsRectItem, QStyleOptionGraphicsItem, QWidget,
)
from PySide6.QtCore import Qt, QRectF, QPointF
from PySide6.QtGui import (
    QPainter, QPen, QBrush, QColor, QFont, QPainterPath,
)
from raccforge.models.ui_model import WidgetNode
from raccforge.core.event_bus import bus


HANDLE_SIZE = 8
MIN_SIZE = 16


class WidgetItem(QGraphicsItem):
    """Visual representation of a WidgetNode on the canvas."""

    # Widget type → display color
    _TYPE_COLORS: dict[str, str] = {
        "Button":      "#1B6EC2",
        "Label":       "#555555",
        "LineEdit":    "#FFFFFF",
        "TextEdit":    "#FFFFFF",
        "Frame":       "#E8E8E8",
        "ComboBox":    "#FFFFFF",
        "CheckBox":    "#EFEFEF",
        "RadioButton": "#EFEFEF",
        "Slider":      "#D0D0D0",
        "ProgressBar": "#1B6EC2",
        "GroupBox":    "#F5F5F5",
        "ListWidget":  "#FFFFFF",
        "TreeView":    "#FFFFFF",
        "TableView":   "#FFFFFF",
        "TabWidget":   "#E8E8E8",
        "ScrollArea":  "#F8F8F8",
        "Separator":   "#CCCCCC",
        "MenuBar":     "#2C2C2C",
        "ToolBar":     "#3C3C3C",
        "StatusBar":   "#F0F0F0",
        "Switch":      "#1B6EC2",
        "Calendar":    "#FFFFFF",
        "SpinBox":     "#FFFFFF",
        "ImageLabel":  "#CCCCCC",
    }

    def __init__(self, node: WidgetNode):
        super().__init__()
        self.node = node
        self._selected = False
        self._hovered = False
        self._resize_handle: int | None = None   # 0-7 = handle index, None = body
        self._drag_start: QPointF | None = None
        self._orig_pos: tuple | None = None
        self._orig_size: tuple | None = None

        self.setFlags(
            QGraphicsItem.GraphicsItemFlag.ItemIsMovable |
            QGraphicsItem.GraphicsItemFlag.ItemIsSelectable |
            QGraphicsItem.GraphicsItemFlag.ItemSendsGeometryChanges |
            QGraphicsItem.GraphicsItemFlag.ItemIsFocusable,
        )
        self.setAcceptHoverEvents(True)
        self.setPos(node.x, node.y)
        self.setZValue(1)

    # ------------------------------------------------------------------ geometry

    def boundingRect(self) -> QRectF:
        # Expand by the handle size so the selection handles / hover border that
        # are painted OUTSIDE the body are included in the repaint region.
        # Otherwise Qt leaves paint trails (pieces of the previous frame / the
        # canvas background image) around moved widgets.
        m = HANDLE_SIZE
        return QRectF(-m, -m, self.node.width + 2 * m, self.node.height + 2 * m)

    def shape(self):
        # Keep hit-testing limited to the actual widget body (not the margin)
        from PySide6.QtGui import QPainterPath
        path = QPainterPath()
        path.addRect(QRectF(0, 0, self.node.width, self.node.height))
        return path

    def _handle_rects(self) -> list[QRectF]:
        w, h = self.node.width, self.node.height
        s = HANDLE_SIZE
        hs = s / 2
        return [
            QRectF(-hs, -hs, s, s),              # 0 TL
            QRectF(w/2 - hs, -hs, s, s),         # 1 TC
            QRectF(w - hs, -hs, s, s),            # 2 TR
            QRectF(w - hs, h/2 - hs, s, s),      # 3 MR
            QRectF(w - hs, h - hs, s, s),         # 4 BR
            QRectF(w/2 - hs, h - hs, s, s),      # 5 BC
            QRectF(-hs, h - hs, s, s),            # 6 BL
            QRectF(-hs, h/2 - hs, s, s),         # 7 ML
        ]

    # ------------------------------------------------------------------ painting

    def paint(self, painter: QPainter, option: QStyleOptionGraphicsItem, widget: QWidget | None = None):
        w, h = self.node.width, self.node.height
        rect = QRectF(0, 0, w, h)
        radius = self.node.properties.get("corner_radius", 4)

        # Each widget paints ONLY inside its own body so nothing bleeds onto the
        # canvas / other widgets (keeps them visually independent).
        painter.save()
        body_path = QPainterPath()
        body_path.addRoundedRect(rect, radius, radius)
        painter.setClipPath(body_path)

        # Background — always opaque so the canvas background image never shows
        # through the widget.
        bg = self.node.properties.get("bg_color",
             self._TYPE_COLORS.get(self.node.widget_type, "#D8D8D8"))
        painter.fillRect(rect, QColor(bg))

        # Image content (ImageLabel / Avatar) clipped to the body
        if self.node.widget_type in ("ImageLabel", "Avatar"):
            self._draw_image(painter, rect)

        # Type label + text/placeholder
        self._draw_type_label(painter, rect)
        text = self.node.properties.get("text", "")
        if text:
            self._draw_text(painter, rect, str(text))
        elif self.node.widget_type == "LineEdit":
            ph = self.node.properties.get("placeholder", "")
            if ph:
                painter.setPen(QPen(QColor("#AAAAAA")))
                self._draw_text(painter, rect, str(ph))
        painter.restore()

        # Border (drawn after, on top, still within the expanded boundingRect)
        border_color = "#1B6EC2" if self._selected else ("#555555" if self._hovered else "#AAAAAA")
        border_width = 2 if (self._selected or self._hovered) else 1
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(QColor(border_color), border_width))
        painter.drawRoundedRect(rect, radius, radius)

        # Selection handles
        if self._selected:
            painter.setPen(QPen(QColor("#1B6EC2"), 1))
            painter.setBrush(QBrush(QColor("#FFFFFF")))
            for hr in self._handle_rects():
                painter.drawRect(hr)

    def _draw_image(self, painter: QPainter, rect: QRectF):
        key = self.node.properties.get("image_path", "")
        if not key:
            return
        from raccforge.utils.asset_manager import AssetManager
        from PySide6.QtGui import QPixmap
        path = AssetManager.resolve(key)
        if not path:
            return
        pix = QPixmap(str(path))
        if pix.isNull():
            return
        scaled = pix.scaled(int(rect.width()), int(rect.height()),
                            Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                            Qt.TransformationMode.SmoothTransformation)
        painter.drawPixmap(rect.toRect(), scaled)

    def _draw_type_label(self, painter: QPainter, rect: QRectF):
        if rect.height() < 30:
            return
        font = QFont("Arial", 7)
        painter.setFont(font)
        painter.setPen(QPen(QColor("#888888")))
        tag_rect = QRectF(rect.x() + 2, rect.y() + 2, rect.width() - 4, 12)
        painter.drawText(tag_rect, Qt.AlignmentFlag.AlignLeft, self.node.widget_type)

    def _draw_text(self, painter: QPainter, rect: QRectF, text: str):
        font_size = self.node.properties.get("font_size", 11)
        bold = self.node.properties.get("font_bold", False)
        fg = self.node.properties.get("fg_color",
             "#FFFFFF" if self.node.widget_type == "Button" else "#222222")
        font = QFont("Arial", int(font_size))
        font.setBold(bool(bold))
        painter.setFont(font)
        painter.setPen(QPen(QColor(fg)))
        text_rect = QRectF(4, 16, rect.width() - 8, rect.height() - 20)
        painter.drawText(text_rect, Qt.AlignmentFlag.AlignCenter, text)

    # ------------------------------------------------------------------ events

    def hoverMoveEvent(self, event):
        self._hovered = True
        pos = event.pos()
        cursor = Qt.CursorShape.SizeAllCursor
        for i, hr in enumerate(self._handle_rects()):
            if hr.contains(pos):
                cursors = [
                    Qt.CursorShape.SizeFDiagCursor,
                    Qt.CursorShape.SizeVerCursor,
                    Qt.CursorShape.SizeBDiagCursor,
                    Qt.CursorShape.SizeHorCursor,
                    Qt.CursorShape.SizeFDiagCursor,
                    Qt.CursorShape.SizeVerCursor,
                    Qt.CursorShape.SizeBDiagCursor,
                    Qt.CursorShape.SizeHorCursor,
                ]
                cursor = cursors[i]
                break
        self.setCursor(cursor)
        self.update()
        super().hoverMoveEvent(event)

    def hoverLeaveEvent(self, event):
        self._hovered = False
        self.setCursor(Qt.CursorShape.ArrowCursor)
        self.update()
        super().hoverLeaveEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            pos = event.pos()
            self._resize_handle = None
            for i, hr in enumerate(self._handle_rects()):
                if hr.contains(pos):
                    self._resize_handle = i
                    self._drag_start = event.scenePos()
                    self._orig_size = (self.node.width, self.node.height)
                    self._orig_pos = (self.node.x, self.node.y)
                    event.accept()
                    return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._resize_handle is not None and self._drag_start is not None:
            delta = event.scenePos() - self._drag_start
            self._apply_resize(self._resize_handle, delta)
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if self._resize_handle is not None:
            bus.widget_resized.emit(self.node.node_id, self.node.width, self.node.height)
            self._resize_handle = None
            self._drag_start = None
        else:
            # Emit final position after move
            pos = self.pos()
            self.node.x, self.node.y = pos.x(), pos.y()
            bus.widget_moved.emit(self.node.node_id, self.node.x, self.node.y)
        super().mouseReleaseEvent(event)

    def itemChange(self, change, value):
        if change == QGraphicsItem.GraphicsItemChange.ItemPositionChange:
            # Snap to grid if scene has it
            scene = self.scene()
            if scene and hasattr(scene, "grid"):
                x, y = scene.grid.snap_point(value.x(), value.y())
                return QPointF(x, y)
        if change == QGraphicsItem.GraphicsItemChange.ItemSelectedChange:
            self._selected = bool(value)
            if bool(value):
                bus.widget_selected.emit(self.node)
            self.update()
        return super().itemChange(change, value)

    def _apply_resize(self, handle: int, delta: QPointF):
        ow, oh = self._orig_size
        ox, oy = self._orig_pos
        dx, dy = delta.x(), delta.y()

        new_x, new_y = ox, oy
        new_w, new_h = ow, oh

        if handle in (2, 3, 4):   # right side
            new_w = max(MIN_SIZE, ow + dx)
        if handle in (0, 6, 7):   # left side
            new_x = ox + dx
            new_w = max(MIN_SIZE, ow - dx)
        if handle in (4, 5, 6):   # bottom
            new_h = max(MIN_SIZE, oh + dy)
        if handle in (0, 1, 2):   # top
            new_y = oy + dy
            new_h = max(MIN_SIZE, oh - dy)

        self.node.x, self.node.y = new_x, new_y
        self.node.width, self.node.height = new_w, new_h
        self.setPos(new_x, new_y)
        self.prepareGeometryChange()
        self.update()
