"""
CustomTkinter code exporter.
"""
from __future__ import annotations
from pathlib import Path
from raccforge.exporters.base_exporter import BaseExporter
from raccforge.models.ui_model import WidgetNode, PageModel


_WIDGET_MAP = {
    "Frame": "ctk.CTkFrame",
    "Button": "ctk.CTkButton",
    "Label": "ctk.CTkLabel",
    "LineEdit": "ctk.CTkEntry",
    "TextEdit": "ctk.CTkTextbox",
    "ComboBox": "ctk.CTkComboBox",
    "CheckBox": "ctk.CTkCheckBox",
    "RadioButton": "ctk.CTkRadioButton",
    "Slider": "ctk.CTkSlider",
    "SpinBox": "ctk.CTkEntry",
    "ProgressBar": "ctk.CTkProgressBar",
    "Switch": "ctk.CTkSwitch",
    "ScrollArea": "ctk.CTkScrollableFrame",
    "TabWidget": "ctk.CTkTabview",
    "ImageLabel": "ctk.CTkLabel",
    "Separator": "ctk.CTkFrame",
}


class CustomTkinterExporter(BaseExporter):
    framework_id = "customtkinter"
    display_name = "CustomTkinter"
    pip_package = "customtkinter"

    def export(self, output_dir: Path):
        from raccforge.exporters.tk_navigation_codegen import (
            needs_navigation, generate_navigation_project, CTK_DIALECT,
        )
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        if needs_navigation(self.project):
            self._write_project_structure(output_dir)
            files = generate_navigation_project(self.project, CTK_DIALECT)
            for filename, source in files.items():
                (output_dir / filename).write_text(source, encoding="utf-8")
            self._write_dev_environment(output_dir)
            return
        super().export(output_dir)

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
            f"import customtkinter as ctk\n"
            f"from {module_name} import {class_name}\n\n\n"
            f"def main():\n"
            f"    ctk.set_appearance_mode('dark')\n"
            f"    ctk.set_default_color_theme('blue')\n"
            f"    app = {class_name}()\n"
            f"    app.mainloop()\n\n\n"
            f"if __name__ == '__main__':\n"
            f"    main()\n"
        )
        (output_dir / "main.py").write_text(code, encoding="utf-8")

    def _write_project_structure(self, output_dir: Path):
        req = output_dir / "requirements.txt"
        req.write_text("customtkinter>=5.2.0\n", encoding="utf-8")

    def _generate_page(self, page: PageModel, class_name: str) -> str:
        setup_lines: list[str] = []

        def visit(node: WidgetNode, parent_var: str):
            if node.widget_type == "Window":
                for child in node.children:
                    visit(child, "self")
                return
            ctk_class = _WIDGET_MAP.get(node.widget_type, "ctk.CTkFrame")
            var = self._sanitize_name(node.name)
            props = node.properties
            kwargs = [f"master={parent_var}"]
            if "text" in props:
                kwargs.append(f"text='{props['text']}'")
            if "fg_color" in props:
                kwargs.append(f"fg_color='{props['fg_color']}'")
            if "corner_radius" in props:
                kwargs.append(f"corner_radius={props['corner_radius']}")
            setup_lines.append(f"        self.{var} = {ctk_class}({', '.join(kwargs)})")
            x, y, w, h = int(node.x), int(node.y), int(node.width), int(node.height)
            setup_lines.append(f"        self.{var}.place(x={x}, y={y}, relwidth=None)")
            setup_lines.append(f"        self.{var}.configure(width={w}, height={h})")
            for child in node.children:
                visit(child, f"self.{var}")

        visit(page.root, "self")
        w, h = int(page.width), int(page.height)
        lines = [
            "import customtkinter as ctk",
            "",
            "",
            f"class {class_name}(ctk.CTk):",
            "    def __init__(self):",
            "        super().__init__()",
            f"        self.title('{page.name}')",
            f"        self.geometry('{w}x{h}')",
            "        self._setup_ui()",
            "",
            "    def _setup_ui(self):",
        ]
        if setup_lines:
            lines.extend(setup_lines)
        else:
            lines.append("        pass")
        return "\n".join(lines) + "\n"
