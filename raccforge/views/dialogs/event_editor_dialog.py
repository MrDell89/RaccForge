"""
Event / code editor with TWO modes:
  1. Conexiones (señal → slot) — visual, Qt-Designer style, no code needed.
     Ideal para personas sin experiencia en programación.
  2. Código Python — escribe lógica personalizada por evento (para expertos).
"""
from __future__ import annotations
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QComboBox, QPlainTextEdit, QPushButton,
    QLabel, QListWidget, QListWidgetItem, QMessageBox, QTabWidget, QWidget,
    QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView,
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont

from raccforge.models.ui_model import WidgetNode
from raccforge.models.navigation import TRIGGER_EVENTS
from raccforge.core.registry import registry


# Common, friendly slots (action that happens on the receiver widget)
COMMON_SLOTS = [
    ("Limpiar contenido", "clear"),
    ("Mostrar", "show"),
    ("Ocultar", "hide"),
    ("Activar (habilitar)", "setEnabled(True)"),
    ("Desactivar (deshabilitar)", "setEnabled(False)"),
    ("Hacer visible", "setVisible(True)"),
    ("Hacer invisible", "setVisible(False)"),
    ("Dar foco", "setFocus"),
    ("Seleccionar todo", "selectAll"),
    ("Alternar (toggle)", "toggle"),
    ("Cerrar", "close"),
]

SIGNALS = ["clicked", "pressed", "released", "toggled", "textChanged",
           "returnPressed", "valueChanged", "currentIndexChanged", "doubleClicked"]


