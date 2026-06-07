"""
Python AST parser — converts existing Python UI code into WidgetNodes.
Supports basic detection of PySide6, PyQt6, Tkinter, CustomTkinter widgets.
"""
from __future__ import annotations
import ast
from pathlib import Path
from raccforge.models.ui_model import WidgetNode, PageModel


_PYSIDE6_REVERSE = {v: k for k, v in {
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
    "Calendar": "QCalendarWidget",
}.items()}

_TK_REVERSE = {
    "Button": "tk.Button",
    "Label": "tk.Label",
    "LineEdit": "tk.Entry",
    "TextEdit": "tk.Text",
    "ComboBox": "ttk.Combobox",
    "CheckBox": "tk.Checkbutton",
    "Frame": "tk.Frame",
}


class ASTParser:
    """
    Lightweight heuristic parser.
    Full fidelity requires running the code; this covers common patterns.
    """

    def __init__(self, framework_hint: str = "pyside6"):
        self.framework_hint = framework_hint
        self._nodes: list[WidgetNode] = []

    def parse_file(self, path: Path) -> PageModel:
        source = Path(path).read_text(encoding="utf-8")
        return self.parse_source(source, name=path.stem)

    def parse_source(self, source: str, name: str = "Imported") -> PageModel:
        try:
            tree = ast.parse(source)
        except SyntaxError as e:
            raise ValueError(f"Syntax error in source: {e}") from e

        page = PageModel(name=name)
        self._nodes = []
        self._visit_module(tree, page.root)
        return page

    def _visit_module(self, tree: ast.Module, root: WidgetNode):
        for node in ast.walk(tree):
            if isinstance(node, ast.Assign):
                self._try_extract_assignment(node, root)

    def _try_extract_assignment(self, node: ast.Assign, root: WidgetNode):
        if not isinstance(node.value, ast.Call):
            return

        call = node.value
        class_name = self._resolve_call_name(call)
        widget_type = self._map_class_name(class_name)
        if widget_type is None:
            return

        var_name = self._get_assign_target(node)
        if var_name is None:
            return

        var_name = var_name.lstrip("self.")
        widget = WidgetNode(
            widget_type=widget_type,
            framework_hint=self.framework_hint,
            name=var_name,
        )
        self._extract_geometry_from_calls(widget, node)
        root.add_child(widget)

    def _resolve_call_name(self, call: ast.Call) -> str:
        if isinstance(call.func, ast.Attribute):
            return f"{self._get_name(call.func.value)}.{call.func.attr}"
        if isinstance(call.func, ast.Name):
            return call.func.id
        return ""

    def _get_name(self, node) -> str:
        if isinstance(node, ast.Name):
            return node.id
        if isinstance(node, ast.Attribute):
            return f"{self._get_name(node.value)}.{node.attr}"
        return ""

    def _get_assign_target(self, node: ast.Assign) -> str | None:
        if not node.targets:
            return None
        t = node.targets[0]
        if isinstance(t, ast.Attribute):
            return f"self.{t.attr}"
        if isinstance(t, ast.Name):
            return t.id
        return None

    def _map_class_name(self, class_name: str) -> str | None:
        lookups = [
            ("QPushButton", "Button"), ("QLabel", "Label"), ("QLineEdit", "LineEdit"),
            ("QTextEdit", "TextEdit"), ("QComboBox", "ComboBox"), ("QCheckBox", "CheckBox"),
            ("QRadioButton", "RadioButton"), ("QSlider", "Slider"), ("QSpinBox", "SpinBox"),
            ("QProgressBar", "ProgressBar"), ("QFrame", "Frame"), ("QGroupBox", "GroupBox"),
            ("QListWidget", "ListWidget"), ("QTreeWidget", "TreeView"),
            ("QTableWidget", "TableView"), ("QScrollArea", "ScrollArea"),
            ("QTabWidget", "TabWidget"), ("QCalendarWidget", "Calendar"),
            ("tk.Button", "Button"), ("tk.Label", "Label"), ("tk.Entry", "LineEdit"),
            ("tk.Text", "TextEdit"), ("ttk.Combobox", "ComboBox"),
            ("tk.Frame", "Frame"), ("tk.LabelFrame", "GroupBox"),
            ("ctk.CTkButton", "Button"), ("ctk.CTkLabel", "Label"),
            ("ctk.CTkEntry", "LineEdit"), ("ctk.CTkFrame", "Frame"),
            ("ctk.CTkComboBox", "ComboBox"), ("ctk.CTkCheckBox", "CheckBox"),
            ("ctk.CTkSlider", "Slider"), ("ctk.CTkProgressBar", "ProgressBar"),
        ]
        for qt_name, widget_type in lookups:
            if qt_name in class_name or class_name.endswith(qt_name.split(".")[-1]):
                return widget_type
        return None

    def _extract_geometry_from_calls(self, widget: WidgetNode, assign_node: ast.Assign):
        # Heuristic: look for .setGeometry or .place calls nearby (limited without full AST walk)
        # For a real project, we'd walk the full function body.
        pass
