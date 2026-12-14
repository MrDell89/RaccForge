"""
Live run / hot reload — exports the current design to a temp folder and runs it
as a child process, streaming output to the integrated console. "Reload" stops,
re-exports and restarts, so you can see design changes running without leaving
RaccForge.
"""
from __future__ import annotations
import sys
import tempfile
from pathlib import Path
from PySide6.QtCore import QProcess, QObject

from raccforge.core.registry import registry
from raccforge.core.event_bus import bus


class RunManager(QObject):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._proc: QProcess | None = None
        self._run_dir: Path | None = None
        self.auto_reload = False

    # ------------------------------------------------------------------ public

    def run(self):
        project = registry.project
        if not project:
            return
        framework = project.target_framework
        if framework == "mixed":
            framework = "pyside6"   # mixed has no concrete target; default
        exporter_cls = registry.get_exporter(framework)
        if not exporter_cls:
            bus.run_log.emit(f"\n[!] No hay exportador para '{framework}'\n")
            return

        self.stop()
        if self._run_dir is None:
            self._run_dir = Path(tempfile.mkdtemp(prefix="raccforge_run_"))

        bus.run_log.emit(f"\n=== Exportando a {self._run_dir} ({framework}) ===\n")
        try:
            registry.project.output_dir = self._run_dir
            exporter_cls(project).export(self._run_dir)
        except Exception as e:
            bus.run_log.emit(f"\n[!] Error al exportar: {e}\n")
            return

        python = self._python_executable()
        if not python:
            bus.run_log.emit(
                "\n[!] No se encontró un intérprete de Python para ejecutar el proyecto.\n"
                "    Instala Python (https://python.org) y asegúrate de que esté en el PATH,\n"
                "    o ejecuta 'setup.bat' dentro de la carpeta exportada para crear el .venv.\n")
            return
        # Safety: never relaunch RaccForge itself
        import os
        if os.path.basename(python).lower().startswith("raccforge"):
            bus.run_log.emit("\n[!] El intérprete resuelto es la propia app; abortando para no reabrir RaccForge.\n")
            return
        bus.run_log.emit(f"=== Ejecutando: {python} main.py ===\n")
        self._proc = QProcess(self)
        self._proc.setWorkingDirectory(str(self._run_dir))
        self._proc.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        self._proc.readyReadStandardOutput.connect(self._on_output)
        self._proc.finished.connect(
            lambda code, _s: bus.run_log.emit(f"\n[app finalizada, código {code}]\n"))
        self._proc.errorOccurred.connect(
            lambda err: bus.run_log.emit(f"\n[error: {err}]\n"))
        self._proc.start(python, ["main.py"])

    def reload(self):
        bus.run_log.emit("\n=== Hot reload ===\n")
        self.run()

    def stop(self):
        if self._proc is not None and self._proc.state() != QProcess.ProcessState.NotRunning:
            self._proc.kill()
            self._proc.waitForFinished(1500)
        self._proc = None

    def is_running(self) -> bool:
        return self._proc is not None and self._proc.state() != QProcess.ProcessState.NotRunning

    def on_design_changed(self):
        """Called when the design changes; reloads if auto-reload is on and running."""
        if self.auto_reload and self.is_running():
            self.reload()

    # ------------------------------------------------------------------ helpers

    def _python_executable(self) -> str:
        """
        Find a REAL Python interpreter to run the exported project.
        Important: when RaccForge itself is packaged with PyInstaller,
        sys.executable is 'RaccForge.exe' (not python) — using it would just
        relaunch RaccForge instead of running the project. So we never use it
        when frozen, and look for a real interpreter instead.
        """
        import shutil
        # 1) Project venv (preferred — has the right dependencies)
        project = registry.project
        candidates: list[Path] = []
        if project and project.venv_path:
            candidates += [Path(project.venv_path) / "Scripts" / "python.exe",
                           Path(project.venv_path) / "bin" / "python"]
        # 2) A venv inside the run/output directory (created by setup scripts)
        if self._run_dir:
            candidates += [self._run_dir / ".venv" / "Scripts" / "python.exe",
                           self._run_dir / ".venv" / "bin" / "python"]
        for c in candidates:
            if c.exists():
                return str(c)

        # 3) Running from source -> sys.executable IS a python interpreter
        if not getattr(sys, "frozen", False):
            return sys.executable

        # 4) Frozen build -> locate a system Python on PATH
        for name in ("python", "python3", "py"):
            found = shutil.which(name)
            if found:
                return found
        return ""   # signal: no interpreter found

    def _on_output(self):
        if self._proc:
            data = bytes(self._proc.readAllStandardOutput()).decode("utf-8", errors="replace")
            bus.run_log.emit(data)
