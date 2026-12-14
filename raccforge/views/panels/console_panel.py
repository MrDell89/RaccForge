"""
Integrated console — a lightweight terminal INSIDE RaccForge (not the system
one). Runs commands via QProcess and streams output. Handy for pip install,
running the exported app, git, etc. without leaving the program.
"""
from __future__ import annotations
import os
import sys
from pathlib import Path
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPlainTextEdit, QLineEdit,
    QPushButton, QLabel, QComboBox,
)
from PySide6.QtCore import QProcess, Qt
from PySide6.QtGui import QFont, QColor

from raccforge.core.event_bus import bus
from raccforge.core.registry import registry


class ConsolePanel(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._proc: QProcess | None = None
        self._history: list[str] = []
        self._hist_index = 0
        self._setup_ui()
        bus.run_log.connect(self._append)

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(4)

        top = QHBoxLayout()
        title = QLabel("Terminal integrada")
        title.setFont(QFont("Arial", 10, QFont.Weight.Bold))
        top.addWidget(title)
        top.addStretch()
        self._cwd_label = QLabel("")
        self._cwd_label.setStyleSheet("color:#888; font-size:10px;")
        top.addWidget(self._cwd_label)
        clear = QPushButton("Limpiar")
        clear.clicked.connect(lambda: self._output.clear())
        top.addWidget(clear)
        stop = QPushButton("Detener")
        stop.clicked.connect(self._stop)
        top.addWidget(stop)
        layout.addLayout(top)

        self._output = QPlainTextEdit()
        self._output.setReadOnly(True)
        self._output.setFont(QFont("Consolas", 10))
        self._output.setStyleSheet(
            "QPlainTextEdit { background:#101010; color:#D4D4D4; border:1px solid #333; }")
        layout.addWidget(self._output)

        row = QHBoxLayout()
        self._prompt = QLabel("›")
        self._prompt.setStyleSheet("color:#E0AF68; font-weight:bold;")
        row.addWidget(self._prompt)
        self._input = QLineEdit()
        self._input.setPlaceholderText("Escribe un comando (ej. pip install pyside6) y pulsa Enter")
        self._input.returnPressed.connect(self._run_input)
        self._input.installEventFilter(self)
        row.addWidget(self._input)
        run_btn = QPushButton("Ejecutar")
        run_btn.clicked.connect(self._run_input)
        row.addWidget(run_btn)
        layout.addLayout(row)

        # Quick shortcuts
        quick = QHBoxLayout()
        quick.addWidget(QLabel("Rápido:"))
        for label, cmd in [
            ("pip install pyside6", "pip install pyside6"),
            ("python --version", "python --version"),
            ("dir", "dir" if os.name == "nt" else "ls"),
        ]:
            b = QPushButton(label)
            b.clicked.connect(lambda _=False, c=cmd: self._run_command(c))
            quick.addWidget(b)
        quick.addStretch()
        layout.addLayout(quick)

        self._update_cwd_label()

    # ------------------------------------------------------------------ cwd

    def _current_dir(self) -> str:
        project = registry.project
        if project:
            if project.output_dir and Path(project.output_dir).exists():
                return str(project.output_dir)
            if project.file_path:
                return str(Path(project.file_path).parent)
        return os.getcwd()

    def _update_cwd_label(self):
        self._cwd_label.setText(self._current_dir())

    # ------------------------------------------------------------------ run

    def _run_input(self):
        cmd = self._input.text().strip()
        if not cmd:
            return
        self._history.append(cmd)
        self._hist_index = len(self._history)
        self._input.clear()
        self._run_command(cmd)

    def _run_command(self, cmd: str):
        if self._proc is not None and self._proc.state() != QProcess.ProcessState.NotRunning:
            self._append("\n[!] Ya hay un proceso en ejecución. Pulsa Detener primero.\n")
            return
        self._update_cwd_label()
        cwd = self._current_dir()
        self._append(f"\n› {cmd}\n")

        self._proc = QProcess(self)
        self._proc.setWorkingDirectory(cwd)
        self._proc.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        self._proc.readyReadStandardOutput.connect(self._on_output)
        self._proc.finished.connect(self._on_finished)
        self._proc.errorOccurred.connect(self._on_error)

        if os.name == "nt":
            self._proc.start("cmd", ["/c", cmd])
        else:
            self._proc.start("/bin/sh", ["-c", cmd])

    def _on_output(self):
        if self._proc:
            data = bytes(self._proc.readAllStandardOutput()).decode("utf-8", errors="replace")
            self._append(data)

    def _on_finished(self, code, status):
        self._append(f"\n[proceso finalizado, código {code}]\n")

    def _on_error(self, err):
        self._append(f"\n[error al ejecutar: {err}]\n")

    def _stop(self):
        if self._proc and self._proc.state() != QProcess.ProcessState.NotRunning:
            self._proc.kill()
            self._append("\n[proceso detenido]\n")

    def _append(self, text: str):
        self._output.moveCursor(self._output.textCursor().MoveOperation.End)
        self._output.insertPlainText(text)
        self._output.moveCursor(self._output.textCursor().MoveOperation.End)

    # ------------------------------------------------------------------ history nav

    def eventFilter(self, obj, event):
        from PySide6.QtCore import QEvent
        if obj is self._input and event.type() == QEvent.Type.KeyPress:
            if event.key() == Qt.Key.Key_Up:
                if self._history and self._hist_index > 0:
                    self._hist_index -= 1
                    self._input.setText(self._history[self._hist_index])
                return True
            if event.key() == Qt.Key.Key_Down:
                if self._history and self._hist_index < len(self._history) - 1:
                    self._hist_index += 1
                    self._input.setText(self._history[self._hist_index])
                else:
                    self._input.clear()
                return True
        return super().eventFilter(obj, event)
