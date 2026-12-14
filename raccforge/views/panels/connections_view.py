"""
Connections / Correlation diagram — Power Pivot–style view where each PAGE is a
box and each TRANSITION is a link line between two pages. Includes a "link mode"
to draw a correlation by dragging from one page to another.
"""
from __future__ import annotations
import math
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGraphicsView, QGraphicsScene,
    QGraphicsItem, QGraphicsRectItem, QGraphicsTextItem, QPushButton, QLabel,
    QGraphicsPathItem, QMenu, QMessageBox,
)
from PySide6.QtCore import Qt, QRectF, QPointF
from PySide6.QtGui import (
    QPainter, QPen, QBrush, QColor, QFont, QPainterPath, QPolygonF,
)

from raccforge.core.registry import registry
from raccforge.core.event_bus import bus
from raccforge.models.navigation import Transition


# ---------------------------------------------------------------------------- box

class PageBox(QGraphicsRectItem):
    """A draggable box representing a page, like the Power Pivot table boxes."""
    WIDTH = 200
    HEADER_H = 34
    ROW_H = 26

    def __init__(self, page, view: "ConnectionsView"):
        self._page = page
        self._view = view
        widgets = [n for n in page.root.flat_list() if n.widget_type != "Window"][:5]
        self._rows = widgets
        height = self.HEADER_H + max(1, len(widgets)) * self.ROW_H + 8
        super().__init__(0, 0, self.WIDTH, height)
        self.setFlags(
            QGraphicsItem.GraphicsItemFlag.ItemIsMovable |
            QGraphicsItem.GraphicsItemFlag.ItemIsSelectable |
            QGraphicsItem.GraphicsItemFlag.ItemSendsScenePositionChanges
        )
        self.setAcceptHoverEvents(True)
        self._hovered = False

    @property
    def page(self):
        return self._page

    def link_anchor_right(self) -> QPointF:
        r = self.sceneBoundingRect()
        return QPointF(r.right(), r.center().y())

    def link_anchor_left(self) -> QPointF:
        r = self.sceneBoundingRect()
        return QPointF(r.left(), r.center().y())

    def hoverEnterEvent(self, e):
        self._hovered = True
        self.update()

    def hoverLeaveEvent(self, e):
        self._hovered = False
        self.update()

    def paint(self, painter: QPainter, option, widget=None):
        r = self.rect()
        link_mode = self._view.link_mode
        # Body
        painter.setBrush(QBrush(QColor("#FFFFFF")))
        border = "#1B6EC2" if (self._hovered and link_mode) else "#7FBF7F"
        painter.setPen(QPen(QColor(border), 2 if self._hovered else 1))
        painter.drawRoundedRect(r, 6, 6)

        # Header
        header_rect = QRectF(r.x(), r.y(), r.width(), self.HEADER_H)
        painter.setBrush(QBrush(QColor("#F3F8F3")))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(header_rect, 6, 6)
        painter.fillRect(QRectF(r.x(), r.y() + self.HEADER_H - 8, r.width(), 8),
                         QColor("#F3F8F3"))

        painter.setPen(QPen(QColor("#2E7D32")))
        painter.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        painter.drawText(QRectF(r.x() + 30, r.y(), r.width() - 34, self.HEADER_H),
                         Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
                         self._page.name)
        # grid icon
        painter.setPen(QPen(QColor("#2E7D32"), 1.4))
        ix, iy = r.x() + 10, r.y() + self.HEADER_H / 2 - 6
        painter.drawRect(QRectF(ix, iy, 12, 12))
        painter.drawLine(int(ix), int(iy + 6), int(ix + 12), int(iy + 6))
        painter.drawLine(int(ix + 6), int(iy), int(ix + 6), int(iy + 12))

        # Rows (widget names)
        painter.setFont(QFont("Segoe UI", 9))
        y = r.y() + self.HEADER_H + 4
        if self._rows:
            for node in self._rows:
                painter.setPen(QPen(QColor("#555555")))
                painter.drawText(QRectF(r.x() + 14, y, r.width() - 18, self.ROW_H),
                                 Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
                                 f"{node.name}")
                y += self.ROW_H
        else:
            painter.setPen(QPen(QColor("#AAAAAA")))
            painter.drawText(QRectF(r.x() + 14, y, r.width() - 18, self.ROW_H),
                             Qt.AlignmentFlag.AlignVCenter, "(sin widgets)")

    def itemChange(self, change, value):
        if change == QGraphicsItem.GraphicsItemChange.ItemScenePositionHasChanged:
            self._view.redraw_links()
        return super().itemChange(change, value)

    def mousePressEvent(self, e):
        if self._view.link_mode:
            self._view.handle_link_click(self)
            e.accept()
            return
        super().mousePressEvent(e)


