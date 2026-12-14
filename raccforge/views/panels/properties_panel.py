"""
Properties inspector panel — shows and edits all properties of the selected widget.
"""
from __future__ import annotations
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QScrollArea, QLabel, QFormLayout,
    QLineEdit, QSpinBox, QDoubleSpinBox, QCheckBox, QComboBox,
    QPushButton, QColorDialog, QFrame, QSizePolicy, QHBoxLayout,
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont, QColor, QPalette

from raccforge.models.ui_model import WidgetNode
from raccforge.widgets.definitions.catalog import PropertyDef, WidgetDefinition
from raccforge.core.event_bus import bus
from raccforge.core.registry import registry


class ColorButton(QPushButton):
    color_changed = Signal(str)

    def __init__(self, color: str = "#FFFFFF", parent=None):
        super().__init__(parent)
        self._color = color
        self._update_style()
        self.setFixedHeight(24)
        self.clicked.connect(self._pick_color)

    def set_color(self, color: str):
        self._color = color
        self._update_style()

    def _update_style(self):
        self.setStyleSheet(
            f"QPushButton {{ background: {self._color}; border: 1px solid #555; border-radius: 3px; }}"
        )
        self.setText(self._color)

    def _pick_color(self):
        dlg = QColorDialog(QColor(self._color), self)
        if dlg.exec():
            color = dlg.selectedColor().name()
            self._color = color
            self._update_style()
            self.color_changed.emit(color)


class AssetButton(QPushButton):
    """Picks an image asset for image_path / icon properties."""
    asset_changed = Signal(str)

    def __init__(self, key: str = "", parent=None):
        super().__init__(parent)
        self._key = key
        self.setFixedHeight(24)
        self.clicked.connect(self._pick)
        self._refresh()

    def set_key(self, key: str):
        self._key = key or ""
        self._refresh()

    def _refresh(self):
        self.setText(self._key or "(sin imagen) — elegir…")

    def _pick(self):
        from PySide6.QtWidgets import QInputDialog, QFileDialog
        from raccforge.core.registry import registry
        from raccforge.utils.asset_manager import AssetManager
        project = registry.project
        keys = list(project.assets.keys()) if project else []
        options = keys + ["📂 Importar nueva imagen…", "✖ Ninguna"]
        choice, ok = QInputDialog.getItem(self, "Elegir imagen", "Asset:", options, 0, False)
        if not ok:
            return
        if choice == "✖ Ninguna":
            self._key = ""
        elif choice == "📂 Importar nueva imagen…":
            from pathlib import Path
            path, _ = QFileDialog.getOpenFileName(
                self, "Importar imagen", "",
                "Imágenes (*.png *.jpg *.jpeg *.gif *.bmp *.svg *.ico *.webp)")
            if path:
                key = AssetManager.import_asset(Path(path))
                self._key = key or ""
        else:
            self._key = choice
        self._refresh()
        self.asset_changed.emit(self._key)


