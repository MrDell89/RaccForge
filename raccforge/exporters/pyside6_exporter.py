"""
PySide6 code exporter.
Generates clean, modern PySide6 code from the Universal UI Model.
"""
from __future__ import annotations
from pathlib import Path
from raccforge.exporters.base_exporter import BaseExporter
from raccforge.models.ui_model import WidgetNode, PageModel
from raccforge.models.project_model import ProjectModel


_WIDGET_MAP = {
    "Frame": "QFrame",
    "Button": "QPushButton",
    "Label": "QLabel",
    "LineEdit": "QLineEdit",
    "TextEdit": "QTextEdit",
    "ComboBox": "QComboBox",
    "CheckBox": "QCheckBox",
    "RadioButton": "QRadioButton",
    "Slider": "QSlider",
    "SpinBox": "QSpinBox",
    "ProgressBar": "QProgressBar",
    "GroupBox": "QGroupBox",
    "TreeView": "QTreeWidget",
    "TableView": "QTableWidget",
    "ListWidget": "QListWidget",
    "ScrollArea": "QScrollArea",
    "TabWidget": "QTabWidget",
    "Splitter": "QSplitter",
    "MenuBar": "QMenuBar",
    "ToolBar": "QToolBar",
    "StatusBar": "QStatusBar",
    "Separator": "QFrame",
    "Calendar": "QCalendarWidget",
    "ImageLabel": "QLabel",
    "Switch": "QCheckBox",
    # Extended widgets
    "Hyperlink": "QLabel",
    "LCDNumber": "QLCDNumber",
    "Avatar": "QLabel",
    "Badge": "QLabel",
    "Dial": "QDial",
    "DateEdit": "QDateEdit",
    "TimeEdit": "QTimeEdit",
    "FontComboBox": "QFontComboBox",
    "ToolButton": "QToolButton",
    "CommandLinkButton": "QCommandLinkButton",
    "Card": "QFrame",
    "StackedWidget": "QStackedWidget",
    "Heading": "QLabel",
    "Paragraph": "QLabel",
    "SearchBar": "QLineEdit",
    "PlainTextEdit": "QPlainTextEdit",
    "DoubleSpinBox": "QDoubleSpinBox",
    "DateTimeEdit": "QDateTimeEdit",
    "ScrollBar": "QScrollBar",
    "ToolBox": "QToolBox",
    "Spacer": "QWidget",
}

_IMPORTS = {
    "QFrame", "QPushButton", "QLabel", "QLineEdit", "QTextEdit", "QComboBox",
    "QCheckBox", "QRadioButton", "QSlider", "QSpinBox", "QProgressBar",
    "QGroupBox", "QTreeWidget", "QTableWidget", "QListWidget", "QScrollArea",
    "QTabWidget", "QSplitter", "QMenuBar", "QToolBar", "QStatusBar",
    "QCalendarWidget",
}


