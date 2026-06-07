"""
Live preview panel — renders the current page using real PySide6 widgets,
so you see exactly how the UI behaves (clickable, typeable, etc.).
Updates automatically on any model change.
"""
from __future__ import annotations
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QLineEdit,
    QTextEdit, QComboBox, QCheckBox, QRadioButton, QSlider, QSpinBox,
    QProgressBar, QGroupBox, QListWidget, QFrame, QScrollArea, QTableWidget,
    QTreeWidget, QCalendarWidget, QSizePolicy,
)
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QFont, QColor, QPalette

from raccforge.models.ui_model import WidgetNode, PageModel
from raccforge.core.event_bus import bus
from raccforge.core.registry import registry


class PreviewPanel(QWidget):
    """A live, interactive render of the active page."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._page: PageModel | None = None
        self._canvas: QWidget | None = None
        self._setup_ui()

        # Debounced refresh — coalesces rapid edits into one rebuild
        self._refresh_timer = QTimer(self)
        self._refresh_timer.setSingleShot(True)
        self._refresh_timer.setInterval(120)
        self._refresh_timer.timeout.connect(self._rebuild)

        for sig in (bus.widget_added, bus.widget_removed, bus.widget_moved,
                    bus.widget_resized, bus.widget_property_changed):
            sig.connect(lambda *a: self._schedule_refresh())
        bus.project_opened.connect(lambda _: self._schedule_refresh())
        bus.canvas_page_changed.connect(lambda _: self._schedule_refresh())

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(4)

        header = QHBoxLayout()
        title = QLabel("Live Preview")
        title.setFont(QFont("Arial", 10, QFont.Weight.Bold))
        header.addWidget(title)
        header.addStretch()
        refresh_btn = QPushButton("⟳")
        refresh_btn.setFixedWidth(28)
        refresh_btn.setToolTip("Refresh preview")
        refresh_btn.clicked.connect(self._rebuild)
        header.addWidget(refresh_btn)
        layout.addLayout(header)

        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(False)
        self._scroll.setStyleSheet("QScrollArea { border: 1px solid #444; background: #2A2A2A; }")
        layout.addWidget(self._scroll)

    # ------------------------------------------------------------------ refresh

    def load_page(self, page: PageModel):
        self._page = page
        self._rebuild()

    def _schedule_refresh(self):
        # Auto-refresh always tracks the active page
        project = registry.project
        if project:
            self._page = project.active_page
        self._refresh_timer.start()

    def _rebuild(self):
        if self._page is None:
            project = registry.project
            if project:
                self._page = project.active_page
        if not self._page:
            return

        canvas = QWidget()
        canvas.setFixedSize(int(self._page.width), int(self._page.height))
        canvas.setStyleSheet(f"background: {self._page.background_color};")

        for child in self._page.root.children:
            self._render_node(child, canvas)

        old = self._scroll.takeWidget()
        if old:
            old.deleteLater()
        self._scroll.setWidget(canvas)
        self._canvas = canvas

    # ------------------------------------------------------------------ rendering

    def _render_node(self, node: WidgetNode, parent: QWidget) -> QWidget | None:
        w = self._create_qt_widget(node, parent)
        if w is None:
            return None
        w.setGeometry(int(node.x), int(node.y), int(node.width), int(node.height))
        self._apply_common(node, w)
        for child in node.children:
            self._render_node(child, w)
        w.show()
        return w

    def _create_qt_widget(self, node: WidgetNode, parent: QWidget) -> QWidget | None:
        t = node.widget_type
        p = node.properties
        text = str(p.get("text", ""))

        if t == "Button":
            return QPushButton(text, parent)
        if t in ("Label", "ImageLabel"):
            lbl = QLabel(text, parent)
            align = p.get("alignment", "left")
            lbl.setAlignment({
                "left": Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
                "center": Qt.AlignmentFlag.AlignCenter,
                "right": Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight,
                "justify": Qt.AlignmentFlag.AlignJustify,
            }.get(align, Qt.AlignmentFlag.AlignLeft))
            if p.get("word_wrap"):
                lbl.setWordWrap(True)
            return lbl
        if t == "LineEdit":
            le = QLineEdit(parent)
            le.setText(text)
            le.setPlaceholderText(str(p.get("placeholder", "")))
            if p.get("echo_mode") == "password":
                le.setEchoMode(QLineEdit.EchoMode.Password)
            return le
        if t == "TextEdit":
            te = QTextEdit(parent)
            if text:
                te.setPlainText(text)
            te.setPlaceholderText(str(p.get("placeholder", "")))
            return te
        if t == "ComboBox":
            cb = QComboBox(parent)
            items = str(p.get("items", "")).splitlines()
            cb.addItems([i for i in items if i.strip()])
            return cb
        if t == "CheckBox":
            chk = QCheckBox(text, parent)
            chk.setChecked(bool(p.get("checked", False)))
            return chk
        if t == "RadioButton":
            rb = QRadioButton(text, parent)
            rb.setChecked(bool(p.get("checked", False)))
            return rb
        if t == "Slider":
            s = QSlider(parent)
            s.setOrientation(Qt.Orientation.Horizontal
                             if p.get("orientation", "horizontal") == "horizontal"
                             else Qt.Orientation.Vertical)
            s.setMinimum(int(p.get("minimum", 0)))
            s.setMaximum(int(p.get("maximum", 100)))
            s.setValue(int(p.get("value", 50)))
            return s
        if t == "SpinBox":
            sp = QSpinBox(parent)
            sp.setMinimum(int(p.get("minimum", 0)))
            sp.setMaximum(int(p.get("maximum", 99)))
            sp.setValue(int(p.get("value", 0)))
            return sp
        if t == "ProgressBar":
            pb = QProgressBar(parent)
            pb.setMinimum(int(p.get("minimum", 0)))
            pb.setMaximum(int(p.get("maximum", 100)))
            pb.setValue(int(p.get("value", 50)))
            pb.setTextVisible(bool(p.get("text_visible", True)))
            return pb
        if t == "GroupBox":
            return QGroupBox(str(p.get("title", "Group")), parent)
        if t == "ListWidget":
            lw = QListWidget(parent)
            items = str(p.get("items", "")).splitlines()
            lw.addItems([i for i in items if i.strip()])
            return lw
        if t == "TableView":
            tbl = QTableWidget(parent)
            tbl.setRowCount(int(p.get("row_count", 5)))
            tbl.setColumnCount(int(p.get("column_count", 4)))
            tbl.setAlternatingRowColors(bool(p.get("alternating_rows", True)))
            return tbl
        if t == "TreeView":
            tv = QTreeWidget(parent)
            tv.setHeaderHidden(not p.get("header_visible", True))
            return tv
        if t == "Calendar":
            return QCalendarWidget(parent)
        if t in ("Frame", "ScrollArea", "TabWidget", "Splitter",
                 "MenuBar", "ToolBar", "StatusBar"):
            f = QFrame(parent)
            f.setFrameShape(QFrame.Shape.StyledPanel)
            return f
        if t == "Separator":
            f = QFrame(parent)
            f.setFrameShape(QFrame.Shape.HLine
                            if p.get("orientation", "horizontal") == "horizontal"
                            else QFrame.Shape.VLine)
            f.setFrameShadow(QFrame.Shadow.Sunken)
            return f
        if t in ("Switch",):
            chk = QCheckBox(text, parent)
            chk.setChecked(bool(p.get("checked", False)))
            return chk
        # Fallback
        f = QFrame(parent)
        f.setFrameShape(QFrame.Shape.Box)
        return f

    def _apply_common(self, node: WidgetNode, w: QWidget):
        p = node.properties

        # Font
        if any(k in p for k in ("font_size", "font_bold", "font_family")):
            font = QFont(str(p.get("font_family", "Arial")), int(p.get("font_size", 10)))
            font.setBold(bool(p.get("font_bold", False)))
            w.setFont(font)

        # Colors via stylesheet (works for most widgets)
        styles = []
        if "bg_color" in p and node.widget_type not in ("Label",):
            styles.append(f"background-color: {p['bg_color']};")
        if "fg_color" in p:
            styles.append(f"color: {p['fg_color']};")
        if "corner_radius" in p:
            styles.append(f"border-radius: {int(p['corner_radius'])}px;")
        if styles:
            w.setStyleSheet(f"{type(w).__name__} {{ {' '.join(styles)} }}")

        if "tooltip" in p and p["tooltip"]:
            w.setToolTip(str(p["tooltip"]))
        if p.get("enabled") is False:
            w.setEnabled(False)
        if p.get("read_only") and hasattr(w, "setReadOnly"):
            w.setReadOnly(True)
