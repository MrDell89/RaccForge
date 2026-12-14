"""
Export dialog — configure and run code export.
"""
from __future__ import annotations
from pathlib import Path
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QComboBox,
    QLineEdit, QPushButton, QFileDialog, QCheckBox, QMessageBox,
    QProgressBar,
)
from PySide6.QtCore import Qt, QThread, Signal, QObject
from PySide6.QtGui import QFont

from raccforge.core.registry import registry
from raccforge.core.event_bus import bus


class _ExportWorker(QObject):
    finished = Signal(str)    # output path
    error = Signal(str)

    def __init__(self, framework: str, output_dir: Path, options: dict | None = None):
        super().__init__()
        self.framework = framework
        self.output_dir = output_dir
        self.options = options or {}

    def run(self):
        try:
            exporter_cls = registry.get_exporter(self.framework)
            if not exporter_cls:
                self.error.emit(f"No exporter found for '{self.framework}'")
                return
            project = registry.project
            exporter = exporter_cls(project)
            exporter.options = self.options
            exporter.export(self.output_dir)
            self.finished.emit(str(self.output_dir))
        except Exception as e:
            self.error.emit(str(e))


class ExportDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Export Project")
        self.setMinimumWidth(480)
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(8)

        # Framework
        layout.addWidget(QLabel("Target Framework:"))
        self._framework_combo = QComboBox()
        frameworks = ["pyside6", "pyqt6", "customtkinter", "tkinter"]
        self._framework_combo.addItems(frameworks)
        project = registry.project
        if project:
            idx = frameworks.index(project.target_framework) if project.target_framework in frameworks else 0
            self._framework_combo.setCurrentIndex(idx)
        layout.addWidget(self._framework_combo)

        # Output directory
        layout.addWidget(QLabel("Output Directory:"))
        dir_row = QHBoxLayout()
        self._dir_edit = QLineEdit()
        if project and project.output_dir:
            self._dir_edit.setText(str(project.output_dir))
        dir_row.addWidget(self._dir_edit)
        browse_btn = QPushButton("Browse...")
        browse_btn.clicked.connect(self._browse)
        dir_row.addWidget(browse_btn)
        layout.addLayout(dir_row)

        # Options
        self._open_vscode = QCheckBox("Open in VSCode after export")
        self._open_vscode.setChecked(True)
        layout.addWidget(self._open_vscode)

        self._write_settings = QCheckBox("Write .vscode/settings.json")
        self._write_settings.setChecked(True)
        layout.addWidget(self._write_settings)

        # Generation options
        layout.addWidget(QLabel("Opciones de generación:"))
        self._opt_dark = QCheckBox("Incluir tema oscuro (theme.qss aplicado en main)")
        self._opt_dark.setChecked(False)
        layout.addWidget(self._opt_dark)
        self._opt_gitignore = QCheckBox("Generar .gitignore")
        self._opt_gitignore.setChecked(True)
        layout.addWidget(self._opt_gitignore)
        self._opt_scripts = QCheckBox("Generar setup/run scripts + README")
        self._opt_scripts.setChecked(True)
        self._opt_scripts.setEnabled(False)  # always on
        layout.addWidget(self._opt_scripts)

        # Progress
        self._progress = QProgressBar()
        self._progress.setRange(0, 0)
        self._progress.setVisible(False)
        layout.addWidget(self._progress)

        # Buttons
        btn_row = QHBoxLayout()
        btn_row.addStretch()
        cancel_btn = QPushButton("Cancel")
        cancel_btn.clicked.connect(self.reject)
        self._export_btn = QPushButton("Export")
        self._export_btn.setDefault(True)
        self._export_btn.clicked.connect(self._do_export)
        btn_row.addWidget(cancel_btn)
        btn_row.addWidget(self._export_btn)
        layout.addLayout(btn_row)

    def _browse(self):
        path = QFileDialog.getExistingDirectory(self, "Select Output Directory")
        if path:
            self._dir_edit.setText(path)

    def _do_export(self):
        output_dir = self._dir_edit.text().strip()
        if not output_dir:
            QMessageBox.warning(self, "Export", "Please select an output directory.")
            return

        framework = self._framework_combo.currentText()
        self._export_btn.setEnabled(False)
        self._progress.setVisible(True)

        options = {
            "dark_theme": self._opt_dark.isChecked(),
            "gitignore": self._opt_gitignore.isChecked(),
        }
        self._worker = _ExportWorker(framework, Path(output_dir), options)
        self._thread = QThread()
        self._worker.moveToThread(self._thread)
        self._thread.started.connect(self._worker.run)
        self._worker.finished.connect(self._on_finished)
        self._worker.error.connect(self._on_error)
        self._worker.finished.connect(self._thread.quit)
        self._worker.error.connect(self._thread.quit)
        self._thread.start()

    def _on_finished(self, output_path: str):
        self._progress.setVisible(False)
        bus.status_message.emit(f"Exported to {output_path}", 4000)
        if self._open_vscode.isChecked():
            from raccforge.vscode_integration.project_detector import VSCodeProjectDetector
            try:
                VSCodeProjectDetector(Path(output_path)).open_in_vscode()
            except RuntimeError:
                pass
        QMessageBox.information(self, "Export Complete",
                                f"Project exported successfully to:\n{output_path}")
        self.accept()

    def _on_error(self, error: str):
        self._progress.setVisible(False)
        self._export_btn.setEnabled(True)
        QMessageBox.critical(self, "Export Failed", f"Export error:\n{error}")
