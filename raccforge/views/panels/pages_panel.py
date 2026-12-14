"""
Pages panel — multi-page management.
"""
from __future__ import annotations
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QListWidget, QListWidgetItem,
    QPushButton, QLabel, QInputDialog, QMenu,
)
from PySide6.QtCore import Qt, Signal, QPoint
from PySide6.QtGui import QFont

from raccforge.core.event_bus import bus
from raccforge.core.registry import registry


class PagesPanel(QWidget):
    page_selected = Signal(int)  # page index

    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()
        bus.project_opened.connect(self._on_project_opened)

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(4)

        title = QLabel("Pages")
        title.setFont(QFont("Arial", 10, QFont.Weight.Bold))
        layout.addWidget(title)

        self._list = QListWidget()
        self._list.setStyleSheet("""
            QListWidget { border: none; background: #252526; color: #CCCCCC; }
            QListWidget::item { padding: 4px; }
            QListWidget::item:selected { background: #094771; }
        """)
        self._list.currentRowChanged.connect(self._on_row_changed)
        self._list.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self._list.customContextMenuRequested.connect(self._show_context_menu)
        layout.addWidget(self._list)

        btn_row = QHBoxLayout()
        self._add_btn = QPushButton("+")
        self._add_btn.setFixedWidth(28)
        self._add_btn.setToolTip("Add page")
        self._add_btn.clicked.connect(self._add_page)
        self._del_btn = QPushButton("−")
        self._del_btn.setFixedWidth(28)
        self._del_btn.setToolTip("Delete page")
        self._del_btn.clicked.connect(self._delete_page)
        btn_row.addWidget(self._add_btn)
        btn_row.addWidget(self._del_btn)
        btn_row.addStretch()
        layout.addLayout(btn_row)

    def _on_project_opened(self, project):
        self._refresh(project)

    def _refresh(self, project=None):
        proj = project or registry.project
        if not proj:
            return
        self._list.clear()
        for page in proj.pages:
            self._list.addItem(QListWidgetItem(page.name))
        self._list.setCurrentRow(proj.active_page_index)

    def _on_row_changed(self, row: int):
        project = registry.project
        if not project or row < 0:
            return
        project.active_page_index = row
        self.page_selected.emit(row)
        bus.canvas_page_changed.emit(row)

    def _add_page(self):
        project = registry.project
        if not project:
            return
        name, ok = QInputDialog.getText(self, "New Page", "Page name:")
        if ok and name:
            project.add_page(name)
            self._refresh()
            self._list.setCurrentRow(len(project.pages) - 1)

    def _delete_page(self):
        project = registry.project
        if not project:
            return
        row = self._list.currentRow()
        if row < 0:
            return
        page_id = project.pages[row].page_id
        if project.remove_page(page_id):
            self._refresh()
            bus.canvas_page_changed.emit(project.active_page_index)

    # ------------------------------------------------------------------ context menu

    def _show_context_menu(self, pos: QPoint):
        project = registry.project
        if not project:
            return
        item = self._list.itemAt(pos)
        menu = QMenu(self)
        act_new = menu.addAction("➕ Nueva página")
        menu.addSeparator()
        act_rename = menu.addAction("✏️ Renombrar página")
        act_dup = menu.addAction("📑 Duplicar página")
        act_del = menu.addAction("🗑️ Eliminar página")
        if item is None:
            act_rename.setEnabled(False)
            act_dup.setEnabled(False)
            act_del.setEnabled(False)
        chosen = menu.exec(self._list.mapToGlobal(pos))
        if chosen == act_new:
            self._add_page()
        elif chosen == act_rename:
            self._rename_page()
        elif chosen == act_dup:
            self._duplicate_page()
        elif chosen == act_del:
            self._delete_page()

    def _rename_page(self):
        project = registry.project
        row = self._list.currentRow()
        if not project or row < 0:
            return
        page = project.pages[row]
        name, ok = QInputDialog.getText(self, "Renombrar página", "Nuevo nombre:", text=page.name)
        if ok and name:
            page.name = name
            self._refresh()
            self._list.setCurrentRow(row)

    def _duplicate_page(self):
        import copy, uuid
        project = registry.project
        row = self._list.currentRow()
        if not project or row < 0:
            return
        original = project.pages[row]
        clone = copy.deepcopy(original)
        clone.page_id = str(uuid.uuid4())
        clone.name = f"{original.name} (copia)"
        # fresh node ids so they don't collide
        for node in clone.root.flat_list():
            node.node_id = str(uuid.uuid4())
        project.pages.insert(row + 1, clone)
        self._refresh()
        self._list.setCurrentRow(row + 1)
        bus.status_message.emit("Página duplicada", 2000)
