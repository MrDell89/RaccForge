"""
Widget palette panel — categorized drag-source list of available widgets.
"""
from __future__ import annotations
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QTreeWidget, QTreeWidgetItem,
    QLineEdit, QLabel, QFrame,
)
from PySide6.QtCore import Qt, QMimeData, QPoint
from PySide6.QtGui import QDrag, QFont, QColor, QPalette

from raccforge.core.registry import registry
from raccforge.core.event_bus import bus


class WidgetPalette(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()
        self._populate()
        bus.framework_changed.connect(lambda _: self._populate())
        bus.project_opened.connect(lambda _: self._populate())

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(4)

        title = QLabel("Widgets")
        title.setFont(QFont("Arial", 10, QFont.Weight.Bold))
        layout.addWidget(title)

        self._search = QLineEdit()
        self._search.setPlaceholderText("Search widgets...")
        self._search.textChanged.connect(self._filter)
        layout.addWidget(self._search)

        self._tree = QTreeWidget()
        self._tree.setHeaderHidden(True)
        self._tree.setDragDropMode(QTreeWidget.DragDropMode.DragOnly)
        self._tree.setStyleSheet("""
            QTreeWidget { border: none; background: #252526; color: #CCCCCC; }
            QTreeWidget::item { padding: 3px; }
            QTreeWidget::item:hover { background: #2A2D2E; }
            QTreeWidget::item:selected { background: #094771; }
        """)
        self._tree.itemPressed.connect(self._on_item_pressed)
        layout.addWidget(self._tree)

    def _populate(self):
        from raccforge.widgets.definitions.catalog import widgets_for_framework, description_es
        self._tree.clear()

        project = registry.project
        framework = project.target_framework if project else "mixed"
        defns = widgets_for_framework(framework)

        by_category: dict[str, list] = {}
        for defn in defns:
            by_category.setdefault(defn.category, []).append(defn)

        category_order = ["Layout", "Input", "Display", "Navigation", "Container"]
        for cat in category_order:
            if cat not in by_category:
                continue
            cat_item = QTreeWidgetItem(self._tree, [cat])
            cat_item.setFont(0, QFont("Arial", 9, QFont.Weight.Bold))
            cat_item.setForeground(0, QColor("#9CDCFE"))
            cat_item.setFlags(cat_item.flags() & ~Qt.ItemFlag.ItemIsSelectable)
            for defn in sorted(by_category[cat], key=lambda d: d.display_name):
                w_item = QTreeWidgetItem(cat_item, [defn.display_name])
                w_item.setData(0, Qt.ItemDataRole.UserRole, defn.widget_id)
                w_item.setToolTip(0, description_es(defn.widget_id, defn.description))
            cat_item.setExpanded(True)

    def _filter(self, text: str):
        text = text.lower()
        root = self._tree.invisibleRootItem()
        for i in range(root.childCount()):
            cat_item = root.child(i)
            visible_count = 0
            for j in range(cat_item.childCount()):
                w_item = cat_item.child(j)
                matches = text in w_item.text(0).lower()
                w_item.setHidden(not matches)
                if matches:
                    visible_count += 1
            cat_item.setHidden(visible_count == 0)

    def _on_item_pressed(self, item: QTreeWidgetItem, column: int):
        widget_id = item.data(0, Qt.ItemDataRole.UserRole)
        if not widget_id:
            return
        drag = QDrag(self._tree)
        mime = QMimeData()
        mime.setText(widget_id)
        drag.setMimeData(mime)
        drag.exec(Qt.DropAction.CopyAction)
