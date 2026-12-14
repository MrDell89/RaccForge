"""
Tkinter code exporter.
"""
from __future__ import annotations
from pathlib import Path
from raccforge.exporters.base_exporter import BaseExporter
from raccforge.models.ui_model import WidgetNode, PageModel


_WIDGET_MAP = {
    "Frame": "tk.Frame",
    "Button": "tk.Button",
    "Label": "tk.Label",
    "LineEdit": "tk.Entry",
    "TextEdit": "tk.Text",
    "ComboBox": "ttk.Combobox",
    "CheckBox": "tk.Checkbutton",
    "RadioButton": "tk.Radiobutton",
    "Slider": "tk.Scale",
    "SpinBox": "tk.Spinbox",
    "ProgressBar": "ttk.Progressbar",
    "ListWidget": "tk.Listbox",
    "TreeView": "ttk.Treeview",
    "TableView": "ttk.Treeview",
    "TabWidget": "ttk.Notebook",
    "GroupBox": "tk.LabelFrame",
    "Separator": "ttk.Separator",
    "MenuBar": "tk.Menu",
    "StatusBar": "tk.Label",
    "ImageLabel": "tk.Label",
}


class TkinterExporter(BaseExporter):
    framework_id = "tkinter"
    display_name = "Tkinter"
    pip_package = "tkinter (incluido en Python)"
    _dialect_name = "tkinter"

    def export(self, output_dir: Path):
        from raccforge.exporters.tk_navigation_codegen import (
            needs_navigation, generate_navigation_project, TK_DIALECT, CTK_DIALECT,
        )
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        if needs_navigation(self.project):
            # Frame-based navigable app (transitions / signal-slot connections)
            dialect = CTK_DIALECT if self._dialect_name == "customtkinter" else TK_DIALECT
            self._write_project_structure(output_dir)
            files = generate_navigation_project(self.project, dialect)
            for filename, source in files.items():
                (output_dir / filename).write_text(source, encoding="utf-8")
            self._write_dev_environment(output_dir)
            return
        # Otherwise fall back to the simple per-page generation
        super().export(output_dir)

    def _write_project_structure(self, output_dir: Path):
        # Tkinter ships with the standard library; requirements is a comment so
        # the generated setup scripts still work.
        (output_dir / "requirements.txt").write_text(
            "# Tkinter forma parte de la biblioteca estándar de Python.\n"
            "# No se requiere instalar dependencias.\n", encoding="utf-8")

    def _export_page(self, page: PageModel, output_dir: Path):
        class_name = self._sanitize_name(page.name).title().replace("_", "")
        filename = self._sanitize_name(page.name).lower() + ".py"
        code = self._generate_page(page, class_name)
        (output_dir / filename).write_text(code, encoding="utf-8")

    def _write_main(self, output_dir: Path):
        first = self.project.pages[0]
        class_name = self._sanitize_name(first.name).title().replace("_", "")
        module_name = self._sanitize_name(first.name).lower()
        code = (
            f"import tkinter as tk\n"
            f"from {module_name} import {class_name}\n\n\n"
            f"def main():\n"
            f"    root = tk.Tk()\n"
            f"    app = {class_name}(root)\n"
            f"    root.mainloop()\n\n\n"
            f"if __name__ == '__main__':\n"
            f"    main()\n"
        )
        (output_dir / "main.py").write_text(code, encoding="utf-8")

    def _generate_page(self, page: PageModel, class_name: str) -> str:
        setup_lines: list[str] = []
        use_ttk = False

        def visit(node: WidgetNode, parent_var: str):
            nonlocal use_ttk
            if node.widget_type == "Window":
                for child in node.children:
                    visit(child, "self.master")
                return
            tk_class = _WIDGET_MAP.get(node.widget_type, "tk.Frame")
            if tk_class.startswith("ttk."):
                use_ttk = True
            var = self._sanitize_name(node.name)
            setup_lines.append(f"        self.{var} = {tk_class}({parent_var})")
            x, y, w, h = int(node.x), int(node.y), int(node.width), int(node.height)
            setup_lines.append(f"        self.{var}.place(x={x}, y={y}, width={w}, height={h})")
            props = node.properties
            configure = {}
            if "text" in props:
                configure["text"] = f"'{props['text']}'"
            if "bg_color" in props:
                configure["bg"] = f"'{props['bg_color']}'"
            if "fg_color" in props:
                configure["fg"] = f"'{props['fg_color']}'"
            if configure:
                kv = ", ".join(f"{k}={v}" for k, v in configure.items())
                setup_lines.append(f"        self.{var}.configure({kv})")
            for child in node.children:
                visit(child, f"self.{var}")

        visit(page.root, "self.master")

        imports = ["import tkinter as tk"]
        if use_ttk:
            imports.append("import tkinter.ttk as ttk")
        imports_str = "\n".join(imports)
        w, h = int(page.width), int(page.height)

        lines = [
            imports_str,
            "",
            "",
            f"class {class_name}:",
            f"    def __init__(self, master):",
            f"        self.master = master",
            f"        master.title('{page.name}')",
            f"        master.geometry('{w}x{h}')",
            "        self._setup_ui()",
            "",
            "    def _setup_ui(self):",
        ]
        if setup_lines:
            lines.extend(setup_lines)
        else:
            lines.append("        pass")
        return "\n".join(lines) + "\n"
