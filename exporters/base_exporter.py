"""
Abstract base for all framework exporters.
"""
from __future__ import annotations
from abc import ABC, abstractmethod
from pathlib import Path
from raccforge.models.project_model import ProjectModel
from raccforge.models.ui_model import WidgetNode, PageModel


class BaseExporter(ABC):
    framework_id: str = "base"
    display_name: str = "Base"

    def __init__(self, project: ProjectModel):
        self.project = project

    def export(self, output_dir: Path):
        """Export all pages to output_dir."""
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        self._write_project_structure(output_dir)
        for page in self.project.pages:
            self._export_page(page, output_dir)
        self._write_main(output_dir)

    def _write_project_structure(self, output_dir: Path):
        """Optionally create requirements.txt, .vscode settings, etc."""

    @abstractmethod
    def _export_page(self, page: PageModel, output_dir: Path):
        """Generate Python file(s) for a single page."""

    @abstractmethod
    def _write_main(self, output_dir: Path):
        """Write the entry-point main.py."""

    # ------------------------------------------------------------------ helpers
    def _sanitize_name(self, name: str) -> str:
        import re
        name = re.sub(r"[^a-zA-Z0-9_]", "_", name)
        if name and name[0].isdigit():
            name = "_" + name
        return name or "widget"

    def _indent(self, code: str, level: int = 1, spaces: int = 4) -> str:
        prefix = " " * (spaces * level)
        return "\n".join(prefix + line if line.strip() else line
                         for line in code.splitlines())
