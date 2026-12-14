"""
Transition editor — define a correlation between two pages:
"When <event> on <widget>, if <conditions>, go to <target page>."
"""
from __future__ import annotations
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, QComboBox, QLineEdit,
    QPushButton, QLabel, QListWidget, QListWidgetItem, QMessageBox, QFrame,
    QWidget,
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont

from raccforge.core.registry import registry
from raccforge.models.navigation import Transition, Condition, OPERATORS, TRIGGER_EVENTS


class TransitionDialog(QDialog):
    def __init__(self, parent=None, transition: Transition | None = None,
                 source_page=None, target_page=None):
        super().__init__(parent)
        self.setWindowTitle("Vincular páginas — Correlación")
        self.resize(560, 560)
        self.project = registry.project
        self._transition = transition or Transition()
        if source_page:
            self._transition.source_page_id = source_page.page_id
        if target_page:
            self._transition.target_page_id = target_page.page_id
        self._setup_ui()
        self._load()

    def _setup_ui(self):
        layout = QVBoxLayout(self)

        title = QLabel("Definir correlación entre pestañas")
        title.setFont(QFont("Arial", 12, QFont.Weight.Bold))
        layout.addWidget(title)

        form = QFormLayout()
        self._name = QLineEdit()
        form.addRow("Nombre:", self._name)

        self._source = QComboBox()
        self._target = QComboBox()
        for p in self.project.pages:
            self._source.addItem(p.name, p.page_id)
            self._target.addItem(p.name, p.page_id)
        self._source.currentIndexChanged.connect(self._reload_triggers)
        form.addRow("Página origen:", self._source)
        form.addRow("Página destino:", self._target)

        self._trigger = QComboBox()
        form.addRow("Widget disparador:", self._trigger)

        self._event = QComboBox()
        self._event.addItems(TRIGGER_EVENTS)
        form.addRow("Evento:", self._event)
        layout.addLayout(form)

        # Conditions
        cond_header = QHBoxLayout()
        cl = QLabel("Condiciones (opcional)")
        cl.setFont(QFont("Arial", 10, QFont.Weight.Bold))
        cond_header.addWidget(cl)
        cond_header.addStretch()
        self._logic = QComboBox()
        self._logic.addItems(["AND", "OR"])
        cond_header.addWidget(QLabel("Combinar:"))
        cond_header.addWidget(self._logic)
        layout.addLayout(cond_header)

        layout.addWidget(QLabel("Solo navega si se cumplen las condiciones. "
                                "Si no hay ninguna, navega siempre."))

        self._cond_list = QListWidget()
        self._cond_list.setMaximumHeight(120)
        layout.addWidget(self._cond_list)

        # Condition builder row
        builder = QFrame()
        builder.setFrameShape(QFrame.Shape.StyledPanel)
        brow = QHBoxLayout(builder)
        self._c_widget = QComboBox()
        self._c_prop = QComboBox()
        self._c_prop.addItems(["text", "current_text", "value", "checked"])
        self._c_op = QComboBox()
        self._c_op.addItems(OPERATORS)
        self._c_value = QLineEdit()
        self._c_value.setPlaceholderText("valor")
        add_cond = QPushButton("+ Añadir")
        add_cond.clicked.connect(self._add_condition)
        for w in (QLabel("Si"), self._c_widget, self._c_prop, self._c_op, self._c_value, add_cond):
            brow.addWidget(w)
        layout.addWidget(builder)

        del_cond = QPushButton("Quitar condición seleccionada")
        del_cond.clicked.connect(self._del_condition)
        layout.addWidget(del_cond)

        # Buttons
        btns = QHBoxLayout()
        btns.addStretch()
        cancel = QPushButton("Cancelar")
        cancel.clicked.connect(self.reject)
        ok = QPushButton("Guardar correlación")
        ok.setDefault(True)
        ok.clicked.connect(self._save)
        btns.addWidget(cancel)
        btns.addWidget(ok)
        layout.addLayout(btns)

    # ------------------------------------------------------------------ data

    def _widgets_of_page(self, page_id: str):
        page = self.project.page_by_id(page_id)
        if not page:
            return []
        return [n for n in page.root.flat_list() if n.widget_type != "Window"]

    def _reload_triggers(self):
        self._trigger.clear()
        self._c_widget.clear()
        page_id = self._source.currentData()
        for n in self._widgets_of_page(page_id):
            self._trigger.addItem(f"{n.name} ({n.widget_type})", n.node_id)
            self._c_widget.addItem(f"{n.name}", n.node_id)

    def _load(self):
        t = self._transition
        self._name.setText(t.name)
        if t.source_page_id:
            i = self._source.findData(t.source_page_id)
            if i >= 0:
                self._source.setCurrentIndex(i)
        if t.target_page_id:
            i = self._target.findData(t.target_page_id)
            if i >= 0:
                self._target.setCurrentIndex(i)
        self._reload_triggers()
        if t.trigger_widget_id:
            i = self._trigger.findData(t.trigger_widget_id)
            if i >= 0:
                self._trigger.setCurrentIndex(i)
        i = self._event.findText(t.trigger_event)
        if i >= 0:
            self._event.setCurrentIndex(i)
        i = self._logic.findText(t.condition_logic)
        if i >= 0:
            self._logic.setCurrentIndex(i)
        for c in t.conditions:
            self._add_condition_item(c)

    def _add_condition_item(self, cond: Condition):
        item = QListWidgetItem(cond.describe())
        item.setData(Qt.ItemDataRole.UserRole, cond)
        self._cond_list.addItem(item)

    def _add_condition(self):
        if self._c_widget.count() == 0:
            return
        cond = Condition(
            widget_id=self._c_widget.currentData(),
            widget_name=self._c_widget.currentText(),
            property=self._c_prop.currentText(),
            operator=self._c_op.currentText(),
            value=self._c_value.text(),
        )
        self._add_condition_item(cond)
        self._c_value.clear()

    def _del_condition(self):
        row = self._cond_list.currentRow()
        if row >= 0:
            self._cond_list.takeItem(row)

    def _save(self):
        src = self._source.currentData()
        tgt = self._target.currentData()
        if src == tgt:
            QMessageBox.warning(self, "Correlación", "La página origen y destino no pueden ser la misma.")
            return
        if self._trigger.count() == 0:
            QMessageBox.warning(self, "Correlación",
                                "La página origen no tiene widgets que puedan disparar la navegación.")
            return
        t = self._transition
        t.name = self._name.text() or "Transición"
        t.source_page_id = src
        t.target_page_id = tgt
        t.trigger_widget_id = self._trigger.currentData()
        t.trigger_widget_name = self._trigger.currentText().split(" (")[0]
        t.trigger_event = self._event.currentText()
        t.condition_logic = self._logic.currentText()
        t.conditions = [self._cond_list.item(i).data(Qt.ItemDataRole.UserRole)
                        for i in range(self._cond_list.count())]
        self.result_transition = t
        self.accept()
