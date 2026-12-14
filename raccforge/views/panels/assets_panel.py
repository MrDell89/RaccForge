"""
Assets panel — import images/icons into the project and preview them.
Imported assets are copied next to the .rfproj and exported with the code.
"""
from __future__ import annotations
from pathlib import Path
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QListWidget, QListWidgetItem,
    QPushButton, QLabel, QFileDialog, QMessageBox,
)
from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QFont, QIcon, QPixmap

from raccforge.core.event_bus import bus
from raccforge.core.registry import registry
from raccforge.utils.asset_manager import AssetManager


class AssetsPanel(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()
        bus.project_opened.connect(lambda _: self.refresh())

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(4)

        title = QLabel("Assets / Imágenes")
        title.setFont(QFont("Arial", 10, QFont.Weight.Bold))
        layout.addWidget(title)

        self._list = QListWidget()
        self._list.setViewMode(QListWidget.ViewMode.IconMode)
        self._list.setIconSize(QSize(64, 64))
        self._list.setResizeMode(QListWidget.ResizeMode.Adjust)
        self._list.setSpacing(6)
        self._list.setStyleSheet("""
            QListWidget { border: none; background: #252526; color: #CCCCCC; }
            QListWidget::item { padding: 4px; }
            QListWidget::item:selected { background: #094771; }
        """)
        layout.addWidget(self._list)

        btn_row = QHBoxLayout()
        imp = QPushButton("Importar imagen…")
        imp.clicked.connect(self._import)
        rem = QPushButton("Quitar")
        rem.clicked.connect(self._remove)
        btn_row.addWidget(imp)
        btn_row.addWidget(rem)
        layout.addLayout(btn_row)

        hint = QLabel("Las imágenes se copian a la carpeta del proyecto y se\n"
                      "exportan junto al código en 'assets/'.")
        hint.setStyleSheet("color: #888; font-size: 10px;")
        hint.setWordWrap(True)
        layout.addWidget(hint)

    def refresh(self):
        self._list.clear()
        project = registry.project
        if not project:
            return
        for key in project.assets:
            item = QListWidgetItem(key)
            item.setData(Qt.ItemDataRole.UserRole, key)
            path = AssetManager.resolve(key)
            if path and AssetManager.is_image(key):
                pix = QPixmap(str(path))
                if not pix.isNull():
                    item.setIcon(QIcon(pix))
            else:
                item.setIcon(QIcon())
            item.setTextAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignBottom)
            self._list.addItem(item)

    def _import(self):
        project = registry.project
        if not project:
            return
        if not project.file_path:
            reply = QMessageBox.question(
                self, "Guardar proyecto",
                "Para importar assets de forma permanente conviene guardar el "
                "proyecto primero.\n¿Continuar igualmente? (se usará la ruta original)",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            if reply == QMessageBox.StandardButton.No:
                return
        paths, _ = QFileDialog.getOpenFileNames(
            self, "Importar imágenes", "",
            "Imágenes (*.png *.jpg *.jpeg *.gif *.bmp *.svg *.ico *.webp)"
        )
        for p in paths:
            key = AssetManager.import_asset(Path(p))
            if key:
                bus.status_message.emit(f"Asset importado: {key}", 2000)
        self.refresh()

    def _remove(self):
        item = self._list.currentItem()
        if not item:
            return
        key = item.data(Qt.ItemDataRole.UserRole)
        AssetManager.remove_asset(key)
        self.refresh()
