"""
Abstract base for all framework exporters.
"""
from __future__ import annotations
from abc import ABC, abstractmethod
from pathlib import Path
from raccforge.models.project_model import ProjectModel
from raccforge.models.ui_model import WidgetNode, PageModel


_DARK_QSS = """\
/* Tema oscuro generado por RaccForge */
QWidget { background-color: #1E1E1E; color: #DCDCDC; font-family: "Segoe UI", Arial; }
QPushButton { background:#3C3C3C; border:1px solid #555; border-radius:6px; padding:6px 14px; }
QPushButton:hover { background:#094771; border-color:#007ACC; }
QLineEdit, QTextEdit, QPlainTextEdit, QComboBox, QSpinBox, QDoubleSpinBox {
    background:#2D2D2D; border:1px solid #555; border-radius:4px; padding:4px; }
QProgressBar { border:1px solid #555; border-radius:4px; text-align:center; }
QProgressBar::chunk { background:#007ACC; border-radius:4px; }
"""


class BaseExporter(ABC):
    framework_id: str = "base"
    display_name: str = "Base"

    def __init__(self, project: ProjectModel):
        self.project = project
        # Optional generation flags, set by the export dialog:
        #   dark_theme, gitignore, readme (default True)
        self.options: dict = {}

    # pip package name required by this framework (override per exporter)
    pip_package: str = ""

    def export(self, output_dir: Path):
        """Export all pages to output_dir."""
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        self._write_project_structure(output_dir)
        for page in self.project.pages:
            self._export_page(page, output_dir)
        self._write_main(output_dir)
        # Always generate a ready-to-run dev environment so the project works
        # out of the box (this is what avoids the "No module named PySide6" pain).
        self._write_dev_environment(output_dir)
        self._write_extras(output_dir)

    def _write_extras(self, output_dir: Path):
        """Optional generation extras controlled by self.options."""
        if self.options.get("gitignore", True):
            (output_dir / ".gitignore").write_text(
                "# Python\n__pycache__/\n*.py[cod]\n*.egg-info/\n"
                ".venv/\nvenv/\nenv/\n.env\n\n# IDE\n.idea/\n*.swp\n\n"
                "# Build\nbuild/\ndist/\n*.spec\n", encoding="utf-8")
        if self.options.get("dark_theme") and self.framework_id in ("pyside6", "pyqt6"):
            (output_dir / "theme.qss").write_text(_DARK_QSS, encoding="utf-8")

    def _write_project_structure(self, output_dir: Path):
        """Optionally create requirements.txt, copy assets, etc."""

    # ------------------------------------------------------------------ dev env
    def _write_dev_environment(self, output_dir: Path):
        """
        Write .vscode/settings.json (pointing at .venv), cross-platform setup &
        run scripts that create .venv + install requirements, and a README.
        """
        import json
        pkg = self.pip_package or self.framework_id

        # .vscode interpreter -> .venv (Windows + Unix candidates)
        vscode_dir = output_dir / ".vscode"
        vscode_dir.mkdir(exist_ok=True)
        settings = {
            "python.defaultInterpreterPath": "${workspaceFolder}/.venv/Scripts/python.exe",
            "python.terminal.activateEnvironment": True,
            "editor.formatOnSave": True,
        }
        (vscode_dir / "settings.json").write_text(
            json.dumps(settings, indent=2), encoding="utf-8")

        # Windows setup
        (output_dir / "setup.bat").write_text(
            "@echo off\r\n"
            "echo Creando entorno virtual .venv ...\r\n"
            "python -m venv .venv\r\n"
            "call .venv\\Scripts\\activate.bat\r\n"
            "python -m pip install --upgrade pip\r\n"
            "pip install -r requirements.txt\r\n"
            "echo.\r\n"
            "echo Listo. Ejecuta run.bat para iniciar la app.\r\n"
            "pause\r\n",
            encoding="utf-8")

        # Windows run
        (output_dir / "run.bat").write_text(
            "@echo off\r\n"
            "if not exist .venv (\r\n"
            "  echo No existe .venv. Ejecutando setup.bat ...\r\n"
            "  call setup.bat\r\n"
            ")\r\n"
            "call .venv\\Scripts\\activate.bat\r\n"
            "python main.py\r\n",
            encoding="utf-8")

        # Unix setup + run
        (output_dir / "setup.sh").write_text(
            "#!/usr/bin/env bash\n"
            "set -e\n"
            "python3 -m venv .venv\n"
            "source .venv/bin/activate\n"
            "python -m pip install --upgrade pip\n"
            "pip install -r requirements.txt\n"
            "echo 'Listo. Ejecuta ./run.sh para iniciar la app.'\n",
            encoding="utf-8")
        (output_dir / "run.sh").write_text(
            "#!/usr/bin/env bash\n"
            "set -e\n"
            "[ -d .venv ] || ./setup.sh\n"
            "source .venv/bin/activate\n"
            "python main.py\n",
            encoding="utf-8")

        # README with copy-paste commands
        (output_dir / "README.md").write_text(self._readme_text(pkg), encoding="utf-8")

    def _readme_text(self, pkg: str) -> str:
        name = self.project.name
        return (
            f"# {name}\n\n"
            f"Proyecto generado con **RaccForge** ({self.display_name}).\n\n"
            "## Inicio rápido\n\n"
            "### Windows (PowerShell)\n"
            "```powershell\n"
            "python -m venv .venv\n"
            "& \".\\.venv\\Scripts\\python.exe\" -m pip install -r requirements.txt\n"
            "& \".\\.venv\\Scripts\\python.exe\" main.py\n"
            "```\n"
            "O simplemente haz doble clic en **setup.bat** y luego **run.bat**.\n\n"
            "### Windows (CMD)\n"
            "```bat\n"
            "setup.bat\n"
            "run.bat\n"
            "```\n\n"
            "### Linux / macOS\n"
            "```bash\n"
            "chmod +x setup.sh run.sh\n"
            "./setup.sh\n"
            "./run.sh\n"
            "```\n\n"
            "## En VSCode\n"
            "1. Abre esta carpeta.\n"
            "2. `Ctrl+Shift+P` -> **Python: Select Interpreter** -> elige `.venv`.\n"
            "3. Ejecuta `main.py` con el botón ▶.\n\n"
            "> Si ves `ModuleNotFoundError: No module named '" + pkg + "'`, es que estás\n"
            "> usando el Python global en vez del de `.venv`. Selecciona el intérprete\n"
            "> de `.venv` (paso 2) o ejecuta `run.bat`.\n"
        )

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