# ---------------------------------------------------------------------------- view

class ConnectionsView(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.link_mode = False
        self._link_source: PageBox | None = None
        self._boxes: dict[str, PageBox] = {}
        self._link_items: list[QGraphicsPathItem] = []
        self._setup_ui()

        bus.project_opened.connect(lambda _: self.rebuild())
        bus.widget_added.connect(lambda _: self.rebuild())
        bus.widget_removed.connect(lambda _: self.rebuild())

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(4)

        bar = QHBoxLayout()
        title = QLabel("Correlación entre pestañas")
        title.setFont(QFont("Arial", 10, QFont.Weight.Bold))
        bar.addWidget(title)
        bar.addStretch()

        self._link_btn = QPushButton("🔗 Vincular páginas")
        self._link_btn.setCheckable(True)
        self._link_btn.toggled.connect(self._toggle_link_mode)
        bar.addWidget(self._link_btn)

        edit_btn = QPushButton("Editar…")
        edit_btn.clicked.connect(self._edit_selected_transition)
        bar.addWidget(edit_btn)

        del_btn = QPushButton("Eliminar")
        del_btn.clicked.connect(self._delete_selected_transition)
        bar.addWidget(del_btn)
        layout.addLayout(bar)

        self._hint = QLabel("Activa «Vincular páginas» y haz clic en la página origen y luego "
                            "en la destino para crear una correlación (estilo Power Pivot).")
        self._hint.setStyleSheet("color: #888; font-size: 10px;")
        self._hint.setWordWrap(True)
        layout.addWidget(self._hint)

        self._scene = QGraphicsScene()
        self._scene.setBackgroundBrush(QColor("#FAFAFA"))
        self._view = QGraphicsView(self._scene)
        self._view.setRenderHint(QPainter.RenderHint.Antialiasing)
        layout.addWidget(self._view)

    # ------------------------------------------------------------------ build

    def rebuild(self):
        self._scene.clear()
        self._boxes.clear()
        self._link_items.clear()
        project = registry.project
        if not project:
            return
        # Lay out page boxes in a horizontal row with spacing
        x = 40
        for page in project.pages:
            box = PageBox(page, self)
            box.setPos(x, 60)
            self._scene.addItem(box)
            self._boxes[page.page_id] = box
            x += PageBox.WIDTH + 140
        self.redraw_links()

    def redraw_links(self):
        for item in self._link_items:
            self._scene.removeItem(item)
        self._link_items.clear()
        project = registry.project
        if not project:
            return
        for t in project.transitions:
            src = self._boxes.get(t.source_page_id)
            tgt = self._boxes.get(t.target_page_id)
            if not src or not tgt:
                continue
            self._draw_link(src, tgt, t)

    def _draw_link(self, src: PageBox, tgt: PageBox, transition: Transition):
        p1 = src.link_anchor_right()
        p2 = tgt.link_anchor_left()
        # If target is to the left, swap anchors
        if p2.x() < p1.x():
            p1 = src.link_anchor_left()
            p2 = tgt.link_anchor_right()

        path = QPainterPath(p1)
        mid_x = (p1.x() + p2.x()) / 2
        path.cubicTo(QPointF(mid_x, p1.y()), QPointF(mid_x, p2.y()), p2)

        item = QGraphicsPathItem(path)
        has_cond = bool(transition.conditions)
        color = QColor("#E0AF68") if has_cond else QColor("#1B6EC2")
        item.setPen(QPen(color, 2))
        item.setZValue(-1)
        item.setData(0, transition.transition_id)
        item.setToolTip(self._transition_tooltip(transition))
        self._scene.addItem(item)
        self._link_items.append(item)

        # Endpoint markers in Power Pivot style: '*' near source, '1' near target
        star = self._scene.addText("*")
        star.setDefaultTextColor(color)
        star.setPos(p1.x() + 4, p1.y() - 18)
        self._link_items.append(star)

        midpoint = path.pointAtPercent(0.5)
        badge = self._scene.addRect(midpoint.x() - 7, midpoint.y() - 7, 14, 14,
                                    QPen(color, 1.5), QBrush(QColor("#FFFFFF")))
        badge.setData(0, transition.transition_id)
        self._link_items.append(badge)

        one = self._scene.addText("1")
        one.setDefaultTextColor(color)
        one.setPos(p2.x() - 16, p2.y() - 18)
        self._link_items.append(one)

        # Label with transition name
        label = self._scene.addText(transition.name)
        label.setDefaultTextColor(QColor("#666666"))
        label.setFont(QFont("Segoe UI", 8))
        label.setPos(midpoint.x() - 20, midpoint.y() + 8)
        self._link_items.append(label)

    def _transition_tooltip(self, t: Transition) -> str:
        conds = "; ".join(c.describe() for c in t.conditions) or "sin condiciones"
        return (f"{t.name}\nDisparador: {t.trigger_widget_name}.{t.trigger_event}\n"
                f"Condiciones ({t.condition_logic}): {conds}")

    # ------------------------------------------------------------------ link mode

    def _toggle_link_mode(self, on: bool):
        self.link_mode = on
        self._link_source = None
        if on:
            self._hint.setText("MODO VINCULAR ACTIVO — clic en la página ORIGEN, luego en la DESTINO.")
            self._hint.setStyleSheet("color: #E0AF68; font-size: 10px; font-weight: bold;")
        else:
            self._hint.setText("Activa «Vincular páginas» y haz clic en la página origen y luego "
                               "en la destino para crear una correlación (estilo Power Pivot).")
            self._hint.setStyleSheet("color: #888; font-size: 10px;")
        for box in self._boxes.values():
            box.update()

    def handle_link_click(self, box: PageBox):
        if self._link_source is None:
            self._link_source = box
            self._hint.setText(f"Origen: {box.page.name}. Ahora haz clic en la página DESTINO.")
            return
        if box is self._link_source:
            return
        source_page = self._link_source.page
        target_page = box.page
        self._link_source = None
        self._link_btn.setChecked(False)
        self._open_transition_dialog(source_page, target_page)

    def _open_transition_dialog(self, source_page, target_page, transition=None):
        from raccforge.views.dialogs.transition_dialog import TransitionDialog
        dlg = TransitionDialog(self, transition=transition,
                               source_page=source_page, target_page=target_page)
        if dlg.exec():
            project = registry.project
            if transition is None:
                project.add_transition(dlg.result_transition)
                bus.status_message.emit("Correlación creada", 2500)
            self.redraw_links()

    # ------------------------------------------------------------------ edit/delete

    def _selected_transition_id(self) -> str | None:
        for item in self._scene.selectedItems():
            tid = item.data(0)
            if tid:
                return tid
        # fall back: first transition
        project = registry.project
        if project and project.transitions:
            return project.transitions[0].transition_id
        return None

    def _edit_selected_transition(self):
        project = registry.project
        if not project or not project.transitions:
            QMessageBox.information(self, "Correlaciones", "No hay correlaciones para editar.")
            return
        tid = self._selected_transition_id()
        t = next((x for x in project.transitions if x.transition_id == tid), None)
        if t:
            src = project.page_by_id(t.source_page_id)
            tgt = project.page_by_id(t.target_page_id)
            self._open_transition_dialog(src, tgt, transition=t)

    def _delete_selected_transition(self):
        project = registry.project
        if not project or not project.transitions:
            return
        tid = self._selected_transition_id()
        if tid and project.remove_transition(tid):
            self.redraw_links()
            bus.status_message.emit("Correlación eliminada", 2000)
