"""
Pages panel — multi-page management.
"""
from __future__ import annotations
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QListWidget, QListWidgetItem,
    QPushButton, QLabel, QInputDialog,
)
from PySide6.QtCore import Qt, Signal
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
