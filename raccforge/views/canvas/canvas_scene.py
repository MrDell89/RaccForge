"""
QGraphicsScene — manages the widget item tree and grid rendering.
"""
from __future__ import annotations
from PySide6.QtWidgets import QGraphicsScene, QGraphicsRectItem
from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QPainter, QPen, QColor, QBrush

from raccforge.models.ui_model import WidgetNode, PageModel
from raccforge.views.canvas.widget_item import WidgetItem
from raccforge.utils.grid import GridSystem
from raccforge.core.event_bus import bus


class CanvasScene(QGraphicsScene):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.grid = GridSystem(grid_size=8)
        self._page: PageModel | None = None
        self._items: dict[str, WidgetItem] = {}   # node_id -> WidgetItem
        self._page_rect: QGraphicsRectItem | None = None

        # Subscribe to model events
        bus.widget_added.connect(self._on_widget_added)
        bus.widget_removed.connect(self._on_widget_removed)
        bus.widget_moved.connect(self._on_widget_moved)
        bus.widget_property_changed.connect(self._on_property_changed)
        bus.layers_reordered.connect(self._reload_current)
        self._z_counter = 1

    # ------------------------------------------------------------------ page

    def load_page(self, page: PageModel):
        self.clear()
        self._items.clear()
        self._page = page

        # Page boundary rect
        self._page_rect = QGraphicsRectItem(0, 0, page.width, page.height)
        self._page_rect.setBrush(QBrush(QColor(page.background_color)))
        self._page_rect.setPen(QPen(QColor("#333333"), 1))
        self._page_rect.setZValue(0)
        self.addItem(self._page_rect)
        self.setSceneRect(-50, -50, page.width + 100, page.height + 100)

        # Load all widgets from tree
        self._load_node(page.root)

    def _reload_current(self):
        if self._page:
            self.load_page(self._page)

    def _load_node(self, node: WidgetNode):
        if node.widget_type == "Window":
            self._z_counter = 1
            for child in node.children:
                self._load_node(child)
            return
        item = WidgetItem(node)
        # Stacking order follows the children list order (later = on top)
        item.setZValue(self._z_counter)
        self._z_counter += 1
        self.addItem(item)
        self._items[node.node_id] = item
        for child in node.children:
            self._load_node(child)

    # ------------------------------------------------------------------ event handlers

    def _on_widget_added(self, node: WidgetNode):
        if node.node_id not in self._items:
            item = WidgetItem(node)
            self.addItem(item)
            self._items[node.node_id] = item

    def _on_widget_removed(self, node_id: str):
        item = self._items.pop(node_id, None)
        if item:
            self.removeItem(item)

    def _on_widget_moved(self, node_id: str, x: float, y: float):
        item = self._items.get(node_id)
        if item:
            item.setPos(x, y)

    def _on_property_changed(self, node_id: str, prop: str, value):
        item = self._items.get(node_id)
        if item:
            item.update()

    # ------------------------------------------------------------------ grid rendering

    def drawBackground(self, painter: QPainter, rect: QRectF):
        super().drawBackground(painter, rect)
        if not self.grid.grid_visible:
            return

        grid = self.grid.grid_size
        pen_light = QPen(QColor("#3A3A3A"), 0.5, Qt.PenStyle.SolidLine)
        pen_dark = QPen(QColor("#505050"), 0.5, Qt.PenStyle.SolidLine)

        left = int(rect.left()) - int(rect.left()) % grid
        top = int(rect.top()) - int(rect.top()) % grid

        x = left
        while x <= rect.right():
            if x % (grid * 8) == 0:
                painter.setPen(pen_dark)
            else:
                painter.setPen(pen_light)
            painter.drawLine(int(x), int(rect.top()), int(x), int(rect.bottom()))
            x += grid

        y = top
        while y <= rect.bottom():
            if y % (grid * 8) == 0:
                painter.setPen(pen_dark)
            else:
                painter.setPen(pen_light)
            painter.drawLine(int(rect.left()), int(y), int(rect.right()), int(y))
            y += grid

    # ------------------------------------------------------------------ helpers

    def get_item(self, node_id: str) -> WidgetItem | None:
        return self._items.get(node_id)

    def selected_nodes(self) -> list[WidgetNode]:
        return [item.node for item in self.selectedItems()
                if isinstance(item, WidgetItem)]