class PySide6Exporter(BaseExporter):
    framework_id = "pyside6"
    display_name = "PySide6"
    pip_package = "PySide6"

    def _write_project_structure(self, output_dir: Path):
        req = output_dir / "requirements.txt"
        req.write_text("PySide6>=6.6.0\n", encoding="utf-8")

        # Copy all imported assets (images, icons) next to the code
        from raccforge.utils.asset_manager import AssetManager
        AssetManager.copy_assets_to(output_dir)

    def _export_page(self, page: PageModel, output_dir: Path):
        class_name = self._sanitize_name(page.name).title().replace("_", "")
        filename = self._sanitize_name(page.name).lower() + ".py"
        code = self._generate_page_class(page, class_name)
        (output_dir / filename).write_text(code, encoding="utf-8")

    def _write_main(self, output_dir: Path):
        # If there are transitions, generate a navigation controller that hosts
        # all pages in a QStackedWidget and main.py just launches it.
        if self.project.transitions:
            from raccforge.exporters.navigation_codegen import generate_navigation_module
            controller_src = generate_navigation_module(self.project)
            (output_dir / "app_controller.py").write_text(controller_src, encoding="utf-8")
            main_code = (
                "from app_controller import main\n\n"
                "if __name__ == '__main__':\n"
                "    main()\n"
            )
            (output_dir / "main.py").write_text(main_code, encoding="utf-8")
            return

        first_page = self.project.pages[0]
        class_name = self._sanitize_name(first_page.name).title().replace("_", "")
        module_name = self._sanitize_name(first_page.name).lower()
        theme_lines = ""
        if self.options.get("dark_theme"):
            theme_lines = (
                "    import os\n"
                "    qss = os.path.join(os.path.dirname(__file__), 'theme.qss')\n"
                "    if os.path.exists(qss):\n"
                "        with open(qss, encoding='utf-8') as f:\n"
                "            app.setStyleSheet(f.read())\n"
            )
        code = (
            f"import sys\n"
            f"from PySide6.QtWidgets import QApplication\n"
            f"from {module_name} import {class_name}\n\n\n"
            f"def main():\n"
            f"    app = QApplication(sys.argv)\n"
            f"{theme_lines}"
            f"    window = {class_name}()\n"
            f"    window.show()\n"
            f"    sys.exit(app.exec())\n\n\n"
            f"if __name__ == '__main__':\n"
            f"    main()\n"
        )
        (output_dir / "main.py").write_text(code, encoding="utf-8")

    # ------------------------------------------------------------------ codegen

    def _generate_page_class(self, page: PageModel, class_name: str) -> str:
        from raccforge.exporters.navigation_codegen import (
            generate_event_handlers, collect_event_methods, generate_signal_connections,
        )
        collected_imports: set[str] = {"QMainWindow", "QWidget"}
        setup_lines: list[str] = []
        event_methods: list[str] = []
        connection_nodes: list[WidgetNode] = []
        var_lookup: dict[str, str] = {}

        def visit(node: WidgetNode, parent_var: str, px: float, py: float):
            if node.widget_type == "Window":
                for child in node.children:
                    visit(child, "central_widget", 0.0, 0.0)
                return

            qt_class = _WIDGET_MAP.get(node.widget_type, "QWidget")
            collected_imports.add(qt_class)
            var = self._sanitize_name(node.name)
            var_lookup[node.node_id] = var
            setup_lines.append(f"        self.{var} = {qt_class}(self.{parent_var})")
            # Geometry is relative to the parent container (correct nesting)
            setup_lines.extend(self._apply_geometry(node, var, px, py))
            setup_lines.extend(self._apply_properties(node, var, qt_class))

            # Wire any custom event handlers
            if node.events:
                setup_lines.extend(generate_event_handlers(var, node))
                event_methods.extend(collect_event_methods(node))
            if getattr(node, "signal_connections", None):
                connection_nodes.append(node)

            for child in node.children:
                visit(child, var, node.x, node.y)

        visit(page.root, "central_widget", 0.0, 0.0)

        # Emit signal→slot connections after all widgets exist
        if connection_nodes:
            setup_lines.append("        # --- Conexiones señal -> slot ---")
            for node in connection_nodes:
                setup_lines.extend(generate_signal_connections(node, var_lookup))

        widgets_import = ", ".join(sorted(collected_imports))
        w, h = int(page.width), int(page.height)

        # Background styling for the central widget
        bg_line = self._page_background_line(page)

        lines = [
            f"from PySide6.QtWidgets import ({widgets_import})",
            "from PySide6.QtCore import Qt",
            "from PySide6.QtGui import QFont, QPixmap, QIcon, QColor",
            "from PySide6.QtWidgets import QGraphicsDropShadowEffect",
            "",
            "",
            f"class {class_name}(QMainWindow):",
            f"    def __init__(self, parent=None):",
            f"        super().__init__(parent)",
            f"        self.setWindowTitle('{page.name}')",
            f"        self.resize({w}, {h})",
            f"        self.central_widget = QWidget(self)",
            f"        self.setCentralWidget(self.central_widget)",
        ]
        if bg_line:
            lines.append(bg_line)
        lines += ["        self._setup_ui()", "", "    def _setup_ui(self):"]

        if setup_lines:
            lines.extend(setup_lines)
        else:
            lines.append("        pass")

        result = "\n".join(lines) + "\n"
        if event_methods:
            result += "\n" + "\n\n".join(event_methods) + "\n"
        return result

    def _page_background_line(self, page: PageModel) -> str:
        mode = getattr(page, "background_mode", "color")
        if mode == "gradient":
            c1 = page.background_color
            c2 = getattr(page, "gradient_end_color", "#FFFFFF")
            grad = (f"qlineargradient(x1:0, y1:0, x2:1, y2:1, "
                    f"stop:0 {c1}, stop:1 {c2})")
            return (f"        self.central_widget.setStyleSheet("
                    f"'QWidget {{ background: {grad}; }}')")
        if mode == "image" and getattr(page, "background_image", ""):
            from raccforge.utils.asset_manager import AssetManager
            rel = AssetManager.export_relpath(page.background_image)
            return (f"        self.central_widget.setStyleSheet("
                    f"'QWidget {{ background-image: url({rel}); }}')")
        return (f"        self.central_widget.setStyleSheet("
                f"'QWidget {{ background-color: {page.background_color}; }}')")

    def _apply_geometry(self, node: WidgetNode, var: str,
                        px: float = 0.0, py: float = 0.0) -> list[str]:
        x = int(node.x - px)
        y = int(node.y - py)
        w, h = int(node.width), int(node.height)
        return [f"        self.{var}.setGeometry({x}, {y}, {w}, {h})"]

    def _apply_properties(self, node: WidgetNode, var: str, qt_class: str) -> list[str]:
        props = node.properties
        lines = []
        if "text" in props and props["text"]:
            text = str(props["text"]).replace("'", "\\'")
            lines.append(f"        self.{var}.setText('{text}')")
        if "placeholder" in props and props["placeholder"]:
            ph = str(props["placeholder"]).replace("'", "\\'")
            lines.append(f"        self.{var}.setPlaceholderText('{ph}')")
        if props.get("enabled") is False:
            lines.append(f"        self.{var}.setEnabled(False)")
        if props.get("visible") is False:
            lines.append(f"        self.{var}.setVisible(False)")
        if props.get("read_only"):
            lines.append(f"        self.{var}.setReadOnly(True)")
        if "tooltip" in props and props["tooltip"]:
            tip = str(props["tooltip"]).replace("'", "\\'")
            lines.append(f"        self.{var}.setToolTip('{tip}')")
        if "font_size" in props or "font_bold" in props or "font_family" in props:
            family = props.get("font_family", "Arial")
            size = props.get("font_size", 12)
            bold = props.get("font_bold", False)
            bold_str = "True" if bold else "False"
            lines.append(f"        _font_{var} = QFont('{family}', {size})")
            lines.append(f"        _font_{var}.setBold({bold_str})")
            lines.append(f"        self.{var}.setFont(_font_{var})")
        # Italic / underline
        if props.get("font_italic") or props.get("font_underline"):
            lines.append(f"        _f = self.{var}.font()")
            if props.get("font_italic"):
                lines.append(f"        _f.setItalic(True)")
            if props.get("font_underline"):
                lines.append(f"        _f.setUnderline(True)")
            lines.append(f"        self.{var}.setFont(_f)")

        # Images from the asset manager (ImageLabel / Avatar)
        if props.get("image_path"):
            from raccforge.utils.asset_manager import AssetManager
            rel = AssetManager.export_relpath(props["image_path"])
            lines.append(f"        self.{var}.setPixmap(QPixmap('{rel}').scaled("
                         f"self.{var}.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))")
            lines.append(f"        self.{var}.setScaledContents(True)")
        # Icons for buttons / tool buttons
        if props.get("icon"):
            from raccforge.utils.asset_manager import AssetManager
            rel = AssetManager.export_relpath(props["icon"])
            lines.append(f"        self.{var}.setIcon(QIcon('{rel}'))")

        # Hyperlink behaviour
        if node.widget_type == "Hyperlink":
            url = str(props.get("url", "")).replace("'", "\\'")
            text = str(props.get("text", "link")).replace("'", "\\'")
            lines.append(f"        self.{var}.setText('<a href=\"{url}\">{text}</a>')")
            lines.append(f"        self.{var}.setOpenExternalLinks(True)")

        # CommandLinkButton description
        if node.widget_type == "CommandLinkButton" and props.get("description"):
            desc = str(props["description"]).replace("'", "\\'")
            lines.append(f"        self.{var}.setDescription('{desc}')")

        # ComboBox / ListWidget items
        if node.widget_type in ("ComboBox",) and props.get("items"):
            items = [i for i in str(props["items"]).splitlines() if i.strip()]
            if items:
                py_list = ", ".join(repr(i) for i in items)
                lines.append(f"        self.{var}.addItems([{py_list}])")
            if props.get("editable"):
                lines.append(f"        self.{var}.setEditable(True)")
        if node.widget_type in ("ListWidget",) and props.get("items"):
            items = [i for i in str(props["items"]).splitlines() if i.strip()]
            if items:
                py_list = ", ".join(repr(i) for i in items)
                lines.append(f"        self.{var}.addItems([{py_list}])")

        # Checkable widgets
        if node.widget_type in ("CheckBox", "RadioButton", "Switch") and props.get("checked"):
            lines.append(f"        self.{var}.setChecked(True)")

        # Label alignment / word wrap
        if node.widget_type in ("Label", "Heading", "Paragraph", "ImageLabel"):
            align = props.get("alignment")
            amap = {"left": "Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter",
                    "center": "Qt.AlignmentFlag.AlignCenter",
                    "right": "Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter",
                    "justify": "Qt.AlignmentFlag.AlignJustify"}
            if align in amap:
                lines.append(f"        self.{var}.setAlignment({amap[align]})")
            if props.get("word_wrap") or node.widget_type == "Paragraph":
                lines.append(f"        self.{var}.setWordWrap(True)")

        # Max length
        if node.widget_type in ("LineEdit", "SearchBar") and props.get("max_length"):
            lines.append(f"        self.{var}.setMaxLength({int(props['max_length'])})")

        # Decimal spin box
        if node.widget_type == "DoubleSpinBox":
            if "minimum" in props:
                lines.append(f"        self.{var}.setMinimum({float(props['minimum'])})")
            if "maximum" in props:
                lines.append(f"        self.{var}.setMaximum({float(props['maximum'])})")
            if "value" in props:
                lines.append(f"        self.{var}.setValue({float(props['value'])})")

        # Numeric value widgets
        if node.widget_type in ("LCDNumber", "Dial", "Slider", "SpinBox", "ProgressBar"):
            if "value" in props:
                if node.widget_type == "LCDNumber":
                    lines.append(f"        self.{var}.display({int(props.get('value', 0))})")
                else:
                    lines.append(f"        self.{var}.setValue({int(props.get('value', 0))})")
            if "minimum" in props and node.widget_type != "LCDNumber":
                lines.append(f"        self.{var}.setMinimum({int(props['minimum'])})")
            if "maximum" in props and node.widget_type != "LCDNumber":
                lines.append(f"        self.{var}.setMaximum({int(props['maximum'])})")

        if node.widget_type == "Separator":
            orient = props.get("orientation", "horizontal")
            if orient == "horizontal":
                lines.append(f"        self.{var}.setFrameShape(QFrame.Shape.HLine)")
            else:
                lines.append(f"        self.{var}.setFrameShape(QFrame.Shape.VLine)")
            lines.append(f"        self.{var}.setFrameShadow(QFrame.Shadow.Sunken)")

        # Advanced visual styling via stylesheet
        style = self._build_stylesheet(node, qt_class)
        if style:
            lines.append(f"        self.{var}.setStyleSheet('{qt_class} {{ {style} }}')")

        # Drop shadow effect
        if props.get("shadow"):
            lines.append(f"        _shadow_{var} = QGraphicsDropShadowEffect()")
            lines.append(f"        _shadow_{var}.setBlurRadius(18)")
            lines.append(f"        _shadow_{var}.setOffset(0, 3)")
            lines.append(f"        _shadow_{var}.setColor(QColor(0, 0, 0, 80))")
            lines.append(f"        self.{var}.setGraphicsEffect(_shadow_{var})")

        # Opacity
        if "opacity" in props and props["opacity"] != 100:
            try:
                op = max(0.0, min(1.0, float(props["opacity"]) / 100.0))
                lines.append(f"        from PySide6.QtWidgets import QGraphicsOpacityEffect")
                lines.append(f"        _op_{var} = QGraphicsOpacityEffect()")
                lines.append(f"        _op_{var}.setOpacity({op})")
                lines.append(f"        self.{var}.setGraphicsEffect(_op_{var})")
            except (TypeError, ValueError):
                pass

        return lines

    def _build_stylesheet(self, node: WidgetNode, qt_class: str) -> str:
        props = node.properties
        decls = []
        # Skip bg/fg here for Hyperlink (uses rich text) and image widgets
        if props.get("bg_color") and node.widget_type not in ("Hyperlink",):
            decls.append(f"background-color: {props['bg_color']};")
        if props.get("fg_color"):
            decls.append(f"color: {props['fg_color']};")
        bw = props.get("border_width", 0)
        if bw and int(bw) > 0:
            bstyle = props.get("border_style", "solid")
            bcolor = props.get("border_color", "#CCCCCC")
            decls.append(f"border: {int(bw)}px {bstyle} {bcolor};")
        if "corner_radius" in props and int(props.get("corner_radius", 0)) > 0:
            decls.append(f"border-radius: {int(props['corner_radius'])}px;")
        if "padding" in props and int(props.get("padding", 0)) > 0:
            decls.append(f"padding: {int(props['padding'])}px;")
        return " ".join(decls)
