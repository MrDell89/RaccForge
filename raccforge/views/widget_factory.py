"""
Live widget factory — builds a REAL, interactive PySide6 widget from a
WidgetNode. Shared by the Live Preview panel and the Help widget reference
(visual examples), so both render widgets identically.
"""
from __future__ import annotations
from PySide6.QtWidgets import (
    QWidget, QLabel, QPushButton, QLineEdit, QTextEdit, QPlainTextEdit,
    QComboBox, QCheckBox, QRadioButton, QSlider, QSpinBox, QDoubleSpinBox,
    QProgressBar, QGroupBox, QListWidget, QFrame, QTableWidget, QTreeWidget,
    QCalendarWidget, QDial, QDateEdit, QTimeEdit, QDateTimeEdit, QFontComboBox,
    QToolButton, QCommandLinkButton, QLCDNumber, QScrollBar, QToolBox,
    QGraphicsDropShadowEffect,
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QColor

from raccforge.models.ui_model import WidgetNode


def render_widget(node: WidgetNode, parent: QWidget | None = None) -> QWidget | None:
    w = _create(node, parent)
    if w is None:
        return None
    _apply_common(node, w)
    return w


def _create(node: WidgetNode, parent) -> QWidget | None:
    t = node.widget_type
    p = node.properties
    text = str(p.get("text", ""))

    if t == "Button":
        return QPushButton(text or "Button", parent)
    if t == "ToolButton":
        b = QToolButton(parent); b.setText(text or "⚙"); return b
    if t == "CommandLinkButton":
        return QCommandLinkButton(text or "Continuar", str(p.get("description", "")), parent)
    if t in ("Label", "Heading", "Paragraph"):
        lbl = QLabel(text or node.widget_type, parent)
        align = p.get("alignment", "left")
        lbl.setAlignment({
            "left": Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
            "center": Qt.AlignmentFlag.AlignCenter,
            "right": Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight,
            "justify": Qt.AlignmentFlag.AlignJustify,
        }.get(align, Qt.AlignmentFlag.AlignLeft))
        if p.get("word_wrap") or t == "Paragraph":
            lbl.setWordWrap(True)
        return lbl
    if t in ("ImageLabel", "Avatar"):
        lbl = QLabel(parent)
        lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        from raccforge.utils.asset_manager import AssetManager
        from PySide6.QtGui import QPixmap
        key = p.get("image_path", "")
        path = AssetManager.resolve(key) if key else None
        if path:
            pix = QPixmap(str(path))
            if not pix.isNull():
                lbl.setPixmap(pix)
                lbl.setScaledContents(True)
                return lbl
        lbl.setText("🖼" if t == "ImageLabel" else "👤")
        lbl.setStyleSheet("background:#ddd; border-radius:%dpx;" % int(p.get("corner_radius", 8)))
        return lbl
    if t == "Hyperlink":
        url = p.get("url", "#"); txt = text or "enlace"
        lbl = QLabel(f'<a href="{url}">{txt}</a>', parent)
        lbl.setOpenExternalLinks(True)
        return lbl
    if t == "Badge":
        lbl = QLabel(text or "9+", parent)
        lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        return lbl
    if t == "LineEdit" or t == "SearchBar":
        le = QLineEdit(parent)
        le.setText(text)
        le.setPlaceholderText(str(p.get("placeholder", "Buscar..." if t == "SearchBar" else "")))
        if p.get("echo_mode") == "password":
            le.setEchoMode(QLineEdit.EchoMode.Password)
        return le
    if t == "TextEdit":
        te = QTextEdit(parent)
        if text:
            te.setPlainText(text)
        te.setPlaceholderText(str(p.get("placeholder", "")))
        return te
    if t == "PlainTextEdit":
        pe = QPlainTextEdit(parent)
        if text:
            pe.setPlainText(text)
        return pe
    if t == "ComboBox":
        cb = QComboBox(parent)
        cb.addItems([i for i in str(p.get("items", "")).splitlines() if i.strip()] or ["Opción 1", "Opción 2"])
        return cb
    if t == "FontComboBox":
        return QFontComboBox(parent)
    if t == "CheckBox":
        chk = QCheckBox(text or "Check", parent); chk.setChecked(bool(p.get("checked"))); return chk
    if t == "Switch":
        chk = QCheckBox(text or "Switch", parent); chk.setChecked(bool(p.get("checked"))); return chk
    if t == "RadioButton":
        rb = QRadioButton(text or "Option", parent); rb.setChecked(bool(p.get("checked"))); return rb
    if t == "Slider":
        s = QSlider(Qt.Orientation.Horizontal if p.get("orientation", "horizontal") == "horizontal"
                    else Qt.Orientation.Vertical, parent)
        s.setRange(int(p.get("minimum", 0)), int(p.get("maximum", 100)))
        s.setValue(int(p.get("value", 50))); return s
    if t == "ScrollBar":
        return QScrollBar(Qt.Orientation.Horizontal, parent)
    if t == "Dial":
        d = QDial(parent); d.setRange(int(p.get("minimum", 0)), int(p.get("maximum", 100)))
        d.setValue(int(p.get("value", 25))); d.setNotchesVisible(bool(p.get("notches_visible", True))); return d
    if t == "SpinBox":
        sp = QSpinBox(parent); sp.setRange(int(p.get("minimum", 0)), int(p.get("maximum", 99)))
        sp.setValue(int(p.get("value", 0))); return sp
    if t == "DoubleSpinBox":
        sp = QDoubleSpinBox(parent); sp.setRange(float(p.get("minimum", 0)), float(p.get("maximum", 99)))
        sp.setValue(float(p.get("value", 0))); return sp
    if t == "DateEdit":
        de = QDateEdit(parent); de.setCalendarPopup(bool(p.get("calendar_popup", True))); return de
    if t == "TimeEdit":
        return QTimeEdit(parent)
    if t == "DateTimeEdit":
        return QDateTimeEdit(parent)
    if t == "LCDNumber":
        l = QLCDNumber(parent); l.setDigitCount(int(p.get("digit_count", 5)))
        l.display(int(p.get("value", 0))); return l
    if t == "ProgressBar":
        pb = QProgressBar(parent); pb.setRange(int(p.get("minimum", 0)), int(p.get("maximum", 100)))
        pb.setValue(int(p.get("value", 50))); pb.setTextVisible(bool(p.get("text_visible", True))); return pb
    if t == "GroupBox":
        return QGroupBox(str(p.get("title", "Group")), parent)
    if t == "ListWidget":
        lw = QListWidget(parent)
        lw.addItems([i for i in str(p.get("items", "")).splitlines() if i.strip()] or ["Item 1", "Item 2", "Item 3"])
        return lw
    if t == "TableView":
        tbl = QTableWidget(int(p.get("row_count", 3)), int(p.get("column_count", 3)), parent)
        tbl.setAlternatingRowColors(bool(p.get("alternating_rows", True))); return tbl
    if t == "TreeView":
        tv = QTreeWidget(parent); tv.setHeaderHidden(not p.get("header_visible", True)); return tv
    if t == "Calendar":
        return QCalendarWidget(parent)
    if t == "ToolBox":
        return QToolBox(parent)
    if t == "Separator":
        f = QFrame(parent)
        f.setFrameShape(QFrame.Shape.HLine if p.get("orientation", "horizontal") == "horizontal"
                        else QFrame.Shape.VLine)
        f.setFrameShadow(QFrame.Shadow.Sunken); return f
    if t in ("Frame", "Card", "ScrollArea", "TabWidget", "Splitter", "StackedWidget",
             "MenuBar", "ToolBar", "StatusBar", "Spacer"):
        f = QFrame(parent); f.setFrameShape(QFrame.Shape.StyledPanel); return f
    f = QFrame(parent); f.setFrameShape(QFrame.Shape.Box); return f


def _apply_common(node: WidgetNode, w: QWidget):
    p = node.properties
    if any(k in p for k in ("font_size", "font_bold", "font_family", "font_italic", "font_underline")):
        font = QFont(str(p.get("font_family", "Arial")), int(p.get("font_size", 10)))
        font.setBold(bool(p.get("font_bold", False)))
        font.setItalic(bool(p.get("font_italic", False)))
        font.setUnderline(bool(p.get("font_underline", False)))
        w.setFont(font)

    styles = []
    if "bg_color" in p and node.widget_type not in ("Label", "Hyperlink"):
        styles.append(f"background-color: {p['bg_color']};")
    if "fg_color" in p:
        styles.append(f"color: {p['fg_color']};")
    if int(p.get("corner_radius", 0)) > 0:
        styles.append(f"border-radius: {int(p['corner_radius'])}px;")
    if int(p.get("border_width", 0)) > 0:
        styles.append(f"border: {int(p['border_width'])}px {p.get('border_style', 'solid')} "
                      f"{p.get('border_color', '#ccc')};")
    if int(p.get("padding", 0)) > 0:
        styles.append(f"padding: {int(p['padding'])}px;")
    if styles:
        w.setStyleSheet(f"{type(w).__name__} {{ {' '.join(styles)} }}")

    if p.get("tooltip"):
        w.setToolTip(str(p["tooltip"]))
    if p.get("enabled") is False:
        w.setEnabled(False)
    if p.get("read_only") and hasattr(w, "setReadOnly"):
        w.setReadOnly(True)
    if p.get("shadow"):
        eff = QGraphicsDropShadowEffect()
        eff.setBlurRadius(16); eff.setOffset(0, 3); eff.setColor(QColor(0, 0, 0, 80))
        w.setGraphicsEffect(eff)
