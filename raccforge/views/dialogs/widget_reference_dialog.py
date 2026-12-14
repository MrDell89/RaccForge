"""
Help → Widget Reference. Explains what every widget does.
"""
from __future__ import annotations
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QTreeWidget, QTreeWidgetItem,
    QTextBrowser, QLineEdit, QLabel, QSplitter, QWidget, QSizePolicy, QFrame,
    QCheckBox,
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QColor

from raccforge.widgets.definitions.catalog import widget_help_entries


class WidgetReferenceDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Referencia de Widgets — Ayuda")
        self.resize(1040, 680)
        # Non-modal, independent window: stays open while you keep using the app
        self.setModal(False)
        self.setWindowFlags(
            Qt.WindowType.Window |
            Qt.WindowType.WindowMinimizeButtonHint |
            Qt.WindowType.WindowMaximizeButtonHint |
            Qt.WindowType.WindowCloseButtonHint
        )
        self._entries = widget_help_entries()
        self._setup_ui()
        self._populate()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 8, 10, 10)
        layout.setSpacing(6)

        # Compact header row: title + search on the same line
        header_row = QHBoxLayout()
        header = QLabel("Guía de Widgets de RaccForge")
        header.setFont(QFont("Arial", 13, QFont.Weight.Bold))
        header_row.addWidget(header)
        header_row.addStretch()
        self._pin = QCheckBox("Siempre encima")
        self._pin.setToolTip("Mantener esta ventana sobre RaccForge mientras diseñas")
        self._pin.toggled.connect(self._toggle_on_top)
        header_row.addWidget(self._pin)
        self._search = QLineEdit()
        self._search.setPlaceholderText("Buscar widget...")
        self._search.setMaximumWidth(320)
        self._search.textChanged.connect(self._filter)
        header_row.addWidget(self._search)
        layout.addLayout(header_row)

        sub = QLabel("Selecciona un widget para ver qué hace y en qué frameworks funciona.")
        sub.setStyleSheet("color: #888;")
        layout.addWidget(sub)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        self._tree = QTreeWidget()
        self._tree.setHeaderHidden(True)
        self._tree.setMinimumWidth(260)
        self._tree.setMaximumWidth(320)
        self._tree.currentItemChanged.connect(self._on_select)
        splitter.addWidget(self._tree)

        # Right side: detail text on top, LIVE visual example below
        right_split = QSplitter(Qt.Orientation.Vertical)
        self._detail = QTextBrowser()
        self._detail.setOpenExternalLinks(True)
        right_split.addWidget(self._detail)

        preview_box = QWidget()
        pv_layout = QVBoxLayout(preview_box)
        pv_layout.setContentsMargins(6, 2, 6, 6)
        pv_title = QLabel("Vista previa en vivo (así se verá):")
        pv_title.setStyleSheet("color:#9ECE6A; font-weight:bold;")
        pv_layout.addWidget(pv_title)
        self._preview_host = QFrame()
        self._preview_host.setStyleSheet(
            "QFrame { background:#F0F0F0; border:1px solid #444; border-radius:4px; }")
        self._preview_host.setMinimumHeight(120)
        self._preview_layout = QVBoxLayout(self._preview_host)
        self._preview_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        pv_layout.addWidget(self._preview_host)
        right_split.addWidget(preview_box)
        right_split.setSizes([360, 180])

        splitter.addWidget(right_split)
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([280, 720])
        # Splitter takes ALL remaining vertical space
        layout.addWidget(splitter, 1)

    def _toggle_on_top(self, on: bool):
        flags = self.windowFlags()
        if on:
            flags |= Qt.WindowType.WindowStaysOnTopHint
        else:
            flags &= ~Qt.WindowType.WindowStaysOnTopHint
        self.setWindowFlags(flags)
        self.show()   # re-show is required after changing window flags

    def _populate(self):
        self._tree.clear()
        by_cat: dict[str, list] = {}
        for e in self._entries:
            by_cat.setdefault(e["category"], []).append(e)
        for cat in ["Layout", "Input", "Display", "Navigation", "Container"]:
            if cat not in by_cat:
                continue
            cat_item = QTreeWidgetItem(self._tree, [cat])
            cat_item.setFont(0, QFont("Arial", 10, QFont.Weight.Bold))
            cat_item.setFlags(cat_item.flags() & ~Qt.ItemFlag.ItemIsSelectable)
            for e in sorted(by_cat[cat], key=lambda x: x["name"]):
                it = QTreeWidgetItem(cat_item, [e["name"]])
                it.setData(0, Qt.ItemDataRole.UserRole, e)
            cat_item.setExpanded(True)

    def _filter(self, text: str):
        text = text.lower()
        root = self._tree.invisibleRootItem()
        for i in range(root.childCount()):
            cat = root.child(i)
            visible = 0
            for j in range(cat.childCount()):
                it = cat.child(j)
                match = text in it.text(0).lower()
                it.setHidden(not match)
                visible += int(match)
            cat.setHidden(visible == 0)

    def _on_select(self, current: QTreeWidgetItem, _prev):
        if not current:
            return
        e = current.data(0, Qt.ItemDataRole.UserRole)
        if not e:
            return
        children = "Sí — puede contener otros widgets" if e["can_have_children"] else "No"
        en = e.get("description_en", "")
        en_html = f"<p style='color:#999;font-size:12px'><i>EN: {en}</i></p>" if en else ""
        example = e.get("example", "")
        example_html = ""
        if example:
            import html as _html
            esc = _html.escape(example)
            example_html = (
                "<h3 style='color:#9ECE6A;margin-bottom:4px'>Ejemplo de uso</h3>"
                "<pre style='background:#1E1E1E; color:#DCDCDC; padding:10px; "
                "border-radius:6px; font-family:Consolas,monospace; font-size:12px; "
                "white-space:pre-wrap'>" + esc + "</pre>"
            )
        html = f"""
        <h2 style='color:#1B6EC2;margin-bottom:2px'>{e['name']}</h2>
        <p style='color:#888;margin-top:0'><b>Categoría:</b> {e['category']} &nbsp;|&nbsp;
        <b>ID interno:</b> <code>{e['id']}</code></p>
        <hr>
        <p style='font-size:15px;line-height:1.4'>{e['description']}</p>
        {en_html}
        <table cellpadding='5' style='margin-top:8px'>
          <tr><td><b>Frameworks compatibles</b></td><td style='color:#9ECE6A'>{e['frameworks']}</td></tr>
          <tr><td><b>Puede contener widgets</b></td><td>{children}</td></tr>
        </table>
        {example_html}
        <hr>
        <p style='color:#888'><i>Arrástralo desde la paleta de widgets al lienzo para usarlo.
        En modo «mixto» están disponibles todos; si eliges una librería concreta, la paleta
        solo mostrará los compatibles.</i></p>
        """
        self._detail.setHtml(html)
        self._update_live_preview(e["id"])

    def _update_live_preview(self, widget_id: str):
        # Clear previous preview
        while self._preview_layout.count():
            item = self._preview_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        from raccforge.core.registry import registry
        from raccforge.views.widget_factory import render_widget
        from raccforge.models.ui_model import WidgetNode

        defn = registry.get_widget_def(widget_id)
        if not defn:
            return
        node = WidgetNode(widget_type=widget_id,
                          width=defn.default_width, height=defn.default_height)
        for prop in defn.properties:
            if prop.default is not None:
                node.properties[prop.name] = prop.default
        # Give text-bearing widgets a friendly sample label
        if "text" in node.properties and not node.properties["text"]:
            node.properties["text"] = defn.display_name
        try:
            w = render_widget(node, self._preview_host)
            if w is not None:
                w.setFixedSize(int(min(defn.default_width, 320)),
                               int(min(defn.default_height, 140)))
                self._preview_layout.addWidget(w, alignment=Qt.AlignmentFlag.AlignCenter)
        except Exception:
            lbl = QLabel("(vista previa no disponible)")
            lbl.setStyleSheet("color:#888;")
            self._preview_layout.addWidget(lbl)