class EventEditorDialog(QDialog):
    def __init__(self, node: WidgetNode, parent=None):
        super().__init__(parent)
        self._node = node
        self.setWindowTitle(f"Eventos y código — {node.name}")
        self.resize(720, 560)
        self._page = self._find_page()
        self._setup_ui()
        self._reload_events()
        self._reload_connections()

    def _find_page(self):
        project = registry.project
        if project:
            _, page = project.find_widget(self._node.node_id)
            return page or project.active_page
        return None

    def _other_widgets(self):
        if not self._page:
            return []
        return [n for n in self._page.root.flat_list()
                if n.widget_type != "Window"]

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        info = QLabel(
            f"Configura cómo reacciona <b>{self._node.name}</b> "
            f"({self._node.widget_type}).<br>"
            "Usa <b>Conexiones</b> si no programas, o <b>Código Python</b> para lógica avanzada."
        )
        info.setWordWrap(True)
        layout.addWidget(info)

        self._tabs = QTabWidget()
        self._tabs.addTab(self._build_connections_tab(), "🔌 Conexiones (sin código)")
        self._tabs.addTab(self._build_code_tab(), "🐍 Código Python")
        layout.addWidget(self._tabs)

        btns = QHBoxLayout()
        btns.addStretch()
        close = QPushButton("Cerrar")
        close.clicked.connect(self.accept)
        btns.addWidget(close)
        layout.addLayout(btns)

    # ================================================================ CONNECTIONS

    def _build_connections_tab(self) -> QWidget:
        w = QWidget()
        v = QVBoxLayout(w)
        v.addWidget(QLabel(
            "«Cuando ocurra una <b>señal</b> en este widget, ejecuta una <b>acción</b> "
            "(slot) en otro widget.» Como el editor de conexiones de Qt Designer."
        ))

        self._conn_table = QTableWidget(0, 4)
        self._conn_table.setHorizontalHeaderLabels(
            ["Emisor", "Señal", "Receptor", "Acción (slot)"])
        self._conn_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self._conn_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self._conn_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        v.addWidget(self._conn_table)

        # Builder row
        builder = QHBoxLayout()
        self._c_signal = QComboBox()
        self._c_signal.addItems(SIGNALS)
        self._c_receiver = QComboBox()
        for n in self._other_widgets():
            self._c_receiver.addItem(f"{n.name} ({n.widget_type})", n.node_id)
        self._c_slot = QComboBox()
        for label, slot in COMMON_SLOTS:
            self._c_slot.addItem(label, slot)
        add = QPushButton("+ Conectar")
        add.clicked.connect(self._add_connection)

        builder.addWidget(QLabel("Señal:"))
        builder.addWidget(self._c_signal)
        builder.addWidget(QLabel("→ Receptor:"))
        builder.addWidget(self._c_receiver)
        builder.addWidget(QLabel("Acción:"))
        builder.addWidget(self._c_slot)
        builder.addWidget(add)
        v.addLayout(builder)

        rm = QPushButton("Eliminar conexión seleccionada")
        rm.clicked.connect(self._remove_connection)
        v.addWidget(rm)
        return w

    def _reload_connections(self):
        self._conn_table.setRowCount(0)
        for conn in self._node.signal_connections:
            self._append_connection_row(conn)

    def _append_connection_row(self, conn: dict):
        row = self._conn_table.rowCount()
        self._conn_table.insertRow(row)
        slot_label = next((lbl for lbl, s in COMMON_SLOTS if s == conn.get("slot")),
                          conn.get("slot", ""))
        values = [self._node.name, conn.get("signal", ""),
                  conn.get("receiver_name", ""), slot_label]
        for col, val in enumerate(values):
            self._conn_table.setItem(row, col, QTableWidgetItem(str(val)))

    def _add_connection(self):
        if self._c_receiver.count() == 0:
            QMessageBox.information(self, "Conexiones",
                                   "No hay otros widgets en la página para conectar.")
            return
        conn = {
            "signal": self._c_signal.currentText(),
            "receiver_id": self._c_receiver.currentData(),
            "receiver_name": self._c_receiver.currentText().split(" (")[0],
            "slot": self._c_slot.currentData(),
        }
        self._node.signal_connections.append(conn)
        self._append_connection_row(conn)

    def _remove_connection(self):
        row = self._conn_table.currentRow()
        if 0 <= row < len(self._node.signal_connections):
            self._node.signal_connections.pop(row)
            self._conn_table.removeRow(row)

    # ================================================================ CODE

    def _build_code_tab(self) -> QWidget:
        w = QWidget()
        body = QHBoxLayout(w)

        left = QVBoxLayout()
        left.addWidget(QLabel("Eventos con código:"))
        self._list = QListWidget()
        self._list.setMaximumWidth(180)
        self._list.currentItemChanged.connect(self._on_select_event)
        left.addWidget(self._list)

        row = QHBoxLayout()
        self._event_combo = QComboBox()
        self._event_combo.addItems(TRIGGER_EVENTS)
        row.addWidget(self._event_combo)
        add = QPushButton("+")
        add.setFixedWidth(30)
        add.clicked.connect(self._add_event)
        row.addWidget(add)
        left.addLayout(row)

        rem = QPushButton("Quitar evento")
        rem.clicked.connect(self._remove_event)
        left.addWidget(rem)
        body.addLayout(left)

        right = QVBoxLayout()
        right.addWidget(QLabel("Código (self = la página):"))
        self._editor = QPlainTextEdit()
        self._editor.setFont(QFont("Consolas", 11))
        self._editor.setStyleSheet(
            "QPlainTextEdit { background:#1E1E1E; color:#DCDCDC; "
            "selection-background-color:#264F78; }"
        )
        self._editor.setPlaceholderText(
            "# Ejemplo:\n"
            "print('botón pulsado')\n"
            "self.txt_user.setText('Hola')\n"
            "self.statusBar().showMessage('Listo')"
        )
        self._editor.textChanged.connect(self._on_code_changed)
        right.addWidget(self._editor)
        body.addLayout(right)

        self._current_event: str | None = None
        return w

    def _reload_events(self):
        self._list.clear()
        for event in self._node.events:
            QListWidgetItem(event, self._list)
        if self._list.count():
            self._list.setCurrentRow(0)

    def _add_event(self):
        event = self._event_combo.currentText()
        if event in self._node.events:
            QMessageBox.information(self, "Eventos", f"El evento '{event}' ya existe.")
            return
        self._node.events[event] = ""
        self._reload_events()
        items = self._list.findItems(event, Qt.MatchFlag.MatchExactly)
        if items:
            self._list.setCurrentItem(items[0])

    def _remove_event(self):
        item = self._list.currentItem()
        if not item:
            return
        self._node.events.pop(item.text(), None)
        self._current_event = None
        self._editor.clear()
        self._reload_events()

    def _on_select_event(self, current: QListWidgetItem, _prev):
        if not current:
            self._current_event = None
            return
        self._current_event = current.text()
        self._editor.blockSignals(True)
        self._editor.setPlainText(self._node.events.get(self._current_event, ""))
        self._editor.blockSignals(False)

    def _on_code_changed(self):
        if self._current_event:
            self._node.events[self._current_event] = self._editor.toPlainText()
