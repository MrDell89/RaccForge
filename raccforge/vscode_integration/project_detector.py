"""
VSCode project detection and integration utilities.
"""
from __future__ import annotations
import json
import os
import subprocess
from pathlib import Path


class VSCodeProjectDetector:
    def __init__(self, root: Path):
        self.root = Path(root)

    def detect(self) -> dict:
        return {
            "is_python_project": self._has_python_files(),
            "venv_path": self._find_venv(),
            "requirements": self._find_requirements(),
            "framework": self._detect_framework(),
            "has_git": (self.root / ".git").exists(),
            "has_vscode": (self.root / ".vscode").exists(),
            "entry_points": self._find_entry_points(),
        }

    def _has_python_files(self) -> bool:
        return any(self.root.rglob("*.py"))

    def _find_venv(self) -> Path | None:
        candidates = ["venv", ".venv", "env", ".env"]
        for name in candidates:
            p = self.root / name
            if (p / "Scripts" / "python.exe").exists():   # Windows
                return p
            if (p / "bin" / "python").exists():            # Unix
                return p
        return None

    def _find_requirements(self) -> list[str]:
        req_file = self.root / "requirements.txt"
        if req_file.exists():
            return req_file.read_text(encoding="utf-8").splitlines()
        return []

    def _detect_framework(self) -> str:
        reqs = "\n".join(self._find_requirements()).lower()
        if "pyside6" in reqs:
            return "pyside6"
        if "pyqt6" in reqs:
            return "pyqt6"
        if "customtkinter" in reqs:
            return "customtkinter"
        for py_file in self.root.rglob("*.py"):
            try:
                content = py_file.read_text(encoding="utf-8", errors="ignore")
                if "PySide6" in content:
                    return "pyside6"
                if "PyQt6" in content:
                    return "pyqt6"
                if "customtkinter" in content:
                    return "customtkinter"
                if "import tkinter" in content or "from tkinter" in content:
                    return "tkinter"
            except Exception:
                pass
        return "unknown"

    def _find_entry_points(self) -> list[str]:
        entries = []
        for name in ["main.py", "app.py", "run.py", "__main__.py"]:
            if (self.root / name).exists():
                entries.append(name)
        return entries

    def open_in_vscode(self, file_path: Path | None = None):
        target = str(file_path or self.root)
        try:
            subprocess.Popen(["code", target], shell=True)
        except FileNotFoundError:
            raise RuntimeError("VSCode ('code') not found in PATH")

    def write_vscode_settings(self, venv_path: Path | None = None):
        vscode_dir = self.root / ".vscode"
        vscode_dir.mkdir(exist_ok=True)
        settings_file = vscode_dir / "settings.json"
        settings = {}
        if settings_file.exists():
            try:
                settings = json.loads(settings_file.read_text(encoding="utf-8"))
            except Exception:
                pass
        if venv_path:
            rel = os.path.relpath(venv_path / "Scripts" / "python.exe", self.root)
            settings["python.defaultInterpreterPath"] = "${workspaceFolder}/" + rel.replace("\\", "/")
        settings.setdefault("editor.formatOnSave", True)
        settings.setdefault("python.analysis.typeCheckingMode", "basic")
        settings_file.write_text(json.dumps(settings, indent=2), encoding="utf-8")
