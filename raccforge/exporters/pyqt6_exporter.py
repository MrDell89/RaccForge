"""
PyQt6 code exporter — mirrors PySide6 with PyQt6 import paths.
"""
from __future__ import annotations
from pathlib import Path
from raccforge.exporters.pyside6_exporter import PySide6Exporter
from raccforge.models.ui_model import PageModel


class PyQt6Exporter(PySide6Exporter):
    framework_id = "pyqt6"
    display_name = "PyQt6"
    pip_package = "PyQt6"

    def _write_project_structure(self, output_dir: Path):
        req = output_dir / "requirements.txt"
        req.write_text("PyQt6>=6.6.0\n", encoding="utf-8")
        from raccforge.utils.asset_manager import AssetManager
        AssetManager.copy_assets_to(output_dir)

    def _generate_page_class(self, page: PageModel, class_name: str) -> str:
        code = super()._generate_page_class(page, class_name)
        return code.replace("from PySide6.", "from PyQt6.")

    def _write_main(self, output_dir: Path):
        first = self.project.pages[0]
        class_name = self._sanitize_name(first.name).title().replace("_", "")
        module_name = self._sanitize_name(first.name).lower()
        code = (
            f"import sys\n"
            f"from PyQt6.QtWidgets import QApplication\n"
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
