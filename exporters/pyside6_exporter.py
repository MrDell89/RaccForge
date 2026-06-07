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

    def _write_project_structure(self, output_dir: Path):
        req = output_dir / "requirements.txt"
        req.write_text("PySide6>=6.6.0\n", encoding="utf-8")

        vscode_dir = output_dir / ".vscode"
        vscode_dir.mkdir(exist_ok=True)
        settings = {
            "python.defaultInterpreterPath": "${workspaceFolder}/venv/Scripts/python.exe",
            "editor.formatOnSave": True,
        }
        import json
        (vscode_dir / "settings.json").write_text(
            json.dumps(settings, indent=2), encoding="utf-8"
        )

    def _export_page(self, page: PageModel, output_dir: Path):
        class_name = self._sanitize_name(page.name).title().replace("_", "")
        filename = self._sanitize_name(page.name).lower() + ".py"
        code = self._generate_page_class(page, class_name)
        (output_dir / filename).write_text(code, encoding="utf-8")

    def _write_main(self, output_dir: Path):
        first_page = self.project.pages[0]
        class_name = self._sanitize_name(first_page.name).title().replace("_", "")
        module_name = self._sanitize_name(first_page.name).lower()
        code = (
            f"import sys\n"
            f"from PySide6.QtWidgets import QApplication\n"
            f"from {module_name} import {class_name}\n\n\n"
            f"def main():\n"
            f"    app = QApplication(sys.argv)\n"
            f"    window = {class_name}()\n"
            f"    window.show()\n"
            f"    sys.exit(app.exec())\n\n\n"
            f"if __name__ == '__main__':\n"
            f"    main()\n"
        )
        (output_dir / "main.py").write_text(code, encoding="utf-8")

    # ------------------------------------------------------------------ codegen

    def _generate_page_class(self, page: PageModel, class_name: str) -> str:
        collected_widgets: list[str] = []
        collected_imports: set[str] = {"QMainWindow", "QWidget"}
        setup_lines: list[str] = []

        def visit(node: WidgetNode, parent_var: str):
            if node.widget_type == "Window":
                for child in node.children:
                    visit(child, "central_widget")
                return

            qt_class = _WIDGET_MAP.get(node.widget_type, "QWidget")
            collected_imports.add(qt_class)
            var = self._sanitize_name(node.name)
            setup_lines.append(f"        self.{var} = {qt_class}(self.{parent_var})")
            setup_lines.extend(self._apply_geometry(node, var))
            setup_lines.extend(self._apply_properties(node, var, qt_class))

            for child in node.children:
                visit(child, var)

        visit(page.root, "central_widget")

        widgets_import = ", ".join(sorted(collected_imports))
        w, h = int(page.width), int(page.height)

        lines = [
            f"from PySide6.QtWidgets import ({widgets_import})",
            "from PySide6.QtCore import Qt",
            "from PySide6.QtGui import QFont",
            "",
            "",
            f"class {class_name}(QMainWindow):",
            f"    def __init__(self, parent=None):",
            f"        super().__init__(parent)",
            f"        self.setWindowTitle('{page.name}')",
            f"        self.resize({w}, {h})",
            f"        self.central_widget = QWidget(self)",
            f"        self.setCentralWidget(self.central_widget)",
            "        self._setup_ui()",
            "",
            "    def _setup_ui(self):",
        ]

        if setup_lines:
            lines.extend(setup_lines)
        else:
            lines.append("        pass")

        return "\n".join(lines) + "\n"

    def _apply_geometry(self, node: WidgetNode, var: str) -> list[str]:
        x, y, w, h = int(node.x), int(node.y), int(node.width), int(node.height)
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
        if node.widget_type == "Separator":
            orient = props.get("orientation", "horizontal")
            if orient == "horizontal":
                lines.append(f"        self.{var}.setFrameShape(QFrame.Shape.HLine)")
            else:
                lines.append(f"        self.{var}.setFrameShape(QFrame.Shape.VLine)")
            lines.append(f"        self.{var}.setFrameShadow(QFrame.Shadow.Sunken)")
        return lines
