"""
Widget hierarchy tree panel — shows parent/child relationships.
"""
from __future__ import annotations
from PySide6.QtWidgets import QWidget, QVBoxLayout, QTreeWidget, QTreeWidgetItem, QLabel
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QColor

from raccforge.models.ui_model import WidgetNode, PageModel
from raccforge.core.event_bus import bus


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
        layout.addWidget(self._tree)

        self._page: PageModel | None = None
        self._node_items: dict[str, QTreeWidgetItem] = {}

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
        if node.widget_type == "Window":
            item.setForeground(0, QColor("#CE9178"))
        self._node_items[node.node_id] = item

        for child in node.children:
            self._build_node(child, item)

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
        if self._suppressing or not node:
            return
        item = self._node_items.get(node.node_id)
        if item:
            self._tree.setCurrentItem(item)

    def _on_project_opened(self, project):
        page = project.active_page
        self.load_page(page)