class PropertiesPanel(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._node: WidgetNode | None = None
        self._editors: dict[str, QWidget] = {}
        self._suppressing = False
        self._setup_ui()

        bus.widget_selected.connect(self._on_widget_selected)
        bus.widget_property_changed.connect(self._on_property_changed)

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(4)

        self._title = QLabel("Properties")
        self._title.setFont(QFont("Arial", 10, QFont.Weight.Bold))
        layout.addWidget(self._title)

        self._name_edit = QLineEdit()
        self._name_edit.setPlaceholderText("Widget name")
        self._name_edit.editingFinished.connect(self._on_name_changed)
        layout.addWidget(self._name_edit)

        # Quick actions: edit events / code
        self._events_btn = QPushButton("⚡ Eventos y código…")
        self._events_btn.clicked.connect(self._edit_events)
        self._events_btn.setEnabled(False)
        layout.addWidget(self._events_btn)

        # Geometry section
        geo_frame = QFrame()
        geo_frame.setFrameShape(QFrame.Shape.StyledPanel)
        geo_layout = QFormLayout(geo_frame)
        geo_layout.setContentsMargins(4, 4, 4, 4)
        geo_layout.setSpacing(2)

        self._x_spin = self._make_double_spin(-9999, 9999)
        self._y_spin = self._make_double_spin(-9999, 9999)
        self._w_spin = self._make_double_spin(1, 9999)
        self._h_spin = self._make_double_spin(1, 9999)
        geo_layout.addRow("X:", self._x_spin)
        geo_layout.addRow("Y:", self._y_spin)
        geo_layout.addRow("W:", self._w_spin)
        geo_layout.addRow("H:", self._h_spin)

        self._x_spin.valueChanged.connect(lambda v: self._set_geo("x", v))
        self._y_spin.valueChanged.connect(lambda v: self._set_geo("y", v))
        self._w_spin.valueChanged.connect(lambda v: self._set_geo("width", v))
        self._h_spin.valueChanged.connect(lambda v: self._set_geo("height", v))
        layout.addWidget(geo_frame)

        # Dynamic properties scroll area
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        self._props_container = QWidget()
        self._props_layout = QVBoxLayout(self._props_container)
        self._props_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self._props_layout.setContentsMargins(0, 0, 0, 0)
        scroll.setWidget(self._props_container)
        layout.addWidget(scroll)

    def _make_double_spin(self, min_v, max_v) -> QDoubleSpinBox:
        s = QDoubleSpinBox()
        s.setRange(min_v, max_v)
        s.setDecimals(0)
        s.setSingleStep(1)
        return s

    # ------------------------------------------------------------------ slots

    def _on_widget_selected(self, node: WidgetNode | None):
        self._node = node
        self._refresh()

    def _on_property_changed(self, node_id: str, prop: str, value):
        if self._node and self._node.node_id == node_id and not self._suppressing:
            editor = self._editors.get(prop)
            if editor:
                self._suppressing = True
                self._set_editor_value(editor, value)
                self._suppressing = False

    def _refresh(self):
        self._editors.clear()
        # Clear dynamic layout
        while self._props_layout.count():
            item = self._props_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        if not self._node:
            self._title.setText("Properties")
            self._name_edit.clear()
            self._events_btn.setEnabled(False)
            self._events_btn.setText("⚡ Eventos y código…")
            return

        self._title.setText(f"{self._node.widget_type} — Properties")
        n = len(self._node.events)
        self._events_btn.setEnabled(True)
        self._events_btn.setText(f"⚡ Eventos y código… ({n})" if n else "⚡ Eventos y código…")
        self._suppressing = True
        self._name_edit.setText(self._node.name)
        self._x_spin.setValue(self._node.x)
        self._y_spin.setValue(self._node.y)
        self._w_spin.setValue(self._node.width)
        self._h_spin.setValue(self._node.height)
        self._suppressing = False

        # Build property editors grouped by group
        defn: WidgetDefinition | None = registry.get_widget_def(self._node.widget_type)
        if not defn:
            return

        groups: dict[str, list[PropertyDef]] = {}
        for prop in defn.properties:
            groups.setdefault(prop.group, []).append(prop)

        for group_name, props in groups.items():
            header = QLabel(group_name)
            header.setFont(QFont("Arial", 8, QFont.Weight.Bold))
            header.setStyleSheet("color: #9CDCFE; padding: 2px;")
            self._props_layout.addWidget(header)

            form = QFrame()
            form.setFrameShape(QFrame.Shape.StyledPanel)
            form_layout = QFormLayout(form)
            form_layout.setContentsMargins(4, 2, 4, 2)
            form_layout.setSpacing(2)

            for prop in props:
                editor = self._make_editor(prop)
                if editor:
                    self._editors[prop.name] = editor
                    current = self._node.properties.get(prop.name, prop.default)
                    self._suppressing = True
                    self._set_editor_value(editor, current)
                    self._suppressing = False
                    form_layout.addRow(f"{prop.label}:", editor)

            self._props_layout.addWidget(form)

    def _make_editor(self, prop: PropertyDef) -> QWidget | None:
        if prop.prop_type == "bool":
            cb = QCheckBox()
            cb.stateChanged.connect(
                lambda state, p=prop: self._emit_change(p.name, bool(state))
            )
            return cb
        if prop.prop_type in ("str",):
            le = QLineEdit()
            le.editingFinished.connect(
                lambda p=prop, e=le: self._emit_change(p.name, e.text())
            )
            return le
        if prop.prop_type == "int":
            sp = QSpinBox()
            sp.setRange(int(prop.min_val or -9999), int(prop.max_val or 9999))
            sp.valueChanged.connect(
                lambda v, p=prop: self._emit_change(p.name, v)
            )
            return sp
        if prop.prop_type == "float":
            sp = QDoubleSpinBox()
            sp.setRange(prop.min_val or -9999, prop.max_val or 9999)
            sp.valueChanged.connect(
                lambda v, p=prop: self._emit_change(p.name, v)
            )
            return sp
        if prop.prop_type == "color":
            btn = ColorButton()
            btn.color_changed.connect(
                lambda c, p=prop: self._emit_change(p.name, c)
            )
            return btn
        if prop.prop_type == "choice":
            cb = QComboBox()
            cb.addItems(prop.choices)
            cb.currentTextChanged.connect(
                lambda v, p=prop: self._emit_change(p.name, v)
            )
            return cb
        if prop.prop_type == "asset":
            ab = AssetButton()
            ab.asset_changed.connect(
                lambda k, p=prop: self._emit_change(p.name, k)
            )
            return ab
        if prop.prop_type == "file":
            le = QLineEdit()
            le.editingFinished.connect(
                lambda p=prop, e=le: self._emit_change(p.name, e.text())
            )
            return le
        return None

    def _set_editor_value(self, editor: QWidget, value):
        if isinstance(editor, QCheckBox):
            editor.setChecked(bool(value))
        elif isinstance(editor, QLineEdit):
            editor.setText(str(value or ""))
        elif isinstance(editor, (QSpinBox, QDoubleSpinBox)):
            try:
                editor.setValue(float(value) if value is not None else 0)
            except (TypeError, ValueError):
                pass
        elif isinstance(editor, ColorButton):
            editor.set_color(str(value or "#FFFFFF"))
        elif isinstance(editor, AssetButton):
            editor.set_key(str(value or ""))
        elif isinstance(editor, QComboBox):
            idx = editor.findText(str(value or ""))
            if idx >= 0:
                editor.setCurrentIndex(idx)

    def _emit_change(self, prop: str, value):
        if self._suppressing or not self._node:
            return
        from raccforge.utils.history import SetPropertyCommand
        history = registry.history
        if history:
            cmd = SetPropertyCommand(self._node, prop, value)
            history.execute(cmd)
        else:
            self._node.properties[prop] = value
            bus.widget_property_changed.emit(self._node.node_id, prop, value)

    def _on_name_changed(self):
        if self._node and not self._suppressing:
            self._node.name = self._name_edit.text()

    def _edit_events(self):
        if not self._node:
            return
        from raccforge.views.dialogs.event_editor_dialog import EventEditorDialog
        dlg = EventEditorDialog(self._node, self)
        dlg.exec()
        # reflect handler count on the button
        n = len(self._node.events)
        self._events_btn.setText(f"⚡ Eventos y código… ({n})" if n else "⚡ Eventos y código…")

    def _set_geo(self, attr: str, value: float):
        if self._suppressing or not self._node:
            return
        setattr(self._node, attr, value)
        if attr in ("x", "y"):
            bus.widget_moved.emit(self._node.node_id, self._node.x, self._node.y)
        else:
            bus.widget_resized.emit(self._node.node_id, self._node.width, self._node.height)
