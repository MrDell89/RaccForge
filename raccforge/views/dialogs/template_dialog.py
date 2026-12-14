"""
New-from-template chooser. Shows the available project templates with a small
live thumbnail of the first page, and creates the chosen project.
"""
from __future__ import annotations
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QListWidget, QListWidgetItem, QLabel,
    QPushButton, QFrame, QGraphicsView, QGraphicsScene, QSplitter, QWidget,
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QPainter, QColor

from raccforge.templates.project_templates import TEMPLATES, TemplateInfo


class TemplateDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Nuevo proyecto — Plantillas")
        self.resize(820, 560)
        self.selected_project = None
        self._setup_ui()
        self._list.setCurrentRow(1)   # default to "Login"

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        title = QLabel("Elige una plantilla para empezar")
        title.setFont(QFont("Arial", 14, QFont.Weight.Bold))
        layout.addWidget(title)
        layout.addWidget(QLabel("Las plantillas crean una UI lista para editar y exportar."))

        split = QSplitter(Qt.Orientation.Horizontal)

        self._list = QListWidget()
        self._list.setMaximumWidth(280)
        self._list.setStyleSheet("""
            QListWidget { background:#252526; color:#CCC; border:none; }
            QListWidget::item { padding:10px; border-bottom:1px solid #333; }
            QListWidget::item:selected { background:#094771; }
        """)
        for t in TEMPLATES:
            item = QListWidgetItem(f"{t.name}\n{t.tags}")
            item.setData(Qt.ItemDataRole.UserRole, t.key)
            self._list.addItem(item)
        self._list.currentRowChanged.connect(self._on_select)
        split.addWidget(self._list)

        right = QWidget()
        rl = QVBoxLayout(right)
        self._name = QLabel()
        self._name.setFont(QFont("Arial", 13, QFont.Weight.Bold))
        self._name.setStyleSheet("color:#9CDCFE;")
        rl.addWidget(self._name)
        self._desc = QLabel()
        self._desc.setWordWrap(True)
        self._desc.setStyleSheet("color:#BBB;")
        rl.addWidget(self._desc)

        rl.addWidget(QLabel("Vista previa:"))
        self._scene = QGraphicsScene()
        self._view = QGraphicsView(self._scene)
        self._view.setRenderHint(QPainter.RenderHint.Antialiasing)
        self._view.setStyleSheet("QGraphicsView { background:#2A2A2A; border:1px solid #444; }")
        rl.addWidget(self._view, 1)
        split.addWidget(right)
        split.setSizes([260, 540])
        layout.addWidget(split, 1)

        btns = QHBoxLayout()
        btns.addStretch()
        cancel = QPushButton("Cancelar")
        cancel.clicked.connect(self.reject)
        create = QPushButton("Crear proyecto")
        create.setDefault(True)
        create.clicked.connect(self._create)
        btns.addWidget(cancel)
        btns.addWidget(create)
        layout.addLayout(btns)

    def _current_template(self) -> TemplateInfo | None:
        item = self._list.currentItem()
        if not item:
            return None
        key = item.data(Qt.ItemDataRole.UserRole)
        return next((t for t in TEMPLATES if t.key == key), None)

    def _on_select(self, _row):
        t = self._current_template()
        if not t:
            return
        self._name.setText(t.name)
        self._desc.setText(t.description)
        self._render_thumbnail(t)

    # Approximate widget colours for the lightweight static thumbnail
    _COLORS = {
        "Button": "#1B6EC2", "Heading": None, "Label": None, "Hyperlink": None,
        "LineEdit": "#FFFFFF", "SearchBar": "#FFFFFF", "ComboBox": "#FFFFFF",
        "CheckBox": None, "ProgressBar": "#9ECE6A", "Card": "#FFFFFF",
        "Frame": "#E8E8E8", "TableView": "#FFFFFF",
    }

    def _render_thumbnail(self, t: TemplateInfo):
        from PySide6.QtGui import QPen, QBrush, QFont as _QFont
        self._scene.clear()
        try:
            project = t.builder()
        except Exception:
            return
        page = project.pages[0]
        self._scene.addRect(0, 0, page.width, page.height,
                            QPen(QColor("#333")), QBrush(QColor(page.background_color)))
        for node in page.root.children:
            self._draw_node(node)
        self._scene.setSceneRect(0, 0, page.width, page.height)
        self._view.fitInView(self._scene.sceneRect(), Qt.AspectRatioMode.KeepAspectRatio)

    def _draw_node(self, node):
        from PySide6.QtGui import QPen, QBrush, QFont as _QFont
        props = node.properties
        bg = props.get("bg_color") or self._COLORS.get(node.widget_type, "#D8D8D8")
        if bg:
            radius = int(props.get("corner_radius", 3))
            rect = self._scene.addRect(0, 0, node.width, node.height,
                                       QPen(QColor("#AAAAAA")), QBrush(QColor(bg)))
            rect.setPos(node.x, node.y)
        text = str(props.get("text", "") or props.get("placeholder", ""))
        if text:
            t = self._scene.addText(text)
            fg = props.get("fg_color", "#FFFFFF" if node.widget_type == "Button" else "#333333")
            t.setDefaultTextColor(QColor(fg))
            fsize = int(props.get("font_size", 11))
            f = _QFont("Arial", max(8, min(fsize, 22)))
            f.setBold(bool(props.get("font_bold")))
            t.setFont(f)
            t.setPos(node.x + 4, node.y + max(0, (node.height - fsize - 6) / 2))
        for child in node.children:
            self._draw_node(child)

    def showEvent(self, event):
        super().showEvent(event)
        t = self._current_template()
        if t:
            self._render_thumbnail(t)

    def _create(self):
        t = self._current_template()
        if not t:
            return
        self.selected_project = t.builder()
        self.accept()
