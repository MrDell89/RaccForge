"""
Widget hierarchy tree panel — shows parent/child relationships.
"""
from __future__ import annotations
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTreeWidget, QTreeWidgetItem,
    QLabel, QPushButton,
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QColor

from raccforge.models.ui_model import WidgetNode, PageModel
from raccforge.core.event_bus import bus
from raccforge.core.registry import registry


class HierarchyTree(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._suppressing = False
        self._setup_ui()

        bus.widget_added.connect(lambda _: self._rebuild())
        bus.widget_removed.connect(lambda _: self._rebuild())
        bus.project_opened.connect(self._on_project_opened)
        bus.widget_selected.connect(self._on_widget_selected)

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(4)

        title = QLabel("Hierarchy")
        title.setFont(QFont("Arial", 10, QFont.Weight.Bold))
        layout.addWidget(title)

        self._tree = QTreeWidget()
        self._tree.setHeaderHidden(True)
        self._tree.setStyleSheet("""
            QTreeWidget { border: none; background: #252526; color: #CCCCCC; }
            QTreeWidget::item { padding: 2px; }
            QTreeWidget::item:hover { background: #2A2D2E; }
            QTreeWidget::item:selected { background: #094771; }
        """)
        self._tree.itemClicked.connect(self._on_item_clicked)
        # Drag & drop reordering (changes z-order / reparents into containers)
        self._tree.setDragEnabled(True)
        self._tree.setAcceptDrops(True)
        self._tree.setDragDropMode(QTreeWidget.DragDropMode.InternalMove)
        self._tree.setSelectionMode(QTreeWidget.SelectionMode.SingleSelection)
        # Intercept drops to sync the model afterwards
        self._tree.dropEvent = self._tree_drop_event
        layout.addWidget(self._tree)

        # Layer controls — reorder z-order
        layer_row = QHBoxLayout()
        layer_lbl = QLabel("Capa:")
        layer_lbl.setStyleSheet("color:#888;")
        up = QPushButton("▲ Subir")
        up.setToolTip("Mostrar este widget por encima de los demás")
        up.clicked.connect(lambda: self._move_layer(+1))
        down = QPushButton("▼ Bajar")
        down.setToolTip("Enviar este widget detrás de los demás")
        down.clicked.connect(lambda: self._move_layer(-1))
        front = QPushButton("Al frente")
        front.clicked.connect(self._bring_to_front)
        back = QPushButton("Al fondo")
        back.clicked.connect(self._send_to_back)
        for w in (layer_lbl, up, down, front, back):
            layer_row.addWidget(w)
        layout.addLayout(layer_row)

        self._page: PageModel | None = None
        self._node_items: dict[str, QTreeWidgetItem] = {}
        self._selected_node: WidgetNode | None = None

    def load_page(self, page: PageModel):
        self._page = page
        self._rebuild()

    def _rebuild(self):
        if not self._page:
            return
        self._tree.clear()
        self._node_items.clear()
        self._build_node(self._page.root, None)
        self._tree.expandAll()

    def _build_node(self, node: WidgetNode, parent_item: QTreeWidgetItem | None):
        label = f"{node.widget_type}  ({node.name})"
        if parent_item is None:
            item = QTreeWidgetItem(self._tree, [label])
        else:
            item = QTreeWidgetItem(parent_item, [label])

        item.setData(0, Qt.ItemDataRole.UserRole, node.node_id)

        # Only the Window root and container widgets accept children on drop
        flags = item.flags() | Qt.ItemFlag.ItemIsDragEnabled
        if node.widget_type == "Window" or self._is_container(node):
            flags |= Qt.ItemFlag.ItemIsDropEnabled
        else:
            flags &= ~Qt.ItemFlag.ItemIsDropEnabled
        if node.widget_type == "Window":
            flags &= ~Qt.ItemFlag.ItemIsDragEnabled   # cannot drag the root
            item.setForeground(0, QColor("#CE9178"))
        item.setFlags(flags)

        self._node_items[node.node_id] = item

        for child in node.children:
            self._build_node(child, item)

    def _is_container(self, node: WidgetNode) -> bool:
        defn = registry.get_widget_def(node.widget_type)
        return bool(defn and defn.can_have_children)

    # ------------------------------------------------------------------ drag&drop

    def _tree_drop_event(self, event):
        # Let Qt perform the visual move, then rebuild the model to match.
        QTreeWidget.dropEvent(self._tree, event)
        self._sync_model_from_tree()

    def _sync_model_from_tree(self):
        if not self._page:
            return
        # Map id -> existing node so we can re-link by tree order
        id_to_node = {n.node_id: n for n in self._page.root.flat_list()}

        def rebuild(tree_item, node):
            new_children = []
            for i in range(tree_item.childCount()):
                child_item = tree_item.child(i)
                cid = child_item.data(0, Qt.ItemDataRole.UserRole)
                child_node = id_to_node.get(cid)
                if child_node is None:
                    continue
                child_node.parent_id = node.node_id
                new_children.append(child_node)
                rebuild(child_item, child_node)
            node.children = new_children

        root_item = self._tree.topLevelItem(0)
        if root_item:
            rebuild(root_item, self._page.root)
        # Reflect new order/parenting on the canvas
        bus.layers_reordered.emit()
        bus.status_message.emit("Jerarquía/capas actualizadas (drag & drop)", 1800)

    def _on_item_clicked(self, item: QTreeWidgetItem, column: int):
        node_id = item.data(0, Qt.ItemDataRole.UserRole)
        if not self._page or not node_id:
            return
        node = self._page.root.find(node_id)
        if node:
            self._suppressing = True
            bus.widget_selected.emit(node)
            self._suppressing = False

    def _on_widget_selected(self, node: WidgetNode | None):
        self._selected_node = node
        if self._suppressing or not node:
            return
        item = self._node_items.get(node.node_id)
        if item:
            self._tree.setCurrentItem(item)

    # ------------------------------------------------------------------ layers

    def _move_layer(self, delta: int):
        node = self._selected_node
        if not node or not self._page:
            return
        parent = self._page.root.find_parent(node.node_id)
        if not parent:
            return
        # delta +1 = bring forward (later in list); UI "Subir" should be forward
        if parent.move_child(node.node_id, delta):
            self._apply_layers()

    def _bring_to_front(self):
        node = self._selected_node
        if not node or not self._page:
            return
        parent = self._page.root.find_parent(node.node_id)
        if parent and node in parent.children:
            parent.children.remove(node)
            parent.children.append(node)
            self._apply_layers()

    def _send_to_back(self):
        node = self._selected_node
        if not node or not self._page:
            return
        parent = self._page.root.find_parent(node.node_id)
        if parent and node in parent.children:
            parent.children.remove(node)
            parent.children.insert(0, node)
            self._apply_layers()

    def _apply_layers(self):
        """Reload canvas to reflect the new stacking order and refresh the tree."""
        bus.layers_reordered.emit()
        self._rebuild()
        bus.status_message.emit("Orden de capas actualizado", 1500)
        if self._selected_node:
            item = self._node_items.get(self._selected_node.node_id)
            if item:
                self._tree.setCurrentItem(item)

    def _on_project_opened(self, project):
        page = project.active_page
        self.load_page(page)
