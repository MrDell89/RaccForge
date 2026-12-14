"""
QGraphicsView — pan, zoom, and drop target for the canvas.
"""
from __future__ import annotations
from PySide6.QtWidgets import QGraphicsView, QMenu
from PySide6.QtCore import Qt, QPointF, QMimeData
from PySide6.QtGui import QPainter, QWheelEvent, QKeyEvent, QDragEnterEvent, QDropEvent

from raccforge.views.canvas.canvas_scene import CanvasScene
from raccforge.models.ui_model import WidgetNode
from raccforge.core.event_bus import bus
from raccforge.core.registry import registry


class CanvasView(QGraphicsView):
    def __init__(self, scene: CanvasScene, parent=None):
        super().__init__(scene, parent)
        self._scene = scene
        self._zoom = 1.0
        self._pan_start = None

        self.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        self.setDragMode(QGraphicsView.DragMode.RubberBandDrag)
        self.setViewportUpdateMode(QGraphicsView.ViewportUpdateMode.FullViewportUpdate)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setAcceptDrops(True)

        # Dark background (infinite canvas area outside the page)
        self.setBackgroundBrush(Qt.GlobalColor.darkGray)

    # ------------------------------------------------------------------ zoom/pan

    def wheelEvent(self, event: QWheelEvent):
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            factor = 1.15 if event.angleDelta().y() > 0 else 1 / 1.15
            self._zoom *= factor
            self._zoom = max(0.1, min(self._zoom, 10.0))
            self.setTransform(self.transform().scale(factor, factor))
            bus.canvas_zoom_changed.emit(self._zoom)
        else:
            super().wheelEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.MiddleButton:
            self._pan_start = event.position().toPoint()
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._pan_start is not None:
            delta = event.position().toPoint() - self._pan_start
            self._pan_start = event.position().toPoint()
            self.horizontalScrollBar().setValue(
                self.horizontalScrollBar().value() - delta.x()
            )
            self.verticalScrollBar().setValue(
                self.verticalScrollBar().value() - delta.y()
            )
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.MiddleButton:
            self._pan_start = None
            self.setCursor(Qt.CursorShape.ArrowCursor)
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def keyPressEvent(self, event: QKeyEvent):
        if event.key() == Qt.Key.Key_Delete or event.key() == Qt.Key.Key_Backspace:
            self._delete_selected()
        elif event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            if event.key() == Qt.Key.Key_0:
                self.reset_zoom()
            elif event.key() == Qt.Key.Key_Equal:
                self._zoom_in()
            elif event.key() == Qt.Key.Key_Minus:
                self._zoom_out()
        super().keyPressEvent(event)

    def _delete_selected(self):
        from raccforge.utils.history import RemoveWidgetCommand
        history = registry.history
        project = registry.project
        if not project or not history:
            return
        page = project.active_page
        for node in self._scene.selected_nodes():
            parent = page.root.find(node.parent_id) if node.parent_id else page.root
            if parent:
                cmd = RemoveWidgetCommand(page, node, parent)
                history.execute(cmd)

    # ------------------------------------------------------------------ context menu

    def contextMenuEvent(self, event):
        from raccforge.views.canvas.widget_item import WidgetItem
        from raccforge.utils.clipboard import clipboard

        scene_pos = self.mapToScene(event.pos())
        item = self.itemAt(event.pos())
        # climb to a WidgetItem if a child was hit
        while item is not None and not isinstance(item, WidgetItem):
            item = item.parentItem()

        menu = QMenu(self)

        if isinstance(item, WidgetItem):
            if not item.isSelected():
                self._scene.clearSelection()
                item.setSelected(True)
            node = item.node
            menu.addAction("Copiar\tCtrl+C", self.copy_selected)
            menu.addAction("Cortar\tCtrl+X", self.cut_selected)
            menu.addAction("Duplicar\tCtrl+D", self.duplicate_selected)
            menu.addAction("Eliminar\tSupr", self._delete_selected)
            menu.addSeparator()
            menu.addAction("Traer al frente", lambda n=node: self._restack(n, "front"))
            menu.addAction("Enviar al fondo", lambda n=node: self._restack(n, "back"))
            menu.addAction("Subir una capa", lambda n=node: self._restack(n, "up"))
            menu.addAction("Bajar una capa", lambda n=node: self._restack(n, "down"))
            menu.addSeparator()
            menu.addAction("⚡ Eventos y código…", lambda n=node: self._edit_events(n))
        else:
            paste_act = menu.addAction("Pegar\tCtrl+V", self.paste)
            paste_act.setEnabled(clipboard.has_content())
            menu.addAction("Seleccionar todo\tCtrl+A", self._select_all)
            menu.addSeparator()
            menu.addAction("📐 Tamaño del canvas…", lambda: bus.request_canvas_size.emit())
            menu.addAction("🎨 Color / fondo del canvas…", lambda: bus.request_canvas_color.emit())

        menu.addSeparator()
        menu.addAction("➕ Nueva página", self._new_page)
        menu.exec(event.globalPos())

    def _restack(self, node, where: str):
        project = registry.project
        if not project:
            return
        page = project.active_page
        parent = page.root.find_parent(node.node_id)
        if not parent:
            return
        if where == "front":
            parent.children.remove(node); parent.children.append(node)
        elif where == "back":
            parent.children.remove(node); parent.children.insert(0, node)
        elif where == "up":
            parent.move_child(node.node_id, +1)
        elif where == "down":
            parent.move_child(node.node_id, -1)
        bus.layers_reordered.emit()
        bus.status_message.emit("Capa actualizada", 1500)

    def _edit_events(self, node):
        from raccforge.views.dialogs.event_editor_dialog import EventEditorDialog
        EventEditorDialog(node, self).exec()

    def _select_all(self):
        for it in self._scene.items():
            it.setSelected(True)

    def _new_page(self):
        project = registry.project
        if not project:
            return
        page = project.add_page()
        project.active_page_index = len(project.pages) - 1
        bus.project_opened.emit(project)
        bus.canvas_page_changed.emit(project.active_page_index)
        bus.status_message.emit(f"Página '{page.name}' creada", 2000)

    # ------------------------------------------------------------------ copy/paste

    def copy_selected(self):
        from raccforge.utils.clipboard import clipboard
        nodes = self._scene.selected_nodes()
        if nodes:
            clipboard.copy(nodes)
            bus.status_message.emit(f"Copied {len(nodes)} widget(s)", 2000)

    def cut_selected(self):
        from raccforge.utils.clipboard import clipboard
        nodes = self._scene.selected_nodes()
        if nodes:
            clipboard.copy(nodes)
            self._delete_selected()
            bus.status_message.emit(f"Cut {len(nodes)} widget(s)", 2000)

    def paste(self):
        from raccforge.utils.clipboard import clipboard
        from raccforge.utils.history import AddWidgetCommand
        if not clipboard.has_content():
            return
        project = registry.project
        history = registry.history
        if not project or not history:
            return
        page = project.active_page
        new_nodes = clipboard.paste(offset=16.0)
        self._scene.clearSelection()
        for node in new_nodes:
            cmd = AddWidgetCommand(page, node, page.root)
            history.execute(cmd)
            item = self._scene.get_item(node.node_id)
            if item:
                item.setSelected(True)
        bus.status_message.emit(f"Pasted {len(new_nodes)} widget(s)", 2000)

    def duplicate_selected(self):
        """Copy + paste in one action."""
        from raccforge.utils.clipboard import clipboard
        nodes = self._scene.selected_nodes()
        if not nodes:
            return
        clipboard.copy(nodes)
        self.paste()

    def reset_zoom(self):
        self.resetTransform()
        self._zoom = 1.0
        bus.canvas_zoom_changed.emit(self._zoom)

    def _zoom_in(self):
        self.scale(1.2, 1.2)
        self._zoom *= 1.2
        bus.canvas_zoom_changed.emit(self._zoom)

    def _zoom_out(self):
        self.scale(1 / 1.2, 1 / 1.2)
        self._zoom /= 1.2
        bus.canvas_zoom_changed.emit(self._zoom)

    # ------------------------------------------------------------------ drag & drop

    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.mimeData().hasText():
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragMoveEvent(self, event):
        if event.mimeData().hasText():
            event.acceptProposedAction()

    def dropEvent(self, event: QDropEvent):
        widget_id = event.mimeData().text()
        scene_pos = self.mapToScene(event.position().toPoint())
        self._create_widget_at(widget_id, scene_pos)
        event.acceptProposedAction()

    def _create_widget_at(self, widget_id: str, pos: QPointF):
        from raccforge.utils.history import AddWidgetCommand
        catalog = registry.get_all_widgets()
        defn = catalog.get(widget_id)
        project = registry.project
        history = registry.history
        if not defn or not project or not history:
            return

        sx, sy = self._scene.grid.snap_point(pos.x(), pos.y())
        node = WidgetNode(
            widget_type=defn.widget_id,
            x=sx, y=sy,
            width=defn.default_width,
            height=defn.default_height,
        )
        # Set default properties
        for prop in defn.properties:
            if prop.default is not None:
                node.properties[prop.name] = prop.default

        page = project.active_page
        cmd = AddWidgetCommand(page, node, page.root)
        history.execute(cmd)
        bus.status_message.emit(f"Added {widget_id}", 2000)
